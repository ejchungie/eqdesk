from dataclasses import FrozenInstanceError

import pytest

from eqdesk.definitions.check import Check, CheckStatus


def test_to_dict_saves_status_as_plain_text():
    check = Check("weights", CheckStatus.WARN, "weights add up to 1")

    assert check.to_dict() == {"name": "weights", "status": "warn", "message": "weights add up to 1"}


@pytest.mark.parametrize("status", list(CheckStatus))
def test_round_trip_through_dict(status):
    check = Check("fees", status, "all fees at the configured rate")

    assert Check.from_dict(check.to_dict()) == check


def test_from_dict_reads_status_into_enum():
    check = Check.from_dict({"name": "fees", "status": "fail", "message": "2 broken"})

    assert check.status is CheckStatus.FAIL


def test_from_dict_rejects_unknown_status():
    with pytest.raises(ValueError):
        Check.from_dict({"name": "fees", "status": "maybe", "message": ""})


def test_check_is_frozen():
    check = Check("fees", CheckStatus.PASS, "ok")

    with pytest.raises(FrozenInstanceError):
        check.status = CheckStatus.FAIL


def test_status_values():
    assert [status.value for status in CheckStatus] == ["pass", "warn", "fail", "accepted"]
