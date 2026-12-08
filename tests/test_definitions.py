from dataclasses import FrozenInstanceError

import pytest

from eqdesk.definitions.nation import Nation
from eqdesk.definitions.universe import Universe

KOREA = Nation("SOUTH KOREA", "KR")


def test_nation_fields():
    assert KOREA.full_name == "SOUTH KOREA"
    assert KOREA.short == "KR"


def test_nations_compare_by_value():
    assert Nation("SOUTH KOREA", "KR") == KOREA
    assert Nation("UNITED STATES", "US") != KOREA


def test_nation_is_frozen_and_hashable():
    with pytest.raises(FrozenInstanceError):
        KOREA.short = "XX"
    assert {KOREA: 1}[Nation("SOUTH KOREA", "KR")] == 1


def test_universe_fields():
    universe = Universe(KOREA, 40)

    assert universe.nation is KOREA
    assert universe.universe_size == 40


def test_universe_is_frozen():
    universe = Universe(KOREA, 40)

    with pytest.raises(FrozenInstanceError):
        universe.universe_size = 100
