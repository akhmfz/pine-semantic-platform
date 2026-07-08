# scoring/baseline.py — Component scores and baseline composite
# Replicates Pine Script f_trendScore, f_momentumScore, f_volatilityScore, f_volumeScore

import pandas as pd
import numpy as np


# ── Normalization functions ──────────────────────────────────────────

def score_higher(val, lo, hi):
    """Linear 0→100 mapping: lo→0, hi→100, clamp."""
    if pd.isna(val):
        return np.nan
    return max(0.0, min(100.0, (val - lo) / (hi - lo) * 100))


def score_lower(val, lo, hi):
    """Linear 100→0 mapping: lo→100, hi→0, clamp."""
    if pd.isna(val):
        return np.nan
    return max(0.0, min(100.0, (hi - val) / (hi - lo) * 100))


def score_range(val, lo, hi, ideal_lo, ideal_hi):
    """Triangle: ideal range → 100, edges → 0."""
    if pd.isna(val):
        return np.nan
    if ideal_lo <= val <= ideal_hi:
        return 100.0
    if val < ideal_lo:
        return max(0.0, (val - lo) / (ideal_lo - lo) * 100) if val > lo else 0.0
    return max(0.0, (hi - val) / (hi - ideal_hi) * 100) if val < hi else 0.0


# ── Trend Score (Pine: f_trendScore) ─────────────────────────────────

def trend_score(df: pd.DataFrame) -> pd.Series:
    """Replicate Pine f_trendScore with 5 sub-indicators."""
    n = len(df)
    scores = np.full(n, np.nan)

    for i in range(n):
        row = df.iloc[i]
        score_sum = 0.0
        count = 0.0

        # EMA Position (weight=3)
        if not pd.isna(row.get('ema20')) and not pd.isna(row.get('ema50')) and not pd.isna(row.get('ema200')):
            c = row['close']
            pos = 2 if c > row['ema200'] else (1 if c > row['ema50'] else (0 if c > row['ema20'] else -1))
            score_sum += (pos + 1) / 3 * 100 * 3
            count += 3

        # SuperTrend direction (weight=2) — approximate with EMA slope + ATR
        if not pd.isna(row.get('atr')):
            atr_pct = row['atr'] / row['close']
            ema_up = row['ema20'] > (df['ema20'].iloc[i - 1] if i > 0 else row['ema20'])
            super_trend_up = ema_up and atr_pct < 0.05
            score_sum += (100 if super_trend_up else 0) * 2
            count += 2

        # ADX Strength (weight=2)
        if not pd.isna(row.get('adx')):
            adx_strong = row['adx'] >= 25
            adx_rising = not pd.isna(row.get('adx_pos')) and not pd.isna(row.get('adx_neg')) and row['adx_pos'] > row['adx_neg']
            adx_score = 80 if (adx_strong and adx_rising) else (20 if adx_strong else 50)
            score_sum += adx_score * 2
            count += 2

        # Trend alignment (weight=1) — EMA20 vs EMA50
        if not pd.isna(row.get('ema20')) and not pd.isna(row.get('ema50')):
            aligned = (row['ema20'] > row['ema50']) == (row['close'] > row['ema20'])
            rising = row['ema20'] > row['ema50']
            align_score = 100 if (aligned and rising) else (0 if aligned else 50)
            score_sum += align_score * 1
            count += 1

        # EMA Slope (weight=1)
        if not pd.isna(row.get('slope_fast')):
            slope_score = score_higher(row['slope_fast'], -0.02, 0.02)
            score_sum += slope_score * 1
            count += 1

        scores[i] = score_sum / count if count > 0 else np.nan

    return pd.Series(scores, index=df.index)


# ── Momentum Score (Pine: f_momentumScore) ───────────────────────────

