"""Public façade for a generic desk book."""

from contextlib import ExitStack

from pandas import DataFrame

from eqdesk.book.contracts import BookStrategy
from eqdesk.book.repository import BookReader, BookWriter
from eqdesk.providers.book_provider import BookProvider
from eqdesk.providers.financial_provider import FinancialProvider
from eqdesk.providers.price_provider import PriceProvider


DEFAULT_STATEMENT_FIELDS = ("ticker", "date", "year", "quarter", "filed", "total_assets")


class Book:
    """A generic desk book with injectable providers and a stable façade API."""

    def __init__(self, strategy: BookStrategy, *, price_provider=None, book_provider=None, financial_provider=None):
        self.strategy = strategy
        region = strategy.universe.region
        self.price_provider = price_provider or PriceProvider(region)
        self.book_provider = book_provider or BookProvider(strategy)
        self.financial_provider = financial_provider or FinancialProvider(region)
        self.reader = BookReader(strategy, self.price_provider, self.book_provider, self.financial_provider)
        self.writer = BookWriter(self.book_provider)
        self._connections: ExitStack | None = None

    def _databases(self):
        return (self.price_provider.database, self.book_provider.database, self.financial_provider.database)

    def __enter__(self):
        self._connections = ExitStack()
        try:
            for database in self._databases():
                database.connect()
                self._connections.callback(database.close)
        except Exception:
            self._connections.close()
            self._connections = None
            raise
        return self

    def __exit__(self, *exc):
        if self._connections is not None:
            return self._connections.__exit__(*exc)
        return False

    def constituents(self) -> DataFrame:
        return self.reader.constituents()

    def tickers(self) -> list[str]:
        return self.reader.tickers()

    def prices_and_normalized(self, tickers: list[str] | None = None) -> tuple[DataFrame, DataFrame]:
        return self.reader.prices_and_normalized(tickers)

    def results(self, collection: str) -> DataFrame:
        return self.reader.results(collection)

    def latest_allocations(self) -> DataFrame:
        return self.reader.latest_allocations()

    def allocations_on(self, date=None) -> DataFrame:
        return self.reader.allocations_on(date)

    def statements(self, fields: tuple[str, ...] = DEFAULT_STATEMENT_FIELDS) -> DataFrame:
        return self.reader.statements(fields)

    def prices_on(self, tickers: list[str], start, end) -> DataFrame:
        return self.reader.prices_on(tickers, start, end)

    def tickers_with(self, collection: str) -> set[str]:
        return self.reader.tickers_with(collection)

    def market(self) -> DataFrame:
        return self.reader.market()

    def names(self) -> dict[str, str]:
        return self.reader.names()

    def save(self, collection: str, data: DataFrame) -> None:
        getattr(self, "writer", BookWriter(self.book_provider)).save(collection, data)

    def save_one(self, collection: str, document: dict) -> None:
        getattr(self, "writer", BookWriter(self.book_provider)).save_one(collection, document)

    def append(self, collection: str, document: dict) -> None:
        getattr(self, "writer", BookWriter(self.book_provider)).append(collection, document)
