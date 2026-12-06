"""Book façade, provider injection, and connection lifecycle tests."""

from types import SimpleNamespace

import pytest

from eqdesk.book.book import Book
from eqdesk.data_definitions.regions import Regions
from eqdesk.data_definitions.universe import Universe


class RecordingDb:
    def __init__(self, *, fails=False):
        self.fails = fails
        self.events = []

    def connect(self):
        self.events.append("connect")
        if self.fails:
            raise RuntimeError("connection failed")

    def close(self):
        self.events.append("close")


def strategy():
    return SimpleNamespace(
        name="demo",
        universe=Universe(Regions.UNITED_STATES, index_size=10, holdings=5),
    )


def provider(database):
    return SimpleNamespace(database=database)


def test_book_accepts_injected_providers():
    prices, books, financials = RecordingDb(), RecordingDb(), RecordingDb()
    book = Book(
        strategy(),
        price_provider=provider(prices),
        book_provider=provider(books),
        financial_provider=provider(financials),
    )

    assert book.price_provider.database is prices
    assert book.book_provider.database is books
    assert book.financial_provider.database is financials


def test_book_closes_every_database_when_context_exits():
    databases = [RecordingDb(), RecordingDb(), RecordingDb()]
    providers = [provider(database) for database in databases]

    with Book(strategy(), price_provider=providers[0], book_provider=providers[1], financial_provider=providers[2]):
        assert [database.events for database in databases] == [["connect"], ["connect"], ["connect"]]

    assert [database.events for database in databases] == [["connect", "close"]] * 3


def test_book_closes_already_opened_databases_when_a_later_connection_fails():
    databases = [RecordingDb(), RecordingDb(fails=True), RecordingDb()]
    providers = [provider(database) for database in databases]

    with pytest.raises(RuntimeError, match="connection failed"):
        with Book(strategy(), price_provider=providers[0], book_provider=providers[1], financial_provider=providers[2]):
            pass

    assert databases[0].events == ["connect", "close"]
    assert databases[1].events == ["connect"]
    assert databases[2].events == []
