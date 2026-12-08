# interfaces

Abstract contracts. None can be instantiated; subclass them and fill in the abstract members.

| File | Class | Holds | You implement |
|---|---|---|---|
| `strategy.py` | `StrategyInterface` | `universe` | `name` |
| `book.py` | `Book` | `strategy` | `name` |
| `broker.py` | `BrokerInterface` | | `nation`, `broker`, `buy`, `sell`, `positions`, `account`, `history`, `fills` |
| `provider.py` | `ProviderInterface` | `database` (built once, on first read) | `name`, `_create_database` |
| `database.py` | `DatabaseInterface` | `name` (from the constructor) | `connect`, `close`, and the insert, find, index, delete and drop calls |

A strategy holds one universe, and the universe holds its nation. A book holds one strategy.

```python
from eqdesk.interfaces.strategy import StrategyInterface
from eqdesk.interfaces.book import Book
from eqdesk.interfaces.provider import ProviderInterface
from eqdesk.database.mongodb import MongoDb
from eqdesk.definitions.nation import Nation
from eqdesk.definitions.universe import Universe

class Absolutes(StrategyInterface):
    @property
    def name(self) -> str:
        return "absolutes"

class DeskBook(Book):
    @property
    def name(self) -> str:
        return f"{self.strategy.name}_{self.strategy.universe.nation.short}"

class PriceProvider(ProviderInterface):
    @property
    def name(self) -> str:
        return "KR_prices"

    def _create_database(self):
        return MongoDb(self.name)

book = DeskBook(Absolutes(Universe(Nation("SOUTH KOREA", "KR"), 40)))
database = PriceProvider().database   # the same MongoDb object on every read
```

Broker methods take and return pandas DataFrames. Amounts are notional, in the nation's currency.
