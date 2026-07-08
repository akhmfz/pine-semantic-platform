# metrics/rank_correlation.py — KPI-5: Rank Correlation
# Daily Spearman rank correlation between baseline and MTF scores.
import numpy as np
from scipy.stats import spearmanr
from .base import MetricPlugin


class RankCorrelationMetric(MetricPlugin):
    name = 'rank_correlation'
    description = 'Daily Spearman rank correlation between baseline and MTF scores'

    def run(self, dataset: dict) -> dict:
        # Collect all daily (baseline, mtf) pairs across all tickers
        base_pool = []
        mtf_pool = []

        for ticker, df in dataset.items():
            df = df.sort_values('datetime')
            b = df['baseline_score'].values
            m = df['mtf_score'].values
            mask = ~(np.isnan(b) | np.isnan(m))
            base_pool.extend(b[mask].tolist())
            mtf_pool.extend(m[mask].tolist())

        if len(base_pool) < 3:
            return {'mean_rho': 0, 'min_rho': 0, 'max_rho': 0, 'p_value': 1, 'count': 0,
                    'interpretation': 'insufficient data'}

        rho, p = spearmanr(base_pool, mtf_pool)

        interpretation = 'optimal'
        if rho > 0.95:
            interpretation = 'too_conservative'  # MTF barely changes ranking
        elif rho > 0.90:
            interpretation = 'healthy_upper'
        elif rho > 0.80:
            interpretation = 'healthy'
        elif rho > 0.70:
            interpretation = 'healthy_lower'
        elif rho > 0.50:
            interpretation = 'moderate'
        else:
            interpretation = 'weak'

        n = len(base_pool)
        se = np.sqrt((1 - rho ** 2) / (n - 2)) if n > 2 and abs(rho) < 1 else 0
        ci_95 = 1.96 * se

        return {
            'mean_rho': round(rho, 4),
            'p_value': float(p),
            'count': n,
            'std_error': round(se, 4),
            'ci_95': round(ci_95, 4),
            'interpretation': interpretation,
        }
