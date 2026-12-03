"""One book's own record of cash, positions and trades, whichever broker executes them.

A real account pools every book, so only this ledger knows which shares belong to which book.
`trades` is the permanent record; `positions` and `account` are current views rebuilt on each save.
"""
import pandas as pd

POSITION_COLUMNS = ["ticker", "shares", "avg_cost", "last_price", "price_date", "value", "weight"]
TRADE_COLUMNS = ["order_id", "date", "ticker", "side", "notional", "limit", "shares", "fill_price", "fee", "status", "reason"]


class BookLedger:

    def __init__(self, book: str, database=None):
        self.book, self.database = book, database
        self.cash, self.start_cash, self.start_date, self.fees_paid = 0.0, 0.0, None, 0.0
        self.holdings: dict[str, dict] = {}  # ticker -> shares, avg_cost, last_price, price_date
        self.trades: list[dict] = []
        self._saved_trades = 0

    def open(self, cash: float, date):
        self.cash, self.start_cash, self.start_date = float(cash), float(cash), date

    def next_order_id(self) -> str:
        return f"{self.book}-{len(self.trades) + 1}"

    def record(self, trade: dict):
        """Every order goes in the trades; a fill also moves cash and shares."""
        self.trades.append(trade)
        if trade["status"] != "filled":
            return
        self.fees_paid += trade["fee"]
        if trade["side"] == "buy":
            self._add(trade)
        else:
            self._remove(trade)

    def _add(self, trade: dict):
        self.cash -= trade["notional"] + trade["fee"]
        held = self.holdings.get(trade["ticker"], {"shares": 0.0, "avg_cost": 0.0})
        shares = held["shares"] + trade["shares"]
        cost = (held["shares"] * held["avg_cost"] + trade["notional"]) / shares
        self.holdings[trade["ticker"]] = {"shares": shares, "avg_cost": cost, "last_price": trade["fill_price"], "price_date": trade["date"]}

    def _remove(self, trade: dict):
        self.cash += trade["notional"] - trade["fee"]
        held = self.holdings[trade["ticker"]]
        held["shares"] -= trade["shares"]
        if held["shares"] <= 1e-9:  # sold everything, apart from rounding
            del self.holdings[trade["ticker"]]

    def shares(self, ticker: str) -> float:
        return self.holdings.get(ticker, {}).get("shares", 0.0)

    def mark(self, date, prices: dict[str, float]):
        """Revalue holdings at new prices. A stock with no new price keeps its last one."""
        for ticker, held in self.holdings.items():
            if ticker in prices:
                held["last_price"], held["price_date"] = float(prices[ticker]), date

    def positions_value(self) -> float:
        return sum(held["shares"] * held["last_price"] for held in self.holdings.values())

    def positions(self) -> pd.DataFrame:
        total = self.cash + self.positions_value()
        rows = [{"ticker": ticker, **held, "value": held["shares"] * held["last_price"],
                 "weight": held["shares"] * held["last_price"] / total} for ticker, held in self.holdings.items()]
        return pd.DataFrame(rows, columns=POSITION_COLUMNS)

    def account(self) -> pd.DataFrame:
        return pd.DataFrame([{"book": self.book, "start_date": self.start_date, "start_cash": self.start_cash, "cash": self.cash,
                              "fees_paid": self.fees_paid, "positions_value": self.positions_value(),
                              "total": self.cash + self.positions_value()}])

    def history(self) -> pd.DataFrame:
        return pd.DataFrame(self.trades, columns=TRADE_COLUMNS)

    def load(self) -> bool:
        """Read the saved book. False when this book has never been saved."""
        self.database.connect()
        account = self.database.find_one("account", {})
        if account is None:
            self.database.close()
            return False
        self.cash, self.start_cash, self.start_date = account["cash"], account["start_cash"], account["start_date"]
        self.fees_paid = account["fees_paid"]
        self.holdings = {row["ticker"]: {k: row[k] for k in ("shares", "avg_cost", "last_price", "price_date")}
                         for row in self.database.find_many("positions")}
        self.trades = [{k: row.get(k) for k in TRADE_COLUMNS} for row in self.database.find_many("trades")]
        self._saved_trades = len(self.trades)
        self.database.close()
        return True

    def save(self, date, benchmark: float | None = None):
        """Trades first, so a run that dies partway can be rebuilt. A second run on a date replaces that date's history."""
        self.database.connect()
        self.database.insert_many("trades", [dict(trade) for trade in self.trades[self._saved_trades:]])
        self._saved_trades = len(self.trades)
        positions = self.positions().to_dict("records")
        self.database.drop_collection("positions")
        self.database.insert_many("positions", [dict(row) for row in positions])
        self.database.drop_collection("account")
        self.database.insert_one("account", self.account().to_dict("records")[0])
        self.database.delete_many("holdings_history", {"date": date})
        self.database.insert_many("holdings_history", [{"date": date, **row} for row in positions])
        self.database.upsert_by_field("value_history", "date", {"date": date, "cash": self.cash, "positions_value": self.positions_value(),
                                                                "total": self.cash + self.positions_value(), "benchmark": benchmark})
        for collection in ("trades", "positions", "holdings_history"):  # positions is dropped each save; a rebuild drops all three
            self.database.create_index(collection, ["ticker"])
        self.database.close()
