# providers/base.py — Abstract provider interface
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime
import pandas as pd


@dataclass
class Bar:
    datetime: datetime
    open: float
    high: float
    low: float
    close: float
    volume: int


class DataProvider(ABC):
    """Interface for all market data providers."""

    @abstractmethod
    def get_hist(self, symbol: str, exchange: str, interval: str,
                 n_bars: int) -> pd.DataFrame:
        """Fetch historical OHLCV data.
        
        Args:
            symbol: Ticker symbol (e.g., 'BBCA')
            exchange: Exchange identifier (e.g., 'IDX')
            interval: Timeframe ('D', 'W', 'M')
            n_bars: Number of bars to fetch (max 5000)
        
        Returns:
            DataFrame with columns: datetime, open, high, low, close, volume
        """
        ...

    @abstractmethod
    def search_symbol(self, query: str, exchange: str) -> list[dict]:
        """Search for a symbol on the exchange."""
        ...

    @property
    @abstractmethod
    def name(self) -> str:
        """Provider identifier (e.g., 'tvdatafeed', 'yfinance')."""
        ...
