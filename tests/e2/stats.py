# stats.py — Statistical significance tests for E2
import numpy as np
from scipy.stats import mannwhitneyu, wilcoxon, ttest_ind, norm


def compute_ci(data: list[float], confidence: float = 0.95) -> dict:
    """Compute confidence interval using normal approximation."""
    if len(data) < 2:
        return {'lower': float('nan'), 'upper': float('nan')}
    a = np.array(data)
    m = np.nanmean(a)
    se = np.nanstd(a) / np.sqrt(np.sum(~np.isnan(a)))
    z = norm.ppf(1 - (1 - confidence) / 2)
    return {
        'lower': round(m - z * se, 4),
        'upper': round(m + z * se, 4),
        'mean': round(m, 4),
        'median': round(float(np.nanmedian(a)), 4),
        'std': round(float(np.nanstd(a)), 4),
        'n': int(np.sum(~np.isnan(a))),
    }


def compare_groups(baseline: list[float], mtf: list[float]) -> dict:
    """Compare baseline vs MTF with statistical tests."""
    b = np.array(baseline)
    m = np.array(mtf)

    # Remove NaN
    b = b[~np.isnan(b)]
    m = m[~np.isnan(m)]

    if len(b) < 2 or len(m) < 2:
        return {
            'n_baseline': len(b),
            'n_mtf': len(m),
            'error': 'Insufficient data',
        }

    result = {
        'n_baseline': len(b),
        'n_mtf': len(m),
        'baseline': {
            'mean': round(float(np.mean(b)), 4),
            'median': round(float(np.median(b)), 4),
            'std': round(float(np.std(b)), 4),
        },
        'mtf': {
            'mean': round(float(np.mean(m)), 4),
            'median': round(float(np.median(m)), 4),
            'std': round(float(np.std(m)), 4),
        },
        'delta': {
            'absolute': round(float(np.mean(m) - np.mean(b)), 4),
            'percent': round((np.mean(m) - np.mean(b)) / np.mean(b) * 100, 2) if np.mean(b) != 0 else 0,
        },
    }

    # Mann-Whitney U (for non-normal distributions)
    if len(b) >= 3 and len(m) >= 3:
        u_stat, u_p = mannwhitneyu(m, b, alternative='two-sided')
        result['mann_whitney_u'] = {
            'statistic': round(float(u_stat), 2),
            'p_value': float(u_p),
            'significant': u_p < 0.05,
            'test': 'Mann-Whitney U (non-parametric)',
            'interpretation': 'different distributions' if u_p < 0.05 else 'no significant difference',
        }

    # Welch's t-test (parametric, unequal variance)
    if len(b) >= 3 and len(m) >= 3:
        t_stat, t_p = ttest_ind(m, b, equal_var=False)
        result['welch_t'] = {
            'statistic': round(float(t_stat), 4),
            'p_value': float(t_p),
            'significant': t_p < 0.05,
            'test': "Welch's t-test (parametric)",
            'interpretation': 'different means' if t_p < 0.05 else 'no significant difference',
        }

    # CI for the difference
    if len(b) >= 2 and len(m) >= 2:
        diffs = m - b
        result['ci_diff'] = compute_ci(diffs.tolist())

    # Effect size (Cohen's d)
    pooled_std = np.sqrt((np.std(b) ** 2 + np.std(m) ** 2) / 2)
    if pooled_std > 0:
        cohens_d = (np.mean(m) - np.mean(b)) / pooled_std
        result['cohens_d'] = round(float(cohens_d), 4)

    return result


def paired_comparison(baseline: list[float], mtf: list[float]) -> dict:
    """Paired comparison using Wilcoxon signed-rank test."""
    b = np.array(baseline)
    m = np.array(mtf)

    # Keep only pairs where both are valid
    mask = ~(np.isnan(b) | np.isnan(m))
    b = b[mask]
    m = m[mask]

    if len(b) < 3:
        return {'error': 'Insufficient paired data'}

    result = {
        'n_pairs': len(b),
        'mean_difference': round(float(np.mean(m - b)), 4),
        'median_difference': round(float(np.median(m - b)), 4),
    }

    if len(b) >= 3:
        w_stat, w_p = wilcoxon(m, b, alternative='two-sided')
        result['wilcoxon'] = {
            'statistic': round(float(w_stat), 2),
            'p_value': float(w_p),
            'significant': w_p < 0.05,
            'test': 'Wilcoxon Signed-Rank (paired, non-parametric)',
        }

    return result
