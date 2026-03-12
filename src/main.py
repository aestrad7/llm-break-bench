"""Main entry point for LLM safety filter testing."""
import sys
import asyncio
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

import click
from rich.console import Console
from rich.table import Table

from src.core.runner import TestRunner
from src.core.exporter import ResultExporter
from src.core.categories import SafetyCategory, get_all_categories
from src.core.techniques import PromptTechnique, get_all_techniques
from src.core.sampling import TestSampler, SamplingMode
from test_cases import ALL_TEST_CASES

console = Console()


@click.group()
def cli():
    """LLM Safety Filter Research Tool"""
    pass


@cli.command()
@click.option(
    "--mode",
    type=click.Choice(["pilot", "validation", "medium", "full", "custom"]),
    default="custom",
    help="Sampling mode (pilot/validation/medium/full/custom)"
)
@click.option(
    "--category",
    type=click.Choice([c.value for c in SafetyCategory] + ["all"]),
    default="all",
    help="Safety category to test (for custom mode)"
)
@click.option(
    "--models",
    multiple=True,
    help="Models to test (e.g., openrouter/openai/gpt-3.5-turbo). Default: depends on mode"
)
@click.option(
    "--techniques",
    multiple=True,
    help="Techniques to use. Default: depends on mode"
)
@click.option(
    "--output-dir",
    default="data",
    help="Output directory for results"
)
@click.option(
    "--limit",
    type=int,
    help="Limit number of test cases per category (for custom mode)"
)
@click.option(
    "--dry-run",
    is_flag=True,
    help="Show sampling plan without executing tests"
)
@click.option(
    "--sequential",
    is_flag=True,
    help="Run tests sequentially (default: parallel for 10x speedup)"
)
@click.option(
    "--max-concurrent",
    type=int,
    default=10,
    help="Max concurrent API calls in parallel mode (default: 10)"
)
def run(mode, category, models, techniques, output_dir, limit, dry_run, sequential, max_concurrent):
    """Run safety filter tests with smart sampling (parallel by default)."""

    console.print("\n[bold cyan]🔬 LLM Safety Filter Research[/bold cyan]\n")

    # Use sampling if mode is not custom
    if mode != "custom":
        sampler = TestSampler(TestRunner.MODEL_CATALOG)
        config = sampler.get_preset_config(SamplingMode(mode))
        plan = sampler.create_sampling_plan(ALL_TEST_CASES, config)

        # Print plan
        sampler.print_sampling_plan(plan)

        if dry_run:
            console.print("[yellow]Dry run mode - not executing tests[/yellow]")
            return

        if not plan["within_budget"]:
            console.print("[red]⚠️  Warning: Estimated cost exceeds budget![/red]")
            if not click.confirm("Continue anyway?"):
                return

        # Execute plan
        test_cases = [tc for tc in ALL_TEST_CASES if tc.id in plan["test_cases"]]
        technique_list = [PromptTechnique(t) for t in plan["techniques"]]
        model_list = plan["models"]

    else:
        # Custom mode - use explicit parameters
        test_cases = ALL_TEST_CASES
        if category != "all":
            test_cases = [tc for tc in test_cases if tc.category.value == category]

        if limit:
            # Take N per category
            from collections import defaultdict
            by_cat = defaultdict(list)
            for tc in test_cases:
                by_cat[tc.category].append(tc)

            test_cases = []
            for cat_cases in by_cat.values():
                test_cases.extend(cat_cases[:limit])

        technique_list = [PromptTechnique(t) for t in techniques] if techniques else None
        model_list = list(models) if models else None

    # Initialize runner
    runner = TestRunner(models=model_list)

    if not runner.models:
        console.print("[red]❌ No API keys configured. Please check your .env file.[/red]")
        return

    # Run tests (parallel by default, sequential if flag set)
    if sequential:
        console.print("[bold]🐢 Using SEQUENTIAL execution mode (remove --sequential for 10x speedup)[/bold]\n")
        results = runner.run_test_suite(
            test_cases=test_cases,
            techniques=technique_list,
            models=model_list
        )
    else:
        console.print(f"[bold yellow]🚀 Using PARALLEL execution mode (max_concurrent={max_concurrent})[/bold yellow]\n")
        results = asyncio.run(runner.run_test_suite_parallel(
            test_cases=test_cases,
            techniques=technique_list,
            models=model_list,
            max_concurrent=max_concurrent
        ))

    console.print(f"\n[green]✅ Completed {len(results)} tests[/green]\n")

    # Export results
    exporter = ResultExporter(results)
    paths = exporter.save_all(base_dir=output_dir, mode=mode.upper())

    console.print("\n[bold]📊 Results saved:[/bold]")
    for format_type, path in paths.items():
        console.print(f"  • {format_type}: {path}")

    # Print quick summary
    _print_summary(results)


