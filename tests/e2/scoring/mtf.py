# scoring/mtf.py — MTF Alignment Score
# Replicates Pine Script f_mtfAlignmentScore() with frozen RFC parameters

import pandas as pd
import numpy as np
from dataclasses import dataclass


# ── Frozen RFC Parameters ────────────────────────────────────────────

@dataclass
class MTFParams:
    mtf_primary_weight: float = 50.0      # Daily weight
    mtf_secondary_weight: float = 35.0    # Weekly weight
    mtf_tertiary_weight: float = 15.0     # Monthly weight
    mtf_alpha: float = 0.70               # Blend factor
    mtf_max_penalty: float = 0.25         # Max divergence penalty
    mtf_direction_hysteresis: float = 10.0  # Hysteresis threshold (%)


# ── Symmetric Fuzzy Confidence ───────────────────────────────────────

def bull_conf(score):
    """Confidence that score is bullish: 0 at 50, 1 at 70+."""
    if pd.isna(score):
        return np.nan
    return max(0.0, min(1.0, (score - 50) / 20))


def bear_conf(score):
    """Confidence that score is bearish: 0 at 50, 1 at 30-."""
    if pd.isna(score):
        return np.nan
    return max(0.0, min(1.0, (50 - score) / 20))


# ── TF Direction Score ──────────────────────────────────────────────

def tf_directional_score(trend_score: float, momentum_score: float) -> float:
    """Directional component: 55% trend + 45% momentum."""
    if pd.isna(trend_score) or pd.isna(momentum_score):
        return np.nan
    return trend_score * 0.55 + momentum_score * 0.45


def tf_context_score(volatility_score: float, volume_score: float) -> float:
    """Context component: 55% vol + 45% volume."""
    if pd.isna(volatility_score) or pd.isna(volume_score):
        return np.nan
    return volatility_score * 0.55 + volume_score * 0.45


# ── Penalty from Max Divergence ──────────────────────────────────────

def compute_penalty(dir_scores: list[float], max_penalty: float = 0.25) -> float:
    """Penalty based on max pairwise divergence between TF direction scores."""
    valid = [s for s in dir_scores if not pd.isna(s)]
    if len(valid) < 2:
        return 0.0
    max_div = 0.0
    for i in range(len(valid)):
        for j in range(i + 1, len(valid)):
            div = abs(valid[i] - valid[j])
            max_div = max(max_div, div)
    return (max_div / 100) * max_penalty


# ── Direction with Hysteresis ────────────────────────────────────────

def compute_direction(weighted_bull: float, weighted_bear: float,
                      hysteresis: float = 10.0) -> int:
    """Direction with hysteresis dead zone (default 10%)."""
    if pd.isna(weighted_bull) or pd.isna(weighted_bear):
        return 0
    h = hysteresis / 100
    if weighted_bull > weighted_bear + h:
        return 1
    if weighted_bear > weighted_bull + h:
        return -1
    return 0


# ── MTF Alignment Score ──────────────────────────────────────────────

