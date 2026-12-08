"""MongoDb against a stand-in client: what it sends to pymongo and what it returns. No server needed."""
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from pymongo import ASCENDING, DESCENDING, errors

from eqdesk.database import mongodb
from eqdesk.database.mongodb import MongoDb


@pytest.fixture
def db():
    database = MongoDb("KR_prices")
    database.client = MagicMock()
    return database


def collection(db, name="prices"):
    return db.client["KR_prices"][name]


def test_name_and_defaults():
    database = MongoDb("KR_prices")

    assert database.name == "KR_prices"
    assert (database.host, database.port, database.uri, database.live) == ("localhost", 27017, "", False)


def test_connect_local_uses_host_and_port(monkeypatch):
    client = MagicMock()
    factory = MagicMock(return_value=client)
    monkeypatch.setattr(mongodb, "MongoClient", factory)

    database = MongoDb("KR_prices", host="db", port=1234)
    database.connect()

    factory.assert_called_once_with(host="db", port=1234, serverSelectionTimeoutMS=2000)
    client.server_info.assert_called_once()
    assert database.client is client


def test_connect_live_uses_uri(monkeypatch):
    factory = MagicMock()
    monkeypatch.setattr(mongodb, "MongoClient", factory)

    MongoDb("KR_prices", uri="mongodb+srv://example", live=True).connect()

    factory.assert_called_once_with("mongodb+srv://example")


def test_connect_reraises_when_server_unreachable(monkeypatch):
    client = MagicMock()
    client.server_info.side_effect = errors.ServerSelectionTimeoutError("down")
    monkeypatch.setattr(mongodb, "MongoClient", MagicMock(return_value=client))

    with pytest.raises(errors.ServerSelectionTimeoutError):
        MongoDb("KR_prices").connect()


def test_insert_one_returns_id_as_text(db):
    collection(db).insert_one.return_value = SimpleNamespace(inserted_id=7)

    assert db.insert_one("prices", {"ticker": "A"}) == "7"
    collection(db).insert_one.assert_called_once_with({"ticker": "A"})


def test_insert_many_returns_ids_as_text(db):
    collection(db).insert_many.return_value = SimpleNamespace(inserted_ids=[1, 2])

    assert db.insert_many("prices", [{"a": 1}, {"a": 2}]) == ["1", "2"]


def test_insert_many_skips_empty_list(db):
    assert db.insert_many("prices", []) == []
    collection(db).insert_many.assert_not_called()


def test_upsert_by_field_matches_on_that_field(db):
    collection(db).update_one.return_value = SimpleNamespace(acknowledged=True)

    assert db.upsert_by_field("account", "book", {"book": "KR_40", "cash": 10}) is True
    collection(db).update_one.assert_called_once_with(
        {"book": "KR_40"}, {"$set": {"book": "KR_40", "cash": 10}}, upsert=True)


def test_find_unique_values_defaults_to_empty_filter(db):
    collection(db).distinct.return_value = ["A", "B"]

    assert db.find_unique_values("prices", "ticker") == ["A", "B"]
    collection(db).distinct.assert_called_once_with("ticker", filter={})


def test_find_one_hides_id(db):
    db.find_one("prices", {"ticker": "A"})

    collection(db).find_one.assert_called_once_with({"ticker": "A"}, {"_id": 0})


def test_find_many_hides_id_and_applies_limit(db):
    collection(db).find.return_value.limit.return_value = iter([{"a": 1}])

    assert db.find_many("prices", limit=5) == [{"a": 1}]
    collection(db).find.assert_called_once_with({}, {"_id": 0})
    collection(db).find.return_value.limit.assert_called_once_with(5)


def test_last_document_sorts_descending_and_takes_one(db):
    cursor = collection(db).find.return_value.sort.return_value.limit
    cursor.return_value = iter([{"date": 2}])

    assert db.last_document("prices", "date") == {"date": 2}
    collection(db).find.return_value.sort.assert_called_once_with("date", DESCENDING)
    cursor.assert_called_once_with(1)


def test_last_document_none_when_empty(db):
    collection(db).find.return_value.sort.return_value.limit.return_value = iter([])

    assert db.last_document("prices", "date") is None


@pytest.mark.parametrize("descending, direction", [(False, ASCENDING), (True, DESCENDING)])
def test_create_index_uses_one_direction_for_all_fields(db, descending, direction):
    collection(db).create_index.return_value = "ticker_date"

    name = db.create_index("prices", ["ticker", "date"], unique=True, name="ticker_date", descending=descending)

    assert name == "ticker_date"
    collection(db).create_index.assert_called_once_with(
        [("ticker", direction), ("date", direction)], unique=True, name="ticker_date")


def test_delete_many_returns_count(db):
    collection(db).delete_many.return_value = SimpleNamespace(deleted_count=3)

    assert db.delete_many("prices", {"ticker": "A"}) == 3


def test_drop_collection(db):
    assert db.drop_collection("prices") is True
    db.client["KR_prices"].drop_collection.assert_called_once_with("prices")


def test_drop_collection_false_on_error(db):
    db.client["KR_prices"].drop_collection.side_effect = RuntimeError("no")

    assert db.drop_collection("prices") is False


def test_clear_database(db):
    assert db.clear_database() is True
    db.client.drop_database.assert_called_once_with("KR_prices")


def test_clear_database_false_on_error(db):
    db.client.drop_database.side_effect = RuntimeError("no")

    assert db.clear_database() is False


def test_close_closes_client(db):
    db.close()

    db.client.close.assert_called_once()


def test_close_before_connect_is_safe():
    MongoDb("KR_prices").close()
