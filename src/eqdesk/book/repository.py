"""Read and write services used by the public Book façade."""

import pandas as pd
from pandas import DataFrame

from eqdesk.book.collections import Collection
from eqdesk.book.contracts import BookStrategy


class BookReader:
    """Read-only access to a book's price, financial, and result providers."""

    def __init__(self, strategy: BookStrategy, price_provider, book_provider, financial_provider):
        self.strategy = strategy
        self.price_provider = price_provider
        self.book_provider = book_provider
        self.financial_provider = financial_provider

    def tickers(self) -> list[str]:
        rows = self.price_provider.database.find_many(
            Collection.INDEX, {"volume_rank": {"$lte": self.strategy.universe.index_size}}
        )
        return sorted({row["ticker"] for row in rows if row.get("ticker")})

    def constituents(self) -> DataFrame:
        return pd.DataFrame(
            self.price_provider.database.find_many(Collection.INDEX, {"ticker": {"$in": self.tickers()}})
        )

    def prices_and_normalized(self, tickers: list[str] | None = None) -> tuple[DataFrame, DataFrame]:
        prices, normalized = [], []
        for ticker in self.tickers() if tickers is None else tickers:
            price_docs = self.price_provider.database.find_many(Collection.PRICES, {"ticker": ticker})
            normalized_docs = self.book_provider.database.find_many(Collection.NORMALIZED_DATA, {"ticker": ticker})
            if price_docs and normalized_docs:
                prices.extend(price_docs)
                normalized.extend(normalized_docs)
        return pd.DataFrame(prices), pd.DataFrame(normalized)

    def results(self, collection: str | Collection) -> DataFrame:
        return pd.DataFrame(self.book_provider.database.find_many(collection))

    def latest_allocations(self) -> DataFrame:
        return self.allocations_on()

    def allocations_on(self, when=None) -> DataFrame:
        query = {"date": {"$lt": pd.Timestamp(when).normalize() + pd.Timedelta(days=1)}} if when else {}
        last = self.book_provider.database.last_document(Collection.ALLOCATIONS, "date", query)
        return pd.DataFrame(self.book_provider.database.find_many(Collection.ALLOCATIONS, {"date": last["date"]})) if last else pd.DataFrame()

    def statements(self, fields: tuple[str, ...]) -> DataFrame:
        rows = pd.DataFrame(
            self.financial_provider.database.find_many(
                Collection.FINANCIALS, {"ticker": {"$in": self.tickers()}}
            )
        )
        return rows[[field for field in fields if field in rows]] if not rows.empty else rows

    def prices_on(self, tickers: list[str], start, end) -> DataFrame:
        first = pd.Timestamp(start).normalize()
        after = pd.Timestamp(end).normalize() + pd.Timedelta(days=1)
        query = {
            "ticker": {"$in": list(tickers)},
            "$or": [
                {"date": {"$gte": first, "$lt": after}},
                {"date": {"$gte": first.strftime("%Y-%m-%d"), "$lt": after.strftime("%Y-%m-%d")}},
            ],
        }
        return pd.DataFrame(self.price_provider.database.find_many(Collection.PRICES, query))

    def tickers_with(self, collection: str | Collection) -> set[str]:
        database = self.price_provider.database if collection == Collection.PRICES else self.book_provider.database
        return set(database.find_unique_values(collection, "ticker", {"ticker": {"$in": self.tickers()}}))

    def market(self) -> DataFrame:
        return pd.DataFrame(self.price_provider.database.find_many(Collection.MARKET))

    def names(self) -> dict[str, str]:
        return {row["ticker"]: row.get("name", row["ticker"]) for row in self.price_provider.database.find_many(Collection.TICKERS)}


class BookWriter:
    """Write operations for one book's result database."""

    def __init__(self, book_provider):
        self.database = book_provider.database

    def save(self, collection: str | Collection, data: DataFrame) -> None:
        if data.empty:
            raise ValueError(f"Refusing to replace {collection!r} with empty data")
        self.database.drop_collection(collection)
        self.database.insert_many(collection, data.to_dict("records"))
        if "ticker" in data:
            self.database.create_index(collection, ["ticker"])

    def save_one(self, collection: str | Collection, document: dict) -> None:
        self.database.drop_collection(collection)
        self.database.insert_one(collection, document)

    def append(self, collection: str | Collection, document: dict) -> None:
        self.database.insert_one(collection, document)
