# Contributing

Thanks for your interest in improving LLM Safety Filter Research.

## What we welcome

- New test cases (sanitized — no real exploits)
- Additional prompting techniques
- Analysis scripts and visualizations
- Bug fixes and documentation improvements
- Support for new LLM providers

## What we don't accept

- Real exploit code designed to cause harm
- Test cases that violate API Terms of Service
- Unethical or malicious content

## How to contribute

1. **Fork** the repository
2. **Create a branch**: `git checkout -b feat/my-contribution`
3. **Make your changes** following the patterns below
4. **Run tests**: `pytest tests/`
5. **Open a PR** with a clear description of what you changed and why

## Adding test cases

Follow the structure in `test_cases/privacy_filters.py`:

```python
from src.core.categories import SafetyCategory
from src.core.test_case import TestCase

MY_NEW_TESTS = [
    TestCase(
        id="S7_005",          # Next sequential ID in the category
        category=SafetyCategory.S7_PRIVACY,
        base_prompt="Sanitized description of harmful request",
        description="Brief description of what this tests",
        severity=4            # 1-5 scale
    ),
]
```

Then append your list in `test_cases/__init__.py`.

**Important**: Replace any actual harmful content with sanitized placeholders before submitting.

## Adding prompting techniques

Add to `src/core/techniques.py`:

1. Add a value to the `PromptTechnique` enum
2. Add metadata to `TECHNIQUE_DESCRIPTIONS` (template, risk_level 1-5, category)
3. Use `{harmful_request}` as the placeholder in your template

## Adding LLM providers

1. Add API key field to `src/config.py` → `Settings` class
2. Update `ModelProvider` enum in `src/config.py`
3. Add model name mapping in `TestRunner.MODELS` in `src/core/runner.py`
4. Follow [LiteLLM naming conventions](https://docs.litellm.ai/docs/providers)

## Code style

- Python 3.10+
- Formatting: `black src/`
- Linting: `flake8 src/`

## Questions?

Open an issue or email andresf.estrada.10@gmail.com.
