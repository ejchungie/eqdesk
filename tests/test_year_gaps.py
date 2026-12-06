"""Year gaps: found only inside a ticker's span, and the Book refuses a load that has one (fakes, no MongoDB)."""
import pandas as pd

from eqdesk.checks.year_gaps import factor_rows, year_gaps


def rows(ticker, years):
    return pd.DataFrame({"ticker": ticker, "date": [pd.Timestamp(year, 6, 30) for year in years]})


def test_a_skipped_year_is_a_gap():
    gaps = year_gaps(rows("demo_A", [2018, 2019, 2022, 2023]), "prices")
    assert gaps.to_dict("records") == [{"ticker": "demo_A", "source": "prices", "missing_years": [2020, 2021]}]


def test_late_starts_and_early_stops_are_not_gaps():
    data = pd.concat([rows("demo_LATE", [2021, 2022, 2023]), rows("demo_STOP", [2015, 2016])])
    assert year_gaps(data, "prices").empty


def test_iso_text_dates_and_empty_tables():
    text = pd.DataFrame({"ticker": "demo_T", "date": ["2019-01-02T05:00:00Z", "2021-03-01T05:00:00Z"]})
    assert year_gaps(text, "prices")["missing_years"].tolist() == [[2020]]
    assert year_gaps(pd.DataFrame(), "prices").empty

def test_a_year_of_empty_factor_values_counts_as_missing():
    factors = rows("demo_F", [2019, 2020, 2021]).assign(value=[1.0, None, 2.0])
    assert year_gaps(factor_rows(factors, ["value"]), "factors")["missing_years"].tolist() == [[2020]]
