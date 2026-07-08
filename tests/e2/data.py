# data.py — CSV loader, validation, and indicator computation
import csv
import pandas as pd
import numpy as np
from pathlib import Path
from datetime import datetime

DATA_DIR = Path(__file__).resolve().parent / 'data'
RAW_DIR = DATA_DIR / 'raw'


def load_csv(path: str | Path) -> list[dict]:
    """Load CSV, normalize columns, return list of row dicts."""
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"Dataset not found: {path}")

    with open(path) as f:
        reader = csv.DictReader(f)
        rows = []
        for i, row in enumerate(reader):
            r = {k.strip().lower(): v.strip() for k, v in row.items()}
            r['_line'] = i + 2
            rows.append(r)
    return rows


def validate(rows: list[dict]) -> dict:
    """Validate dataset integrity, return report dict."""
    report = {
        'total_rows': len(rows),
        'unique_tickers': sorted(set(r['ticker'] for r in rows)),
        'date_range': {'min': None, 'max': None},
        'errors': [],
        'warnings': [],
    }

    if not rows:
        report['errors'].append('Empty dataset')
        report['valid'] = False
        return report

    dates = sorted(set(r['date'] for r in rows if r.get('date')))
    if dates:
        report['date_range']['min'] = dates[0]
        report['date_range']['max'] = dates[-1]

    ticker_rows = {}
    for r in rows:
        ticker_rows.setdefault(r['ticker'], []).append(r['date'])

    for r in rows:
        t = r.get('ticker', '')
        d = r.get('date', '')
        tf = r.get('timeframe', '')

        if not t or len(t) > 10 or not t.isascii():
            report['errors'].append(f"Line {r.get('_line', '?')}: invalid ticker '{t}'")
        if d:
            try:
                datetime.strptime(d, '%Y-%m-%d')
            except ValueError:
                report['errors'].append(f"Line {r.get('_line', '?')}: invalid date '{d}'")
        if tf and tf not in ('D', 'W', 'M'):
            report['warnings'].append(f"Line {r.get('_line', '?')}: unknown timeframe '{tf}'")

    report['valid'] = len(report['errors']) == 0
    return report


