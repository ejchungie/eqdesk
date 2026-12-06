"""The pretend broker and its ledger, on fixed prices and a small in-memory database."""
from datetime import datetime

import pytest

from eqdesk.brokers.book_ledger import BookLedger
from eqdesk.brokers.paper import Paper
from eqdesk.data_definitions.regions import Regions

DAY1, DAY2 = datetime(2026, 11, 2), datetime(2026, 11, 3)


class FakeDb:
    """The MongoDb methods the ledger uses."""

    def __init__(self):
        self.collections = {}

    def connect(self):
        pass

    def close(self):
        pass

    def _rows(self, name):
        return self.collections.setdefault(name, [])

    def find_one(self, name, query):
        return (self._rows(name) or [None])[0]

    def find_many(self, name):
        return list(self._rows(name))

    def insert_one(self, name, row):
        self._rows(name).append(row)

    def insert_many(self, name, rows):
        self._rows(name).extend(rows)

    def drop_collection(self, name):
        self.collections[name] = []

    def delete_many(self, name, query):
        self.collections[name] = [r for r in self._rows(name) if any(r.get(k) != v for k, v in query.items())]

    def create_index(self, name, fields):
        pass

    def upsert_by_field(self, name, field, row):
        self.delete_many(name, {field: row[field]})
        self._rows(name).append(row)


def broker(region=Regions.UNITED_STATES, cash=1000.0, database=None, **kwargs):
    ledger = BookLedger("demo_TEST", database)
    ledger.open(cash, DAY1)
    paper = Paper(region, ledger, **kwargs)
    paper.set_prices(DAY1, {"A": 10.0, "B": 20.0})
    return paper


def test_buy_fills_at_the_price_with_the_fee_on_top():
    paper = broker()
    trade = paper.buy("A", 100.0).iloc[0]
    assert (trade["status"], trade["fill_price"], trade["shares"], trade["fee"]) == ("filled", 10.0, 10.0, 0.05)
    assert paper.account().iloc[0]["cash"] == pytest.approx(899.95)


def test_cash_and_positions_add_up_after_a_buy_and_a_sell():
    paper = broker()
    paper.buy("A", 100.0)
    paper.set_prices(DAY2, {"A": 20.0})
    paper.sell("A", 100.0)
    account = paper.account().iloc[0]
    assert paper.ledger.shares("A") == pytest.approx(5.0)
    assert account["cash"] == pytest.approx(1000 - 100.05 + 99.95)
    assert account["positions_value"] == pytest.approx(100.0)
    assert account["fees_paid"] == pytest.approx(0.10)


def test_an_order_bigger_than_the_cash_is_refused_and_recorded():
    paper = broker()
    trade = paper.buy("A", 1000.0).iloc[0]  # the fee takes it over
    assert (trade["status"], trade["reason"]) == ("refused", "not enough cash")
    assert paper.account().iloc[0]["cash"] == 1000.0
    assert len(paper.history()) == 1


def test_selling_more_than_held_is_refused_and_selling_all_clears_the_position():
    paper = broker()
    paper.buy("A", 100.0)
    assert paper.sell("A", 100.01).iloc[0]["reason"] == "more than held"
    assert paper.sell("A", 100.0).iloc[0]["status"] == "filled"
    assert paper.positions().empty


def test_no_price_and_a_bad_amount_are_refused():
    paper = broker()
    assert paper.buy("Z", 100.0).iloc[0]["reason"] == "no price"
    assert paper.buy("A", 0).iloc[0]["reason"] == "amount must be above zero"


def test_limits():
    paper = broker()
    assert paper.buy("A", 100.0, limit=9.0).iloc[0]["reason"] == "limit not met"
    assert paper.buy("A", 100.0, limit=10.0).iloc[0]["status"] == "filled"
    assert paper.sell("A", 50.0, limit=11.0).iloc[0]["reason"] == "limit not met"
    assert paper.sell("A", 50.0, limit=10.0).iloc[0]["status"] == "filled"


def test_korea_charges_the_tax_on_sales_only():
    paper = broker(Regions.SOUTH_KOREA)
    assert paper.buy("A", 100.0).iloc[0]["fee"] == pytest.approx(0.015)
    assert paper.sell("A", 100.0).iloc[0]["fee"] == pytest.approx(0.215)


def test_slippage_moves_the_fill_against_us():
    paper = broker(slippage=0.01)
    assert paper.buy("A", 101.0).iloc[0]["fill_price"] == pytest.approx(10.1)
    assert paper.sell("A", 50.0).iloc[0]["fill_price"] == pytest.approx(9.9)


def test_costs_can_be_injected_for_a_desk_policy():
    paper = broker(costs={"buy": 0.0, "sell": 0.01})

    assert paper.buy("A", 100.0).iloc[0]["fee"] == 0.0


def test_fills_since_skips_earlier_and_refused_orders():
    paper = broker()
    paper.buy("A", 100.0)
    paper.set_prices(DAY2, {"A": 10.0, "B": 20.0})
    paper.buy("B", 100.0)
    paper.buy("Z", 100.0)
    assert paper.fills(DAY2)["ticker"].tolist() == ["B"]


def test_new_prices_revalue_and_a_missing_price_keeps_the_last():
    paper = broker()
    paper.buy("A", 100.0)
    paper.buy("B", 100.0)
    paper.set_prices(DAY2, {"A": 30.0})
    positions = paper.positions().set_index("ticker")
    assert positions.loc["A", "value"] == pytest.approx(300.0)
    assert positions.loc["B", "value"] == pytest.approx(100.0)
    assert positions.loc["B", "price_date"] == DAY1


def test_a_saved_book_loads_back_the_same():
    database = FakeDb()
    paper = broker(database=database)
    paper.buy("A", 100.0)
    paper.ledger.save(DAY1, benchmark=5.0)
    reloaded = BookLedger("demo_TEST", database)
    assert reloaded.load()
    assert (reloaded.cash, reloaded.shares("A"), len(reloaded.trades)) == (paper.ledger.cash, 10.0, 1)
    assert reloaded.next_order_id() == "demo_TEST-2"


def test_a_second_save_on_a_date_replaces_it_and_trades_are_not_repeated():
    database = FakeDb()
    paper = broker(database=database)
    paper.buy("A", 100.0)
    paper.ledger.save(DAY1)
    paper.ledger.save(DAY1)
    assert len(database.collections["trades"]) == 1
    assert len(database.collections["holdings_history"]) == 1
    assert len(database.collections["value_history"]) == 1


def test_a_book_never_saved_says_so():
    assert not BookLedger("demo_TEST", FakeDb()).load()
