"""
IDataSource — Single Responsibility: fetch OHLCV data.
Concrete implementations can be yfinance, alpaca, CSV, etc.
"""
from abc import ABC, abstractmethod
import pandas as pd


class IDataSource(ABC):
    """Fetch OHLCV market data for a given symbol and interval."""

    @abstractmethod
    def fetch(self, symbol: str, interval: str, period: str) -> pd.DataFrame:
        """
        Returns a DataFrame with columns: Open, High, Low, Close, Volume.
        Index is datetime. Raises ValueError if no data available.
        """
        ...

    @abstractmethod
    def get_live_price(self, symbol: str) -> float:
        """Returns current market price. Returns 0.0 if unavailable."""
        ...

    @abstractmethod
    def get_prev_close(self, symbol: str) -> float:
        """Returns previous close price. Returns 0.0 if unavailable."""
        ...
