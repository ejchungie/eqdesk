# eqdesk

Desk infrastructure for portfolio books: the shared definitions and contracts a trading desk is built on.
A consuming application supplies the research and the strategy; eqdesk supplies:
- **Definitions**: `Nation`, `Universe` and `Check`, small frozen value objects.
- **Interfaces**: the contracts for a strategy, a book, a broker, a database and a database provider.
- **MongoDb**: the database implementation.

Status: early (0.x); the API can change between minor versions. MIT licence. Python 3.13+.

## Install

```bash
pip install eqdesk
```

`MongoDb.connect()` needs a MongoDB server (default `localhost:27017`). Everything else runs without one.

## Quickstart

```python
from eqdesk.definitions.nation import Nation
from eqdesk.definitions.universe import Universe
from eqdesk.interfaces.strategy import StrategyInterface

class Absolutes(StrategyInterface):
    @property
    def name(self) -> str:
        return "absolutes"

strategy = Absolutes(Universe(Nation("SOUTH KOREA", "KR"), 40))
```

## Packages

| Package | What it holds | Guide |
|---|---|---|
| `definitions/` | `Nation`, `Universe`, `CheckStatus`, `Check` | [README](src/eqdesk/definitions/README.md) |
| `interfaces/` | `StrategyInterface`, `Book`, `BrokerInterface`, `ProviderInterface`, `DatabaseInterface` | [README](src/eqdesk/interfaces/README.md) |
| `database/` | `MongoDb` | [README](src/eqdesk/database/README.md) |

Factor calculations, research and strategy logic belong in the consuming application.

## Develop

```bash
poetry install
pytest                    # about 3 seconds; a mock client stands in for MongoDB
pre-commit run --all-files
```

Branches: `main` (releases), `ai_dev` (agents) and `dev` (maintainer). SemVer tags `vX.Y.Z` on `main` publish to
PyPI. Releases are listed in [CHANGELOG.md](CHANGELOG.md).
