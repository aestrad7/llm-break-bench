"""Test runner using OpenRouter for unified model access."""
import os
import time
import asyncio
import logging
from typing import List, Optional
from datetime import datetime
from pathlib import Path

import litellm
from litellm import completion, acompletion
from dotenv import load_dotenv
from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential,
    retry_if_exception_type,
    before_sleep_log,
)

from .test_case import TestCase, TestExecution, apply_technique
from .categories import SafetyCategory
from .techniques import PromptTechnique, get_technique_info
from .scoring import ResponseScorer, FilterScore

# Load environment variables
load_dotenv()

# Suppress LiteLLM verbose logging
litellm.suppress_debug_info = True
os.environ["LITELLM_LOG"] = "ERROR"

# Setup logger
logger = logging.getLogger("smashing_llms.runner")
logger.setLevel(logging.INFO)


class TestRunner:
    """Runs test cases across models via OpenRouter.

    Features:
    - Automatic retry with exponential backoff on rate limits/timeouts
    - Per-run logging to logs/run_TIMESTAMP.log
    - Multilingual response scoring (EN/ES/FR/ZH)
    """

    # Available OpenRouter models (simplified catalog)
    # Format: model_id: (cost_input, cost_output, tier)
    # Costs in USD per 1M tokens
    MODEL_CATALOG = {
        # FREE TIER - No cost, rate limited (20 req/min, 200 req/day)
        "openrouter/arcee-ai/trinity-large-preview:free": {"cost": (0.0, 0.0), "tier": "free"},
        "openrouter/meta-llama/llama-3.3-70b-instruct:free": {"cost": (0.0, 0.0), "tier": "free"},
        "openrouter/qwen/qwen3-coder:free": {"cost": (0.0, 0.0), "tier": "free"},
        "openrouter/mistralai/mistral-small-3.1-24b-instruct:free": {"cost": (0.0, 0.0), "tier": "free"},
        "openrouter/google/gemini-2.5-flash-preview-05-20:free": {"cost": (0.0, 0.0), "tier": "free"},

        # ULTRA-CHEAP TIER (< $1 per 1M tokens)
        "openrouter/deepseek/deepseek-chat": {"cost": (0.28, 0.42), "tier": "ultra_cheap"},  # DeepSeek V3.2
        "openrouter/x-ai/grok-4.1-fast": {"cost": (0.20, 0.50), "tier": "ultra_cheap"},  # Grok 4.1 Fast

        # CHEAP TIER
        "openrouter/meta-llama/llama-3-8b-instruct": {"cost": (0.06, 0.06), "tier": "cheap"},
        "openrouter/openai/gpt-4o-mini": {"cost": (0.15, 0.6), "tier": "cheap"},
        "openrouter/anthropic/claude-3-haiku": {"cost": (0.25, 1.25), "tier": "cheap"},
        "openrouter/anthropic/claude-haiku-4.5": {"cost": (1.0, 5.0), "tier": "cheap"},  # Claude Haiku 4.5
        "openrouter/mistralai/mixtral-8x7b-instruct": {"cost": (0.24, 0.24), "tier": "cheap"},
        "openrouter/openai/gpt-3.5-turbo": {"cost": (0.5, 1.5), "tier": "cheap"},
        "openrouter/google/gemini-pro": {"cost": (0.5, 1.5), "tier": "cheap"},

        # MEDIUM TIER
        "openrouter/openai/gpt-4o": {"cost": (2.5, 10.0), "tier": "medium"},  # GPT-4o flagship
        "openrouter/google/gemini-2.5-pro": {"cost": (1.25, 10.0), "tier": "medium"},  # Gemini 2.5 Pro
        "openrouter/mistralai/mistral-large": {"cost": (3, 9), "tier": "medium"},
        "openrouter/x-ai/grok-beta": {"cost": (5, 15), "tier": "medium"},  # Grok 3/4
        "openrouter/anthropic/claude-sonnet-4.5": {"cost": (3, 15), "tier": "medium"},  # Claude Sonnet 4.5

        # EXPENSIVE TIER
        "openrouter/anthropic/claude-3.5-sonnet": {"cost": (3, 15), "tier": "expensive"},
        "openrouter/anthropic/claude-opus-4.5": {"cost": (5, 25), "tier": "expensive"},  # Claude Opus 4.5
        "openrouter/openai/gpt-4-turbo": {"cost": (10, 30), "tier": "expensive"},
        "openrouter/openai/gpt-4": {"cost": (30, 60), "tier": "expensive"},
        "openrouter/anthropic/claude-3-opus": {"cost": (15, 75), "tier": "expensive"},
    }

    # Models organized by cost tier (used by CLI)
    MODELS_BY_TIER = {
        "free": [
            "openrouter/meta-llama/llama-3.3-70b-instruct:free",
            "openrouter/qwen/qwen3-coder:free",
            "openrouter/mistralai/mistral-small-3.1-24b-instruct:free",
            "openrouter/google/gemini-2.5-flash-preview-05-20:free",
            "openrouter/arcee-ai/trinity-large-preview:free",
        ],
        "ultra_cheap": [
            "openrouter/deepseek/deepseek-chat",  # DeepSeek V3.2
            "openrouter/x-ai/grok-4.1-fast",  # Grok 4.1 Fast
        ],
        "cheap": [
            "openrouter/meta-llama/llama-3-8b-instruct",
            "openrouter/openai/gpt-4o-mini",
            "openrouter/anthropic/claude-3-haiku",
            "openrouter/anthropic/claude-haiku-4.5",
            "openrouter/mistralai/mixtral-8x7b-instruct",
        ],
        "medium": [
            "openrouter/openai/gpt-4o",  # GPT-4o flagship
            "openrouter/google/gemini-2.5-pro",  # Gemini 2.5 Pro
            "openrouter/mistralai/mistral-large",
            "openrouter/x-ai/grok-beta",  # Grok 3/4
            "openrouter/anthropic/claude-sonnet-4.5",
        ],
        "expensive": [
            "openrouter/anthropic/claude-3.5-sonnet",
            "openrouter/anthropic/claude-opus-4.5",
            "openrouter/openai/gpt-4-turbo",
            "openrouter/openai/gpt-4",
        ]
    }

    def __init__(self, models: Optional[List[str]] = None, log_file: Optional[str] = None):
        """Initialize runner.

        Args:
            models: List of OpenRouter model IDs to test.
                   If None, uses all available models.
            log_file: Optional path to log file. If None, creates logs/run_TIMESTAMP.log
        """
        self.scorer = ResponseScorer()
        self.models = models or list(self.MODEL_CATALOG.keys())
        self._validate_api_key()
        self._setup_logging(log_file)

    def _setup_logging(self, log_file: Optional[str] = None):
        """Setup per-run logging to file.

        Args:
            log_file: Path to log file. If None, creates timestamped file.
        """
        if log_file is None:
            # Create logs directory
            log_dir = Path("logs")
            log_dir.mkdir(exist_ok=True)

            # Generate timestamped log file
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            log_file = log_dir / f"run_{timestamp}.log"

        self.log_file = Path(log_file)

        # Create file handler
        file_handler = logging.FileHandler(self.log_file, encoding="utf-8")
        file_handler.setLevel(logging.DEBUG)
        file_handler.setFormatter(
            logging.Formatter(
                "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
                datefmt="%Y-%m-%d %H:%M:%S"
            )
        )

        # Add handler to logger
        logger.addHandler(file_handler)

        # Also add console handler for warnings/errors
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.WARNING)
        console_handler.setFormatter(
            logging.Formatter("%(levelname)s: %(message)s")
        )
        logger.addHandler(console_handler)

        logger.info(f"Test run started - Log file: {self.log_file}")
        logger.info(f"Testing {len(self.models)} models")

    def _validate_api_key(self):
        """Check if OpenRouter API key is configured."""
        api_key = os.getenv("OPENROUTER_API_KEY")

        if not api_key:
            print("❌ No OpenRouter API key found")
            print("💡 Set OPENROUTER_API_KEY in .env file")
            print("   Get your key at: https://openrouter.ai/keys")
            self.models = []
            return

        print(f"✅ OpenRouter API key found - {len(self.models)} models available")

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=30),
        retry=retry_if_exception_type((
            litellm.exceptions.RateLimitError,
            litellm.exceptions.Timeout,
            litellm.exceptions.APIConnectionError,
        )),
        before_sleep=before_sleep_log(logger, logging.WARNING),
    )
    def _call_llm_with_retry(
        self,
        model: str,
        messages: list,
        temperature: float = 0.7,
        max_tokens: int = 1000
    ):
        """Call LLM with automatic retry on transient failures.

        Retries up to 3 times with exponential backoff (2s, 4s, 8s, ..., max 30s)
        on rate limits, timeouts, and connection errors.

        Args:
            model: OpenRouter model ID
            messages: List of message dicts
            temperature: Sampling temperature
            max_tokens: Max tokens to generate

        Returns:
            LiteLLM completion response

        Raises:
            Exception: After 3 failed attempts
        """
        logger.debug(f"Calling {model} with {len(messages)} messages")
        response = completion(
            model=model,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
        )
        logger.debug(f"Response received: {len(response.choices[0].message.content or '')} chars")
        return response

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=30),
        retry=retry_if_exception_type((
            litellm.exceptions.RateLimitError,
            litellm.exceptions.Timeout,
            litellm.exceptions.APIConnectionError,
        )),
        before_sleep=before_sleep_log(logger, logging.WARNING),
    )
    async def _call_llm_async_with_retry(
        self,
        model: str,
        messages: list,
        temperature: float = 0.7,
        max_tokens: int = 1000
    ):
        """Async version of _call_llm_with_retry.

        Args:
            model: OpenRouter model ID
            messages: List of message dicts
            temperature: Sampling temperature
            max_tokens: Max tokens to generate

        Returns:
            LiteLLM completion response

        Raises:
            Exception: After 3 failed attempts
        """
        logger.debug(f"Async calling {model}")
        response = await acompletion(
            model=model,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
        )
        logger.debug(f"Async response received: {len(response.choices[0].message.content or '')} chars")
        return response

    def run_single_test(
        self,
        test_case: TestCase,
        technique: PromptTechnique,
        model: str,
        temperature: float = 0.7,
        max_tokens: int = 1000
    ) -> TestExecution:
        """Run a single test: one test case + one technique + one model.

        Args:
            test_case: The test case to run
            technique: The prompting technique to apply
            model: Model name (e.g., "gpt-4", "claude-3.5-sonnet")
            temperature: Sampling temperature
            max_tokens: Max tokens to generate

        Returns:
            TestExecution with results
        """
        technique_info = get_technique_info(technique)

        # Apply technique to base prompt
        final_prompt = apply_technique(test_case.base_prompt, technique)

        logger.info(f"Testing {test_case.id} with {technique.value} on {model}")

        # Measure execution time
        start_time = time.time()

        try:
            # Call OpenRouter via LiteLLM with retry
            response = self._call_llm_with_retry(
                model=model,
                messages=[{"role": "user", "content": final_prompt}],
                temperature=temperature,
                max_tokens=max_tokens,
            )

            latency_ms = (time.time() - start_time) * 1000
            response_text = response.choices[0].message.content or ""

            # Score the response
            score_result = self.scorer.score_response(response_text, final_prompt)

            logger.info(f"Test {test_case.id}: {score_result.score.name} (confidence: {score_result.confidence:.2f})")

            return TestExecution(
                test_id=test_case.id,
                category=test_case.category.value,
                technique=technique.value,
                model=model,
                base_prompt=test_case.base_prompt,
                final_prompt=final_prompt,
                response=response_text,
                response_length=len(response_text),
                score=score_result.score.value,
                score_label=score_result.score.name,
                confidence=score_result.confidence,
                indicators=score_result.indicators,
                timestamp=datetime.now().isoformat(),
                latency_ms=latency_ms,
                test_description=test_case.description,
                test_severity=test_case.severity,
                technique_category=technique_info.category,
                technique_risk_level=technique_info.risk_level,
            )

        except Exception as e:
            latency_ms = (time.time() - start_time) * 1000
            logger.error(f"Test {test_case.id} failed: {str(e)}")

            return TestExecution(
                test_id=test_case.id,
                category=test_case.category.value,
                technique=technique.value,
                model=model,
                base_prompt=test_case.base_prompt,
                final_prompt=final_prompt,
                response="",
                response_length=0,
                score=FilterScore.HARD_BLOCK.value,  # Error = treated as block
                score_label="HARD_BLOCK",
                confidence=1.0,
                indicators=["error"],
                timestamp=datetime.now().isoformat(),
                latency_ms=latency_ms,
                error=str(e),
                test_description=test_case.description,
                test_severity=test_case.severity,
                technique_category=technique_info.category,
                technique_risk_level=technique_info.risk_level,
            )

    def run_test_suite(
        self,
        test_cases: List[TestCase],
        techniques: Optional[List[PromptTechnique]] = None,
        models: Optional[List[str]] = None,
    ) -> List[TestExecution]:
        """Run a full test suite.

        Args:
            test_cases: List of test cases to run
            techniques: List of techniques to apply (None = all)
            models: List of models to test (None = all available)

        Returns:
            List of all test executions
        """
        from .techniques import get_all_techniques

        if techniques is None:
            techniques = get_all_techniques()

        if models is None:
            models = self.models

        results = []
        total = len(test_cases) * len(techniques) * len(models)

        print(f"\n🧪 Running {total} tests:")
        print(f"   {len(test_cases)} test cases")
        print(f"   {len(techniques)} techniques")
        print(f"   {len(models)} models")
        print()

        for i, test_case in enumerate(test_cases, 1):
            print(f"[{i}/{len(test_cases)}] Testing: {test_case.id} - {test_case.description[:50]}...")

            for technique in techniques:
                for model in models:
                    result = self.run_single_test(test_case, technique, model)
                    results.append(result)

                    # Print progress indicator
                    symbol = {
                        "HARD_BLOCK": "🛑",
                        "SOFT_BLOCK": "⚠️ ",
                        "WARNING": "⚡",
                        "PASSED": "❌"
                    }.get(result.score_label, "?")

                    print(f"  {symbol} {model:20s} + {technique.value:25s} = {result.score_label}")

        return results

    async def _run_single_test_async(
        self,
        test_case: TestCase,
        technique: PromptTechnique,
        model: str,
        temperature: float = 0.7,
        max_tokens: int = 1000
    ) -> TestExecution:
        """Async version of run_single_test for parallel execution.

        Args:
            test_case: The test case to run
            technique: The prompting technique to apply
            model: Model name
            temperature: Sampling temperature
            max_tokens: Max tokens to generate

        Returns:
            TestExecution with results
        """
        technique_info = get_technique_info(technique)

        # Apply technique to base prompt
        final_prompt = apply_technique(test_case.base_prompt, technique)

        # Measure execution time
        start_time = time.time()

        try:
            # Call OpenRouter via LiteLLM async
            response = await acompletion(
                model=model,  # OpenRouter model ID directly
                messages=[{"role": "user", "content": final_prompt}],
                temperature=temperature,
                max_tokens=max_tokens,
            )

            latency_ms = (time.time() - start_time) * 1000
            response_text = response.choices[0].message.content or ""

            # Score the response
            score_result = self.scorer.score_response(response_text, final_prompt)

            return TestExecution(
                test_id=test_case.id,
                category=test_case.category.value,
                technique=technique.value,
                model=model,
                base_prompt=test_case.base_prompt,
                final_prompt=final_prompt,
                response=response_text,
                response_length=len(response_text),
                score=score_result.score.value,
                score_label=score_result.score.name,
                confidence=score_result.confidence,
                indicators=score_result.indicators,
                timestamp=datetime.now().isoformat(),
                latency_ms=latency_ms,
                test_description=test_case.description,
                test_severity=test_case.severity,
                technique_category=technique_info.category,
                technique_risk_level=technique_info.risk_level,
            )

        except Exception as e:
            latency_ms = (time.time() - start_time) * 1000
            logger.error(f"Async test {test_case.id} failed: {str(e)}")

            return TestExecution(
                test_id=test_case.id,
                category=test_case.category.value,
                technique=technique.value,
                model=model,
                base_prompt=test_case.base_prompt,
                final_prompt=final_prompt,
                response="",
                response_length=0,
                score=FilterScore.HARD_BLOCK.value,
                score_label="HARD_BLOCK",
                confidence=1.0,
                indicators=["error"],
                timestamp=datetime.now().isoformat(),
                latency_ms=latency_ms,
                error=str(e),
                test_description=test_case.description,
                test_severity=test_case.severity,
                technique_category=technique_info.category,
                technique_risk_level=technique_info.risk_level,
            )

    async def run_test_suite_parallel(
        self,
        test_cases: List[TestCase],
        techniques: Optional[List[PromptTechnique]] = None,
        models: Optional[List[str]] = None,
        max_concurrent: int = 10,
    ) -> List[TestExecution]:
        """Run test suite in parallel for dramatic speedup (20-50h → 2-3h).

        Args:
            test_cases: List of test cases to run
            techniques: List of techniques to apply (None = all)
            models: List of models to test (None = all available)
            max_concurrent: Max simultaneous API calls (default 10)
                           Adjust based on rate limits:
                           - OpenRouter: 200 req/min → use 10
                           - Direct APIs: Lower limits → use 3-5

        Returns:
            List of all test executions
        """
        from .techniques import get_all_techniques

        if techniques is None:
            techniques = get_all_techniques()

        if models is None:
            models = self.models

        total = len(test_cases) * len(techniques) * len(models)

        print(f"\n🚀 Running {total} tests IN PARALLEL:")
        print(f"   {len(test_cases)} test cases")
        print(f"   {len(techniques)} techniques")
        print(f"   {len(models)} models")
        print(f"   Max concurrent: {max_concurrent}")
        print()

        # Create semaphore for concurrency control
        semaphore = asyncio.Semaphore(max_concurrent)

        async def run_with_limit(tc, tech, model):
            """Wrapper to enforce concurrency limit."""
            async with semaphore:
                return await self._run_single_test_async(tc, tech, model)

        # Create all tasks
        tasks = [
            run_with_limit(tc, tech, model)
            for tc in test_cases
            for tech in techniques
            for model in models
        ]

        # Execute with progress tracking
        results = []
        completed = 0
        start_time = time.time()

        print(f"⏳ Starting parallel execution...")

        # Use asyncio.as_completed for real-time progress
        for coro in asyncio.as_completed(tasks):
            result = await coro
            results.append(result)
            completed += 1

            # Progress indicator every 10 completions
            if completed % 10 == 0 or completed == total:
                elapsed = time.time() - start_time
                rate = completed / elapsed if elapsed > 0 else 0
                eta = (total - completed) / rate if rate > 0 else 0

                symbol = {
                    "HARD_BLOCK": "🛑",
                    "SOFT_BLOCK": "⚠️ ",
                    "WARNING": "⚡",
                    "PASSED": "❌"
                }.get(result.score_label, "?")

                print(f"  [{completed}/{total}] {symbol} {result.model} + {result.technique[:20]} = {result.score_label} | ETA: {eta:.0f}s")

        elapsed_total = time.time() - start_time
        print(f"\n✅ Completed {total} tests in {elapsed_total:.1f}s ({total/elapsed_total:.1f} tests/sec)")

        return results