def momentum_score(df: pd.DataFrame) -> pd.Series:
    n = len(df)
    scores = np.full(n, np.nan)

    for i in range(n):
        row = df.iloc[i]
        score_sum = 0.0
        count = 0.0

        # RSI (weight=3)
        if not pd.isna(row.get('rsi')):
            rsi_score = score_higher(row['rsi'], 30, 70)
            score_sum += rsi_score * 3
            count += 3

        # MACD (weight=3)
        if not pd.isna(row.get('macd_hist')):
            macd_bullish = not pd.isna(row.get('macd')) and row['macd'] > 0
            macd_hist_rising = row['macd_hist'] > (df['macd_hist'].iloc[i - 2] if i >= 2 else row['macd_hist'])
            macd_zero = True  # approximate: macd above signal
            if not pd.isna(row.get('macd_signal')):
                macd_zero = row['macd'] > row['macd_signal']

            if macd_bullish and macd_hist_rising:
                macd_score = 90 if macd_zero else 70
            elif macd_bullish:
                macd_score = 70 if macd_zero else 55
            elif macd_hist_rising:
                macd_score = 45
            else:
                macd_score = 35 if macd_zero else 10
            score_sum += macd_score * 3
            count += 3

        # Stochastic (weight=2)
        if not pd.isna(row.get('stoch_k')):
            stoch_score = score_higher(row['stoch_k'], 20, 80)
            score_sum += stoch_score * 2
            count += 2

        # RSI Direction (weight=1)
        if not pd.isna(row.get('rsi')):
            rsi_rising = row['rsi'] > (df['rsi'].iloc[i - 1] if i > 0 else row['rsi'])
            score_sum += (70 if rsi_rising else 30) * 1
            count += 1

        # MACD Hist Slope (weight=1)
        if not pd.isna(row.get('macd_hist')):
            hist_rising = row['macd_hist'] > (df['macd_hist'].iloc[i - 2] if i >= 2 else row['macd_hist'])
            score_sum += (70 if hist_rising else 30) * 1
            count += 1

        scores[i] = score_sum / count if count > 0 else np.nan

    return pd.Series(scores, index=df.index)


# ── Volatility Score (Pine: f_volatilityScore) ───────────────────────

def volatility_score(df: pd.DataFrame) -> pd.Series:
    n = len(df)
    scores = np.full(n, np.nan)

    # BB width SMA for ratio
    bb_width_sma = df['bb_width'].rolling(window=20).mean()

    for i in range(n):
        row = df.iloc[i]
        score_sum = 0.0
        count = 0.0

        # BB Width Ratio (weight=3)
        if not pd.isna(row.get('bb_width')) and not pd.isna(bb_width_sma.iloc[i]):
            ratio = row['bb_width'] / bb_width_sma.iloc[i]
            score_sum += score_range(ratio, 0.3, 3.0, 0.8, 1.2) * 3
            count += 3

        # Choppiness Index (weight=3)
        # CI = 100 * log10(∑ATR_n / (max_high - min_low)) / log10(n)
        if i >= 13:
            atr_sum = df['atr'].iloc[i - 13:i + 1].sum()
            high_max = df['high'].iloc[i - 13:i + 1].max()
            low_min = df['low'].iloc[i - 13:i + 1].min()
            if atr_sum > 0 and (high_max - low_min) > 0:
                chop = 100 * np.log10(atr_sum / (high_max - low_min)) / np.log10(14)
                chop = min(100, max(0, chop))
                chop_score = 100 - chop
                score_sum += chop_score * 3
                count += 3

        # ATR% (weight=2)
        if not pd.isna(row.get('atr_percent')):
            score_sum += score_range(row['atr_percent'], 0.5, 10.0, 1.0, 3.0) * 2
            count += 2

        # BB Position (weight=1)
        if not pd.isna(row.get('bb_position')):
            pos_score = 100 - abs(row['bb_position'] - 50) * 2
            score_sum += max(0, min(100, pos_score)) * 1
            count += 1

        scores[i] = score_sum / count if count > 0 else np.nan

    return pd.Series(scores, index=df.index)


