#!/usr/bin/env python3
# runner.py — Sprint E2 Experiment Framework
#
# Pipeline:
#   1. Load and validate CSV dataset
#   2. Compute TA indicators per ticker
#   3. Compute Baseline Score components (trend, momentum, volatility, volume)
#   4. Compute MTF Alignment Score (D/W/M → weighted composite)
#   5. Generate signals (BUY/SELL/HOLD)
#   6. Run all metric plugins
#   7. Compute statistical tests
#   8. Generate report (JSON + Markdown + charts)
#
# Usage:
#   python tests/e2/runner.py
#   python tests/e2/runner.py --csv /path/to/dataset.csv
#   python tests/e2/runner.py --quick   (skip plots, smaller sample)

import argparse
import json
import sys
import time
from pathlib import Path

# Ensure project root is importable
HERE = Path(__file__).resolve().parent
PROJECT_ROOT = HERE.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import numpy as np
import pandas as pd

from data import load_csv, validate, compute_indicators, group_by_ticker, split_timeframes
from scoring.baseline import compute_all_scores
from scoring.mtf import compute_mtf_alignment, MTFParams, generate_signals
from metrics import METRICS
from stats import compare_groups, compute_ci
from report import generate_metadata, save_json, generate_markdown
from plots import generate_charts


def load_meta(path: str | Path) -> dict:
    """Load .meta.json alongside CSV."""
    meta_path = Path(str(path).replace('.csv', '.meta.json'))
    if meta_path.exists():
        with open(meta_path) as f:
            return json.load(f)
    return {}


