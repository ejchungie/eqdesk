"""Performance checks for one book (eq #57): can its saved allocations, portfolios and performance be trusted?

Each check takes plain frames read through the Book and returns a CheckResult; none touches a database.
Contributions are recomputed here independently from the research application, so a slip in either calculation shows.
"""
import pandas as pd

from eqdesk.checks.result import CheckResult, Status

WEIGHT_TOLERANCE = 1e-6
RETURN_TOLERANCE = 1e-9
METRIC_TOLERANCE = 1e-6
CONCENTRATION_LIMIT = 0.10  # one stock above 10% of the book is a warning


def holdings_count(allocations: pd.DataFrame, expected: int) -> CheckResult:
    """Every date holds exactly the universe's number of stocks."""
    counts = allocations.groupby("date")["ticker"].nunique().rename("holdings").reset_index()
    broken = counts[counts["holdings"] != expected]
    return CheckResult.judge("holdings_count", broken, f"{expected} stocks held on each of {len(counts)} dates")


def weights(allocations: pd.DataFrame) -> CheckResult:
    """Weights add up to 1 on every date, and none is negative or missing."""
    sums = allocations.groupby("date")["weight"].sum().rename("weight_sum").reset_index()
    off = sums[(sums["weight_sum"] - 1).abs() > WEIGHT_TOLERANCE]
    bad = allocations[allocations["weight"].isna() | (allocations["weight"] < 0)][["date", "ticker", "weight"]]
    broken = pd.concat([off, bad], ignore_index=True)
    return CheckResult.judge("weights", broken, "weights add up to 1 per date, none negative or missing")


def daily_contributions(allocations: pd.DataFrame) -> pd.Series:
    """Weight times each stock's daily return, added up per date (the first date has no return)."""
    frame = allocations.sort_values(["ticker", "date"])
    returns = frame.groupby("ticker")["price"].pct_change().fillna(0.0)
    return (returns * frame["weight"]).groupby(frame["date"]).sum().sort_index().iloc[1:]


def contributions(allocations: pd.DataFrame, portfolios: pd.DataFrame) -> CheckResult:
    """The saved daily portfolio return equals the sum of each stock's weight times its return."""
    expected = daily_contributions(allocations).rename("recomputed")
    saved = portfolios.set_index("date")["weighted_return"].rename("saved")
    both = pd.concat([expected, saved], axis=1)
    both["gap"] = (both["recomputed"] - both["saved"]).abs()
    broken = both[both["gap"].isna() | (both["gap"] > RETURN_TOLERANCE)].reset_index()
    return CheckResult.judge("contributions", broken, f"saved daily returns match weight x return on {len(both)} dates")


def recalculated_metrics(recalculated: dict, saved: dict) -> CheckResult:
    """The saved performance figures match a fresh calculation from the allocations."""
    rows = [{"metric": key, "saved": saved.get(key), "recalculated": value}
            for key, value in recalculated.items()
            if saved.get(key) is None or abs(value - saved[key]) > METRIC_TOLERANCE]
    return CheckResult.judge("recalculated_metrics", pd.DataFrame(rows),
                             f"saved {', '.join(recalculated)} match a fresh calculation")


def concentration(allocations: pd.DataFrame, limit: float = CONCENTRATION_LIMIT) -> CheckResult:
    """No single stock above `limit` of the book (a warning, not a failure): one row per stock, its largest weight."""
    heavy = allocations[allocations["weight"] > limit]
    worst = (heavy.groupby("ticker")["weight"].agg(["max", "count"])
             .rename(columns={"max": "largest_weight", "count": "days_above"}).reset_index()
             .sort_values("largest_weight", ascending=False))
    return CheckResult.judge("concentration", worst, f"no stock above {limit:.0%} of the book", failing=Status.WARN)
