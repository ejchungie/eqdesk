"""Small interfaces shared by the desk's book infrastructure."""

from typing import Protocol


class BookStrategy(Protocol):
    """The strategy information needed by a desk book.

    The desk deliberately knows nothing about factors. A consuming product may
    provide a richer strategy implementation and a specialized Book.
    """

    name: str
    universe: object
