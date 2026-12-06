"""Independent tests for eqdesk's universal check registries."""

from datetime import datetime, timedelta

import pandas as pd

from eqdesk.checks import AllocationCheck, LedgerCheck, PriceCheck
from eqdesk.checks.result import CheckDocument, CheckRenderer, Status
from eqdesk.checks.ledger import PaperData


def allocations():
    start = datetime(2026, 1, 1)
    return pd.DataFrame({
        "date": [start, start, start + timedelta(days=1), start + timedelta(days=1)],
        "ticker": ["A", "B", "A", "B"],
        "price": [10.0, 20.0, 11.0, 19.0],
        "weight": [0.5, 0.5, 0.5, 0.5],
    })


def test_allocation_enum_runs_atomic_checks():
    data = allocations()

    holdings = AllocationCheck.HOLDINGS_COUNT.run(data, 2)
    weights = AllocationCheck.WEIGHTS.run(data)

    assert holdings.status is Status.PASS
    assert weights.status is Status.PASS


def test_price_enum_runs_atomic_checks():
    data = allocations()
    market = pd.DataFrame({"date": data["date"].unique()})

    result = PriceCheck.BAD_PRICES.run(data)
    coverage = PriceCheck.MISSING_DAYS.run(data, market)

    assert result.status is Status.PASS
    assert coverage.status is Status.PASS


def test_ledger_enum_runs_atomic_checks():
    paper = PaperData(
        account={"start_cash": 1000.0, "cash": 1000.0, "total": 1000.0},
        trades=pd.DataFrame(columns=["status", "notional", "side", "fee", "shares", "ticker"]),
        positions=pd.DataFrame(columns=["ticker", "shares", "last_price"]),
        value=pd.DataFrame(columns=["date", "total"]),
    )

    assert LedgerCheck.CASH.run(paper).status is Status.PASS
    assert LedgerCheck.SHARES.run(paper).status is Status.PASS


def test_result_persistence_and_rendering_are_separate_services():
    result = AllocationCheck.WEIGHTS.run(allocations())

    document = CheckDocument.from_result(result)

    assert document.to_dict()["name"] == "weights"
    assert CheckRenderer.line(result).startswith("PASS")
