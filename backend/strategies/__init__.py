"""
StrategyRegistry — Single Responsibility: know which strategies exist.
Open for extension: register new strategies without touching any other file.
Closed for modification: existing strategy classes are never touched.

Usage:
    from backend.strategies import registry
    strategy = registry.get("pro_mtf")
    all_strats = registry.all()
"""
from typing import Dict, List, Optional

from backend.interfaces import IStrategy
from .implementations import (
    ProMTFStrategy,
    VWAPEMAStrategy,
    RSIReversalStrategy,
    BollingerBreakoutStrategy,
    MACDCrossoverStrategy,
    SupertrendScalperStrategy,
)


class StrategyRegistry:
    """Holds all registered strategies indexed by key."""

    def __init__(self):
        self._strategies: Dict[str, IStrategy] = {}

    def register(self, strategy: IStrategy) -> "StrategyRegistry":
        """Fluent registration — returns self for chaining."""
        self._strategies[strategy.key] = strategy
        return self

    def get(self, key: str) -> Optional[IStrategy]:
        return self._strategies.get(key)

    def all(self) -> List[IStrategy]:
        return list(self._strategies.values())

    def keys(self) -> List[str]:
        return list(self._strategies.keys())

    def to_list(self) -> List[dict]:
        return [s.to_dict() for s in self._strategies.values()]


# ── Singleton registry — populated at import time ────────────────────────────
registry = (
    StrategyRegistry()
    .register(ProMTFStrategy())
    .register(VWAPEMAStrategy())
    .register(RSIReversalStrategy())
    .register(BollingerBreakoutStrategy())
    .register(MACDCrossoverStrategy())
    .register(SupertrendScalperStrategy())
)
