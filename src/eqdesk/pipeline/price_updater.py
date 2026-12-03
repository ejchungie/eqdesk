"""Adds a region's new prices to its database, from each stock's own last date."""
from datetime import datetime, timedelta

import pandas as pd

MARKET_TICKER = "market"  # the benchmark's key in the last-date table


def plain_days(dates: pd.Series) -> pd.Series:
    """US dates are stored as text and the others as dates: compare them all as plain days."""
    return pd.to_datetime(dates, utc=True).dt.tz_localize(None).dt.normalize()


class PriceUpdater:
    """database: a MongoDb for the region's prices. feed: your data source, with latest_day(today),
    stocks(tickers, start, end) and benchmark(start, end) returning
    DataFrames with date (and ticker), `errors` (ticker -> message) and `source`."""

    def __init__(self, database, feed):
        self.database, self.feed = database, feed

    def update(self, tickers: list[str], today: datetime) -> dict[str, int]:
        """New rows for these stocks and the benchmark. Returns how many were added, and how many stocks failed."""
        self.database.connect()
        end = self.feed.latest_day(today)
        last = self._last_days(tickers)
        new_prices = self._new_rows(self._fetch_stocks, last, end, by_ticker=True)
        self.database.insert_many("prices", new_prices.to_dict("records"))
        new_market = self._new_rows(self.feed.benchmark, {MARKET_TICKER: self._last_day("market", {})}, end, by_ticker=False)
        self.database.insert_many("market", new_market.to_dict("records"))
        missing = [ticker for ticker, day in last.items() if day is None]
        errors = {**self.feed.errors, **{ticker: "no earlier prices" for ticker in missing}}
        self.database.insert_many("errors", [{"ticker": ticker, "source": self.feed.source, "message": message} for ticker, message in errors.items()])
        self.database.close()
        return {"stock_rows": len(new_prices), "market_rows": len(new_market), "failed": len(errors)}

    def latest(self, tickers: list[str]) -> pd.DataFrame:
        """Each stock's newest stored price: ticker, date, price."""
        self.database.connect()
        rows = [self.database.last_document("prices", "date", {"ticker": ticker}) for ticker in tickers]
        self.database.close()
        latest = pd.DataFrame([row for row in rows if row], columns=["ticker", "date", "price"])
        return latest.assign(date=plain_days(latest["date"]))

    def latest_benchmark(self) -> float | None:
        self.database.connect()
        row = self.database.last_document("market", "date", {})
        self.database.close()
        return float(row["price"]) if row else None

    def _last_day(self, collection: str, query: dict) -> pd.Timestamp | None:
        row = self.database.last_document(collection, "date", query)
        return plain_days(pd.Series([row["date"]])).iloc[0] if row else None

    def _last_days(self, tickers: list[str]) -> dict:
        return {ticker: self._last_day("prices", {"ticker": ticker}) for ticker in tickers}

    def _fetch_stocks(self, start, end, tickers):
        return self.feed.stocks(tickers, start, end)

    def _new_rows(self, fetch, last: dict, end: datetime, by_ticker: bool) -> pd.DataFrame:
        """Asks from the earliest last date, then keeps only what each one doesn't have yet."""
        known = {key: day for key, day in last.items() if day is not None}
        if not known or min(known.values()).to_pydatetime() + timedelta(days=1) > end:
            return pd.DataFrame()
        start = min(known.values()).to_pydatetime() + timedelta(days=1)
        rows = fetch(start, end, list(known)) if by_ticker else fetch(start, end)
        if rows.empty:
            return rows
        keys = rows["ticker"].map(known) if by_ticker else pd.Series(known[MARKET_TICKER], index=rows.index)
        return rows[plain_days(rows["date"]) > keys].reset_index(drop=True)
