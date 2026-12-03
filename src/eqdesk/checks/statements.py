"""Statement checks for one book (eq #58): was each statement public before the book used it, and does it look sane?

The balance-sheet factor uses a quarter's statement `factor_delay` quarters later (e.g. 4), so a
statement dated Q1 2025 drives the Q1 2026 portfolio. Comparing with published reports stays manual.
"""
import pandas as pd

from eqdesk.checks.days import days
from eqdesk.checks.result import CheckResult, Status
from eqdesk.checks.settings import CheckSettings


def _by_ticker(statements: pd.DataFrame) -> pd.DataFrame:
    frame = statements.copy()
    frame["date"] = days(frame["date"]).values
    return frame.sort_values(["ticker", "date"]).reset_index(drop=True)


def filed_before_use(statements: pd.DataFrame, factor_delay: int, settings: CheckSettings) -> CheckResult:
    """Each statement was filed on or before the day the book first used it."""
    if not settings.has_filing_dates or "filed" not in statements:
        return CheckResult("filed_before_use", Status.WARN, "not checkable: this market's statements carry no filing date")
    frame = _by_ticker(statements)
    frame["used_from"] = frame.groupby("ticker")["date"].shift(-factor_delay)
    frame["filed_on"] = pd.to_datetime(frame["filed"].astype("Int64").astype(str), format="%Y%m%d", errors="coerce")
    used = frame.dropna(subset=["used_from"])
    broken = used[used["filed_on"].isna() | (used["filed_on"] > used["used_from"])][["ticker", "date", "filed_on", "used_from"]]
    return CheckResult.judge("filed_before_use", broken, f"all {len(used)} used statements were filed before use")


def statement_jumps(statements: pd.DataFrame, settings: CheckSettings) -> CheckResult:
    """No total-assets change of more than `statement_jump` times between a stock's back-to-back quarters (a warning)."""
    frame = _by_ticker(statements)
    frame["previous"] = frame.groupby("ticker")["total_assets"].shift(1)
    ratio = frame["total_assets"] / frame["previous"]
    jump = (ratio > settings.statement_jump) | (ratio < 1 / settings.statement_jump) | (frame["total_assets"] <= 0)
    broken = frame[jump & frame["previous"].notna()][["ticker", "date", "previous", "total_assets"]]
    return CheckResult.judge("statement_jumps", broken, f"no total assets moving over {settings.statement_jump:g}x in a quarter",
                             Status.WARN)
