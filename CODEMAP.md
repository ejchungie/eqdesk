# eqdesk code map

Read this first when changing the code; update it in the same commit when files are added, moved,
renamed or split.

## Layers

```mermaid
flowchart TD
  STR["consumer strategy contract"] --> PR
  DD["data_definitions<br/>Regions · Universe · trading costs"] --> STR
  DB["database<br/>MongoDb"] --> PR["providers<br/>database names"]
  PR --> BK["book<br/>Book"]
  STR --> BK
  DB --> BR["brokers<br/>Paper · BookLedger · PaperBook · PaperReader"]
  DD --> BR
  DB --> PL["pipeline<br/>PriceUpdater"]
  DD --> CK
```

The consuming application owns factor calculations, factor providers, and strategy interpretation. eqdesk's
desk infrastructure accepts a small strategy contract (`name`, `universe`) and does not depend on FactorFrame.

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
| `providers/price_provider.py`, `financial_provider.py` | `<REGION>_prices`, `_financials` |
| `providers/book_provider.py` | `<strategy>_<universe>` |
| `book/contracts.py` | `BookStrategy`: the minimal strategy protocol needed by a desk book |
| `book/collections.py` | `Collection`: canonical book collection names |
| `book/repository.py` | `BookReader` and `BookWriter`: read/write services behind the Book façade |
| `book/book.py` | `Book`: injectable façade and exception-safe provider session |
| `brokers/base_broker.py` | `BaseBroker` contract |
| `brokers/paper.py` | `Paper`: fills orders at given prices with region fees, writes to the ledger |
| `brokers/book_ledger.py` | `BookLedger`: cash, positions, trades, value history; load and save |
| `brokers/paper_book.py` | `PaperBook`: first_buy, rebalance, revalue, save; `paper_book_name` |
| `brokers/paper_reader.py` | `PaperReader`: read-only view of a paper book (for dashboards) |
| `pipeline/price_updater.py` | `PriceUpdater`: new prices and benchmark rows from a feed; `plain_days` |
| `checks/result.py` | `Status`, `CheckResult`, `CheckDocument`, and `CheckRenderer` |
| `checks/registry.py` | `CheckSpec`: immutable callable metadata used by check enums |
| `checks/allocation.py` | `AllocationCheck`: holdings-count, weight, and return-contribution invariants |
| `checks/price.py` | `PriceCheck`: price validity and coverage invariants |
| `checks/ledger.py` | `LedgerCheck`: cash, shares, and account-total reconciliation |
| `checks/execution.py` | `ExecutionCheck`: fills, fees, refused orders, and rebalance weights |
| `checks/days.py` | `days`: stored dates as plain calendar days |
| `checks/ledger.py` | `PaperData`, `LedgerCheck`: cash, shares, and account-total reconciliation |
| `checks/execution.py` | `ExecutionCheck`: fill prices, refused orders, fees, and rebalance weights |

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
| How research becomes targets | the consuming application |
| What a book saves or reads | `book/book.py` |
| Database names | `providers/` |
| Fees | `data_definitions/trading_costs.py` |
| Paper trading rules (minimum trade, start cash) | `brokers/paper_book.py` |
| A new universal check | a pure function returning `CheckResult`, registered through the matching category enum |
| Market-specific check rules | the consuming application |
| Price update flow | `pipeline/price_updater.py` |
