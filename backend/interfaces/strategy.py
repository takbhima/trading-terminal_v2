"""
IStrategy — Open/Closed Principle: new strategies extend without modifying existing code.
Signal is an immutable dataclass — strategies return these, never raw dicts.
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import List, Optional
import pandas as pd


@dataclass(frozen=True)
class Signal:
    """
    Immutable trading signal produced by a strategy.
    frozen=True ensures strategies can't mutate signals after creation.
    """
    time:       int        # unix timestamp (UTC)
    type:       str        # 'BUY' | 'SELL'
    price:      float
    sl:         float      # stop loss
    tp:         float      # take profit (1× ATR R:R = 2)
    rsi:        float
    atr:        float
    confidence: float      # 0–100
    strategy:   str        # strategy key identifier

    # Optional enrichment (added later by TargetTimeEstimator)
    target_time:     Optional[str]   = field(default=None)
    target_datetime: Optional[str]   = field(default=None)
    target_bars:     Optional[float] = field(default=None)


class IStrategy(ABC):
    """
    Open for extension (new strategies), closed for modification.
    Each strategy is a self-contained class, not a function.
    """

    @property
    @abstractmethod
    def key(self) -> str:
        """Unique snake_case identifier used as API key and registry key."""
        ...

    @property
    @abstractmethod
    def name(self) -> str:
        """Human-readable strategy name."""
        ...

    @property
    @abstractmethod
    def description(self) -> str:
        ...

    @property
    @abstractmethod
    def signals_per_day(self) -> str:
        """Approximate range string, e.g. '1–3'."""
        ...

    @property
    @abstractmethod
    def best_for(self) -> str:
        """Timeframes this strategy suits, e.g. '5m, 15m'."""
        ...

    @property
    @abstractmethod
    def style(self) -> str:
        """Trading style: 'Swing' | 'Intraday' | 'Scalping' | etc."""
        ...

    @property
    @abstractmethod
    def color(self) -> str:
        """Hex color for UI rendering, e.g. '#3b82f6'."""
        ...

    @abstractmethod
    def generate(self, df: pd.DataFrame, ts_fn) -> List[Signal]:
        """
        Compute signals from OHLCV data.
        ts_fn(index) → int (unix ts) or str (YYYY-MM-DD) depending on interval.
        Must be pure — no I/O, no state mutation.
        """
        ...

    def to_dict(self) -> dict:
        """Serialize strategy metadata for API responses."""
        return {
            "key":         self.key,
            "name":        self.name,
            "description": self.description,
            "signals_day": self.signals_per_day,
            "best_for":    self.best_for,
            "style":       self.style,
            "color":       self.color,
        }
