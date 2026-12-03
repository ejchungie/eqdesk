"""Trade checks for one paper book (eq #59): does its ledger add up, and did it trade at the right prices and weights?

Inputs are plain frames from the PaperReader (the paper database) and the Book (prices, allocations, backtest).
"""
from dataclasses import dataclass, field

import pandas as pd

from eqdesk.checks.days import days
from eqdesk.checks.result import CheckResult, Status

CASH_TOLERANCE = 0.01      # in the book's currency
SHARE_TOLERANCE = 1e-9
PRICE_TOLERANCE = 1e-6     # share of the price; slippage is 0
WEIGHT_TOLERANCE = 0.01    # 1 point off target right after a rebalance is a warning
BACKTEST_GAP = 0.02        # paper and backtest returns more than 2 points apart is a warning


@dataclass
class PaperData:
    """One paper book's saved records; `account` None when the book has never been opened."""
    account: dict | None = None
    trades: pd.DataFrame = field(default_factory=pd.DataFrame)
    positions: pd.DataFrame = field(default_factory=pd.DataFrame)
    value: pd.DataFrame = field(default_factory=pd.DataFrame)
    holdings_history: pd.DataFrame = field(default_factory=pd.DataFrame)


def _filled(trades: pd.DataFrame) -> pd.DataFrame:
    return trades[trades["status"] == "filled"]


def ledger_cash(paper: PaperData) -> CheckResult:
    """Replaying every fill from the starting cash gives the saved cash."""
    fills = _filled(paper.trades)
    signed = fills["notional"].where(fills["side"] == "sell", -fills["notional"]) - fills["fee"]
    replayed = paper.account["start_cash"] + signed.sum()
    gap = replayed - paper.account["cash"]
    rows = pd.DataFrame([{"replayed": replayed, "saved": paper.account["cash"]}]) if abs(gap) > CASH_TOLERANCE else pd.DataFrame()
    return CheckResult.judge("ledger_cash", rows, f"cash replayed from {len(fills)} fills matches the account")


def ledger_shares(paper: PaperData) -> CheckResult:
    """Each position's shares equal its bought minus its sold shares, and nothing sold out is still listed."""
    fills = _filled(paper.trades)
    replayed = fills["shares"].where(fills["side"] == "buy", -fills["shares"]).groupby(fills["ticker"]).sum()
    replayed = replayed[replayed.abs() > SHARE_TOLERANCE]
    saved = paper.positions.set_index("ticker")["shares"] if not paper.positions.empty else pd.Series(dtype=float)
    both = pd.concat([replayed.rename("replayed"), saved.rename("saved")], axis=1).fillna(0.0)
    broken = both[(both["replayed"] - both["saved"]).abs() > SHARE_TOLERANCE].reset_index(names="ticker")
    return CheckResult.judge("ledger_shares", broken, f"all {len(both)} positions match their trades")


def account_total(paper: PaperData) -> CheckResult:
    """Cash plus shares x last price equals the saved total and the last value-history day."""
    positions_value = (paper.positions["shares"] * paper.positions["last_price"]).sum() if not paper.positions.empty else 0.0
    rebuilt = paper.account["cash"] + positions_value
    last_value = paper.value.sort_values("date")["total"].iloc[-1] if not paper.value.empty else None
    rows = []
    if abs(rebuilt - paper.account["total"]) > CASH_TOLERANCE:
        rows.append({"what": "account total", "rebuilt": rebuilt, "saved": paper.account["total"]})
    if last_value is None or abs(last_value - paper.account["total"]) > CASH_TOLERANCE:
        rows.append({"what": "last value-history day", "rebuilt": paper.account["total"], "saved": last_value})
    return CheckResult.judge("account_total", pd.DataFrame(rows), "cash + positions = account total = last day's value")


def fill_prices(trades: pd.DataFrame, prices: pd.DataFrame) -> CheckResult:
    """Every fill is at that day's stored price (slippage 0)."""
    fills = _filled(trades).assign(day=lambda f: days(f["date"]).values)
    stored = prices.assign(day=days(prices["date"]).values)[["ticker", "day", "price"]] if not prices.empty \
        else pd.DataFrame(columns=["ticker", "day", "price"])
    joined = fills.merge(stored, on=["ticker", "day"], how="left")
    off = joined["price"].isna() | ((joined["fill_price"] / joined["price"] - 1).abs() > PRICE_TOLERANCE)
    broken = joined[off][["day", "ticker", "side", "fill_price", "price"]]
    return CheckResult.judge("fill_prices", broken, f"all {len(fills)} fills at that day's stored price")


def refused_orders(trades: pd.DataFrame) -> CheckResult:
    """Orders the pretend broker refused (a warning: the book ends up off target)."""
    refused = trades[trades["status"] != "filled"][["date", "ticker", "side", "notional", "reason"]]
    return CheckResult.judge("refused_orders", refused, "no refused orders", Status.WARN)


def fees(trades: pd.DataFrame, rates: dict[str, float]) -> CheckResult:
    """Each fee is the amount times the region's rate for its side."""
    fills = _filled(trades)
    expected = fills["notional"] * fills["side"].map(rates)
    broken = fills[(fills["fee"] - expected).abs() > 1e-9 * fills["notional"].abs().clip(lower=1)][["date", "ticker", "side", "notional", "fee"]]
    return CheckResult.judge("fees", broken, f"all {len(fills)} fees at the region's rate")


def rebalance_weights(holdings_history: pd.DataFrame, targets: dict) -> CheckResult:
    """Right after each trade day, each stock is within 1 point of its target weight (a warning)."""
    rows = []
    history = holdings_history.assign(day=days(holdings_history["date"]).values) if not holdings_history.empty else holdings_history
    for day, target in targets.items():
        held = history[history["day"] == days([day]).iloc[0]].set_index("ticker")["weight"] if not history.empty else pd.Series(dtype=float)
        wanted = target.groupby("ticker")["weight"].sum()
        both = pd.concat([wanted / wanted.sum(), held], axis=1, keys=["target", "actual"]).fillna(0.0)
        off = both[(both["target"] - both["actual"]).abs() > WEIGHT_TOLERANCE]
        rows += [{"day": day, "ticker": t, **r} for t, r in off.to_dict("index").items()]
    return CheckResult.judge("rebalance_weights", pd.DataFrame(rows),
                             f"weights within 1 point of target after each of {len(targets)} trade days", Status.WARN)


def paper_vs_backtest(value: pd.DataFrame, portfolios: pd.DataFrame) -> CheckResult:
    """Over the days both cover, the paper return is within 2 points of the backtest's (a warning; eq #77)."""
    paper = value.assign(day=days(value["date"]).values).set_index("day")["total"].sort_index()
    backtest = portfolios.assign(day=days(portfolios["date"]).values).set_index("day")["weighted_return"].sort_index()
    first, last = paper.index.min(), min(paper.index.max(), backtest.index.max())
    if last <= first:
        return CheckResult("paper_vs_backtest", Status.WARN, "no days both cover yet")
    paper_return = paper[:last].iloc[-1] / paper.loc[first] - 1
    backtest_return = (1 + backtest[(backtest.index > first) & (backtest.index <= last)]).prod() - 1
    row = pd.DataFrame([{"from": first, "to": last, "paper": paper_return, "backtest": backtest_return}])
    broken = row if abs(paper_return - backtest_return) > BACKTEST_GAP else pd.DataFrame()
    return CheckResult.judge("paper_vs_backtest", broken,
                             f"paper {paper_return:+.2%} vs backtest {backtest_return:+.2%}, {first:%Y-%m-%d} to {last:%Y-%m-%d}",
                             Status.WARN)
