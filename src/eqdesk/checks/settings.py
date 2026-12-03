"""Book-check rules that can differ by market (eq #58; the class moved to core in eq #97).

Each desk fills one per region; the checks read it, never hard-code it.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class CheckSettings:
    daily_move_limit: float     # the largest one-day move the exchange allows (or that is believable)
    limit_is_hard: bool         # True: the exchange enforces it, so a bigger move is an error; False: only suspicious
    stale_days: int = 5         # the same price this many days in a row while held is a warning (suspensions allowed)
    statement_jump: float = 5.0  # total assets moving more than this many times quarter to quarter is a warning
    has_filing_dates: bool = True  # statements carry the date they were filed
    dividends: str = "not confirmed"  # how prices and the benchmark treat dividends: checked by hand, not by code
    excused_move_days: tuple[tuple[str, str], ...] = ()  # (YYYY-MM-DD, reason): market events daily_moves excuses
