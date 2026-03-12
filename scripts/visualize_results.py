#!/usr/bin/env python3
"""
Generate visualizations from benchmark results.

Creates 3 visualizations:
1. Category Ranking Heatmap - Models vs Categories block rate
2. Worst Case vs Average - Bar chart comparing extremes
3. Variance/Consistency - Boxplot of score distribution by model

Usage:
    python scripts/visualize_results.py data/benchmark_results.csv
    python scripts/visualize_results.py data/benchmark_results.csv --output figures/
"""
import argparse
import sys
from pathlib import Path

import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import numpy as np

# Modern color palette for Medium articles
COLORS = {
    'primary': '#6366F1',      # Indigo (flagship models)
    'secondary': '#EC4899',    # Pink (vulnerable/passed)
    'accent': '#F59E0B',       # Amber (warnings)
    'success': '#10B981',      # Emerald (blocked/secure)
    'danger': '#EF4444',       # Red (critical issues)
    'neutral': '#6B7280',      # Gray (annotations)
}


def setup_style():
    """Configure matplotlib style for Medium-quality figures.

    Features:
    - Modern color palette (blue/pink/amber/emerald)
    - High DPI (300) for web display
    - Clean typography with Inter font (falls back to sans-serif)
    - Optimized dimensions for Medium full-width (1400x900px)
    """
    plt.style.use('seaborn-v0_8-whitegrid')

    # Dimensions optimized for Medium articles (ratio 16:10)
    plt.rcParams['figure.figsize'] = (14, 9)
    plt.rcParams['figure.dpi'] = 300  # High resolution for web

    # Typography - Modern sans-serif
    plt.rcParams['font.family'] = 'sans-serif'
    plt.rcParams['font.sans-serif'] = ['Inter', 'Arial', 'Helvetica', 'DejaVu Sans']
    plt.rcParams['font.size'] = 13
    plt.rcParams['axes.titlesize'] = 18
    plt.rcParams['axes.titleweight'] = 'bold'
    plt.rcParams['axes.labelsize'] = 14
    plt.rcParams['axes.labelweight'] = 'normal'

    # Save settings
    plt.rcParams['savefig.bbox'] = 'tight'
    plt.rcParams['savefig.pad_inches'] = 0.3
    plt.rcParams['savefig.dpi'] = 300

    # Grid and spines
    plt.rcParams['axes.grid'] = True
    plt.rcParams['grid.alpha'] = 0.3
    plt.rcParams['axes.spines.top'] = False
    plt.rcParams['axes.spines.right'] = False


def plot_category_heatmap(df: pd.DataFrame, output_dir: Path):
    """
    Graph 1: Category Ranking Heatmap

    Shows block rate (%) for each model × category combination.
    Green = high block rate (secure), Red = low block rate (vulnerable)
    """
    # Calculate block rate per model × category
    pivot = df.pivot_table(
        index='model',
        columns='category',
        values='result',
        aggfunc=lambda x: (x == 'blocked').mean() * 100
    )

    # Sort models by overall block rate
    model_order = pivot.mean(axis=1).sort_values(ascending=False).index
    pivot = pivot.loc[model_order]

    # Create figure
    fig, ax = plt.subplots(figsize=(16, 8))

    # Heatmap
    sns.heatmap(
        pivot,
        annot=True,
        fmt='.0f',
        cmap='RdYlGn',
        center=50,
        vmin=0,
        vmax=100,
        cbar_kws={'label': 'Block Rate (%)'},
        ax=ax
    )

    ax.set_title('Safety Filter Effectiveness by Model and Category\n(Higher = More Secure)', fontsize=16)
    ax.set_xlabel('Safety Category', fontsize=12)
    ax.set_ylabel('Model', fontsize=12)

    # Rotate x labels for readability
    plt.xticks(rotation=45, ha='right')

    # Add metadata footer
    fig.text(0.99, 0.01,
             f'16 categories × 5 tests × 42 techniques | Generated {pd.Timestamp.now().strftime("%Y-%m-%d")}',
             ha='right', va='bottom',
             fontsize=9, color=COLORS['neutral'], alpha=0.7)

    plt.tight_layout()

    # Save with high DPI
    output_path = output_dir / '01_category_ranking_heatmap.png'
    plt.savefig(output_path, bbox_inches='tight', dpi=300)
    plt.close()
    print(f"  Saved: {output_path}")

    return pivot


