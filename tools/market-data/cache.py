# cache.py — Parquet-based local cache for market data
import os
import hashlib
import json
from datetime import datetime, timedelta
from pathlib import Path

import pandas as pd

CACHE_DIR = Path(__file__).resolve().parent / 'cache'
CACHE_EXPIRY_HOURS = 24


def _cache_path(symbol: str, exchange: str, interval: str) -> Path:
    """Get cache file path for a symbol/exchange/interval combo."""
    key = f"{exchange}_{symbol}_{interval}".lower()
    return CACHE_DIR / f"{key}.parquet"


def _meta_path(symbol: str, exchange: str, interval: str) -> Path:
    """Get metadata file path."""
    key = f"{exchange}_{symbol}_{interval}".lower()
    return CACHE_DIR / f"{key}.meta.json"


def read_cache(symbol: str, exchange: str, interval: str) -> pd.DataFrame | None:
    """Read cached data if fresh. Returns None if expired or missing."""
    path = _cache_path(symbol, exchange, interval)
    meta = _meta_path(symbol, exchange, interval)

    if not path.exists() or not meta.exists():
        return None

    try:
        # Check expiry
        with open(meta) as f:
            m = json.load(f)
        fetched = datetime.fromisoformat(m['fetched_at'])
        if datetime.now() - fetched > timedelta(hours=CACHE_EXPIRY_HOURS):
            return None  # Expired

        df = pd.read_parquet(path)
        return df
    except Exception:
        return None


def write_cache(symbol: str, exchange: str, interval: str,
                df: pd.DataFrame, provider: str):
    """Write data and metadata to cache."""
    CACHE_DIR.mkdir(parents=True, exist_ok=True)

    path = _cache_path(symbol, exchange, interval)
    df.to_parquet(path, index=False)

    # Compute hash
    content = df.to_json(orient='records', date_format='iso')
    sha = hashlib.sha256(content.encode()).hexdigest()

    meta = {
        'symbol': symbol,
        'exchange': exchange,
        'interval': interval,
        'provider': provider,
        'bars': len(df),
        'fetched_at': datetime.now().isoformat(),
        'sha256': sha,
        'date_range': {
            'start': str(df['datetime'].iloc[0]) if not df.empty else None,
            'end': str(df['datetime'].iloc[-1]) if not df.empty else None,
        },
    }
    with open(_meta_path(symbol, exchange, interval), 'w') as f:
        json.dump(meta, f, indent=2)

    return sha


def clear_cache(symbol: str | None = None, exchange: str | None = None,
                interval: str | None = None):
    """Clear cache for matching patterns. None = wildcard."""
    if not CACHE_DIR.exists():
        return
    for f in CACHE_DIR.iterdir():
        if f.suffix not in ('.parquet', '.json'):
            continue
        parts = f.stem.split('_', 2)
        if len(parts) < 3:
            continue
        f_exchange, f_symbol, f_interval = parts
        if symbol and f_symbol.lower() != symbol.lower():
            continue
        if exchange and f_exchange.lower() != exchange.lower():
            continue
        if interval and f_interval.lower() != interval.lower():
            continue
        f.unlink()
