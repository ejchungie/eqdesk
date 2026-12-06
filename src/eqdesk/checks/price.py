"""Universal price validity checks and their enum registry."""

from enum import Enum
from typing import Any

import pandas as pd

from eqdesk.checks.days import days
from eqdesk.checks.registry import CheckSpec
from eqdesk.checks.result import CheckResult


def bad_prices(allocations: pd.DataFrame) -> CheckResult:
    """No missing, zero, or negative price on a held day."""
    broken = allocations[allocations["price"].isna() | (allocations["price"] <= 0)][["date", "ticker", "price"]]
    return CheckResult.judge("bad_prices", broken, "every held price is above zero")


def missing_days(allocations: pd.DataFrame, market: pd.DataFrame) -> CheckResult:
    """Every benchmark trading day in the book's period has a book price."""
    book_days = days(allocations["date"])
    first, last = book_days.min(), book_days.max()
    market_days = days(market["date"])
    expected = set(market_days[(market_days >= first) & (market_days <= last)])
    missing = sorted(expected - set(book_days))
    return CheckResult.judge("missing_days", pd.DataFrame({"date": missing}),
                             f"book has prices on all {len(expected)} benchmark trading days")


class PriceCheck(Enum):
    """Checks that validate prices used by a book."""

    BAD_PRICES = CheckSpec("bad_prices", bad_prices)
    MISSING_DAYS = CheckSpec("missing_days", missing_days)

    def run(self, *args: Any, **kwargs: Any):
        return self.value.run(*args, **kwargs)
