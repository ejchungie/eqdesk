# eqdesk

Run factor strategies as books. eqdesk sits on top of [factorframe](https://github.com/ejchungie/factorframe):
factorframe computes factors, weights and backtests; eqdesk adds the desk around them.
- **Strategies** pick each quarter's stocks from a ranked index, using only what was known then.
- A **paper broker** trades a book with fees and keeps a full ledger.
- A **Book** reads and writes a strategy's data in MongoDB.
- **Price updates** add new prices from your own data feed.
- **Book checks** test whether a book's numbers can be trusted.

Status: early (0.x); the API can change between minor versions. MIT licence. Python 3.13+.

## Install

```bash
pip install eqdesk          # installs factorframe too
```

The strategy and backtest parts run on plain DataFrames. Book, the providers, PaperBook and PriceUpdater
need a MongoDB server (default `localhost:27017`).

## Quickstart (no database needed)

```python
from pandas import DataFrame

from factorframe.data_definitions.financials import generate_financial_dummy_data
from factorframe.factor.single_factor import SingleFactor
from factorframe.metric.metric import Metrics
from factorframe.portfolio.allocation_type import AllocationType
from factorframe.portfolio.factor_portfolio import FactorPortfolio
from factorframe.portfolio.weighting import WeightingType
from factorframe.utils.timeframe import TimeFrame

from eqdesk.data_definitions.regions import Regions
from eqdesk.data_definitions.universe import Universe
from eqdesk.strategy.asinglefactorstrategy import ASingleFactorStrategy


class EquityToAssets(SingleFactor):
    name = "equity_to_assets"
    timeframe = TimeFrame.QUARTER
    factor_delay = 1
    factor_memory = 1

    def factor_calculations(self, data: DataFrame) -> DataFrame:
        data["factor"] = data["total_equity"] / data["total_assets"]
        return data.dropna(subset=["date"])[["date", "ticker", "factor"]]


class EquityToAssetsStrategy(ASingleFactorStrategy):
    factor = EquityToAssets()


# 20 stocks; each quarter the 10 most traded form the index and the strategy holds 5 of them
universe = Universe(Regions.UNITED_STATES, index_size=10, holdings=5)
portfolio = FactorPortfolio(TimeFrame.QUARTER, WeightingType.FACTOR, AllocationType.INDEXING)
strategy = EquityToAssetsStrategy("example", portfolio, universe, TimeFrame.QUARTER)

financials = generate_financial_dummy_data(num_tickers=20, num_years=5)
factors = strategy.factor.calculate(financials)
prices = financials[["date", "ticker", "price"]].assign(volume=1000)
index = financials.assign(year=financials["date"].dt.year, quarter=financials["date"].dt.quarter)
index["volume_rank"] = index.groupby(["year", "quarter"])["volume"].rank(ascending=False, method="first")
index = index[["year", "quarter", "ticker", "volume_rank"]]

result = strategy.historical_performance(factors, prices, index)
print(strategy.universe.name, Metrics(periods_per_year=4).calculate(result.dropna(subset=["weight"])))
# <universe name> {'total_return': ..., 'annualized_volatility': ..., 'sharpe_ratio': ..., 'max_drawdown': ...}
```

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
| Strategy | `strategy/` | a factor (or several) + a factorframe portfolio + a Universe |
| Book | `book/book.py` | a strategy plus its databases: `with Book(strategy) as book:` |
| Providers | `providers/` | pick database names: `<REGION>_prices`, `<REGION>_factors`, `<REGION>_financials`, `<strategy>_<universe>` |
| Paper trading | `brokers/` | `Paper` broker, `BookLedger`, `PaperBook` (database `<strategy>_<universe>_paper`), `PaperReader` |
| Price updates | `pipeline/price_updater.py` | `PriceUpdater(database, feed).update(tickers, today)` |
| Checks | `checks/` | functions returning `CheckResult` (pass / warn / fail, message, rows); `year_gaps` finds tickers that skip a year, and `book.check_year_gaps(factors)` raises `YearGapError` before a load is saved |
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

- **A strategy:** subclass `ASingleFactorStrategy` (set `factor`) or `AMultiFactorStrategy` (list `factors`).
  Override `strategy_specific` to change how members and prices are picked.
- **A data feed for PriceUpdater:** an object with `latest_day(today)`, `stocks(tickers, start, end)`,
  `benchmark(start, end)` (DataFrames with date and, for stocks, ticker), `errors` (dict) and `source` (str).
- **A real broker:** subclass `BaseBroker`; record fills in a `BookLedger` so the trade checks still apply.
- **Market rules for the checks:** fill a `CheckSettings` per region (daily move limit, stale days, ...).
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
