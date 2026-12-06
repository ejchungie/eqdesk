# eqdesk

Run portfolio books and paper-trading infrastructure. eqdesk is a generic desk layer; a consuming application
such as a research application interprets research and passes it a strategy or target allocations.
- **Books** read and write portfolio data in MongoDB.
- A **paper broker** trades a book with fees and keeps a full ledger.
- A **Book** reads and writes a strategy's data in MongoDB.
- **Price updates** add new prices from your own data feed.
- **Book checks** test whether a book's numbers can be trusted.

Status: early (0.x); the API can change between minor versions. MIT licence. Python 3.13+.

## Install

```bash
pip install eqdesk
```

The strategy and backtest parts run on plain DataFrames. Book, the providers, PaperBook and PriceUpdater
need a MongoDB server (default `localhost:27017`).

## Quickstart

```python
from eqdesk.data_definitions.regions import Regions
from eqdesk.data_definitions.universe import Universe
from eqdesk.book.book import Book

universe = Universe(Regions.UNITED_STATES, index_size=10, holdings=5)

class Strategy:
    name = "example"
    universe = universe

with Book(Strategy()) as book:
    allocations = book.latest_allocations()
```

Factor calculations, factor providers, and backtests belong in the consuming application.

## How it fits together

```mermaid
flowchart LR
  FEED["your data feed"] --> PU["PriceUpdater<br/>new prices into MongoDB"]
  PU --> DB[("&lt;REGION&gt;_prices · _factors · _financials")]
  DB --> BK["Book(strategy)<br/>reads data, writes &lt;strategy&gt;_&lt;universe&gt;"]
  ST["Strategy<br/>(factor + portfolio + Universe)"] --> BK
  BK --> HP["historical_performance<br/>allocations, portfolio"]
  HP --> PB["PaperBook + Paper broker<br/>trades, ledger, value history"]
  HP --> CK["checks<br/>pass / warn / fail"]
  PB --> CK
```

| Concept | Where | What it is |
|---|---|---|
| Region | `data_definitions/regions.py` | a market; prefixes its databases (`UNITED_STATES_prices`) |
| Universe | `data_definitions/universe.py` | region + index size + how many to hold; its `name` (`<short>_<TYPE>_<size>`) names the book |
| Strategy | consuming application | translates research into targets and provides a Universe |
| Book | `book/book.py` | injectable façade over `BookReader` and `BookWriter`: `with Book(strategy) as book:` |
| Providers | `providers/` | pick database names: `<REGION>_prices`, `<REGION>_financials`, `<strategy>_<universe>` |
| Paper trading | `brokers/` | `Paper` broker, `BookLedger`, `PaperBook` (database `<strategy>_<universe>_paper`), `PaperReader` |
| Price updates | `pipeline/price_updater.py` | `PriceUpdater(database, feed).update(tickers, today)` |
| Checks | `checks/` | universal invariants grouped by category enums; each check returns a `CheckResult` |
| Trading costs | `data_definitions/trading_costs.py` | buy and sell cost rates by region (estimates) |

### Data layout in MongoDB

| Database | Collections the package reads or writes |
|---|---|
| `<REGION>_prices` | `prices` (date, ticker, price, volume), `index` (year, quarter, ticker, volume_rank), `market` (benchmark), `tickers` (ticker, name), `errors` |
| `<REGION>_factors` | one collection per factor `name` (date, ticker, factor) |
| `<REGION>_financials` | `financials` (ticker, date, year, quarter, filed, statement fields) |
| `<strategy>_<universe>` | results you save: `normalized_data`, `allocations`, `portfolios`, `errors`, check runs |
| `<strategy>_<universe>_paper` | the paper ledger: account, positions, trades, value history |

## Extending it

- **A consuming application:** translate research into target allocations or orders, then pass them to the desk.
- **Universal checks:** invoke `AllocationCheck`, `PriceCheck`, `LedgerCheck`, or `ExecutionCheck` at the
  procedure boundary that owns the data being validated.
- **Book services:** use `BookReader` for read-only access and `BookWriter` for persistence; `Book` remains the
  compatibility façade and connection-lifecycle boundary.
- **A data feed for PriceUpdater:** an object with `latest_day(today)`, `stocks(tickers, start, end)`,
  `benchmark(start, end)` (DataFrames with date and, for stocks, ticker), `errors` (dict) and `source` (str).
- **A real broker:** subclass `BaseBroker`; record fills in a `BookLedger` so the trade checks still apply.
- **Research-specific market rules:** belong in the consuming application, not in eqdesk.
- **A new region:** add a `Regions` member and its `trading_costs` entry.

## Known limits

- Only `UniverseType.VOLUME` has an index ranking today (`index.volume_rank`); SIZE and PRICE are placeholders.
- The Japan trading-cost rate is a placeholder, not researched.
- Dates: some stored data keeps ISO text dates, some keeps datetimes; the helpers compare plain days.

## More

- [CODEMAP.md](CODEMAP.md): every file and where to change what.
- [CHANGELOG.md](CHANGELOG.md): releases.

## Docs
- [Architecture](docs/ARCHITECTURE.md): what it does, layers, data flow, how to run and test, setup, where to start
- [Class diagrams](docs/CLASSES.md): made by `class_diagrams.py` from the code
