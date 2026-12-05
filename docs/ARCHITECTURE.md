# eqdesk architecture

The short tour for someone taking over the code. More detail is in:
- [README.md](../README.md): install, quickstart, how it fits together and the MongoDB layout.
- [CODEMAP.md](../CODEMAP.md): every file and where to change what.

## What it does
eqdesk runs factor strategies as **books**. It sits on top of [factorframe](https://github.com/ejchungie/factorframe):
factorframe computes factors, weights and backtests, and eqdesk adds the desk around them:
- **Strategies** pick each quarter's stocks from a ranked index, using only what was known at the time.
- A **paper broker** trades a book with fees and keeps a full ledger.
- A **Book** reads and writes a strategy's data in MongoDB.
- **Price updates** add new prices from a data feed you pass in.
- **Book checks** test whether a book's numbers can be trusted.

## Layers

```mermaid
flowchart LR
    subgraph Upstream
        ff[factorframe<br/>factors, portfolio, backtest, metrics]
    end
    subgraph Strategy
        dd[data_definitions<br/>Regions, Universe, trading costs] --> str[strategy<br/>members per quarter]
    end
    subgraph Storage
        db[database<br/>MongoDb] --> pr[providers<br/>database names] --> bk[book<br/>Book]
    end
    subgraph Trading
        br[brokers<br/>Paper, BookLedger, PaperBook] --> pl[pipeline<br/>PriceUpdater]
    end
    subgraph Checks
        ck[checks<br/>CheckResult per test]
    end
    ff --> str --> bk
    db --> br
    ff --> ck
```

| Package | Owns | Rule |
|---|---|---|
| `strategy/` | `AFactorStrategy` and its single- and multi-factor subclasses; `constituents.py` picks each quarter's members | Uses only data known at the time |
| `book/` | `Book`: what a strategy saves and reads | |
| `providers/` | Database names per region and kind (prices, statements, factors, books) | |
| `brokers/` | `Paper` (the broker interface), `PaperBook` (trades with fees), `BookLedger`, `PaperReader` | Trading rules (minimum trade, start cash) live in `paper_book.py` |
| `pipeline/` | `PriceUpdater`: adds new prices from a feed function you pass in | No downloads in the package |
| `checks/` | One function per check, returning `CheckResult`; market rules in `CheckSettings` | |
| `data_definitions/` | `Regions`, `Universe`, trading costs | |
| `database/mongodb.py` | `MongoDb` | The only code that talks to MongoDB |

## Run and test
```
poetry install
pytest                    # about 3 seconds; fakes stand in for MongoDB
pre-commit run --all-files
```
The strategy and backtest parts run on plain DataFrames. Book, the providers, `PaperBook` and `PriceUpdater` need a
MongoDB server (default `localhost:27017`). There are no environment variables or keys.

## Releases
- Branches: `main` (releases), `ai_dev` (agents) and `dev` (maintainer). `ai_dev` merges into `main` with `--no-ff`, on the maintainer's OK.
- SemVer tags `vX.Y.Z` with a CHANGELOG entry. A tag on `main` publishes to PyPI (`.github/workflows/publish.yml`), and CI runs the tests (`ci.yml`).
- A change that needs factorframe lands there first and is released, then this repo raises its requirement.

## Where to start
1. The README quickstart: a backtest with no database.
2. `src/eqdesk/strategy/afactorstrategy.py`: the strategy base class.
3. `src/eqdesk/book/book.py` and `src/eqdesk/brokers/paper_book.py`: a book and its paper trading.
4. Class diagrams: [CLASSES.md](CLASSES.md).
