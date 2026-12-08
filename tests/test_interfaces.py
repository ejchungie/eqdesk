import pytest

from eqdesk.definitions.nation import Nation
from eqdesk.definitions.universe import Universe
from eqdesk.interfaces.book import Book
from eqdesk.interfaces.broker import BrokerInterface
from eqdesk.interfaces.database import DatabaseInterface
from eqdesk.interfaces.provider import ProviderInterface
from eqdesk.interfaces.strategy import StrategyInterface

KOREA = Nation("SOUTH KOREA", "KR")


class Strategy(StrategyInterface):
    @property
    def name(self) -> str:
        return "absolutes"


class DeskBook(Book):
    @property
    def name(self) -> str:
        return f"{self.strategy.name}_{self.strategy.universe.universe_size}"


class Database(DatabaseInterface):
    """Every abstract method stubbed, so the interface's own behavior can be tested."""

    def connect(self): ...
    def close(self): ...
    def insert_one(self, collection_name, document): ...
    def insert_many(self, collection_name, documents): ...
    def upsert_by_field(self, collection_name, query_field, document): ...
    def find_unique_values(self, collection_name, field_name, query=None): ...
    def find_one(self, collection_name, query): ...
    def find_many(self, collection_name, query=None, limit=0): ...
    def last_document(self, collection_name, sort_field, query=None): ...
    def create_index(self, collection_name, fields, *, unique=False, name=None, descending=False): ...
    def delete_many(self, collection_name, query): ...
    def drop_collection(self, collection_name): ...
    def clear_database(self): ...


class Provider(ProviderInterface):
    def __init__(self):
        super().__init__()
        self.created = 0

    @property
    def name(self) -> str:
        return "KR_prices"

    def _create_database(self) -> DatabaseInterface:
        self.created += 1
        return Database(self.name)


@pytest.mark.parametrize("interface, args", [
    (Book, (None,)),
    (BrokerInterface, ()),
    (DatabaseInterface, ("x",)),
    (ProviderInterface, ()),
    (StrategyInterface, (None,)),
])
def test_interfaces_cannot_be_instantiated(interface, args):
    with pytest.raises(TypeError, match="abstract"):
        interface(*args)


def test_database_name_comes_from_constructor():
    assert Database("KR_prices").name == "KR_prices"


def test_provider_creates_its_database_once():
    provider = Provider()

    first = provider.database
    second = provider.database

    assert first is second
    assert first.name == "KR_prices"
    assert provider.created == 1


def test_strategy_holds_its_universe():
    universe = Universe(KOREA, 40)
    strategy = Strategy(universe)

    assert strategy.universe is universe
    assert strategy.universe.nation is KOREA
    assert strategy.name == "absolutes"


def test_book_holds_its_strategy():
    strategy = Strategy(Universe(KOREA, 40))
    book = DeskBook(strategy)

    assert book.strategy is strategy
    assert book.name == "absolutes_40"
