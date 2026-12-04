"""Year gaps: a ticker with no data for a whole year between its first and last year (late starts and early stops aren't gaps)."""
import pandas as pd

from eqdesk.checks.days import days

GAP_COLUMNS = ["ticker", "source", "missing_years"]


class YearGapError(ValueError):
    """A book was about to load a ticker whose prices or factors skip a year."""

    def __init__(self, gaps: pd.DataFrame):
        self.gaps = gaps
        lines = [f"{row.ticker} {row.source}: no data in {', '.join(map(str, row.missing_years))}" for row in gaps.itertuples()]
        super().__init__(f"{len(gaps)} year gap(s): " + "; ".join(lines))


def missing_years(years) -> list[int]:
    """The years between the first and the last that have no data."""
    present = {int(year) for year in years}
    return [year for year in range(min(present), max(present) + 1) if year not in present] if present else []


def year_gaps(rows: pd.DataFrame, source: str) -> pd.DataFrame:
    """One row per ticker with a year gap in `rows` (columns ticker and date): ticker, source, missing_years."""
    if rows.empty:
        return pd.DataFrame(columns=GAP_COLUMNS)
    years = pd.DataFrame({"ticker": rows["ticker"].to_numpy(), "year": days(rows["date"]).dt.year.to_numpy()})
    found = [{"ticker": ticker, "source": source, "missing_years": gap}
             for ticker, group in years.groupby("ticker") if (gap := missing_years(group["year"]))]
    return pd.DataFrame(found, columns=GAP_COLUMNS)


def factor_rows(factors: pd.DataFrame, factor_names: list[str]) -> pd.DataFrame:
    """The rows (ticker, date) with at least one factor value: a year of empty values counts as missing."""
    names = [name for name in factor_names if name in factors]
    if factors.empty or not names:
        return pd.DataFrame(columns=["ticker", "date"])
    return factors.loc[factors[names].notna().any(axis=1), ["ticker", "date"]]
