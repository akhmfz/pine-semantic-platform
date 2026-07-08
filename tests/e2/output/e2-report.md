# Sprint E2 — Real Market Validation Report

**Generated**: 2026-07-09T00:30:28.304779
**Dataset**: idx80_20260708.csv
**Symbols**: 168  |  **Rows**: 65,001
**Provider**: yfinance
**RFC**: P1-2

## Parameters (Frozen)

| Parameter | Value |
|---|---|
| Primary/Secondary/Tertiary | 50.0/35.0/15.0 |
| α (blend) | 0.7 |
| Max Penalty | 0.25 |
| Hysteresis | 10.0 |
| Baseline (T/M/V/Vo) | 30/30/20/20 |

## Dataset Validation

- **Status**: ✅ VALID
- **Total Rows**: 65,001
- **Unique Tickers**: 168
- **Date Range**: 2016-10-31 → 2026-07-08

## Scoring Summary

| Metric | Baseline | MTF | Δ |
|---|---|---|---|
| Mean | 50.9335 | 45.6928 | -10.3% |
| Median | 47.2595 | 42.5698 | -9.9% |
| Std | 15.4082 | 14.2949 | -7.2% |
| Min | 19.4415 | 15.3088 | -21.3% |
| Max | 89.2088 | 86.668 | -2.8% |

## Statistical Significance

### Baseline

| Metric | Value |
|---|---|
| mean | 50.9335 |
| median | 47.2595 |
| std | 15.4082 |

### Mtf

| Metric | Value |
|---|---|
| mean | 45.6928 |
| median | 42.5698 |
| std | 14.2949 |

### Delta

| Metric | Value |
|---|---|
| absolute | -5.2407 |
| percent | -10.29 |

### Mann Whitney U

| Metric | Value |
|---|---|
| statistic | 830318067.0 |
| p_value | 0.0 |
| significant | True |
| test | Mann-Whitney U (non-parametric) |
| interpretation | different distributions |

### Welch T

| Metric | Value |
|---|---|
| statistic | -53.2528 |
| p_value | 0.0 |
| significant | True |
| test | Welch's t-test (parametric) |
| interpretation | different means |

### Ci Diff

| Metric | Value |
|---|---|
| lower | -5.2878 |
| upper | -5.1936 |
| mean | -5.2407 |
| median | -5.197 |
| std | 5.1346 |
| n | 45614 |

## Key Performance Indicators

### Persistence

**Mean run length of consecutive same-direction signals**

```json
{
  "description": "Mean run length of consecutive same-direction signals",
  "result": {
    "baseline": {
      "mean": 3.865985345160046,
      "median": 2.0,
      "std": 4.91779433106965,
      "min": 1.0,
      "max": 93.0,
      "count": 5186
    },
    "mtf": {
      "mean": 7.334486010688463,
      "median": 3.0,
      "std": 12.342616343772717,
      "min": 1.0,
      "max": 213.0,
      "count": 3181
    },
    "ratio": 1.9,
    "delta_pct": 89.7
  }
}
```

### Forward Return

**Forward return of scores for N=[3,5,10] days at top-20% scores**

```json
{
  "description": "Forward return of scores for N=[3,5,10] days at top-20% scores",
  "result": {
    "n3": {
      "baseline": {
        "mean": -8.545164204576857,
        "median": -5.108477392427995,
        "std": 14.249866993191073,
        "count": 9759,
        "min": -69.8601011099806,
        "max": 44.74852630667625
      },
      "mtf": {
        "mean": -6.347723332747107,
        "median": -3.2277713896496936,
        "std": 13.034383898000584,
        "count": 9380,
        "min": -67.41479814579625,
        "max": 54.91794619278386
      },
      "delta_pp": 2.2,
      "improvement_pct": 25.7
    },
    "n5": {
      "baseline": {
        "mean": -11.790381880725004,
        "median": -7.759836790979742,
        "std": 16.34547617349722,
        "count": 9726,
        "min": -71.86220520674652,
        "max": 36.64884839799879
      },
      "mtf": {
        "mean": -9.282290380224104,
        "median": -5.92858693502433,
        "std": 15.351283030634267,
        "count": 9335,
        "min": -73.26010743790607,
        "max": 49.06791433445047
      },
      "delta_pp": 2.51,
      "improvement_pct": 21.3
    },
    "n10": {
      "baseline": {
        "mean": -17.193188055612637,
        "median": -13.789787203006746,
        "std": 19.006694377993114,
        "count": 9634,
        "min": -72.27468877368588,
        "max": 40.81558473361547
      },
      "mtf": {
        "mean": -15.250685369390316,
        "median": -12.472160605032643,
        "std": 18.65150124403692,
        "count": 9230,
        "min": -68.03628639754282,
        "max": 72.39978635161188
      },
      "delta_pp": 1.94,
      "improvement_pct": 11.3
    }
  }
}
```

### Rank Correlation

**Daily Spearman rank correlation between baseline and MTF scores**

```json
{
  "description": "Daily Spearman rank correlation between baseline and MTF scores",
  "result": {
    "mean_rho": 0.9411,
    "p_value": 0.0,
    "count": 45614,
    "std_error": 0.0016,
    "ci_95": 0.0031,
    "interpretation": "healthy_upper"
  }
}
```

### Whipsaw

**Signal reversal frequency (BUY→SELL→BUY within 3 bars)**

```json
{
  "description": "Signal reversal frequency (BUY\u2192SELL\u2192BUY within 3 bars)",
  "result": {
    "baseline": {
      "flips": 1,
      "rate_pct": 0.0
    },
    "mtf": {
      "flips": 0,
      "rate_pct": 0.0
    },
    "reduction_pct": 100.0,
    "target_met": true
  }
}
```

### Stability

**% of days with >10pt day-over-day score change (lower = better)**

```json
{
  "description": "% of days with >10pt day-over-day score change (lower = better)",
  "result": {
    "baseline": {
      "unstable_bars": 7395,
      "total_bars": 45446,
      "rate_pct": 16.27
    },
    "mtf": {
      "unstable_bars": 4129,
      "total_bars": 45446,
      "rate_pct": 9.09
    },
    "improvement_pct": 44.2,
    "target_met": true
  }
}
```

### Churn

**Signal churn rate — how often signals change state (lower = better)**

```json
{
  "description": "Signal churn rate \u2014 how often signals change state (lower = better)",
  "result": {
    "baseline": {
      "flips": 9988,
      "total": 45446,
      "churn_rate_pct": 21.98
    },
    "mtf": {
      "flips": 6031,
      "total": 45446,
      "churn_rate_pct": 13.27
    },
    "reduction_pct": 39.6,
    "target_met": true
  }
}
```

### Coverage

**% of stocks where MTF meaningfully changes the score**

```json
{
  "description": "% of stocks where MTF meaningfully changes the score",
  "result": {
    "coverage_pct": 100.0,
    "affected_stocks": 168,
    "total_stocks": 168,
    "mean_abs_delta": 5.95,
    "top_affected": [
      "bbri",
      "klbf",
      "jsmr",
      "indf",
      "pwon"
    ],
    "least_affected": [
      "soho",
      "skbm",
      "luck",
      "bapa",
      "sdmu"
    ],
    "target_met": true
  }
}
```

## Charts

![score_distribution.png](charts/score_distribution.png)

![persistence.png](charts/persistence.png)

![rank_correlation.png](charts/rank_correlation.png)

![churn.png](charts/churn.png)

---

*Report generated by pine-semantic-platform/tests/e2*