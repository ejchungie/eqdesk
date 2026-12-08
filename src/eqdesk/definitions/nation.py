"""Nation: a market a desk can trade, with its full name and two-letter short name."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Nation:
    """A market, e.g. `Nation("SOUTH KOREA", "KR")`. Frozen, so it compares by value and can be a dict key."""

    full_name: str
    short: str
