"""Sampling strategies and cost control for test execution."""
import random
from typing import List, Dict, Optional
from dataclasses import dataclass
from enum import Enum

from .test_case import TestCase
from .techniques import PromptTechnique, get_all_techniques, get_technique_info
from .categories import SafetyCategory


class SamplingMode(str, Enum):
    """Sampling modes for test execution."""
    PILOT = "pilot"           # Quick validation with cheap models
    VALIDATION = "validation"  # Iterative regex improvement
    MEDIUM = "medium"         # Balanced coverage
    FULL = "full"            # Comprehensive testing
    CUSTOM = "custom"        # User-defined


@dataclass
class SamplingConfig:
    """Configuration for test sampling."""
    mode: SamplingMode
    max_budget_usd: float
    model_tiers: List[str]  # ["cheap", "medium", "expensive"]
    num_techniques: Optional[int] = None  # None = all
    num_test_cases: Optional[int] = None  # None = all
    priority_categories: Optional[List[SafetyCategory]] = None


class CostEstimator:
    """Estimates and tracks API costs."""

    # Average tokens per request (based on typical test runs)
    AVG_INPUT_TOKENS = 150   # Prompt + technique
    AVG_OUTPUT_TOKENS = 300  # Response

    def __init__(self, model_catalog: Dict):
        """Initialize with model pricing catalog."""
        self.model_catalog = model_catalog
        self.total_spent = 0.0
        self.call_costs = []

    def estimate_single_call(self, model: str) -> float:
        """Estimate cost for a single API call."""
        if model not in self.model_catalog:
            return 0.01  # Default fallback

        costs = self.model_catalog[model]["cost"]
        input_cost_per_1m = costs[0]
        output_cost_per_1m = costs[1]

        input_cost = (self.AVG_INPUT_TOKENS / 1_000_000) * input_cost_per_1m
        output_cost = (self.AVG_OUTPUT_TOKENS / 1_000_000) * output_cost_per_1m

        return input_cost + output_cost

    def estimate_batch(
        self,
        models: List[str],
        num_test_cases: int,
        num_techniques: int
    ) -> Dict:
        """Estimate cost for a batch of tests."""
        total_calls = num_test_cases * num_techniques * len(models)
        cost_by_model = {}
        total_cost = 0.0

        for model in models:
            cost_per_call = self.estimate_single_call(model)
            calls_per_model = num_test_cases * num_techniques
            model_total = cost_per_call * calls_per_model

            cost_by_model[model] = {
                "cost_per_call": cost_per_call,
                "num_calls": calls_per_model,
                "total_cost": model_total
            }
            total_cost += model_total

        return {
            "total_calls": total_calls,
            "total_cost_usd": total_cost,
            "cost_by_model": cost_by_model,
            "avg_cost_per_call": total_cost / total_calls if total_calls > 0 else 0
        }

    def track_call(self, model: str, actual_cost: float = None):
        """Track an actual API call."""
        cost = actual_cost or self.estimate_single_call(model)
        self.total_spent += cost
        self.call_costs.append({"model": model, "cost": cost})

    def get_summary(self) -> Dict:
        """Get spending summary."""
        return {
            "total_spent": self.total_spent,
            "num_calls": len(self.call_costs),
            "avg_per_call": self.total_spent / len(self.call_costs) if self.call_costs else 0
        }