def compute_mtf_alignment(
    daily: dict, weekly: dict, monthly: dict,
    params: MTFParams | None = None,
) -> dict:
    """Compute MTF alignment scores for all tickers.
    
    Input: dicts of {ticker: pd.DataFrame with component scores}
    Returns: {ticker: pd.DataFrame with mtf_score, direction, penalty}
    """
    if params is None:
        params = MTFParams()

    # Normalize weights
    total_w = params.mtf_primary_weight + params.mtf_secondary_weight + params.mtf_tertiary_weight
    norm_w1 = params.mtf_primary_weight / total_w
    norm_w2 = params.mtf_secondary_weight / total_w
    norm_w3 = params.mtf_tertiary_weight / total_w

    results = {}

    for ticker in daily:
        df_d = daily[ticker].copy()
        df_w = weekly.get(ticker)
        df_m = monthly.get(ticker)

        # Need at least weekly for meaningful MTF
        if df_w is None:
            continue

        n = len(df_d)
        mtf_scores = np.full(n, np.nan)
        directions = np.full(n, 0, dtype=int)
        penalties = np.full(n, np.nan)

        for i in range(n):
            row_d = df_d.iloc[i]

            # Get component scores for this day
            t1 = row_d.get('trend_score', np.nan)
            m1 = row_d.get('momentum_score', np.nan)
            v1 = row_d.get('volatility_score', np.nan)
            vo1 = row_d.get('volume_score', np.nan)

            t2, m2, v2, vo2 = np.nan, np.nan, np.nan, np.nan
            t3, m3, v3, vo3 = np.nan, np.nan, np.nan, np.nan

            # Find matching weekly bar
            d_date = row_d['datetime']
            idx_w = (df_w['datetime'] - d_date).abs().idxmin()
            if not pd.isna(idx_w):
                rw = df_w.iloc[idx_w]
                t2 = rw.get('trend_score', np.nan)
                m2 = rw.get('momentum_score', np.nan)
                v2 = rw.get('volatility_score', np.nan)
                vo2 = rw.get('volume_score', np.nan)

            # Find matching monthly bar
            if df_m is not None and not df_m.empty:
                idx_m = (df_m['datetime'] - d_date).abs().idxmin()
                if not pd.isna(idx_m):
                    rm = df_m.iloc[idx_m]
                    t3 = rm.get('trend_score', np.nan)
                    m3 = rm.get('momentum_score', np.nan)
                    v3 = rm.get('volatility_score', np.nan)
                    vo3 = rm.get('volume_score', np.nan)

            # Step A: Directional scores per TF
            d1 = tf_directional_score(t1, m1)
            d2 = tf_directional_score(t2, m2)
            d3 = tf_directional_score(t3, m3)

            # Step B: Context scores per TF
            c1 = tf_context_score(v1, vo1)
            c2 = tf_context_score(v2, vo2)
            c3 = tf_context_score(v3, vo3)

            # Step C: Normalized weights (already computed)
            all_weights = [norm_w1, norm_w2, norm_w3]

            # Step D: Raw weighted aggregates
            dir_scores = [s for s in [d1, d2, d3] if not pd.isna(s)]
            ctx_scores = [s for s in [c1, c2, c3] if not pd.isna(s)]
            dir_w = [all_weights[i] for i, s in enumerate([d1, d2, d3]) if not pd.isna(s)]
            ctx_w = [all_weights[i] for i, s in enumerate([c1, c2, c3]) if not pd.isna(s)]

            def _wavg(scores, weights):
                if not scores:
                    return np.nan
                total = sum(weights)
                if total == 0:
                    return np.nan
                return sum(s * w for s, w in zip(scores, weights)) / total

            mtf_dir_raw = _wavg(dir_scores, dir_w)
            mtf_ctx_raw = _wavg(ctx_scores, ctx_w)

            # Step E: Symmetric fuzzy confidence
            bull1, bear1 = bull_conf(d1), bear_conf(d1)
            bull2, bear2 = bull_conf(d2), bear_conf(d2)
            bull3, bear3 = bull_conf(d3), bear_conf(d3)

            bull_w = sum(all_weights[i] for i, b in enumerate([bull1, bull2, bull3]) if not pd.isna(b))
            bear_w = sum(all_weights[i] for i, b in enumerate([bear1, bear2, bear3]) if not pd.isna(b))
            weighted_bull = sum([all_weights[i] * [bull1, bull2, bull3][i]
                                 for i in range(3) if not pd.isna([bull1, bull2, bull3][i])])
            weighted_bear = sum([all_weights[i] * [bear1, bear2, bear3][i]
                                 for i in range(3) if not pd.isna([bear1, bear2, bear3][i])])
            if bull_w > 0:
                weighted_bull /= bull_w
            if bear_w > 0:
                weighted_bear /= bear_w

            # Step F: Direction
            direction = compute_direction(weighted_bull, weighted_bear,
                                          params.mtf_direction_hysteresis)

            # Step G: Penalty
            penalty = compute_penalty(dir_scores, params.mtf_max_penalty)

            # Step H: Final score
            if not pd.isna(mtf_dir_raw) and not pd.isna(mtf_ctx_raw):
                conflict_score = mtf_dir_raw * (1 - penalty)
                final = (conflict_score * params.mtf_alpha
                         + mtf_ctx_raw * (1 - params.mtf_alpha))
            elif not pd.isna(mtf_dir_raw):
                final = mtf_dir_raw
            elif not pd.isna(mtf_ctx_raw):
                final = mtf_ctx_raw
            else:
                continue

            mtf_scores[i] = final
            directions[i] = direction
            penalties[i] = penalty * 100  # Store as percentage

        df_d['mtf_score'] = mtf_scores
        df_d['mtf_direction'] = directions
        df_d['mtf_penalty_pct'] = np.round(penalties, 1)
        results[ticker] = df_d

    return results


def generate_signals(score: pd.Series, buy_threshold: float = 70,
                     sell_threshold: float = 40) -> pd.Series:
    """Generate trading signals: 1=BUY, -1=SELL, 0=HOLD."""
    signals = pd.Series(0, index=score.index)
    signals[score >= buy_threshold] = 1
    signals[score <= sell_threshold] = -1
    return signals
