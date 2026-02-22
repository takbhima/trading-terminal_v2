# 🚀 Pro Trading Terminal — v2 SOLID Edition

A complete architectural rewrite of v1 applying all five SOLID principles.
**Identical features. Radically better structure.**

---

## What Changed (v1 → v2)

| v1 (Original) | v2 (SOLID) |
|---|---|
| `indicators.py` — monolithic functions module | One class per indicator, all implement `IIndicator` |
| `strategies.py` — one dict + 6 functions | 6 independent classes, each implements `IStrategy` |
| `STRATEGIES` dict — hardcoded registry | `StrategyRegistry` class — open for extension |
| `main.py` imports `get_data` directly | `main.py` depends on `IDataSource` abstraction |
| `TradeManager` owns both logic + storage | `TradeService` (logic) + `ITradeStore` (storage) |
| `watchlist_store.py` — free functions | `JsonWatchlistStore` implementing `IWatchlistStore` |
| `news_fetcher.py` — one giant module | `MultiSourceNewsService` implementing `INewsSource` |
| `predictor.py` — free functions | `TechnicalNewsPredictor` implementing `IPredictor` |
| Signal as `dict` | `Signal` as frozen `dataclass` |
| Bar state tracked in `main.py` | `BarStateTracker` class |
| `main.py` knows concrete classes everywhere | `main.py` is the only composition root |

---

## File Structure

```
├── main.py                          ← Composition root ONLY. Wires dependencies.
├── requirements.txt
├── watchlist.json
│
├── backend/
│   ├── interfaces/                  ← All abstractions (no concrete code)
│   │   ├── __init__.py
│   │   ├── data_source.py           ← IDataSource
│   │   ├── indicator.py             ← IIndicator
│   │   ├── strategy.py              ← IStrategy + Signal dataclass
│   │   ├── news_source.py           ← INewsSource + NewsArticle dataclass
│   │   ├── trade_store.py           ← ITradeStore + Trade/TradeExit dataclasses
│   │   ├── watchlist_store.py       ← IWatchlistStore + WatchlistItem dataclass
│   │   ├── predictor.py             ← IPredictor + Prediction dataclass
│   │   └── notifier.py              ← INotifier
│   │
│   ├── indicators/                  ← Concrete indicator classes
│   │   └── __init__.py              ← EMA, RSI, ATR, Supertrend, VWAP, BollingerBands, MACD
│   │
│   ├── strategies/                  ← Strategy classes + registry
│   │   ├── __init__.py              ← StrategyRegistry singleton
│   │   ├── base.py                  ← BaseStrategy (shared signal builder)
│   │   └── implementations.py      ← 6 strategy classes
│   │
│   ├── services/                    ← Business logic services
│   │   ├── __init__.py
│   │   ├── data_source.py           ← YFinanceDataSource (implements IDataSource)
│   │   ├── trade_service.py         ← TradeService (depends on ITradeStore)
│   │   ├── news_service.py          ← MultiSourceNewsService (implements INewsSource)
│   │   ├── predictor.py             ← TechnicalNewsPredictor (implements IPredictor)
│   │   ├── chart_service.py         ← ChartService (pure computation)
│   │   ├── target_time.py           ← TargetTimeEstimator (pure computation)
│   │   └── market_hours.py          ← MarketHoursService (pure computation)
│   │
│   ├── repositories/               ← Data persistence implementations
│   │   ├── __init__.py
│   │   ├── trade_store.py           ← InMemoryTradeStore (implements ITradeStore)
│   │   └── watchlist_store.py       ← JsonWatchlistStore (implements IWatchlistStore)
│   │
│   └── utils/
│       ├── __init__.py
│       └── bar_tracker.py           ← BarStateTracker (live OHLC bar state)
│
└── frontend/
    └── index.html                   ← Unchanged from v1
```

---

## SOLID Principles — Applied

### S — Single Responsibility Principle
> *A class should have only one reason to change.*

Every class in v2 has exactly one job:

| Class | Sole Responsibility |
|---|---|
| `EMA`, `RSI`, `ATR`, `Supertrend`, `VWAP`, `BollingerBands`, `MACD` | Compute one indicator |
| `ProMTFStrategy`, `VWAPEMAStrategy`, … | Generate signals for one strategy |
| `StrategyRegistry` | Know which strategies exist |
| `TradeService` | Decide when to open/close trades |
| `InMemoryTradeStore` | Persist trade objects in memory |
| `ChartService` | Convert DataFrames to chart-ready dicts |
| `TargetTimeEstimator` | Estimate when a target will be hit |
| `MarketHoursService` | Know which markets are open |
| `BarStateTracker` | Track the running OHLC bar |
| `MultiSourceNewsService` | Fetch news with fallback chain |
| `TechnicalNewsPredictor` | Generate directional predictions |

In v1, `main.py` contained bar state tracking, signal scanning, trade management, and timestamp formatting — all mixed together.
In v2, `main.py` is purely a **composition root**: it wires dependencies and defines routes.

---

### O — Open/Closed Principle
> *Open for extension, closed for modification.*

