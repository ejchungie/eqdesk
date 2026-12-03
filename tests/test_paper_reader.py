from datetime import datetime

import pytest

from eqdesk.brokers.paper_reader import PaperReader
from tests.test_paper import FakeDb


def book(value_rows, benchmark_missing=False):
    db = FakeDb()
    db.collections["account"] = [{"_id": 1, "book": "b", "start_date": datetime(2026, 11, 4), "start_cash": 1000.0,
                                  "cash": 10.0, "fees_paid": 1.0, "positions_value": 1090.0, "total": 1100.0}]
    db.collections["value_history"] = [{"date": d, "total": t, "benchmark": None if benchmark_missing else b} for d, t, b in value_rows]
    db.collections["positions"] = [
        {"ticker": "A", "shares": 1, "avg_cost": 1, "last_price": 2, "price_date": datetime(2026, 11, 14), "value": 2, "weight": 0.2},
        {"ticker": "B", "shares": 1, "avg_cost": 1, "last_price": 8, "price_date": datetime(2026, 11, 13), "value": 8, "weight": 0.8}]
    return PaperReader("b", db)


ROWS = [(datetime(2026, 11, 14), 1100.0, 55.0), (datetime(2026, 11, 4), 1000.0, 50.0)]


def test_value_starts_book_and_benchmark_at_100_in_date_order():
    value = book(ROWS).value()
    assert list(value["book_index"]) == [100.0, pytest.approx(110.0)]
    assert list(value["benchmark_index"]) == [100.0, pytest.approx(110.0)]


def test_summary_return_vs_benchmark_and_latest_price_date():
    summary = book(ROWS).summary()
    assert summary["return"] == pytest.approx(0.10)
    assert summary["vs_benchmark"] == pytest.approx(0.0)
    assert summary["price_date"] == datetime(2026, 11, 14)


def test_missing_benchmark_gives_no_comparison():
    summary = book(ROWS, benchmark_missing=True).summary()
    assert summary["vs_benchmark"] is None


def test_positions_heaviest_first_and_no_mongo_ids():
    reader = book(ROWS)
    assert list(reader.positions()["ticker"]) == ["B", "A"]
    assert "_id" not in reader.account()


def test_best_and_worst_by_gain_since_bought():
    performers = book(ROWS).performers()  # A: 1 -> 2 (+100%), B: 1 -> 8 (+700%)
    assert performers["best"]["ticker"] == "B" and performers["best"]["gain"] == pytest.approx(7.0)
    assert performers["worst"]["ticker"] == "A" and performers["worst"]["gain"] == pytest.approx(1.0)


def test_a_book_never_saved():
    reader = PaperReader("empty", FakeDb())
    assert reader.summary() is None and reader.performers() is None
    assert reader.value().empty and reader.trades().empty
