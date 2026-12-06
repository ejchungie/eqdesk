"""Universal allocation checks and their enum registry."""

from enum import Enum
from typing import Any

import pandas as pd

from eqdesk.checks.registry import CheckSpec
from eqdesk.checks.result import CheckResult

WEIGHT_TOLERANCE = 1e-6
RETURN_TOLERANCE = 1e-9


def holdings_count(allocations: pd.DataFrame, expected: int) -> CheckResult:
    """Every date holds exactly the expected number of securities."""
    counts = allocations.groupby("date")["ticker"].nunique().rename("holdings").reset_index()
    broken = counts[counts["holdings"] != expected]
    return CheckResult.judge("holdings_count", broken, f"{expected} stocks held on each of {len(counts)} dates")


def weights(allocations: pd.DataFrame) -> CheckResult:
    """Weights add up to one on every date and contain no negative or missing values."""
    sums = allocations.groupby("date")["weight"].sum().rename("weight_sum").reset_index()
    off = sums[(sums["weight_sum"] - 1).abs() > WEIGHT_TOLERANCE]
    bad = allocations[allocations["weight"].isna() | (allocations["weight"] < 0)][["date", "ticker", "weight"]]
    return CheckResult.judge("weights", pd.concat([off, bad], ignore_index=True),
                             "weights add up to 1 per date, none negative or missing")


def daily_contributions(allocations: pd.DataFrame) -> pd.Series:
    """Return each date's sum of weight times security return."""
    frame = allocations.sort_values(["ticker", "date"])
    returns = frame.groupby("ticker")["price"].pct_change().fillna(0.0)
    return (returns * frame["weight"]).groupby(frame["date"]).sum().sort_index().iloc[1:]


def contributions(allocations: pd.DataFrame, portfolios: pd.DataFrame) -> CheckResult:
    """Saved daily portfolio returns match independently recomputed contributions."""
    expected = daily_contributions(allocations).rename("recomputed")
    saved = portfolios.set_index("date")["weighted_return"].rename("saved")
    both = pd.concat([expected, saved], axis=1)
    both["gap"] = (both["recomputed"] - both["saved"]).abs()
    broken = both[both["gap"].isna() | (both["gap"] > RETURN_TOLERANCE)].reset_index()
    return CheckResult.judge("contributions", broken,
                             f"saved daily returns match weight x return on {len(both)} dates")


class AllocationCheck(Enum):
    """Checks that validate a constructed portfolio's allocations."""

    HOLDINGS_COUNT = CheckSpec("holdings_count", holdings_count)
    WEIGHTS = CheckSpec("weights", weights)
    CONTRIBUTIONS = CheckSpec("contributions", contributions)

    def run(self, *args: Any, **kwargs: Any):
        return self.value.run(*args, **kwargs)
