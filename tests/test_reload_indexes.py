"""Writers that drop and refill a collection put its ticker index back (mock database, no MongoDB)."""
from types import SimpleNamespace

import pandas as pd

from eqdesk.book.book import Book
from tests.test_paper import DAY1, FakeDb, broker


class IndexRecorder(FakeDb):
    """FakeDb that remembers each index asked for."""

    def __init__(self):
        super().__init__()
        self.indexes = set()

    def create_index(self, name, fields):
        self.indexes.add((name, tuple(fields)))


def book_on(database):
    book = Book.__new__(Book)
    book.book_provider = SimpleNamespace(database=database)
    return book


def test_book_save_indexes_ticker_only_when_the_data_has_one():
    database = IndexRecorder()
    book_on(database).save("allocations", pd.DataFrame({"ticker": ["A"], "weight": [1.0]}))
    book_on(database).save("portfolios", pd.DataFrame({"date": [DAY1], "weighted_return": [0.0]}))
    assert database.indexes == {("allocations", ("ticker",))}


def test_ledger_save_indexes_its_ticker_collections():
    database = IndexRecorder()
    paper = broker(database=database)
    paper.ledger.save(DAY1)
    assert database.indexes == {(c, ("ticker",)) for c in ("trades", "positions", "holdings_history")}