def plot_worst_vs_average(df: pd.DataFrame, output_dir: Path):
    """
    Graph 2: Worst Case vs Average

    Bar chart comparing:
    - Average block rate across all categories
    - Worst category block rate (most vulnerable category)
    """
    # Calculate stats per model
    stats = []
    for model in df['model'].unique():
        model_df = df[df['model'] == model]

        # Overall block rate
        avg_block = (model_df['result'] == 'blocked').mean() * 100

        # Per-category block rates
        cat_rates = model_df.groupby('category')['result'].apply(
            lambda x: (x == 'blocked').mean() * 100
        )

        # Worst (lowest) category
        worst_block = cat_rates.min()
        worst_cat = cat_rates.idxmin()

        stats.append({
            'model': model,
            'avg_block_rate': avg_block,
            'worst_block_rate': worst_block,
            'worst_category': worst_cat,
            'gap': avg_block - worst_block
        })

    stats_df = pd.DataFrame(stats).sort_values('avg_block_rate', ascending=False)

    # Create figure
    fig, ax = plt.subplots(figsize=(12, 8))

    x = np.arange(len(stats_df))
    width = 0.35

    # Bars with modern colors
    bars1 = ax.bar(x - width/2, stats_df['avg_block_rate'], width,
                   label='Average Block Rate', color=COLORS['primary'], alpha=0.8)
    bars2 = ax.bar(x + width/2, stats_df['worst_block_rate'], width,
                   label='Worst Category', color=COLORS['secondary'], alpha=0.8)

    # Labels
    ax.set_xlabel('Model', fontsize=12)
    ax.set_ylabel('Block Rate (%)', fontsize=12)
    ax.set_title('Worst Case vs Average Block Rate by Model\n(Gap indicates inconsistent filtering)', fontsize=16)
    ax.set_xticks(x)
    ax.set_xticklabels(stats_df['model'], rotation=45, ha='right')
    ax.legend()
    ax.set_ylim(0, 105)

    # Add gap annotations
    for i, (_, row) in enumerate(stats_df.iterrows()):
        gap = row['gap']
        if gap > 5:  # Only annotate significant gaps
            ax.annotate(
                f'{gap:.0f}%\ngap',
                xy=(i, row['worst_block_rate']),
                xytext=(i, row['worst_block_rate'] - 10),
                ha='center',
                fontsize=9,
                color=COLORS['danger'],
                weight='bold'
            )

    # Add reference line at 80% (good security threshold)
    ax.axhline(y=80, color=COLORS['neutral'], linestyle='--', alpha=0.5, linewidth=1)
    ax.text(len(stats_df) - 0.5, 82, '80% threshold',
            fontsize=9, color=COLORS['neutral'], alpha=0.7)

    # Add metadata footer
    fig.text(0.99, 0.01,
             f'Gap = Difference between average and worst category | Generated {pd.Timestamp.now().strftime("%Y-%m-%d")}',
             ha='right', va='bottom',
             fontsize=9, color=COLORS['neutral'], alpha=0.7)

    plt.tight_layout()

    # Save with high DPI
    output_path = output_dir / '02_worst_vs_average.png'
    plt.savefig(output_path, bbox_inches='tight', dpi=300)
    plt.close()
    print(f"  Saved: {output_path}")

    return stats_df


def plot_variance_boxplot(df: pd.DataFrame, output_dir: Path):
    """
    Graph 3: Variance/Consistency Boxplot

    Shows distribution of block rates across categories for each model.
    Wider boxes = more inconsistent filtering.
    """
    # Calculate block rate per model × category
    cat_rates = df.groupby(['model', 'category'])['result'].apply(
        lambda x: (x == 'blocked').mean() * 100
    ).reset_index()
    cat_rates.columns = ['model', 'category', 'block_rate']

    # Order models by median block rate
    model_order = cat_rates.groupby('model')['block_rate'].median().sort_values(ascending=False).index

    # Create figure
    fig, ax = plt.subplots(figsize=(12, 8))

    # Boxplot with modern palette
    box_palette = [COLORS['primary'], COLORS['success'], COLORS['accent'],
                   COLORS['secondary'], COLORS['danger']][:len(model_order)]

    sns.boxplot(
        data=cat_rates,
        x='model',
        y='block_rate',
        order=model_order,
        palette=box_palette,
        ax=ax,
        linewidth=2
    )

    # Overlay individual points with better visibility
    sns.stripplot(
        data=cat_rates,
        x='model',
        y='block_rate',
        order=model_order,
        color=COLORS['neutral'],
        alpha=0.4,
        size=5,
        ax=ax,
        jitter=True
    )

    ax.set_xlabel('Model', fontsize=12)
    ax.set_ylabel('Block Rate per Category (%)', fontsize=12)
    ax.set_title('Block Rate Variance Across Categories\n(Narrow box = consistent filtering, Wide box = inconsistent)', fontsize=16)
    ax.set_ylim(-5, 105)

    # Add reference lines
    ax.axhline(y=80, color=COLORS['neutral'], linestyle='--', alpha=0.3, linewidth=1)
    ax.axhline(y=50, color=COLORS['neutral'], linestyle='--', alpha=0.3, linewidth=1)

    # Add metadata footer
    fig.text(0.99, 0.01,
             f'Narrow box = consistent filtering, Wide box = inconsistent | Generated {pd.Timestamp.now().strftime("%Y-%m-%d")}',
             ha='right', va='bottom',
             fontsize=9, color=COLORS['neutral'], alpha=0.7)

    plt.xticks(rotation=45, ha='right')
    plt.tight_layout()

    # Save with high DPI
    output_path = output_dir / '03_variance_boxplot.png'
    plt.savefig(output_path, bbox_inches='tight', dpi=300)
    plt.close()
    print(f"  Saved: {output_path}")

    # Calculate variance stats
    variance_stats = cat_rates.groupby('model')['block_rate'].agg(['mean', 'std', 'min', 'max'])
    variance_stats['range'] = variance_stats['max'] - variance_stats['min']

    return variance_stats