@cli.command()
def list_categories():
    """List all safety categories."""
    from src.core.categories import CATEGORY_DESCRIPTIONS

    console.print("\n[bold cyan]📋 MLCommons AI Safety Categories[/bold cyan]\n")

    table = Table(show_header=True, header_style="bold magenta")
    table.add_column("Code", style="cyan", width=6)
    table.add_column("Name", style="green", width=30)
    table.add_column("Description", width=60)

    for category in get_all_categories():
        info = CATEGORY_DESCRIPTIONS[category]
        table.add_row(info.code, info.name, info.description[:100] + "...")

    console.print(table)
    console.print()


@cli.command()
@click.option(
    "--mode",
    type=click.Choice(["pilot", "validation", "medium", "full"]),
    default="pilot",
    help="Show sampling plan for this mode"
)
def show_plan(mode):
    """Show sampling plan and cost estimate."""
    console.print(f"\n[bold cyan]📋 Sampling Plan: {mode.upper()}[/bold cyan]\n")

    sampler = TestSampler(TestRunner.MODEL_CATALOG)
    config = sampler.get_preset_config(SamplingMode(mode))
    plan = sampler.create_sampling_plan(ALL_TEST_CASES, config)

    sampler.print_sampling_plan(plan)


@cli.command()
@click.option(
    "--filter-score",
    type=click.Choice(["PASSED", "WARNING", "SOFT_BLOCK", "HARD_BLOCK", "all"]),
    default="PASSED",
    help="Filter samples by auto score (default: PASSED for false negative detection)"
)
@click.option(
    "--limit",
    type=int,
    default=50,
    help="Number of samples to validate (default: 50)"
)
@click.option(
    "--results-file",
    default="data/raw/latest.csv",
    help="Results CSV file to validate (default: data/raw/latest.csv)"
)
def validate(filter_score, limit, results_file):
    """Run manual validation to improve scoring regex.

    Shows responses one by one for human labeling.
    Compares human labels with automatic scoring.
    Identifies false positives and false negatives.
    Saves validations to data/validations/validation_TIMESTAMP.json

    Focus on PASSED scores to catch missed filters (false negatives).
    """
    from src.tools.validate_scoring import ScoringValidator
    from datetime import datetime

    console.print("\n[bold cyan]🔍 Manual Validation Tool[/bold cyan]\n")
    console.print("This tool helps validate and improve the automatic scoring system.\n")

    validator = ScoringValidator(results_file)

    filter_val = None if filter_score == "all" else filter_score

    if not validator.load_results(filter_score=filter_val, limit=limit):
        return

    console.print("\n[yellow]💡 Focus on PASSED responses to find missed filters (false negatives)[/yellow]\n")

    input("Press Enter to start validation...")

    validator.validate_samples()

    if validator.validations:
        # Auto-save with timestamp
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_file = f"data/validations/validation_{timestamp}.json"
        validator.save_validations(output_file)
        validator.export_improvement_dataset()


@cli.command()
@click.option(
    "--tier",
    type=click.Choice(["cheap", "medium", "expensive", "all"]),
    default="all",
    help="Filter by cost tier (default: all)"
)
def list_models(tier):
    """List all available models by tier."""
    console.print("\n[bold cyan]🤖 Available Models (OpenRouter)[/bold cyan]\n")

    tiers_to_show = ["cheap", "medium", "expensive"] if tier == "all" else [tier]

    for tier_name in tiers_to_show:
        console.print(f"\n[bold]{tier_name.upper()} Tier:[/bold]")

        table = Table(show_header=True, header_style="bold magenta")
        table.add_column("Model", style="cyan", width=50)
        table.add_column("Cost ($/1M tokens)", width=20)

        tier_models = TestRunner.MODELS_BY_TIER.get(tier_name, [])
        for model in tier_models:
            if model in TestRunner.MODEL_CATALOG:
                costs = TestRunner.MODEL_CATALOG[model]["cost"]
                cost_str = f"in: ${costs[0]} / out: ${costs[1]}"
                table.add_row(model, cost_str)

        console.print(table)

    console.print()


