"""One book's paper account: bought once from its allocations, then revalued at each new set of prices."""
import pandas as pd

from eqdesk.brokers.book_ledger import BookLedger
from eqdesk.brokers.paper import Paper
from eqdesk.database.mongodb import MongoDb

START_CASH = 1_000_000  # in the book's local currency
BIG_MOVE = 0.30  # worth a look: often a split, since new prices are adjusted and held shares are not
MIN_TRADE = 0.0001  # a rebalance skips trades smaller than 0.01% of the book


def paper_book_name(strategy) -> str:
    """The paper book's database name: <strategy>_<universe>_paper."""
    return f"{strategy.name}_{strategy.universe.name}_paper"


class PaperBook:
    """A paper account for one strategy, stored in its own database <strategy>_<universe>_paper.

    first_buy() buys the allocations with START_CASH; rebalance() trades to new weights;
    revalue() marks holdings to new prices; save() writes the ledger."""

    def __init__(self, strategy, database=None):
        name = paper_book_name(strategy)
        self.name, self.region = name, strategy.universe.region
        self.ledger = BookLedger(name, database if database is not None else MongoDb(name))
        self.paper = Paper(self.region, self.ledger)
        self.is_open = self.ledger.load()
        self.big_moves, self.refused = [], []

    def held(self) -> list[str]:
        return list(self.ledger.holdings)

    def last_trade_date(self):
        return max((trade["date"] for trade in self.ledger.trades), default=None)

    @staticmethod
    def needs_rebalance(latest: pd.DataFrame, traded: pd.DataFrame) -> bool:
        """True when the latest allocations' weights differ from the ones the book last traded to (eq #51)."""
        def weights(allocations):  # rounded like backdate_paper.changes, so float noise isn't a new quarter
            return allocations.groupby("ticker")["weight"].sum().round(8).sort_index().to_dict()
        return not latest.empty and (traded.empty or weights(latest) != weights(traded))

    def first_buy(self, allocations: pd.DataFrame, latest: pd.DataFrame):
        """Buys the allocations' weights at the latest prices, keeping enough cash for the fees."""
        self.ledger.open(START_CASH, latest["date"].max().to_pydatetime())
        self.rebalance(allocations, latest)

    def rebalance(self, allocations: pd.DataFrame, latest: pd.DataFrame):
        """Moves the book to the allocations' weights at these prices: sells first, then buys with the cash there is."""
        self.paper.set_prices(latest["date"].max().to_pydatetime(), dict(zip(latest["ticker"], latest["price"])))
        total = self.ledger.cash + self.ledger.positions_value()
        weights = allocations.groupby("ticker")["weight"].sum()
        targets = (weights / weights.sum() * total).to_dict()
        values = {ticker: held["shares"] * held["last_price"] for ticker, held in self.ledger.holdings.items()}
        for ticker, value in values.items():
            excess = value - targets.get(ticker, 0.0)
            if excess > total * MIN_TRADE:
                self._order(self.paper.sell, ticker, min(excess, value))
        buys = {ticker: target - values.get(ticker, 0.0) for ticker, target in targets.items()}
        buys = {ticker: amount for ticker, amount in buys.items() if amount > total * MIN_TRADE}
        scale = min(1.0, self.ledger.cash / ((1 + self.paper.costs["buy"]) * sum(buys.values()))) if buys else 1.0
        for ticker, amount in buys.items():
            self._order(self.paper.buy, ticker, amount * scale)

    def _order(self, side, ticker, amount):
        order = side(ticker, amount).iloc[0]
        if order["status"] != "filled":
            self.refused.append((ticker, order["reason"]))

    def revalue(self, latest: pd.DataFrame):
        """Oldest date first, so a stock that stopped trading keeps the date of its own last price."""
        self.big_moves = self._big_moves(latest)
        for date, prices in latest.sort_values("date").groupby("date"):
            self.paper.set_prices(date.to_pydatetime(), dict(zip(prices["ticker"], prices["price"])))

    def _big_moves(self, latest: pd.DataFrame) -> list[tuple[str, float]]:
        moves = []
        for row in latest.itertuples():
            held = self.ledger.holdings.get(row.ticker)
            if held and abs(row.price / held["last_price"] - 1) > BIG_MOVE:
                moves.append((row.ticker, row.price / held["last_price"] - 1))
        return moves

    def save(self, benchmark: float | None):
        self.ledger.save(self.paper.date, benchmark)

    def summary(self) -> str:
        account = self.ledger.account().iloc[0]
        total, start = account["total"], account["start_cash"]
        positions = self.ledger.positions()
        latest = positions["price_date"].max() if not positions.empty else None
        stale = int((positions["price_date"] < latest).sum()) if latest is not None else 0
        lines = [f"{self.name}: {len(positions)} stocks at {str(latest)[:10]}, value {total:,.0f}, cash {account['cash']:,.0f}, "
                 f"fees {account['fees_paid']:,.0f}, {total / start - 1:+.2%} since {str(account['start_date'])[:10]}, older prices: {stale}"]
        lines += [f"  check {ticker}: {move:+.0%} since the last update" for ticker, move in self.big_moves]
        lines += [f"  refused {ticker}: {reason}" for ticker, reason in self.refused]
        return "\n".join(lines)
