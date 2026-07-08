# providers/tradingview.py — tvdatafeed-enhanced data provider
import os
import pandas as pd
from datetime import datetime

from .base import DataProvider


# Interval mapping: our short codes → tvdatafeed Interval enum
INTERVAL_MAP = {
    '1': 'in_1_minute',
    '5': 'in_5_minute',
    '15': 'in_15_minute',
    '30': 'in_30_minute',
    '60': 'in_1_hour',
    'D': 'in_daily',
    'W': 'in_weekly',
    'M': 'in_monthly',
}


class TVDatafeedProvider(DataProvider):
    """Provider using tvdatafeed-enhanced library."""

    def __init__(self, username: str | None = None, password: str | None = None):
        self._username = username or os.getenv('TV_USERNAME')
        self._password = password or os.getenv('TV_PASSWORD')
        self._tv = None

    def _lazy_init(self):
        if self._tv is not None:
            return
        try:
            from tvDatafeed import TvDatafeed, Interval
        except ImportError:
            raise ImportError(
                "tvdatafeed-enhanced not installed. Run:\n"
                "  pip install tvdatafeed-enhanced\n"
                "Or for the original fork:\n"
                "  pip install --upgrade --no-cache-dir git+https://github.com/rongardF/tvdatafeed.git"
            )
        self._Interval = Interval
        if self._username and self._password:
            self._tv = TvDatafeed(self._username, self._password)
        else:
            import warnings
            warnings.warn("No TV credentials. Data may be limited or timeout.")
            self._tv = TvDatafeed()

    def _resolve_interval(self, code: str):
        """Convert short interval code to tvdatafeed Interval enum."""
        attr = INTERVAL_MAP.get(code)
        if not attr:
            raise ValueError(f"Unsupported interval: {code}. Use D, W, M, or 1, 5, 15, 30, 60")
        return getattr(self._Interval, attr)

    def get_hist(self, symbol: str, exchange: str = 'IDX',
                 interval: str = 'D', n_bars: int = 500) -> pd.DataFrame:
        self._lazy_init()
        tv_interval = self._resolve_interval(interval)

        df = self._tv.get_hist(
            symbol=symbol,
            exchange=exchange,
            interval=tv_interval,
            n_bars=n_bars,
        )

        if df is None or df.empty:
            raise RuntimeError(
                f"No data returned for {symbol} on {exchange} ({interval}). "
                "Check symbol format or try with login credentials."
            )

        # tvdatafeed returns 'datetime' as index, columns: open, high, low, close, volume
        df = df.reset_index()
        # Ensure datetime is timezone-naive for consistent serialization
        if 'datetime' in df.columns:
            if hasattr(df['datetime'], 'dt'):
                df['datetime'] = df['datetime'].dt.tz_localize(None)
        return df

    def search_symbol(self, query: str, exchange: str = 'IDX') -> list[dict]:
        self._lazy_init()
        results = self._tv.search_symbol(query, exchange)
        if results is None:
            return []
        return results

    @property
    def name(self) -> str:
        return 'tvdatafeed'


# YFinance fallback provider
class YFinanceProvider(DataProvider):
    """Provider using yfinance. Useful as fallback when TV is unavailable."""

    def get_hist(self, symbol: str, exchange: str = 'IDX',
                 interval: str = 'D', n_bars: int = 500) -> pd.DataFrame:
        try:
            import yfinance as yf
        except ImportError:
            raise ImportError("yfinance not installed. Run: pip install yfinance")

        # yfinance uses .JK suffix for IDX
        yf_symbol = f"{symbol}.JK"

        # Map interval
        yf_interval = '1d'
        if interval == 'W':
            yf_interval = '1wk'
        elif interval == 'M':
            yf_interval = '1mo'

        # yfinance uses period, not n_bars
        period = '1y'
        if n_bars >= 500:
            period = '2y'
        if n_bars > 1000:
            period = '5y'
        if n_bars > 2500:
            period = 'max'

        ticker = yf.Ticker(yf_symbol)
        df = ticker.history(period=period, interval=yf_interval)

        if df.empty:
            raise RuntimeError(f"No data for {yf_symbol} via yfinance")

        df = df.reset_index()
        df = df.rename(columns={
            'Date': 'datetime',
            'Open': 'open',
            'High': 'high',
            'Low': 'low',
            'Close': 'close',
            'Volume': 'volume',
        })
        # Keep only OHLCV columns
        cols = ['datetime', 'open', 'high', 'low', 'close', 'volume']
        df = df[[c for c in cols if c in df.columns]]

        if 'datetime' in df.columns and hasattr(df['datetime'], 'dt'):
            df['datetime'] = df['datetime'].dt.tz_localize(None)

        return df.tail(n_bars).reset_index(drop=True)

    def search_symbol(self, query: str, exchange: str = '') -> list[dict]:
        return []

    @property
    def name(self) -> str:
        return 'yfinance'
