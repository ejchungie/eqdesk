"""Who is in the index each quarter, using only what was known when the quarter began."""
import pandas as pd
from pandas import DataFrame

from factorframe.utils.data_processor import DataProcessor

PERIOD = ["year", "quarter"]


def _with_period(data: DataFrame) -> DataFrame:
    return DataProcessor.extract_calendar_horizons(data).drop(columns=["week", "month"])


def quarterly_members(index: DataFrame, factors: DataFrame, size: int, holdings: int) -> DataFrame:
    """Exactly `holdings` tickers per quarter. The index is up to `size` tickers with a factor that quarter
    that have already reached the top `size`, best volume_rank first; the largest factors in it are held.
    Fewer than `holdings` means the dataset is wrong: stop."""
    scored = _with_period(factors.dropna(subset=["factor"]))[PERIOD + ["ticker", "factor"]].drop_duplicates(PERIOD + ["ticker"])
    rows = index[PERIOD + ["ticker", "volume_rank"]].copy()
    rows["period"] = rows["year"] * 4 + rows["quarter"]
    first_in_top = rows[rows["volume_rank"] <= size].groupby("ticker")["period"].min().rename("first_in_top")
    rows = rows.join(first_in_top, on="ticker")
    eligible = rows[rows["period"] >= rows["first_in_top"]].merge(scored, on=PERIOD + ["ticker"])
    in_index = eligible.sort_values(PERIOD + ["volume_rank", "ticker"]).groupby(PERIOD).head(size)
    members = (in_index.sort_values(PERIOD + ["factor", "ticker"], ascending=[True, True, False, True])
               .groupby(PERIOD).head(holdings)[PERIOD + ["ticker", "volume_rank"]].reset_index(drop=True))
    counts = members.groupby(PERIOD)["ticker"].count().reindex(
        pd.MultiIndex.from_frame(scored[PERIOD].drop_duplicates()), fill_value=0)
    short = counts[counts < holdings]
    if not short.empty:
        raise ValueError(f"Universe can't hold {holdings} stocks; check the dataset. Short quarters: {short.to_dict()}")
    return members


def members_only(factors: DataFrame, members: DataFrame) -> DataFrame:
    """The factor rows of each quarter's members, with the original columns."""
    return _with_period(factors).merge(members[PERIOD + ["ticker"]], on=PERIOD + ["ticker"])[list(factors.columns)]


def held_prices(prices: DataFrame, members: DataFrame) -> DataFrame:
    """One row per member per trading day of its quarter. A day with no price (a suspended stock)
    keeps the last known price with zero volume, so its return that day is 0."""
    known = _with_period(prices)[PERIOD + ["date", "ticker", "price", "volume"]]
    known["date"] = pd.to_datetime(known["date"], utc=True)  # US dates are stored as text
    known = known.sort_values("date")
    calendar = known[PERIOD + ["date"]].drop_duplicates()
    held = members.merge(calendar, on=PERIOD).sort_values("date")
    held = pd.merge_asof(held, known[["date", "ticker", "price"]], on="date", by="ticker")
    if held["price"].isna().any():
        missing = sorted(held.loc[held["price"].isna(), "ticker"].unique())
        raise ValueError(f"Members with no earlier price; check the dataset: {missing}")
    held = held.merge(known[["date", "ticker", "volume"]], on=["date", "ticker"], how="left")
    held["volume"] = held["volume"].fillna(0).astype("int64")
    return held