# ── Volume Score (Pine: f_volumeScore) ───────────────────────────────

def volume_score(df: pd.DataFrame) -> pd.Series:
    n = len(df)
    scores = np.full(n, np.nan)

    # OBV direction
    obv_rising = df['obv'].diff(1) > 0 if 'obv' in df.columns else pd.Series(False, index=df.index)

    # Smooth net volume
    df = df.copy()
    df['net_vol'] = np.where(df['close'] >= df['close'].shift(1), df['volume'], -df['volume'])
    df['net_vol_smooth'] = df['net_vol'].rolling(window=5).mean()
    df['vol_spike'] = df['vol_ratio'] > 1.5 if 'vol_ratio' in df.columns else pd.Series(False, index=df.index)

    for i in range(n):
        row = df.iloc[i]
        score_sum = 0.0
        count = 0.0

        # Volume Ratio (weight=3)
        if not pd.isna(row.get('vol_ratio')):
            score_sum += score_range(row['vol_ratio'], 0.2, 5.0, 0.8, 2.0) * 3
            count += 3

        # OBV Agreement (weight=3)
        if not pd.isna(row.get('obv')):
            price_rising = row['close'] > (df['close'].iloc[i - 1] if i > 0 else row['close'])
            obv_agree = obv_rising.iloc[i] == price_rising
            score_sum += (80 if obv_agree else 30) * 3
            count += 3

        # Net Volume Direction (weight=2)
        if not pd.isna(row.get('net_vol_smooth')):
            score_sum += (70 if row['net_vol_smooth'] > 0 else 30) * 2
            count += 2

        # Volume Spike Quality (weight=1)
        spike_score = 50.0
        if not pd.isna(row.get('vol_ratio')) and row.get('vol_spike', False):
            close_upper = row['close'] >= (row['high'] + row['low']) / 2
            net_pos = not pd.isna(row.get('net_vol_smooth')) and row['net_vol_smooth'] > 0
            spike_score = 90 if (close_upper and net_pos) else (70 if (close_upper or net_pos) else 30)
        score_sum += spike_score * 1
        count += 1

        scores[i] = score_sum / count if count > 0 else np.nan

    return pd.Series(scores, index=df.index)


# ── Composite Baseline Score ─────────────────────────────────────────

def baseline_composite(ts: pd.Series, ms: pd.Series, vs: pd.Series, vols: pd.Series,
                       w_trend: float = 30, w_momentum: float = 30,
                       w_volatility: float = 20, w_volume: float = 20) -> pd.Series:
    """Weighted composite; weights default to 30/30/20/20."""
    total = w_trend + w_momentum + w_volatility + w_volume
    norm_t = w_trend / total * 100
    norm_m = w_momentum / total * 100
    norm_v = w_volatility / total * 100
    norm_vol = w_volume / total * 100

    def _composite(i):
        s = 0.0
        w = 0.0
        if not pd.isna(ts.iloc[i]):
            s += ts.iloc[i] * norm_t
            w += norm_t
        if not pd.isna(ms.iloc[i]):
            s += ms.iloc[i] * norm_m
            w += norm_m
        if not pd.isna(vs.iloc[i]):
            s += vs.iloc[i] * norm_v
            w += norm_v
        if not pd.isna(vols.iloc[i]):
            s += vols.iloc[i] * norm_vol
            w += norm_vol
        return s / w if w > 0 else np.nan

    return pd.Series([_composite(i) for i in range(len(ts))], index=ts.index)


def compute_all_scores(df: pd.DataFrame) -> pd.DataFrame:
    """Compute all 4 component scores + baseline composite in one pass."""
    df = df.copy()
    df['trend_score'] = trend_score(df)
    df['momentum_score'] = momentum_score(df)
    df['volatility_score'] = volatility_score(df)
    df['volume_score'] = volume_score(df)
    df['baseline_score'] = baseline_composite(
        df['trend_score'], df['momentum_score'],
        df['volatility_score'], df['volume_score'])
    return df
