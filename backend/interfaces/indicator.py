"""
IIndicator — Interface Segregation: indicators only compute, never fetch data.
"""
from abc import ABC, abstractmethod
import pandas as pd


class IIndicator(ABC):
    """Compute a single technical indicator from a DataFrame."""

    @property
    @abstractmethod
    def name(self) -> str:
        """Unique identifier for this indicator, e.g. 'EMA_9'."""
        ...

    @abstractmethod
    def compute(self, df: pd.DataFrame) -> pd.Series:
        """
        Receives a DataFrame with OHLCV columns.
        Returns a Series aligned to df's index.
        Must be pure — no side effects, no I/O.
        """
        ...
