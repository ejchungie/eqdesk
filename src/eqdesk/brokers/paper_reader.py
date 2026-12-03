"""Reads one paper book's saved records for the dashboard. Read only: it never writes or downloads."""
import pandas as pd

from eqdesk.brokers.book_ledger import POSITION_COLUMNS, TRADE_COLUMNS
from eqdesk.database.mongodb import MongoDb

VALUE_COLUMNS = ["date", "total", "benchmark", "book_index", "benchmark_index"]


class PaperReader:

    def __init__(self, book: str, database=None):
        self.book = book
        self.database = database if database is not None else MongoDb(book)

    def _rows(self, collection: str) -> list[dict]:
        self.database.connect()
        rows = [{k: v for k, v in row.items() if k != "_id"} for row in self.database.find_many(collection)]
        self.database.close()
        return rows

    def account(self) -> dict | None:
        rows = self._rows("account")
        return rows[0] if rows else None

    def value(self) -> pd.DataFrame:
        """One row per date. Book and benchmark are both indexed to 100 on the first date that has each."""
        df = pd.DataFrame(self._rows("value_history"), columns=["date", "total", "benchmark"])
        if df.empty:
            return pd.DataFrame(columns=VALUE_COLUMNS)
        df = df.sort_values("date").reset_index(drop=True)
        df["benchmark"] = pd.to_numeric(df["benchmark"], errors="coerce")  # None (no benchmark price) becomes NaN
        df["book_index"] = df["total"] / df["total"].iloc[0] * 100
        first_benchmark = df["benchmark"].dropna()
        df["benchmark_index"] = df["benchmark"] / first_benchmark.iloc[0] * 100 if not first_benchmark.empty else float("nan")
        return df[VALUE_COLUMNS]

    def positions(self) -> pd.DataFrame:
        df = pd.DataFrame(self._rows("positions"), columns=POSITION_COLUMNS)
        return df.sort_values("weight", ascending=False).reset_index(drop=True)

    def trades(self) -> pd.DataFrame:
        df = pd.DataFrame(self._rows("trades"), columns=TRADE_COLUMNS)
        return df.sort_values("date", ascending=False).reset_index(drop=True)

    def holdings_history(self) -> pd.DataFrame:
        """Each saved day's positions (date, ticker, shares, value, weight, ...), for the book checks (eq #59)."""
        return pd.DataFrame(self._rows("holdings_history"))

    def performers(self) -> dict | None:
        """The held stocks with the biggest and smallest gain since bought (last price / average cost - 1),
        as {"best": {...}, "worst": {...}}; None when nothing is held."""
        df = self.positions()
        if df.empty:
            return None
        gains = df["last_price"] / df["avg_cost"] - 1
        pick = lambda i: {"ticker": df.at[i, "ticker"], "gain": gains[i], "value": df.at[i, "value"]}
        return {"best": pick(gains.idxmax()), "worst": pick(gains.idxmin())}

    def summary(self) -> dict | None:
        """What a book's card shows; None when the book has never been saved."""
        account, value = self.account(), self.value()
        if account is None:
            return None
        book_return = account["total"] / account["start_cash"] - 1
        bench = value["benchmark_index"].dropna()
        bench_return = bench.iloc[-1] / 100 - 1 if not bench.empty else None
        positions = self.positions()
        return {"total": account["total"], "start_date": account["start_date"], "return": book_return,
                "vs_benchmark": book_return - bench_return if bench_return is not None else None,
                "price_date": positions["price_date"].max() if not positions.empty else None}
