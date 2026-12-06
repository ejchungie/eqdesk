"""Generic desk book: portfolio state, prices, financials, and book results."""
from eqdesk.book.contracts import BookStrategy
from eqdesk.providers.price_provider import PriceProvider
from eqdesk.providers.book_provider import BookProvider
from eqdesk.providers.financial_provider import FinancialProvider

import pandas as pd
from pandas import DataFrame

class Book(object):
    """A strategy applied to its universe, with the data it needs.

    The Book owns the desk providers and writes only to its own book database
    (e.g. <strategy>_<universe>, eq #55). It does not interpret factors.
    Product-specific books can add providers and research behavior by subclassing it.
    """

    def __init__(self, strategy: BookStrategy):
        self.strategy = strategy
        region = strategy.universe.region
        self.price_provider = PriceProvider(region)
        self.book_provider = BookProvider(strategy)
        self.financial_provider = FinancialProvider(region)  # statements, read by the book checks (eq #58)

    def _databases(self):
        return (self.price_provider.database, self.book_provider.database, self.financial_provider.database)

    def __enter__(self):
        for database in self._databases():
            database.connect()
        return self

    def __exit__(self, *exc):
        for database in self._databases():
            database.close()

    def constituents(self) -> DataFrame:
        """Every "index" row of the universe's tickers, ranks above the limit included, so the strategy
        can fill a gap: year, quarter, ticker, volume_rank."""
        return pd.DataFrame(self.price_provider.database.find_many("index",{"ticker":{"$in":self.tickers()}}))

    def tickers(self) -> list[str]:
        """Every ticker that reaches the index size in at least one quarter (the data to load)."""
        index_size = self.strategy.universe.index_size
        rows = self.price_provider.database.find_many("index",{"volume_rank":{"$lte":index_size}})
        return sorted({row["ticker"] for row in rows if row.get("ticker")})

    def prices_and_normalized(self,tickers:list[str] | None = None) -> tuple[DataFrame,DataFrame]:
        """Prices and saved normalized_data for every ticker (default: the universe) that has both;
        a ticker missing either is printed and skipped."""
        prices, normalized = [], []
        for ticker in self.tickers() if tickers is None else tickers:
            price_docs = self.price_provider.database.find_many("prices",{"ticker":ticker})
            normalized_docs = self.book_provider.database.find_many("normalized_data",{"ticker":ticker})
            if price_docs and normalized_docs:
                prices.extend(price_docs)
                normalized.extend(normalized_docs)
            else:
                print(ticker,"missing data",len(price_docs),len(normalized_docs))
        return pd.DataFrame(prices), pd.DataFrame(normalized)

    def results(self,collection:str) -> DataFrame:
        """A saved collection from the book database, e.g. "portfolios" or "allocations"."""
        return pd.DataFrame(self.book_provider.database.find_many(collection))

    def latest_allocations(self) -> DataFrame:
        """The book's allocations on its last date, empty if it has none."""
        return self.allocations_on()

    def allocations_on(self, date=None) -> DataFrame:
        """The allocations in effect on a day (its own or the last one before it); the latest with no date."""
        database = self.book_provider.database
        # the whole day: US allocations are stored at 04:00, trades at midnight
        query = {"date": {"$lt": pd.Timestamp(date).normalize() + pd.Timedelta(days=1)}} if date else {}
        last = database.last_document("allocations", "date", query)
        return pd.DataFrame(database.find_many("allocations", {"date": last["date"]})) if last else pd.DataFrame()

    def statements(self, fields: tuple[str, ...] = ("ticker", "date", "year", "quarter", "filed", "total_assets")) -> DataFrame:
        """The universe's quarterly statements (only the fields asked for that exist), for the book checks."""
        rows = pd.DataFrame(self.financial_provider.database.find_many("financials", {"ticker": {"$in": self.tickers()}}))
        return rows[[field for field in fields if field in rows]] if not rows.empty else rows

    def prices_on(self, tickers: list[str], start, end) -> DataFrame:
        """Stored prices (ticker, date, price) for some stocks between two days, both included (eq #59: fill checks)."""
        first, after = pd.Timestamp(start).normalize(), pd.Timestamp(end).normalize() + pd.Timedelta(days=1)
        # US prices store dates as ISO text ("2026-11-30T05:00:00Z"), Korea as datetimes: ask for both
        query = {"ticker": {"$in": list(tickers)}, "$or": [
            {"date": {"$gte": first, "$lt": after}},
            {"date": {"$gte": first.strftime("%Y-%m-%d"), "$lt": after.strftime("%Y-%m-%d")}}]}
        return pd.DataFrame(self.price_provider.database.find_many("prices", query))

    def tickers_with(self, collection: str) -> set[str]:
        """Universe tickers that have rows in "prices" (price database) or "normalized_data" (book database)."""
        database = self.price_provider.database if collection == "prices" else self.book_provider.database
        return set(database.find_unique_values(collection, "ticker", {"ticker": {"$in": self.tickers()}}))

    def market(self) -> DataFrame:
        """The region's benchmark index series (date, price, ...)."""
        return pd.DataFrame(self.price_provider.database.find_many("market"))

    def names(self) -> dict[str,str]:
        """Company name by ticker (the ticker itself where no name is stored)."""
        return {t["ticker"]: t.get("name", t["ticker"]) for t in self.price_provider.database.find_many("tickers")}

    def save(self,collection:str,data:DataFrame):
        """Replace a collection in the book database (refuses empty data)."""
        if data.empty:
            raise ValueError(f"Refusing to replace {collection!r} with empty data")
        self.book_provider.database.drop_collection(collection)
        self.book_provider.database.insert_many(collection,data.to_dict("records"))
        if "ticker" in data:  # dropping the collection dropped its index
            self.book_provider.database.create_index(collection,["ticker"])

    def save_one(self,collection:str,document:dict):
        """Replace a collection in the book database with one document."""
        self.book_provider.database.drop_collection(collection)
        self.book_provider.database.insert_one(collection,document)

    def append(self,collection:str,document:dict):
        """Add one document to a book collection, keeping the earlier ones (e.g. each book-check run)."""
        self.book_provider.database.insert_one(collection,document)
