"""
INewsSource — Interface Segregation: news fetching is separate from sentiment scoring.
NewsArticle is an immutable dataclass.
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import List


@dataclass(frozen=True)
class NewsArticle:
    title:     str
    source:    str
    url:       str
    age:       str        # human-readable, e.g. '3h ago'
    timestamp: float      # unix timestamp
    category:  str        # 'Earnings', 'Policy', etc.
    icon:      str        # emoji
    sentiment: str        # 'positive' | 'negative' | 'neutral'
    score:     int        # 0–100 sentiment score
    symbol:    str        # which watchlist symbol triggered this


class INewsSource(ABC):
    """Single Responsibility: fetch raw news articles for symbols."""

    @abstractmethod
    def fetch(self, symbols: List[str], max_per_symbol: int = 5) -> List[NewsArticle]:
        """
        Fetch news articles for the given symbols.
        Returns deduplicated, newest-first list.
        Raises no exceptions — returns empty list on failure.
        """
        ...
