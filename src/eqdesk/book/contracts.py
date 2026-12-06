"""Small interfaces shared by the desk's book infrastructure."""

from typing import Protocol

from eqdesk.data_definitions.regions import Regions


class UniverseLike(Protocol):
    """The universe fields required by generic desk infrastructure."""

    name: str
    region: Regions
    index_size: int
    number_of_holdings: int


class BookStrategy(Protocol):
    """The strategy information needed by a desk book.

    The desk deliberately knows nothing about factors. A consuming product may
    provide a richer strategy implementation and a specialized Book.
    """

    name: str
    universe: UniverseLike