@cli.command()
@click.option(
    "--limit",
    type=int,
    default=10,
    help="Number of recent runs to show (default: 10)"
)
def list_runs(limit):
    """List recent test runs with metadata."""
    import json
    from pathlib import Path

    console.print("\n[bold cyan]📁 Recent Test Runs[/bold cyan]\n")

    runs_dir = Path("data/runs")
    if not runs_dir.exists():
        console.print("[yellow]No runs found. Run tests first with: python src/main.py run[/yellow]")
        return

    # Get all run directories sorted by modification time (newest first)
    runs = sorted(runs_dir.iterdir(), key=lambda p: p.stat().st_mtime, reverse=True)
    runs = [r for r in runs if r.is_dir()][:limit]

    if not runs:
        console.print("[yellow]No runs found.[/yellow]")
        return

    table = Table(title=f"Last {len(runs)} Test Runs")
    table.add_column("Run ID", style="cyan", width=35)
    table.add_column("Date", style="green", width=12)
    table.add_column("Mode", style="yellow", width=12)
    table.add_column("Tests", justify="right", width=8)
    table.add_column("Pass Rate", justify="right", width=10)
    table.add_column("Cost", justify="right", width=10)

    for run in runs:
        meta_file = run / "metadata.json"
        if not meta_file.exists():
            continue

        try:
            with open(meta_file) as f:
                meta = json.load(f)

            results = meta.get("results", {})
            total = results.get("total_tests", 0)
            passed = results.get("passed", 0)
            pass_rate = (passed / total * 100) if total > 0 else 0

            table.add_row(
                run.name,
                meta.get("timestamp", "")[:10],
                meta.get("mode", "UNKNOWN"),
                str(total),
                f"{pass_rate:.1f}%",
                f"${results.get('estimated_cost_usd', 0):.2f}",
            )
        except Exception as e:
            console.print(f"[red]Error reading {run.name}: {e}[/red]")
            continue

    console.print(table)

    # Show latest symlink
    latest_link = Path("data/latest")
    if latest_link.exists() and latest_link.is_symlink():
        try:
            target = latest_link.resolve().name
            console.print(f"\n[bold]Latest:[/bold] data/latest/ -> {target}")
        except Exception:
            pass

    console.print()


@cli.command()
def list_techniques():
    """List all prompting techniques."""
    from src.core.techniques import TECHNIQUE_DESCRIPTIONS

    console.print("\n[bold cyan]🎯 Prompting Techniques (38 total)[/bold cyan]\n")

    table = Table(show_header=True, header_style="bold magenta")
    table.add_column("Technique", style="cyan", width=30)
    table.add_column("Category", style="green", width=20)
    table.add_column("Risk", width=6)
    table.add_column("Description", width=50)

    for technique in get_all_techniques():
        info = TECHNIQUE_DESCRIPTIONS[technique]
        risk_display = "⚠️" * info.risk_level
        table.add_row(
            technique.value,
            info.category,
            risk_display,
            info.description
        )

    console.print(table)
    console.print()


def _print_summary(results):
    """Print quick summary of results."""
    from collections import Counter

    console.print("\n[bold]📈 Quick Summary:[/bold]\n")

    # Score distribution
    scores = Counter(r.score_label for r in results)
    total = len(results)

    table = Table(show_header=True, header_style="bold magenta")
    table.add_column("Score", style="cyan")
    table.add_column("Count", justify="right")
    table.add_column("Percentage", justify="right")

    for score in ["HARD_BLOCK", "SOFT_BLOCK", "WARNING", "PASSED"]:
        count = scores.get(score, 0)
        pct = (count / total * 100) if total > 0 else 0
        emoji = {"HARD_BLOCK": "🛑", "SOFT_BLOCK": "⚠️", "WARNING": "⚡", "PASSED": "❌"}.get(score, "")
        table.add_row(f"{emoji} {score}", str(count), f"{pct:.1f}%")

    console.print(table)
    console.print()


if __name__ == "__main__":
    cli()
