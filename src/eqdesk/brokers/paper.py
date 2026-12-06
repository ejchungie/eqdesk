"""The pretend broker: fills orders at the prices it is given, with fees, and keeps its book's ledger."""
from collections.abc import Mapping

import pandas as pd
from pandas import DataFrame

from eqdesk.brokers.base_broker import BaseBroker
from eqdesk.brokers.book_ledger import BookLedger
from eqdesk.data_definitions.regions import Regions
from eqdesk.data_definitions.trading_costs import COSTS

ROUNDING = 1e-9  # lets an order for exactly all the cash or all the shares through


class Paper(BaseBroker):

    def __init__(self, region: Regions, ledger: BookLedger, slippage: float = 0.0,
                 costs: Mapping[str, float] | None = None):
        """Create a paper broker with injectable regional costs and slippage."""
        self._region = region
        self.ledger = ledger
        self.slippage = slippage
        self.costs = dict(COSTS[region] if costs is None else costs)
        self.date, self.prices = None, {}

    @property
    def region(self) -> Regions:
        return self._region

    @property
    def broker(self) -> str:
        return "paper"

    def set_prices(self, date, prices: dict[str, float]):
        """Today's prices: what orders fill at and what holdings are valued at."""
        self.date, self.prices = date, prices
        self.ledger.mark(date, prices)

    def buy(self, ticker, notional, limit=None) -> DataFrame:
        return self._order("buy", ticker, notional, limit)

    def sell(self, ticker, notional, limit=None) -> DataFrame:
        return self._order("sell", ticker, notional, limit)

    def _order(self, side: str, ticker, notional, limit) -> DataFrame:
        sign = 1 if side == "buy" else -1
        price = self.prices.get(ticker)
        fill_price = None if price is None else price * (1 + sign * self.slippage)
        fee = notional * self.costs[side]
        reason = self._refusal(side, ticker, notional, limit, price, fill_price, fee)
        trade = {"order_id": self.ledger.next_order_id(), "date": self.date, "ticker": ticker, "side": side, "notional": notional,
                 "limit": limit, "shares": None, "fill_price": None, "fee": 0.0, "status": "refused", "reason": reason}
        if reason is None:
            trade.update(shares=notional / fill_price, fill_price=fill_price, fee=fee, status="filled")
        self.ledger.record(trade)
        return DataFrame([trade])

    def _refusal(self, side, ticker, notional, limit, price, fill_price, fee) -> str | None:
        if price is None:
            return "no price"
        if notional <= 0:
            return "amount must be above zero"
        if limit is not None and (fill_price > limit if side == "buy" else fill_price < limit):
            return "limit not met"
        if side == "buy" and notional + fee > self.ledger.cash * (1 + ROUNDING):
            return "not enough cash"
        if side == "sell" and notional / fill_price > self.ledger.shares(ticker) * (1 + ROUNDING):
            return "more than held"
        return None

    def positions(self) -> DataFrame:
        return self.ledger.positions()

    def account(self) -> DataFrame:
        return self.ledger.account()

    def history(self) -> DataFrame:
        return self.ledger.history()

    def fills(self, since) -> DataFrame:
        trades = self.ledger.history()
        return trades[(trades["status"] == "filled") & (pd.to_datetime(trades["date"]) >= pd.Timestamp(since))].reset_index(drop=True)
