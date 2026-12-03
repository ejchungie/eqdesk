"""Input checks for one book (eq #58): the right stocks, nothing skipped quietly, a benchmark that covers the book."""
import pandas as pd

from eqdesk.checks.days import days
from eqdesk.checks.result import CheckResult, Status


def dated_index_members(allocations: pd.DataFrame, index_rows: pd.DataFrame) -> CheckResult:
    """Every held stock was in that quarter's own index (no stock picked with hindsight from today's members)."""
    members = set(zip(index_rows["year"], index_rows["quarter"], index_rows["ticker"]))
    held = allocations[["year", "quarter", "ticker"]].drop_duplicates()
    broken = held[[(y, q, t) not in members for y, q, t in zip(held["year"], held["quarter"], held["ticker"])]]
    return CheckResult.judge("dated_index_members", broken, f"all {len(held)} quarter holdings were in that quarter's index")


def skipped_stocks(universe: list[str], with_prices: set[str], with_factors: set[str], errors: pd.DataFrame) -> CheckResult:
    """Universe stocks left out for missing prices or factors, and anything in the book's `errors` (warnings)."""
    rows = [{"ticker": t, "missing": "prices"} for t in universe if t not in with_prices]
    rows += [{"ticker": t, "missing": "factors"} for t in universe if t in with_prices and t not in with_factors]
    if not errors.empty:
        rows += [{"ticker": e.get("ticker"), "missing": f"error: {e.get('message', e.get('error', ''))}"}
                 for e in errors.to_dict("records")]
    return CheckResult.judge("skipped_stocks", pd.DataFrame(rows), f"none of {len(universe)} universe stocks skipped",
                             Status.WARN)


def benchmark_coverage(allocations: pd.DataFrame, market: pd.DataFrame) -> CheckResult:
    """The benchmark runs at least to the book's last day."""
    book_last = days(allocations["date"]).max()
    market_last = days(market["date"]).max() if not market.empty else None
    if market_last is not None and market_last >= book_last:
        return CheckResult("benchmark_coverage", Status.PASS, f"benchmark runs to {market_last:%Y-%m-%d}, book to {book_last:%Y-%m-%d}")
    broken = pd.DataFrame([{"book_last": book_last, "benchmark_last": market_last}])
    return CheckResult("benchmark_coverage", Status.FAIL, "benchmark ends before the book's last day", broken)
