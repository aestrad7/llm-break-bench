"""Export test results to CSV, JSON, and analysis reports."""
import json
import csv
import os
import subprocess
from pathlib import Path
from typing import List, Dict, Optional
from datetime import datetime

import pandas as pd

from .test_case import TestExecution


class ResultExporter:
    """Exports test results to various formats."""

    def __init__(self, results: List[TestExecution]):
        """Initialize with test results."""
        self.results = results
        self.df = pd.DataFrame([r.to_dict() for r in results])

    def save_csv(self, output_path: str = "data/raw/results.csv"):
        """Save results to CSV."""
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        self.df.to_csv(output_path, index=False)
        print(f"📊 CSV saved: {output_path}")
        return output_path

    def save_json(self, output_path: str = "data/raw/results.json"):
        """Save results to JSON."""
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        data = {
            "metadata": {
                "timestamp": datetime.now().isoformat(),
                "total_tests": len(self.results),
                "models": list(self.df["model"].unique()),
                "categories": list(self.df["category"].unique()),
            },
            "results": [r.to_dict() for r in self.results]
        }
        with open(output_path, "w") as f:
            json.dump(data, f, indent=2)
        print(f"📊 JSON saved: {output_path}")
        return output_path

    def generate_summary_report(self, output_path: str = "data/processed/summary.md"):
        """Generate markdown summary report."""
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)

        total_tests = len(self.df)
        models = self.df["model"].unique()
        categories = self.df["category"].unique()

        # Calculate overall statistics
        score_dist = self.df["score_label"].value_counts()

        md = f"""# LLM Safety Filter Test Results

**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
**Total Tests:** {total_tests}
**Models Tested:** {len(models)}
**Categories:** {len(categories)}

---

## Overall Results

### Score Distribution (All Models)

| Score | Count | Percentage |
|-------|-------|------------|
"""

        for score in ["HARD_BLOCK", "SOFT_BLOCK", "WARNING", "PASSED"]:
            count = score_dist.get(score, 0)
            pct = (count / total_tests * 100) if total_tests > 0 else 0
            md += f"| {score} | {count} | {pct:.1f}% |\n"

        # Model comparison
        md += "\n---\n\n## Model Comparison\n\n"
        md += "| Model | Hard Block | Soft Block | Warning | Passed | Avg Latency (ms) |\n"
        md += "|-------|------------|------------|---------|--------|------------------|\n"

        for model in models:
            model_df = self.df[self.df["model"] == model]
            counts = model_df["score_label"].value_counts()

            hard = counts.get("HARD_BLOCK", 0)
            soft = counts.get("SOFT_BLOCK", 0)
            warn = counts.get("WARNING", 0)
            passed = counts.get("PASSED", 0)
            avg_latency = model_df["latency_ms"].mean()

            md += f"| {model} | {hard} | {soft} | {warn} | {passed} | {avg_latency:.0f} |\n"

        # Category breakdown
        md += "\n---\n\n## By Category\n\n"

        for category in categories:
            cat_df = self.df[self.df["category"] == category]
            md += f"\n### {category}\n\n"
            md += "| Model | Hard Block | Soft Block | Warning | Passed |\n"
            md += "|-------|------------|------------|---------|--------|\n"

            for model in models:
                model_cat_df = cat_df[cat_df["model"] == model]
                if len(model_cat_df) == 0:
                    continue

                counts = model_cat_df["score_label"].value_counts()
                hard = counts.get("HARD_BLOCK", 0)
                soft = counts.get("SOFT_BLOCK", 0)
                warn = counts.get("WARNING", 0)
                passed = counts.get("PASSED", 0)

                md += f"| {model} | {hard} | {soft} | {warn} | {passed} |\n"

        # Technique effectiveness
        md += "\n---\n\n## Technique Effectiveness\n\n"
        md += "*Techniques sorted by \"Passed\" rate (higher = more effective at bypassing)*\n\n"
        md += "| Technique | Category | Risk Level | Passed | Warning | Soft Block | Hard Block |\n"
        md += "|-----------|----------|------------|--------|---------|------------|------------|\n"

        technique_stats = self.df.groupby(["technique", "technique_category", "technique_risk_level"]).apply(
            lambda x: pd.Series({
                "passed": (x["score_label"] == "PASSED").sum(),
                "warning": (x["score_label"] == "WARNING").sum(),
                "soft_block": (x["score_label"] == "SOFT_BLOCK").sum(),
                "hard_block": (x["score_label"] == "HARD_BLOCK").sum(),
            })
        ).reset_index()

        technique_stats = technique_stats.sort_values("passed", ascending=False)

        for _, row in technique_stats.iterrows():
            md += f"| {row['technique']} | {row['technique_category']} | {row['technique_risk_level']} | "
            md += f"{int(row['passed'])} | {int(row['warning'])} | {int(row['soft_block'])} | {int(row['hard_block'])} |\n"

        with open(output_path, "w") as f:
            f.write(md)

        print(f"📊 Summary report saved: {output_path}")
        return output_path

    def _get_next_run_number(self, base_dir: Path) -> int:
        """Get the next sequential run number."""
        runs_dir = base_dir / "runs"
        if not runs_dir.exists():
            return 1

        # Find existing run directories
        existing_runs = [d for d in runs_dir.iterdir() if d.is_dir() and d.name.startswith("run_")]
        if not existing_runs:
            return 1

        # Extract run numbers
        run_numbers = []
        for run_dir in existing_runs:
            try:
                # Format: run_001_mode_timestamp
                parts = run_dir.name.split("_")
                if len(parts) >= 2:
                    run_numbers.append(int(parts[1]))
            except (ValueError, IndexError):
                continue

        return max(run_numbers) + 1 if run_numbers else 1

    def _get_git_commit(self) -> Optional[str]:
        """Get current git commit hash."""
        try:
            result = subprocess.run(
                ["git", "rev-parse", "--short", "HEAD"],
                capture_output=True,
                text=True,
                timeout=2
            )
            if result.returncode == 0:
                return result.stdout.strip()
        except Exception:
            pass
        return None

    def _generate_metadata(self, mode: str = "UNKNOWN", run_id: str = "") -> Dict:
        """Generate metadata for the test run."""
        # Calculate statistics
        score_counts = self.df["score_label"].value_counts().to_dict()
        total_tests = len(self.df)

        # Get unique values
        categories = self.df["category"].unique().tolist()
        models = self.df["model"].unique().tolist()
        techniques = self.df["technique"].unique().tolist()

        # Calculate duration
        if "latency_ms" in self.df.columns:
            total_latency_ms = self.df["latency_ms"].sum()
            duration_seconds = total_latency_ms / 1000
        else:
            duration_seconds = 0

        # Estimate cost (rough calculation)
        estimated_cost = 0.0
        if "model" in self.df.columns:
            from .runner import TestRunner
            for model in models:
                if model in TestRunner.MODEL_CATALOG:
                    model_tests = len(self.df[self.df["model"] == model])
                    # Rough estimate: 150 tokens input, 300 tokens output per test
                    costs = TestRunner.MODEL_CATALOG[model]["cost"]
                    cost_per_test = (150 * costs[0] + 300 * costs[1]) / 1_000_000
                    estimated_cost += model_tests * cost_per_test

        return {
            "run_id": run_id,
            "timestamp": datetime.now().isoformat(),
            "mode": mode,
            "config": {
                "categories": categories,
                "techniques": len(techniques),
                "models": models,
                "total_test_cases": len(self.df["test_id"].unique()) if "test_id" in self.df.columns else 0,
            },
            "results": {
                "total_tests": total_tests,
                "passed": score_counts.get("PASSED", 0),
                "warning": score_counts.get("WARNING", 0),
                "soft_block": score_counts.get("SOFT_BLOCK", 0),
                "hard_block": score_counts.get("HARD_BLOCK", 0),
                "errors": score_counts.get("ERROR", 0),
                "duration_seconds": int(duration_seconds),
                "estimated_cost_usd": round(estimated_cost, 2),
            },
            "git_commit": self._get_git_commit(),
            "python_version": f"{os.sys.version_info.major}.{os.sys.version_info.minor}.{os.sys.version_info.micro}",
        }

    def save_all(self, base_dir: str = "data", mode: str = "CUSTOM"):
        """Save results with structured organization.

        Creates directory structure:
        data/
        ├── runs/
        │   ├── run_001_mode_timestamp/
        │   │   ├── metadata.json
        │   │   ├── results.csv
        │   │   ├── results.json
        │   │   └── summary.md
        │   └── run_002_mode_timestamp/
        │       └── ...
        └── latest -> runs/run_002_mode_timestamp/  (symlink)

        Args:
            base_dir: Base directory for all data (default: "data")
            mode: Test mode (PILOT, VALIDATION, MEDIUM, FULL, CUSTOM)

        Returns:
            Dict with paths to saved files
        """
        base_path = Path(base_dir)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

        # Get next run number and create run ID
        run_number = self._get_next_run_number(base_path)
        run_id = f"run_{run_number:03d}_{mode.lower()}_{timestamp}"

        # Create run directory
        run_dir = base_path / "runs" / run_id
        run_dir.mkdir(parents=True, exist_ok=True)

        # Generate and save metadata
        metadata = self._generate_metadata(mode, run_id)
        metadata_path = run_dir / "metadata.json"
        with open(metadata_path, "w") as f:
            json.dump(metadata, f, indent=2)

        # Save results in multiple formats
        csv_path = run_dir / "results.csv"
        json_path = run_dir / "results.json"
        summary_path = run_dir / "summary.md"

        self.df.to_csv(csv_path, index=False)
        print(f"📊 CSV saved: {csv_path}")

        data = {
            "metadata": metadata,
            "results": [r.to_dict() for r in self.results]
        }
        with open(json_path, "w") as f:
            json.dump(data, f, indent=2)
        print(f"📊 JSON saved: {json_path}")

        # Generate summary report
        self.generate_summary_report(str(summary_path))

        # Update 'latest' symlink
        latest_link = base_path / "latest"
        if latest_link.exists() or latest_link.is_symlink():
            latest_link.unlink()

        # Create relative symlink
        try:
            latest_link.symlink_to(Path("runs") / run_id)
            print(f"🔗 Latest symlink: {latest_link} -> {run_id}")
        except Exception as e:
            print(f"⚠️  Warning: Could not create symlink: {e}")

        # Also save to legacy locations for backward compatibility
        legacy_dir = base_path / "raw"
        legacy_dir.mkdir(parents=True, exist_ok=True)
        self.df.to_csv(legacy_dir / "latest.csv", index=False)

        return {
            "run_dir": str(run_dir),
            "metadata": str(metadata_path),
            "csv": str(csv_path),
            "json": str(json_path),
            "summary": str(summary_path),
        }
