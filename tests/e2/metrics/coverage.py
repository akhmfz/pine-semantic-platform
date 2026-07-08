# metrics/coverage.py — KPI-6: Coverage
# % of stocks where |delta| > 1.0 on more than 10% of days.
import numpy as np
from .base import MetricPlugin


class CoverageMetric(MetricPlugin):
    name = 'coverage'
    description = '% of stocks where MTF meaningfully changes the score'

    def run(self, dataset: dict) -> dict:
        affected_stocks = 0
        total_stocks = 0
        all_deltas = []
        stock_details = []

        for ticker, df in dataset.items():
            total_stocks += 1
            df = df.sort_values('datetime')
            base_s = df['baseline_score'].values
            mtf_s = df['mtf_score'].values

            mask = ~(np.isnan(base_s) | np.isnan(mtf_s))
            deltas = np.abs(mtf_s[mask] - base_s[mask])
            all_deltas.extend(deltas.tolist())

            significant_days = int(np.sum(deltas > 1.0))
            threshold = max(1, int(len(deltas) * 0.1))

            if significant_days > threshold:
                affected_stocks += 1

            stock_details.append({
                'ticker': ticker,
                'mean_delta': round(float(np.mean(deltas)), 2) if len(deltas) > 0 else 0,
                'significant_days': significant_days,
                'total_days': len(deltas),
            })

        coverage_pct = affected_stocks / total_stocks * 100 if total_stocks > 0 else 0
        stock_details.sort(key=lambda x: x['mean_delta'], reverse=True)

        return {
            'coverage_pct': round(coverage_pct, 1),
            'affected_stocks': affected_stocks,
            'total_stocks': total_stocks,
            'mean_abs_delta': round(float(np.mean(all_deltas)), 2) if all_deltas else 0,
            'top_affected': [s['ticker'] for s in stock_details[:5]],
            'least_affected': [s['ticker'] for s in stock_details[-5:]],
            'target_met': coverage_pct >= 80,
        }
