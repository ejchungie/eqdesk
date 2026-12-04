# eqdesk code map

Read this first when changing the code; update it in the same commit when files are added, moved,
renamed or split.

## Layers

```mermaid
flowchart TD
  FF["factorframe<br/>factors · portfolio · backtest · metrics"] --> STR["strategy<br/>members per quarter, backtest"]
  DD["data_definitions<br/>Regions · Universe · trading costs"] --> STR
  DB["database<br/>MongoDb"] --> PR["providers<br/>database names"]
  STR --> PR
  PR --> BK["book<br/>Book"]
  STR --> BK
  DB --> BR["brokers<br/>Paper · BookLedger · PaperBook · PaperReader"]
  DD --> BR
  DB --> PL["pipeline<br/>PriceUpdater"]
  CK["checks<br/>book checks"] --> FF
  DD --> CK
```

Only `database/mongodb.py` talks to MongoDB; nothing in the package downloads data (feeds are passed in).

## Files (`src/eqdesk/`)

| File | What it holds |
|---|---|
| `__init__.py` | package docstring |
| `data_definitions/regions.py` | `Regions` enum: full name, code, short |
| `data_definitions/universe.py` | `Universe` (region, index_size, type, holdings, name), `UniverseType` |
| `data_definitions/trading_costs.py` | `COSTS`: buy and sell cost rates by region |
| `database/mongodb.py` | `MongoDb`: connect, find, insert, upsert, last_document, create_index, delete, drop, close |
| `providers/base_provider.py` | `BaseProvider`: one database by name |
| `providers/price_provider.py`, `factor_provider.py`, `financial_provider.py` | `<REGION>_prices`, `_factors`, `_financials` |
| `providers/book_provider.py` | `<strategy>_<universe>` |
| `strategy/afactorstrategy.py` | `AFactorStrategy`: strategy_specific, historical_performance, recommendations |
| `strategy/asinglefactorstrategy.py` | `ASingleFactorStrategy`: one factor, normalize_factors |
| `strategy/amultifactorstrategy.py` | `AMultiFactorStrategy`: several factors, model_calculations (corr, mean, regression) |
| `strategy/constituents.py` | `quarterly_members`, `members_only`, `held_prices`: point-in-time index members |
| `book/book.py` | `Book`: context manager over the providers; reads data, saves results; `check_year_gaps` before a load is saved |
| `brokers/base_broker.py` | `BaseBroker` contract |
| `brokers/paper.py` | `Paper`: fills orders at given prices with region fees, writes to the ledger |
| `brokers/book_ledger.py` | `BookLedger`: cash, positions, trades, value history; load and save |
| `brokers/paper_book.py` | `PaperBook`: first_buy, rebalance, revalue, save; `paper_book_name` |
| `brokers/paper_reader.py` | `PaperReader`: read-only view of a paper book (for dashboards) |
| `pipeline/price_updater.py` | `PriceUpdater`: new prices and benchmark rows from a feed; `plain_days` |
| `checks/result.py` | `Status`, `CheckResult` (judge, accept, to_document, line) |
| `checks/settings.py` | `CheckSettings`: per-market rules |
| `checks/days.py` | `days`: stored dates as plain calendar days |
| `checks/inputs.py` | point-in-time members, skipped stocks, benchmark coverage |
| `checks/performance.py` | holdings count, weights, contributions, recalculated metrics, concentration |
| `checks/prices.py` | bad prices, missing days, daily moves, stale prices |
| `checks/year_gaps.py` | `year_gaps`, `factor_rows`, `YearGapError`: a year with no prices or factor values inside a ticker's span |
| `checks/statements.py` | filed before use, statement jumps |
| `checks/trades.py` | `PaperData`; ledger cash and shares, totals, fill prices, refused orders, fees, rebalance weights, paper vs backtest |

## Tests (`tests/`)

| File | Covers |
|---|---|
| `test_paper.py` | Paper broker and ledger on an in-memory fake database |
| `test_paper_reader.py` | PaperReader views |
| `test_reweight.py` | a paper book rebalances only when its latest allocations change |
| `test_reload_indexes.py` | writers that replace a collection put its ticker index back |

Run: `pytest` from the repo root (about 3 s, no MongoDB needed).

## Where to change what

| Change | Where |
|---|---|
| How quarterly members are picked | `strategy/constituents.py`, `AFactorStrategy.strategy_specific` |
| What a book saves or reads | `book/book.py` |
| Database names | `providers/` |
| Fees | `data_definitions/trading_costs.py` |
| Paper trading rules (minimum trade, start cash) | `brokers/paper_book.py` |
| A new check | a function in the matching `checks/` file returning `CheckResult` |
| Market-specific check rules | `checks/settings.py` (`CheckSettings` fields) |
| Price update flow | `pipeline/price_updater.py` |
