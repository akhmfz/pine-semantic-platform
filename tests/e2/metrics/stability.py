# metrics/stability.py — KPI-1: Signal Stability
# % of days where score changes >10pt day-over-day (lower = more stable).
import numpy as np
from .base import MetricPlugin


class StabilityMetric(MetricPlugin):
    name = 'stability'
    description = '% of days with >10pt day-over-day score change (lower = better)'

    def run(self, dataset: dict) -> dict:
        base_unstable = 0
        mtf_unstable = 0
        base_total = 0
        mtf_total = 0

        for ticker, df in dataset.items():
            df = df.sort_values('datetime')
            base_s = df['baseline_score'].values
            mtf_s = df['mtf_score'].values

            base_diff = np.abs(np.diff(base_s))
            mtf_diff = np.abs(np.diff(mtf_s))

            mask_b = ~np.isnan(base_diff)
            mask_m = ~np.isnan(mtf_diff)

            base_unstable += int(np.sum(base_diff[mask_b] > 10))
            mtf_unstable += int(np.sum(mtf_diff[mask_m] > 10))
            base_total += int(np.sum(mask_b))
            mtf_total += int(np.sum(mask_m))

        base_pct = base_unstable / base_total * 100 if base_total > 0 else 0
        mtf_pct = mtf_unstable / mtf_total * 100 if mtf_total > 0 else 0
        improvement = ((base_pct - mtf_pct) / base_pct * 100) if base_pct > 0 else 0

        return {
            'baseline': {'unstable_bars': base_unstable, 'total_bars': base_total, 'rate_pct': round(base_pct, 2)},
            'mtf': {'unstable_bars': mtf_unstable, 'total_bars': mtf_total, 'rate_pct': round(mtf_pct, 2)},
            'improvement_pct': round(improvement, 1),
            'target_met': mtf_pct <= base_pct,
        }
