# metrics/forward_return.py — KPI-4: Forward Return
# For days where score >= 70, computes forward score return at N=[3,5,10] days.
import numpy as np
from .base import MetricPlugin


class ForwardReturnMetric(MetricPlugin):
    name = 'forward_return'
    description = 'Forward return of scores for N=[3,5,10] days at top-20% scores'

    def run(self, dataset: dict) -> dict:
        windows = [3, 5, 10]
        results = {}

        for n in windows:
            base_returns = []
            mtf_returns = []

            for ticker, df in dataset.items():
                df = df.sort_values('datetime')
                scores_base = df['baseline_score'].values
                scores_mtf = df['mtf_score'].values
                threshold_b = np.percentile(scores_base[~np.isnan(scores_base)], 80) if np.sum(~np.isnan(scores_base)) > 0 else 70
                threshold_m = np.percentile(scores_mtf[~np.isnan(scores_mtf)], 80) if np.sum(~np.isnan(scores_mtf)) > 0 else 70

                for i in range(len(scores_base) - n):
                    if not np.isnan(scores_base[i]) and scores_base[i] >= threshold_b:
                        ret = (scores_base[i + n] - scores_base[i]) / scores_base[i] * 100
                        if not np.isnan(ret):
                            base_returns.append(ret)

                    if not np.isnan(scores_mtf[i]) and scores_mtf[i] >= threshold_m:
                        ret = (scores_mtf[i + n] - scores_mtf[i]) / scores_mtf[i] * 100
                        if not np.isnan(ret):
                            mtf_returns.append(ret)

            def stats(arr):
                if not arr:
                    return {'mean': 0, 'median': 0, 'std': 0, 'count': 0}
                a = np.array(arr)
                return {
                    'mean': float(np.mean(a)),
                    'median': float(np.median(a)),
                    'std': float(np.std(a)),
                    'count': len(a),
                    'min': float(np.min(a)),
                    'max': float(np.max(a)),
                }

            base_s = stats(base_returns)
            mtf_s = stats(mtf_returns)
            delta = mtf_s['mean'] - base_s['mean']

            results[f'n{n}'] = {
                'baseline': base_s,
                'mtf': mtf_s,
                'delta_pp': round(delta, 2),
                'improvement_pct': round(delta / abs(base_s['mean']) * 100, 1) if base_s['mean'] != 0 else 0,
            }

        return results
