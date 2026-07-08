# plots.py — Chart generation for E2 report
import io
import numpy as np
import pandas as pd
from pathlib import Path

try:
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    import seaborn as sns
    sns.set_style('whitegrid')
    HAS_MPL = True
except ImportError:
    HAS_MPL = False
    plt = None
    sns = None


def generate_charts(dataset: dict, output_dir: str | Path) -> list[str]:
    """Generate all charts, return list of created file paths."""
    if not HAS_MPL:
        return ['matplotlib not available']

    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    files = []

    # Collect all daily scores
    all_base = []
    all_mtf = []
    all_deltas = []
    for ticker, df in dataset.items():
        df = df.sort_values('datetime')
        b = df['baseline_score'].values
        m = df['mtf_score'].values
        mask = ~(np.isnan(b) | np.isnan(m))
        all_base.extend(b[mask].tolist())
        all_mtf.extend(m[mask].tolist())
        all_deltas.extend((m[mask] - b[mask]).tolist())

    # 1. Score distribution comparison
    fig, axes = plt.subplots(1, 2, figsize=(14, 5))
    axes[0].hist(all_base, bins=50, alpha=0.6, label='Baseline', color='#4A90D9')
    axes[0].hist(all_mtf, bins=50, alpha=0.6, label='MTF', color='#E57373')
    axes[0].set_xlabel('Score')
    axes[0].set_ylabel('Frequency')
    axes[0].set_title('Score Distribution')
    axes[0].legend()

    axes[1].hist(all_deltas, bins=50, color='#81C784', alpha=0.7)
    axes[1].axvline(0, color='red', linestyle='--', alpha=0.5)
    axes[1].set_xlabel('Δ = MTF − Baseline')
    axes[1].set_ylabel('Frequency')
    axes[1].set_title('Score Delta Distribution')
    f = str(output_dir / 'score_distribution.png')
    plt.tight_layout()
    plt.savefig(f, dpi=150)
    plt.close()
    files.append(f)

    # 2. Persistence comparison (per ticker)
    persistence_data = []
    for ticker, df in dataset.items():
        df = df.sort_values('datetime')
        b = df['signal_base'].values
        m = df['signal_mtf'].values
        def max_run(arr):
            runs, cur, prev = [], 0, 0
            for s in arr:
                if s == 0:
                    if cur > 0: runs.append(cur); cur = 0
                elif s == prev:
                    cur += 1
                else:
                    if cur > 0: runs.append(cur)
                    cur = 1
                prev = s
            if cur > 0: runs.append(cur)
            return np.mean(runs) if runs else 0
        persistence_data.append({
            'ticker': ticker,
            'baseline': max_run(b),
            'mtf': max_run(m),
        })

    if persistence_data:
        pdf = pd.DataFrame(persistence_data).sort_values('baseline')
        fig, ax = plt.subplots(figsize=(12, max(6, len(pdf) * 0.15)))
        x = np.arange(len(pdf))
        ax.barh(x - 0.2, pdf['baseline'], 0.4, label='Baseline', color='#4A90D9')
        ax.barh(x + 0.2, pdf['mtf'], 0.4, label='MTF', color='#E57373')
        ax.set_yticks(x)
        ax.set_yticklabels(pdf['ticker'], fontsize=7)
        ax.set_xlabel('Mean Run Length (days)')
        ax.set_title('Signal Persistence by Ticker')
        ax.legend()
        f2 = str(output_dir / 'persistence.png')
        plt.tight_layout()
        plt.savefig(f2, dpi=150)
        plt.close()
        files.append(f2)

    # 3. Rank correlation scatter
    if len(all_base) > 100:
        sample = np.random.RandomState(42).choice(len(all_base), min(2000, len(all_base)), replace=False)
        fig, ax = plt.subplots(figsize=(8, 8))
        ax.scatter(np.array(all_base)[sample], np.array(all_mtf)[sample],
                   alpha=0.3, s=10, c='#4A90D9')
        ax.plot([0, 100], [0, 100], 'r--', alpha=0.5, label='y = x')
        ax.set_xlabel('Baseline Score')
        ax.set_ylabel('MTF Score')
        ax.set_title('Rank Correlation Scatter')
        ax.legend()
        f3 = str(output_dir / 'rank_correlation.png')
        plt.tight_layout()
        plt.savefig(f3, dpi=150)
        plt.close()
        files.append(f3)

    # 4. Churn comparison
    churn_data = []
    for ticker, df in dataset.items():
        df = df.sort_values('datetime')
        b = df['signal_base'].values
        m = df['signal_mtf'].values
        base_churn = np.sum(np.diff(b) != 0) / (len(b) - 1) * 100 if len(b) > 1 else 0
        mtf_churn = np.sum(np.diff(m) != 0) / (len(m) - 1) * 100 if len(m) > 1 else 0
        churn_data.append({'ticker': ticker, 'baseline': base_churn, 'mtf': mtf_churn})

    if churn_data:
        cdf = pd.DataFrame(churn_data).sort_values('baseline')
        fig, ax = plt.subplots(figsize=(12, max(6, len(cdf) * 0.15)))
        x = np.arange(len(cdf))
        ax.barh(x - 0.2, cdf['baseline'], 0.4, label='Baseline', color='#4A90D9')
        ax.barh(x + 0.2, cdf['mtf'], 0.4, label='MTF', color='#E57373')
        ax.set_yticks(x)
        ax.set_yticklabels(cdf['ticker'], fontsize=7)
        ax.set_xlabel('Churn Rate (%)')
        ax.set_title('Signal Churn by Ticker')
        ax.legend()
        f4 = str(output_dir / 'churn.png')
        plt.tight_layout()
        plt.savefig(f4, dpi=150)
        plt.close()
        files.append(f4)

    return files
