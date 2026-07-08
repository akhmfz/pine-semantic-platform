# metrics/persistence.py — KPI-2: Signal Persistence
# Mean run length of consecutive same-direction signals (ignoring HOLD=0).
from .base import MetricPlugin


class PersistenceMetric(MetricPlugin):
    name = 'persistence'
    description = 'Mean run length of consecutive same-direction signals'

    def run(self, dataset: dict) -> dict:
        base_runs = []
        mtf_runs = []

        for ticker, df in dataset.items():
            df = df.sort_values('datetime')
            base_sig = df['signal_base'].values
            mtf_sig = df['signal_mtf'].values

            for sig_arr, store in [(base_sig, base_runs), (mtf_sig, mtf_runs)]:
                run_len = 0
                prev = 0
                for s in sig_arr:
                    if s != 0:
                        if s == prev:
                            run_len += 1
                        else:
                            if run_len > 0:
                                store.append(run_len)
                            run_len = 1
                        prev = s
                    else:
                        if run_len > 0:
                            store.append(run_len)
                            run_len = 0
                        prev = 0
                if run_len > 0:
                    store.append(run_len)

        import numpy as np
        def stats(arr):
            if not arr:
                return {'mean': 0, 'median': 0, 'std': 0, 'count': 0}
            a = np.array(arr)
            return {
                'mean': float(np.mean(a)),
                'median': float(np.median(a)),
                'std': float(np.std(a)),
                'min': float(np.min(a)),
                'max': float(np.max(a)),
                'count': len(a),
            }

        base_s = stats(base_runs)
        mtf_s = stats(mtf_runs)

        ratio = mtf_s['mean'] / base_s['mean'] if base_s['mean'] > 0 else float('inf')
        delta_pct = (mtf_s['mean'] - base_s['mean']) / base_s['mean'] * 100 if base_s['mean'] > 0 else 0

        return {
            'baseline': base_s,
            'mtf': mtf_s,
            'ratio': round(ratio, 2),
            'delta_pct': round(delta_pct, 1),
        }
