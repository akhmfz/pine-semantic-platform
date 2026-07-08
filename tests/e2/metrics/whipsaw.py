# metrics/whipsaw.py — KPI-3: Whipsaw Reduction
# Count of bull-bear-bull flips within <=3 bars (a != b != c && a == c).
import numpy as np
from .base import MetricPlugin


class WhipsawMetric(MetricPlugin):
    name = 'whipsaw'
    description = 'Signal reversal frequency (BUY→SELL→BUY within 3 bars)'

    def run(self, dataset: dict) -> dict:
        base_flips = 0
        mtf_flips = 0
        base_total_bars = 0
        mtf_total_bars = 0

        for ticker, df in dataset.items():
            df = df.sort_values('datetime')
            base_sig = df['signal_base'].values
            mtf_sig = df['signal_mtf'].values

            for sig_arr in [base_sig, mtf_sig]:
                for i in range(len(sig_arr) - 4):
                    a, b, c, d, e = sig_arr[i:i + 5]
                    # Pattern: same-direction signal (a), flip (b), then back (c) within 3 bars
                    if a != 0 and b != 0 and a != b:
                        for k in range(1, 4):
                            if i + k < len(sig_arr) and sig_arr[i + k] != 0 and sig_arr[i + k] == a:
                                if sig_arr is base_sig:
                                    base_flips += 1
                                else:
                                    mtf_flips += 1
                                break

            base_total_bars += len(base_sig)
            mtf_total_bars += len(mtf_sig)

        base_rate = base_flips / base_total_bars * 100 if base_total_bars > 0 else 0
        mtf_rate = mtf_flips / mtf_total_bars * 100 if mtf_total_bars > 0 else 0

        reduction = ((base_rate - mtf_rate) / base_rate * 100) if base_rate > 0 else 0

        return {
            'baseline': {'flips': base_flips, 'rate_pct': round(base_rate, 2)},
            'mtf': {'flips': mtf_flips, 'rate_pct': round(mtf_rate, 2)},
            'reduction_pct': round(reduction, 1),
            'target_met': reduction > 0,
        }