def compute_indicators(df: pd.DataFrame) -> pd.DataFrame:
    """Compute TA indicators on a single-ticker OHLCV DataFrame.
    
    DataFrame must have columns: datetime, open, high, low, close, volume
    Must be sorted by datetime ascending.
    """
    df = df.copy().sort_values('datetime').reset_index(drop=True)
    n = len(df)

    try:
        import ta
    except ImportError:
        raise ImportError("Install ta: pip install ta")

    if n < 20:
        df[['ema20', 'ema50', 'ema200', 'rsi', 'macd', 'macd_signal', 'macd_hist',
            'stoch_k', 'stoch_d', 'adx', 'adx_pos', 'adx_neg',
            'bb_upper', 'bb_middle', 'bb_lower', 'bb_width', 'bb_position',
            'atr', 'atr_percent', 'vol_ma', 'vol_ratio', 'obv']] = float('nan')
        return df

    n_ema = min(200, max(20, n - 1))
    n_ema20 = min(20, n - 1)
    n_ema50 = min(50, n - 1)

    # EMAs with adaptive windows
    df['ema20'] = ta.trend.ema_indicator(df['close'], window=n_ema20)
    df['ema50'] = ta.trend.ema_indicator(df['close'], window=n_ema50) if n_ema50 >= 20 else float('nan')
    df['ema200'] = ta.trend.ema_indicator(df['close'], window=n_ema) if n_ema >= 20 else float('nan')

    df['slope_fast'] = df['ema20'].pct_change(1)

    df['rsi'] = ta.momentum.rsi(df['close'], window=min(14, n - 1))

    # MACD
    try:
        macd = ta.trend.MACD(df['close'])
        df['macd'] = macd.macd()
        df['macd_signal'] = macd.macd_signal()
        df['macd_hist'] = macd.macd_diff()
    except Exception:
        for c in ['macd', 'macd_signal', 'macd_hist']:
            df[c] = float('nan')

    # Stochastic
    try:
        stoch = ta.momentum.StochasticOscillator(df['high'], df['low'], df['close'])
        df['stoch_k'] = stoch.stoch()
        df['stoch_d'] = stoch.stoch_signal()
    except Exception:
        for c in ['stoch_k', 'stoch_d']:
            df[c] = float('nan')

    # ADX
    try:
        adx = ta.trend.ADXIndicator(df['high'], df['low'], df['close'], window=min(14, n - 1))
        df['adx'] = adx.adx()
        df['adx_pos'] = adx.adx_pos()
        df['adx_neg'] = adx.adx_neg()
    except Exception:
        for c in ['adx', 'adx_pos', 'adx_neg']:
            df[c] = float('nan')

    # Bollinger Bands
    try:
        bb_window = min(20, n - 1)
        bb = ta.volatility.BollingerBands(df['close'], window=bb_window)
        df['bb_upper'] = bb.bollinger_hband()
        df['bb_middle'] = bb.bollinger_mavg()
        df['bb_lower'] = bb.bollinger_lband()
        bb_mid = df['bb_middle'].replace(0, float('nan'))
        df['bb_width'] = (df['bb_upper'] - df['bb_lower']) / bb_mid
        bb_range = (df['bb_upper'] - df['bb_lower']).replace(0, float('nan'))
        df['bb_position'] = ((df['close'] - df['bb_lower']) / bb_range * 100)
    except Exception:
        for c in ['bb_upper', 'bb_middle', 'bb_lower', 'bb_width', 'bb_position']:
            df[c] = float('nan')

    # ATR
    try:
        atr = ta.volatility.AverageTrueRange(df['high'], df['low'], df['close'], window=min(14, n - 1))
        df['atr'] = atr.average_true_range()
        close_safe = df['close'].replace(0, float('nan'))
        df['atr_percent'] = df['atr'] / close_safe * 100
    except Exception:
        for c in ['atr', 'atr_percent']:
            df[c] = float('nan')

    # Volume MA and ratio
    df['vol_ma'] = df['volume'].rolling(window=min(20, n - 1)).mean()
    vol_ma_safe = df['vol_ma'].replace(0, float('nan'))
    df['vol_ratio'] = df['volume'] / vol_ma_safe

    # OBV
    try:
        df['obv'] = ta.volume.OnBalanceVolumeIndicator(df['close'], df['volume']).on_balance_volume()
    except Exception:
        df['obv'] = float('nan')

    # ATR MA for Choppiness
    df['atr_ma'] = df['atr'].rolling(window=min(14, n - 1)).sum()

    return df


def add_tf_label(df: pd.DataFrame) -> pd.DataFrame:
    """Add timeframe label column."""
    df['timeframe'] = 'D'
    return df


def group_by_ticker(rows: list[dict]) -> dict[str, pd.DataFrame]:
    """Group CSV rows by ticker into per-ticker DataFrames."""
    groups = {}
    for r in rows:
        groups.setdefault(r['ticker'], []).append(r)
    result = {}
    for ticker, gr in groups.items():
        gr_sorted = sorted(gr, key=lambda x: (x['date'], x.get('timeframe', 'D')))
        records = []
        for r in gr_sorted:
            records.append({
                'datetime': r['date'],
                'open': float(r.get('open', 0) or 0),
                'high': float(r.get('high', 0) or 0),
                'low': float(r.get('low', 0) or 0),
                'close': float(r.get('close', 0) or 0),
                'volume': float(r.get('volume_raw', r.get('volume', 0)) or 0),
                'timeframe': r.get('timeframe', 'D'),
            })
        df = pd.DataFrame(records)
        df['datetime'] = pd.to_datetime(df['datetime'])
        result[ticker] = df
    return result


def split_timeframes(ticker_dfs: dict[str, pd.DataFrame]
                     ) -> tuple[dict[str, pd.DataFrame], dict[str, pd.DataFrame], dict[str, pd.DataFrame]]:
    """Split per-ticker DataFrames by timeframe."""
    daily, weekly, monthly = {}, {}, {}
    for ticker, df in ticker_dfs.items():
        for tf, store in [('D', daily), ('W', weekly), ('M', monthly)]:
            sub = df[df['timeframe'] == tf].copy()
            if not sub.empty:
                store[ticker] = sub.reset_index(drop=True)
    return daily, weekly, monthly
