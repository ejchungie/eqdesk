# eqdesk architecture

The short tour for someone taking over the code. More detail is in:
- [README.md](../README.md): install, quickstart, how it fits together and the MongoDB layout.
- [CODEMAP.md](../CODEMAP.md): every file and where to change what.

## What it does
eqdesk provides generic **desk infrastructure**. A consuming application interprets research and
passes the desk a strategy or target allocations:
- A **paper broker** trades a book with fees and keeps a full ledger.
- A **Book** reads and writes a strategy's data in MongoDB.
- **Price updates** add new prices from a data feed you pass in.
- **Book checks** test whether a book's numbers can be trusted.

## Layers

```mermaid
flowchart LR
    subgraph Upstream
        app[consumer application<br/>research, factors, targets]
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
    app --> str --> bk
    db --> br
    ff --> ck
```

| Package | Owns | Rule |
|---|---|---|
| consuming application | factor calculations, research, and target construction | Uses only data known at the time |
| `book/` | `Book` façade, `BookReader`, and `BookWriter` | Read/write responsibilities stay separate |
| `providers/` | Database names per region and kind (prices, statements, factors, books) | |
| `brokers/` | `Paper` (the broker interface), `PaperBook` (trades with fees), `BookLedger`, `PaperReader` | Trading rules (minimum trade, start cash) live in `paper_book.py` |
| `pipeline/` | `PriceUpdater`: adds new prices from a feed function you pass in | No downloads in the package |
| `checks/` | Universal allocation, price, ledger, and execution checks grouped by category enums | |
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
- The desk package remains independent of research-framework versions.
- Universal checks are registered by category enum and invoked by the process that owns the data being validated;
  the desk does not run a global research check suite.

## Where to start
1. `src/eqdesk/book/contracts.py`: the strategy boundary.
2. `src/eqdesk/book/book.py` and `src/eqdesk/brokers/paper_book.py`: a book and its paper trading.
4. Class diagrams: [CLASSES.md](CLASSES.md).
