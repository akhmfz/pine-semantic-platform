# metrics/churn.py — KPI-8: Signal Churn Rate
# How often signals flip between BUY/SELL/HOLD (lower = more stable).
import numpy as np
from .base import MetricPlugin


class ChurnMetric(MetricPlugin):
    name = 'churn'
    description = 'Signal churn rate — how often signals change state (lower = better)'

    def run(self, dataset: dict) -> dict:
        base_flips = 0
        mtf_flips = 0
        base_total = 0
        mtf_total = 0

        for ticker, df in dataset.items():
            df = df.sort_values('datetime')
            base_sig = df['signal_base'].values
            mtf_sig = df['signal_mtf'].values

            base_flips += int(np.sum(np.diff(base_sig) != 0))
            mtf_flips += int(np.sum(np.diff(mtf_sig) != 0))
            base_total += len(base_sig) - 1
            mtf_total += len(mtf_sig) - 1

        base_churn = base_flips / base_total * 100 if base_total > 0 else 0
        mtf_churn = mtf_flips / mtf_total * 100 if mtf_total > 0 else 0
        reduction = ((base_churn - mtf_churn) / base_churn * 100) if base_churn > 0 else 0

        return {
            'baseline': {'flips': base_flips, 'total': base_total, 'churn_rate_pct': round(base_churn, 2)},
            'mtf': {'flips': mtf_flips, 'total': mtf_total, 'churn_rate_pct': round(mtf_churn, 2)},
            'reduction_pct': round(reduction, 1),
            'target_met': mtf_flips < base_flips,
        }
