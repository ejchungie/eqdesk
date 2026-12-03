"""Price checks for one book (eq #58), on the prices the book actually used (its allocations).

A move or a repeat counts only between two days the stock was held back to back, so a stock that leaves the
book and comes back later is never compared across the gap.
"""
import pandas as pd

from eqdesk.checks.days import days
from eqdesk.checks.result import CheckResult, Status
from eqdesk.checks.settings import CheckSettings


def held_days(allocations: pd.DataFrame) -> pd.DataFrame:
    """date (day only), ticker, price, sorted, with `back_to_back`: the row before is the same stock on the book's previous day."""
    frame = allocations[["date", "ticker", "price"]].copy()
    frame["date"] = days(frame["date"]).values
    day_number = {day: i for i, day in enumerate(sorted(frame["date"].unique()))}
    frame = frame.sort_values(["ticker", "date"]).reset_index(drop=True)
    frame["day"] = frame["date"].map(day_number)
    frame["back_to_back"] = frame.groupby("ticker")["day"].diff().eq(1)
    return frame


def bad_prices(allocations: pd.DataFrame) -> CheckResult:
    """No missing, zero or negative price on a held day."""
    broken = allocations[allocations["price"].isna() | (allocations["price"] <= 0)][["date", "ticker", "price"]]
    return CheckResult.judge("bad_prices", broken, "every held price is above zero")


def missing_days(allocations: pd.DataFrame, market: pd.DataFrame) -> CheckResult:
    """Every benchmark trading day between the book's first and last day has the book's prices."""
    book_days = days(allocations["date"])
    first, last = book_days.min(), book_days.max()
    market_days = days(market["date"])
    expected = set(market_days[(market_days >= first) & (market_days <= last)])
    missing = sorted(expected - set(book_days))
    return CheckResult.judge("missing_days", pd.DataFrame({"date": missing}),
                             f"book has prices on all {len(expected)} benchmark trading days")


def daily_moves(allocations: pd.DataFrame, settings: CheckSettings) -> CheckResult:
    """No one-day move beyond the market's limit (a failure where the exchange enforces it, else a warning)."""
    frame = held_days(allocations)
    frame["move"] = frame.groupby("ticker")["price"].pct_change()
    beyond = frame["move"].abs() > settings.daily_move_limit + 1e-6  # a move of exactly the limit (limit-up) is allowed
    broken = frame[frame["back_to_back"] & beyond][["date", "ticker", "price", "move"]]
    reasons = dict(settings.excused_move_days)  # whole-market event days (data_definitions/market_events.py)
    excused = broken["date"].dt.strftime("%Y-%m-%d").isin(reasons)
    failing = Status.FAIL if settings.limit_is_hard else Status.WARN
    result = CheckResult.judge("daily_moves", broken[~excused], f"no one-day move beyond {settings.daily_move_limit:.0%}",
                               failing)
    if excused.any():
        result.note = "; ".join(f"{len(rows)} excused on {day} ({', '.join(rows['ticker'])}): {reasons[day]}"
                                for day, rows in broken[excused].groupby(broken["date"].dt.strftime("%Y-%m-%d")))
    return result


def stale_prices(allocations: pd.DataFrame, settings: CheckSettings) -> CheckResult:
    """No stock held at the very same price for `stale_days` days in a row (a warning: suspensions are allowed)."""
    frame = held_days(allocations)
    same = frame["back_to_back"] & frame.groupby("ticker")["price"].diff().eq(0)
    run_start = (~same).cumsum()  # a new run whenever the price changes or the holding breaks
    runs = frame.assign(run=run_start).groupby(["ticker", "run"]).agg(first=("date", "min"), last=("date", "max"),
                                                                       days=("date", "size"), price=("price", "first"))
    broken = runs[runs["days"] >= settings.stale_days].reset_index().drop(columns="run")
    return CheckResult.judge("stale_prices", broken, f"no price unchanged {settings.stale_days}+ days in a row",
                             Status.WARN)
