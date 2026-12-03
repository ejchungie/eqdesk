"""Calendar days for the book checks: stored dates mix plain (Korea) and UTC (US benchmark) times of day."""
import pandas as pd


def days(dates) -> pd.Series:
    """Each date as a plain calendar day: UTC times read as UTC, then the time and zone dropped."""
    return pd.to_datetime(pd.Series(dates), utc=True).dt.tz_localize(None).dt.normalize()