**Adding a 7th strategy in v2:**
```python
# backend/strategies/implementations.py — add one new class:
class MyNewStrategy(BaseStrategy):
    @property
    def key(self) -> str: return "my_strategy"
    # ... implement 6 properties ...
    def generate(self, df, ts_fn): ...

# backend/strategies/__init__.py — register it:
registry.register(MyNewStrategy())
```
**Zero other files change.** The API, WebSocket, chart system, and trade service all work automatically.

**Adding a new data source (e.g., Alpaca):**
```python
class AlpacaDataSource(IDataSource):
    def fetch(self, symbol, interval, period): ...
    def get_live_price(self, symbol): ...
    def get_prev_close(self, symbol): ...
```
Then in `main.py`, swap one line:
```python
_data = AlpacaDataSource(api_key="...")   # was YFinanceDataSource()
```

**Adding a database-backed trade store:**
```python
class SQLiteTradeStore(ITradeStore): ...
# In main.py:
_trade_store = SQLiteTradeStore("trades.db")  # was InMemoryTradeStore()
```

---

### L — Liskov Substitution Principle
> *Subclasses must be substitutable for their base types.*

Every concrete class can replace its interface without breaking callers:

- `TradeService` receives `ITradeStore` — works with `InMemoryTradeStore`, `SQLiteTradeStore`, or a mock.
- `ChartService.build_chart_data()` accepts `IStrategy` — any strategy, without special cases.
- `api_predict()` calls `IPredictor.predict()` — swap `TechnicalNewsPredictor` for an `MLPredictor` with no API changes.
- `Signal` is a frozen dataclass — all strategies return the same type, eliminating dict-key errors.

In v1, strategies returned raw `dict`s with different key sets, causing subtle bugs when keys were missing.

---

### I — Interface Segregation Principle
> *Clients should not depend on methods they don't use.*

Interfaces are narrow and purpose-specific:

```
IDataSource     → fetch(), get_live_price(), get_prev_close()
IIndicator      → name, compute()
IStrategy       → key/name/description/… properties, generate()
INewsSource     → fetch()
ITradeStore     → save_active/get_active/remove/save_closed/get_history
IWatchlistStore → load/add/remove
IPredictor      → predict()
INotifier       → notify_signal(), notify_trade_exit()
```

`ChartService` only needs `IStrategy.generate()` and properties — it never touches trade logic.
`TradeService` only needs `ITradeStore` — it never knows about yfinance or the filesystem.
`TargetTimeEstimator` takes a DataFrame and floats — no interface needed at all (pure function).

In v1, everything was imported everywhere via circular imports and monolithic modules.

---

### D — Dependency Inversion Principle
> *High-level modules should depend on abstractions, not concretions.*

```
main.py (high-level)
  │
  ├── depends on IDataSource  ←  YFinanceDataSource implements it
  ├── depends on ITradeStore  ←  InMemoryTradeStore implements it
  ├── depends on IWatchlistStore ← JsonWatchlistStore implements it
  ├── depends on INewsSource  ←  MultiSourceNewsService implements it
  └── depends on IPredictor   ←  TechnicalNewsPredictor implements it

TradeService (high-level business logic)
  └── depends on ITradeStore  ←  never imports InMemoryTradeStore
```

`main.py` is the **only** file that imports concrete classes. Every other file imports only interfaces or siblings at the same layer.

---

## Other Design Improvements

### Immutable Signal dataclass
```python
@dataclass(frozen=True)
class Signal:
    time: int; type: str; price: float; sl: float; tp: float
    rsi: float; atr: float; confidence: float; strategy: str
```
- Frozen: strategies can't accidentally mutate signals after creation.
- Type-safe: no more missing dict keys at runtime.
- Self-documenting: every field is named and typed.

### StrategyRegistry — fluent builder
```python
registry = (
    StrategyRegistry()
    .register(ProMTFStrategy())
    .register(VWAPEMAStrategy())
    ...
)
```
One place to see all strategies. Auto-serializes to API via `to_list()`.

### BarStateTracker — extracted concern
In v1, bar state was a raw dict in `main.py`'s global scope.
In v2, it's a class with `update()` and `reset()`, trivially testable.

### Pure computation services
`TargetTimeEstimator`, `MarketHoursService`, `ChartService` have **no I/O**.
They take inputs, return outputs. Easy to unit test with `pytest` without mocks.

---

## Setup

```bash
pip install -r requirements.txt
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
# Open: http://localhost:8000
```

---

## Extending the System

### Add a 7th strategy
1. Create a class in `backend/strategies/implementations.py` extending `BaseStrategy`
2. Call `registry.register(MyStrategy())` in `backend/strategies/__init__.py`

### Swap data source
1. Implement `IDataSource` in a new file
2. Change one line in `main.py`

### Add persistent trade storage
1. Implement `ITradeStore` with SQLite/Redis
2. Change one line in `main.py`

### Add push notifications
1. Implement `INotifier` (e.g., `TelegramNotifier`)
2. Inject into `main.py` and call at signal/exit events

### Add ML-based prediction
1. Implement `IPredictor` as `MLPredictor`
2. Change one line in `main.py`

---

## Version History

| Version | Notes |
|---|---|
| 1.0 | Original — all features, monolithic structure |
| 2.0 | Full SOLID rewrite — identical features, clean architecture |

---

*For educational purposes only. Not financial advice.*