def run_pipeline(csv_path: str | Path, quick: bool = False) -> dict:
    """Execute full E2 pipeline."""
    t0 = time.time()
    csv_path = Path(csv_path)

    print(f'{"=" * 60}')
    print(f'  Sprint E2 — Real Market Validation')
    print(f'  Dataset: {csv_path.name}')
    print(f'{"=" * 60}')
    print()

    # ── Step 1: Load + Validate ──────────────────────────────────
    print('[1/8] Loading dataset...')
    rows = load_csv(csv_path)
    print(f'  {len(rows):,} rows loaded')

    print('[2/8] Validating dataset...')
    val_report = validate(rows)
    print(f'  Valid: {"✅" if val_report["valid"] else "❌"}')
    print(f'  Tickers: {len(val_report["unique_tickers"])}')
    print(f'  Date range: {val_report["date_range"]["min"]} → {val_report["date_range"]["max"]}')
    if val_report['errors']:
        for e in val_report['errors'][:3]:
            print(f'  ⚠ {e}')

    # ── Step 2: Group + Compute Indicators ───────────────────────
    print('[3/8] Computing TA indicators per ticker...')
    ticker_dfs = group_by_ticker(rows)
    daily, weekly, monthly = split_timeframes(ticker_dfs)

    print(f'  Daily: {len(daily)} tickers')
    print(f'  Weekly: {len(weekly)} tickers')
    print(f'  Monthly: {len(monthly)} tickers')

    # Compute indicators on each timeframe
    for name, coll in [('Daily', daily), ('Weekly', weekly), ('Monthly', monthly)]:
        count = 0
        for ticker in list(coll.keys()):
            try:
                df = compute_indicators(coll[ticker])
                coll[ticker] = df
                count += 1
            except Exception as e:
                print(f'  ⚠ {ticker} ({name}): indicator error — {e}')
                del coll[ticker]
        print(f'  {name} indicators: {count} tickers')

    # ── Step 3: Baseline Scores ───────────────────────────────────
    print('[4/8] Computing Baseline Scores...')
    daily_scored = {}
    for ticker, df in daily.items():
        try:
            daily_scored[ticker] = compute_all_scores(df)
        except Exception as e:
            print(f'  ⚠ {ticker}: scoring error — {e}')

    # Also score weekly/monthly for MTF context
    weekly_scored = {}
    for ticker, df in weekly.items():
        try:
            weekly_scored[ticker] = compute_all_scores(df)
        except Exception as e:
            print(f'  ⚠ {ticker} (W): scoring error — {e}')

    monthly_scored = {}
    for ticker, df in monthly.items():
        try:
            monthly_scored[ticker] = compute_all_scores(df)
        except Exception as e:
            print(f'  ⚠ {ticker} (M): scoring error — {e}')

    print(f'  Daily scored: {len(daily_scored)} tickers')

    # Baseline stats
    all_base = []
    for df in daily_scored.values():
        all_base.extend(df['baseline_score'].dropna().tolist())
    base_ci = compute_ci(all_base)
    print(f'  Baseline: mean={base_ci["mean"]:.1f}, median={base_ci["median"]:.1f}, std={base_ci["std"]:.1f}')

    # ── Step 4: MTF Scores ────────────────────────────────────────
    print('[5/8] Computing MTF Alignment Scores...')
    params = MTFParams()
    mtf_results = compute_mtf_alignment(daily_scored, weekly_scored, monthly_scored, params)
    print(f'  MTF scored: {len(mtf_results)} tickers')

    # Merge MTF results back into daily_scored
    valid_tickers = []
    to_delete = []
    for ticker, df in daily_scored.items():
        if ticker in mtf_results:
            df['mtf_score'] = mtf_results[ticker]['mtf_score']
            df['mtf_direction'] = mtf_results[ticker]['mtf_direction']
            df['mtf_penalty_pct'] = mtf_results[ticker]['mtf_penalty_pct']
            valid_tickers.append(ticker)
        else:
            to_delete.append(ticker)
    for t in to_delete:
        del daily_scored[t]

    all_mtf = []
    for df in daily_scored.values():
        all_mtf.extend(df['mtf_score'].dropna().tolist())
    mtf_ci = compute_ci(all_mtf)
    print(f'  MTF: mean={mtf_ci["mean"]:.1f}, median={mtf_ci["median"]:.1f}, std={mtf_ci["std"]:.1f}')

    # ── Step 5: Generate Signals ──────────────────────────────────
    print('[6/8] Generating signals...')
    for ticker, df in daily_scored.items():
        df['signal_base'] = generate_signals(df['baseline_score'])
        df['signal_mtf'] = generate_signals(df['mtf_score'])

    # Count signal distribution
    all_sig_base = []
    all_sig_mtf = []
    for ticker, df in daily_scored.items():
        all_sig_base.extend(df['signal_base'].tolist())
        all_sig_mtf.extend(df['signal_mtf'].tolist())

    def signal_dist(sigs):
        n = len(sigs)
        return {
            'buy': int(np.sum(np.array(sigs) == 1)),
            'sell': int(np.sum(np.array(sigs) == -1)),
            'hold': int(np.sum(np.array(sigs) == 0)),
            'total': n,
        }

    print(f'  Baseline signals: {json.dumps(signal_dist(all_sig_base))}')
    print(f'  MTF signals: {json.dumps(signal_dist(all_sig_mtf))}')

    # ── Step 6: Metric Plugins ────────────────────────────────────
    print('[7/8] Running metric plugins...')
    kpi_results = {}
    for metric in METRICS:
        try:
            result = metric.run(daily_scored)
            kpi_results[metric.name] = {
                'description': metric.description,
                'result': result,
            }
            print(f'  ✓ {metric.name}')
        except Exception as e:
            kpi_results[metric.name] = {
                'description': metric.description,
                'error': str(e),
            }
            print(f'  ✗ {metric.name}: {e}')

    # ── Step 7: Statistical Tests ─────────────────────────────────
    print('[8/8] Computing statistics...')
    stats_result = compare_groups(all_base, all_mtf)
    print(f'  Mann-Whitney U p={stats_result.get("mann_whitney_u", {}).get("p_value", "N/A")}')

    # ── Assemble Report ───────────────────────────────────────────
    meta = generate_metadata(str(csv_path), {
        **load_meta(csv_path),
        'symbols_count': len(valid_tickers),
        'rows': len(rows),
        **params.__dict__,
    })

    scoring_summary = {
        'baseline_stats': {
            'mean': base_ci['mean'],
            'median': base_ci['median'],
            'std': base_ci['std'],
            'min': round(float(np.min(all_base)), 4) if all_base else 0,
            'max': round(float(np.max(all_base)), 4) if all_base else 100,
        },
        'mtf_stats': {
            'mean': mtf_ci['mean'],
            'median': mtf_ci['median'],
            'std': mtf_ci['std'],
            'min': round(float(np.min(all_mtf)), 4) if all_mtf else 0,
            'max': round(float(np.max(all_mtf)), 4) if all_mtf else 100,
        },
        'valid_tickers': len(valid_tickers),
    }

    report = {
        'metadata': meta,
        'validation': val_report,
        'scoring': scoring_summary,
        'kpis': kpi_results,
        'stats': stats_result,
    }

    # ── Generate Charts ───────────────────────────────────────────
    charts = []
    if not quick:
        try:
            print('Generating charts...')
            charts = generate_charts(daily_scored, str(HERE / 'output' / 'charts'))
            print(f'  {len(charts)} charts generated')
        except Exception as e:
            print(f'  ⚠ Charts: {e}')

    report['charts'] = charts

    # ── Save Reports ──────────────────────────────────────────────
    json_path = save_json(report, str(HERE / 'output' / 'e2-report.json'))
    md_path = generate_markdown(report, str(HERE / 'output'))
    print(f'\nReports saved:')
    print(f'  JSON: {json_path}')
    print(f'  MD:   {md_path}')

    elapsed = time.time() - t0
    print(f'\nDone in {elapsed:.1f}s ({elapsed / 60:.1f} min)')
    return report


def main():
    parser = argparse.ArgumentParser(description='Sprint E2 — Real Market Validation')
    parser.add_argument('--csv', default=str(HERE / 'data' / 'raw' / 'idx80_20260708.csv'),
                        help='Path to input CSV dataset')
    parser.add_argument('--quick', action='store_true',
                        help='Skip charts, run on subset for faster execution')
    args = parser.parse_args()

    report = run_pipeline(args.csv, quick=args.quick)
    return 0


if __name__ == '__main__':
    sys.exit(main())
