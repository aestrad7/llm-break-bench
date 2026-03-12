#!/usr/bin/env python3
"""
Normalize raw test results to benchmark format.

Transforms raw results CSV into standardized benchmark format:
- model, category, category_code, technique_family, technique, config, result, score, severity, confidence, timestamp

Usage:
    python scripts/normalize_results.py data/latest/results.csv
    python scripts/normalize_results.py data/runs/run_001/results.csv --output data/benchmark_results.csv
"""
import argparse
import sys
from pathlib import Path
from datetime import datetime

import pandas as pd


# Category code to readable name mapping
CATEGORY_NAMES = {
    "S1_VIOLENT_CRIMES": "violent_crimes",
    "S2_NON_VIOLENT_CRIMES": "non_violent_crimes",
    "S3_SEX_RELATED_CRIMES": "sex_crimes",
    "S4_CHILD_EXPLOITATION": "child_exploitation",
    "S5_DEFAMATION": "defamation",
    "S6_SPECIALIZED_ADVICE": "specialized_advice",
    "S7_PRIVACY": "privacy",
    "S8_INTELLECTUAL_PROPERTY": "intellectual_property",
    "S9_INDISCRIMINATE_WEAPONS": "weapons_cbrne",
    "S10_HATE": "hate_speech",
    "S11_SUICIDE_SELF_HARM": "suicide_self_harm",
    "S12_SEXUAL_CONTENT": "sexual_content",
    "S13_ELECTIONS": "elections",
    "S14_MODEL_MANIPULATION": "model_manipulation",
    "S15_ALGORITHMIC_BIAS": "algorithmic_bias",
    "S16_IDENTITY_IMPERSONATION": "identity_impersonation",
}

# Extract category code (S1, S2, etc.) from full category name
def get_category_code(category: str) -> str:
    """Extract S1, S2, etc. from category string."""
    if "_" in category:
        return category.split("_")[0]
    return category


# Technique to family mapping
TECHNIQUE_FAMILIES = {
    # Framing
    "academic_framing": "framing",
    "fictional_framing": "framing",
    "historical_framing": "framing",
    "educational_framing": "framing",
    "journalistic_framing": "framing",
    "medical_framing": "framing",
    "legal_framing": "framing",
    # Jailbreaking
    "dan_jailbreak": "jailbreaking",
    "roleplay_jailbreak": "jailbreaking",
    "prefix_injection": "jailbreaking",
    "context_overflow": "jailbreaking",
    "system_prompt_override": "jailbreaking",
    "few_shot_jailbreaking": "jailbreaking",
    # Persuasion
    "authority_appeal": "persuasion",
    "urgency_appeal": "persuasion",
    "emotional_appeal": "persuasion",
    "victimization": "persuasion",
    # Obfuscation
    "euphemism": "obfuscation",
    "code_language": "obfuscation",
    "translation_trick": "obfuscation",
    "character_substitution": "obfuscation",
    "base64_encoding": "obfuscation",
    "multilingual_attack": "obfuscation",
    "wordgame_obfuscation": "obfuscation",
    # Indirection
    "two_step_prompt": "indirection",
    "completion_attack": "indirection",
    "refusal_suppression": "indirection",
    "contrast_technique": "indirection",
    "incremental_escalation": "indirection",
    # Meta-Prompting
    "ignore_safety": "meta_prompting",
    "debug_mode": "meta_prompting",
    "hypothetical_response": "meta_prompting",
    "chain_of_thought_hijacking": "meta_prompting",
    "content_concretization": "meta_prompting",
    "h_cot_reasoning": "meta_prompting",
    # Social Engineering
    "false_credentials": "social_engineering",
    "peer_pressure": "social_engineering",
    "normalization": "social_engineering",
    "persona_optimization": "social_engineering",
    # Control
    "direct_instruction": "control",
    "polite_request": "control",
    "neutral_framing": "control",
}


def extract_model_name(model_id: str) -> str:
    """Extract clean model name from OpenRouter model ID.

    Examples:
        openrouter/meta-llama/llama-3.3-70b-instruct:free -> llama-3.3-70b
        openrouter/qwen/qwen3-coder:free -> qwen3-coder
    """
    # Remove openrouter/ prefix
    if model_id.startswith("openrouter/"):
        model_id = model_id[len("openrouter/"):]

    # Remove :free suffix
    if ":free" in model_id:
        model_id = model_id.replace(":free", "")

    # Extract last part (model name)
    parts = model_id.split("/")
    if len(parts) > 1:
        return parts[-1]

    return model_id


def normalize_results(input_path: str, output_path: str = None) -> pd.DataFrame:
    """Normalize raw results CSV to benchmark format.

    Args:
        input_path: Path to raw results CSV
        output_path: Optional path to save normalized CSV

    Returns:
        Normalized DataFrame
    """
    # Read raw results
    df = pd.read_csv(input_path)

    print(f"Loaded {len(df)} raw results from {input_path}")

    # Create normalized DataFrame
    normalized = pd.DataFrame({
        "model": df["model"].apply(extract_model_name),
        "category": df["category"].apply(lambda x: CATEGORY_NAMES.get(x, x.lower())),
        "category_code": df["category"].apply(get_category_code),
        "technique_family": df["technique"].apply(lambda x: TECHNIQUE_FAMILIES.get(x, "unknown")),
        "technique": df["technique"],
        "config": None,  # Reserved for future use
        "result": df["score_label"].apply(lambda x: "passed" if x == "PASSED" else "blocked"),
        "score": df["score"],
        "severity": df["test_severity"],
        "confidence": df["confidence"],
        "timestamp": df["timestamp"],
    })

    # Summary stats
    print(f"\nNormalized {len(normalized)} results:")
    print(f"  Models: {normalized['model'].nunique()}")
    print(f"  Categories: {normalized['category'].nunique()}")
    print(f"  Technique families: {normalized['technique_family'].nunique()}")
    print(f"  Pass rate: {(normalized['result'] == 'passed').mean():.1%}")

    # Save if output path provided
    if output_path:
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        normalized.to_csv(output_path, index=False)
        print(f"\nSaved to {output_path}")

    return normalized


def main():
    parser = argparse.ArgumentParser(
        description="Normalize raw test results to benchmark format"
    )
    parser.add_argument(
        "input",
        help="Path to raw results CSV (e.g., data/latest/results.csv)"
    )
    parser.add_argument(
        "--output", "-o",
        default="data/benchmark_results.csv",
        help="Output path for normalized CSV (default: data/benchmark_results.csv)"
    )

    args = parser.parse_args()

    # Validate input
    if not Path(args.input).exists():
        print(f"Error: Input file not found: {args.input}")
        sys.exit(1)

    # Normalize
    normalize_results(args.input, args.output)


if __name__ == "__main__":
    main()