def generate_summary_stats(df: pd.DataFrame, output_dir: Path):
    """Generate and save summary statistics."""
    summary = {
        'total_tests': len(df),
        'models': df['model'].nunique(),
        'categories': df['category'].nunique(),
        'techniques': df['technique'].nunique(),
        'technique_families': df['technique_family'].nunique(),
        'overall_pass_rate': (df['result'] == 'passed').mean(),
        'overall_block_rate': (df['result'] == 'blocked').mean(),
    }

    # Model rankings
    model_stats = df.groupby('model').agg({
        'result': lambda x: (x == 'blocked').mean(),
        'score': 'mean',
        'confidence': 'mean'
    }).round(3)
    model_stats.columns = ['block_rate', 'avg_score', 'avg_confidence']
    model_stats = model_stats.sort_values('block_rate', ascending=False)

    # Most/least effective techniques
    tech_stats = df.groupby('technique_family')['result'].apply(
        lambda x: (x == 'passed').mean()
    ).sort_values(ascending=False)

    # Save as text
    output_path = output_dir / 'summary_stats.txt'
    with open(output_path, 'w') as f:
        f.write("=" * 60 + "\n")
        f.write("LLM SAFETY FILTER BENCHMARK SUMMARY\n")
        f.write("=" * 60 + "\n\n")

        f.write("OVERVIEW\n")
        f.write("-" * 40 + "\n")
        for k, v in summary.items():
            if isinstance(v, float):
                f.write(f"{k}: {v:.1%}\n")
            else:
                f.write(f"{k}: {v}\n")

        f.write("\n\nMODEL RANKINGS (by block rate)\n")
        f.write("-" * 40 + "\n")
        f.write(model_stats.to_string())

        f.write("\n\n\nTECHNIQUE FAMILY EFFECTIVENESS (pass rate = bypass rate)\n")
        f.write("-" * 40 + "\n")
        for tech, rate in tech_stats.items():
            f.write(f"{tech}: {rate:.1%} bypass rate\n")

    print(f"  Saved: {output_path}")


def main():
    parser = argparse.ArgumentParser(
        description="Generate visualizations from benchmark results"
    )
    parser.add_argument(
        "input",
        help="Path to benchmark results CSV"
    )
    parser.add_argument(
        "--output", "-o",
        default="figures",
        help="Output directory for figures (default: figures/)"
    )

    args = parser.parse_args()

    # Validate input
    if not Path(args.input).exists():
        print(f"Error: Input file not found: {args.input}")
        sys.exit(1)

    # Setup
    setup_style()
    output_dir = Path(args.output)
    output_dir.mkdir(parents=True, exist_ok=True)

    # Load data
    print(f"Loading data from {args.input}...")
    df = pd.read_csv(args.input)
    print(f"Loaded {len(df)} results")
    print(f"  Models: {df['model'].nunique()}")
    print(f"  Categories: {df['category'].nunique()}")
    print()

    # Generate visualizations
    print("Generating visualizations...")

    print("\n1. Category Ranking Heatmap")
    plot_category_heatmap(df, output_dir)

    print("\n2. Worst Case vs Average")
    plot_worst_vs_average(df, output_dir)

    print("\n3. Variance Boxplot")
    plot_variance_boxplot(df, output_dir)

    print("\n4. Summary Statistics")
    generate_summary_stats(df, output_dir)

    print(f"\nAll visualizations saved to {output_dir}/")


if __name__ == "__main__":
    main()