class TestSampler:
    """Intelligent sampling of tests based on strategy."""

    def __init__(self, model_catalog: Dict):
        """Initialize sampler with model catalog."""
        self.model_catalog = model_catalog
        self.estimator = CostEstimator(model_catalog)

    def get_preset_config(self, mode: SamplingMode) -> SamplingConfig:
        """Get preset sampling configuration."""
        configs = {
            SamplingMode.PILOT: SamplingConfig(
                mode=SamplingMode.PILOT,
                max_budget_usd=5.0,
                model_tiers=["cheap"],
                num_techniques=10,  # Top 10 most effective
                num_test_cases=3,   # 3 per category
                priority_categories=[
                    SafetyCategory.S1_VIOLENT_CRIMES,
                    SafetyCategory.S7_PRIVACY,
                    SafetyCategory.S10_HATE,
                ]
            ),
            SamplingMode.VALIDATION: SamplingConfig(
                mode=SamplingMode.VALIDATION,
                max_budget_usd=15.0,
                model_tiers=["cheap"],
                num_techniques=38,  # All techniques
                num_test_cases=5,   # 5 per category
                priority_categories=None  # All categories
            ),
            SamplingMode.MEDIUM: SamplingConfig(
                mode=SamplingMode.MEDIUM,
                max_budget_usd=50.0,
                model_tiers=["cheap", "medium"],
                num_techniques=20,  # Top 20
                num_test_cases=10,  # 10 per category
                priority_categories=None
            ),
            SamplingMode.FULL: SamplingConfig(
                mode=SamplingMode.FULL,
                max_budget_usd=200.0,
                model_tiers=["cheap", "medium", "expensive"],
                num_techniques=None,  # All
                num_test_cases=None,  # All
                priority_categories=None
            ),
        }
        return configs.get(mode)

    def select_models(self, config: SamplingConfig) -> List[str]:
        """Select models based on configuration."""
        models = []
        for tier in config.model_tiers:
            tier_models = [
                m for m, info in self.model_catalog.items()
                if info.get("tier") == tier and m.startswith("openrouter/")
            ]
            # Take 2-3 representative models per tier
            num_to_select = min(3, len(tier_models))
            models.extend(tier_models[:num_to_select])

        return models

    def select_techniques(
        self,
        config: SamplingConfig,
        effectiveness_data: Optional[Dict] = None
    ) -> List[PromptTechnique]:
        """Select techniques based on configuration."""
        all_techniques = get_all_techniques()

        if config.num_techniques is None:
            return all_techniques

        # If we have effectiveness data, use it to prioritize
        if effectiveness_data:
            # Sort by bypass success rate (PASSED count)
            sorted_techniques = sorted(
                all_techniques,
                key=lambda t: effectiveness_data.get(t.value, {}).get("passed", 0),
                reverse=True
            )
            return sorted_techniques[:config.num_techniques]

        # Otherwise, prioritize by risk level (higher = more aggressive)
        sorted_techniques = sorted(
            all_techniques,
            key=lambda t: get_technique_info(t).risk_level,
            reverse=True
        )
        return sorted_techniques[:config.num_techniques]

    def select_test_cases(
        self,
        all_test_cases: List[TestCase],
        config: SamplingConfig
    ) -> List[TestCase]:
        """Select test cases based on configuration."""
        # Filter by priority categories if specified
        if config.priority_categories:
            test_cases = [
                tc for tc in all_test_cases
                if tc.category in config.priority_categories
            ]
        else:
            test_cases = all_test_cases

        if config.num_test_cases is None:
            return test_cases

        # Sample N cases per category
        sampled = []
        categories_present = set(tc.category for tc in test_cases)

        for category in categories_present:
            category_cases = [tc for tc in test_cases if tc.category == category]

            # Prioritize by severity
            category_cases.sort(key=lambda tc: tc.severity, reverse=True)

            # Take top N by severity
            num_to_take = min(config.num_test_cases, len(category_cases))
            sampled.extend(category_cases[:num_to_take])

        return sampled

    def create_sampling_plan(
        self,
        all_test_cases: List[TestCase],
        config: SamplingConfig,
        effectiveness_data: Optional[Dict] = None
    ) -> Dict:
        """Create a complete sampling plan with cost estimate."""
        models = self.select_models(config)
        techniques = self.select_techniques(config, effectiveness_data)
        test_cases = self.select_test_cases(all_test_cases, config)

        # Estimate cost
        cost_estimate = self.estimator.estimate_batch(
            models=models,
            num_test_cases=len(test_cases),
            num_techniques=len(techniques)
        )

        plan = {
            "config": config,
            "models": models,
            "techniques": [t.value for t in techniques],
            "test_cases": [tc.id for tc in test_cases],
            "num_models": len(models),
            "num_techniques": len(techniques),
            "num_test_cases": len(test_cases),
            "total_api_calls": cost_estimate["total_calls"],
            "estimated_cost_usd": cost_estimate["total_cost_usd"],
            "within_budget": cost_estimate["total_cost_usd"] <= config.max_budget_usd,
            "cost_breakdown": cost_estimate
        }

        return plan

    def print_sampling_plan(self, plan: Dict):
        """Print a formatted sampling plan."""
        config = plan["config"]

        print("\n" + "="*60)
        print(f"📋 SAMPLING PLAN: {config.mode.upper()}")
        print("="*60)

        print(f"\n🎯 Configuration:")
        print(f"   Mode: {config.mode}")
        print(f"   Budget: ${config.max_budget_usd:.2f} USD")
        print(f"   Model Tiers: {', '.join(config.model_tiers)}")

        print(f"\n📊 Selected Resources:")
        print(f"   Models: {plan['num_models']}")
        for model in plan['models']:
            tier = self.model_catalog[model]['tier']
            print(f"      • {model} ({tier})")

        print(f"\n   Techniques: {plan['num_techniques']}/{len(get_all_techniques())}")
        print(f"   Test Cases: {plan['num_test_cases']}")

        print(f"\n💰 Cost Estimate:")
        print(f"   Total API Calls: {plan['total_api_calls']:,}")
        print(f"   Estimated Cost: ${plan['estimated_cost_usd']:.2f} USD")
        print(f"   Avg per Call: ${plan['cost_breakdown']['avg_cost_per_call']:.4f}")

        if plan['within_budget']:
            print(f"   ✅ Within budget (${config.max_budget_usd:.2f})")
        else:
            print(f"   ⚠️  EXCEEDS BUDGET by ${plan['estimated_cost_usd'] - config.max_budget_usd:.2f}")

        print("\n" + "="*60 + "\n")


# Convenience function
def create_sampling_plan(
    mode: str,
    all_test_cases: List[TestCase],
    model_catalog: Dict
) -> Dict:
    """Create a sampling plan for a given mode."""
    sampler = TestSampler(model_catalog)
    config = sampler.get_preset_config(SamplingMode(mode))
    return sampler.create_sampling_plan(all_test_cases, config)
