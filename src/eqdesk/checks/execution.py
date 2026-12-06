"""Universal execution checks and their enum registry."""

from enum import Enum
from typing import Any

import pandas as pd

from eqdesk.checks.days import days
from eqdesk.checks.registry import CheckSpec
from eqdesk.checks.result import CheckResult, Status

PRICE_TOLERANCE = 1e-6
WEIGHT_TOLERANCE = 0.01


def _filled(trades: pd.DataFrame) -> pd.DataFrame:
    return trades[trades["status"] == "filled"]


def fill_prices(trades: pd.DataFrame, prices: pd.DataFrame) -> CheckResult:
    """Every fill is at that day's stored price."""
    fills = _filled(trades).assign(day=lambda frame: days(frame["date"]).values)
    stored = prices.assign(day=days(prices["date"]).values)[["ticker", "day", "price"]] \
        if not prices.empty else pd.DataFrame(columns=["ticker", "day", "price"])
    joined = fills.merge(stored, on=["ticker", "day"], how="left")
    off = joined["price"].isna() | ((joined["fill_price"] / joined["price"] - 1).abs() > PRICE_TOLERANCE)
    broken = joined[off][["day", "ticker", "side", "fill_price", "price"]]
    return CheckResult.judge("fill_prices", broken, f"all {len(fills)} fills at that day's stored price")


def refused_orders(trades: pd.DataFrame) -> CheckResult:
    """Refused orders are warnings because they can leave a book off target."""
    refused = trades[trades["status"] != "filled"][["date", "ticker", "side", "notional", "reason"]]
    return CheckResult.judge("refused_orders", refused, "no refused orders", Status.WARN)


def fees(trades: pd.DataFrame, rates: dict[str, float]) -> CheckResult:
    """Each fill's fee equals notional times the configured side rate."""
    fills = _filled(trades)
    expected = fills["notional"] * fills["side"].map(rates)
    broken = fills[(fills["fee"] - expected).abs() > 1e-9 * fills["notional"].abs().clip(lower=1)] \
        [["date", "ticker", "side", "notional", "fee"]]
    return CheckResult.judge("fees", broken, f"all {len(fills)} fees at the configured rate")


def rebalance_weights(holdings_history: pd.DataFrame, targets: dict) -> CheckResult:
    """Actual weights are within one percentage point of target after each trade day."""
    rows = []
    history = holdings_history.assign(day=days(holdings_history["date"]).values) if not holdings_history.empty else holdings_history
    for day, target in targets.items():
        held = history[history["day"] == days([day]).iloc[0]].set_index("ticker")["weight"] \
            if not history.empty else pd.Series(dtype=float)
        wanted = target.groupby("ticker")["weight"].sum()
        both = pd.concat([wanted / wanted.sum(), held], axis=1, keys=["target", "actual"]).fillna(0.0)
        off = both[(both["target"] - both["actual"]).abs() > WEIGHT_TOLERANCE]
        rows += [{"day": day, "ticker": ticker, **values} for ticker, values in off.to_dict("index").items()]
    return CheckResult.judge("rebalance_weights", pd.DataFrame(rows),
                             f"weights within 1 point of target after each of {len(targets)} trade days", Status.WARN)


class ExecutionCheck(Enum):
    """Checks that validate fills, fees, refused orders, and target execution."""

    FILL_PRICES = CheckSpec("fill_prices", fill_prices)
    REFUSED_ORDERS = CheckSpec("refused_orders", refused_orders)
    FEES = CheckSpec("fees", fees)
    REBALANCE_WEIGHTS = CheckSpec("rebalance_weights", rebalance_weights)

    def run(self, *args: Any, **kwargs: Any):
        return self.value.run(*args, **kwargs)


__all__ = ["ExecutionCheck", "fees", "fill_prices", "rebalance_weights", "refused_orders"]
