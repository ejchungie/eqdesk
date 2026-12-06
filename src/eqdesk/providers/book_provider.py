"""BookProvider: the database holding one book's results, named <strategy>_<universe>."""
from eqdesk.providers.base_provider import BaseProvider
from eqdesk.book.contracts import BookStrategy


class BookProvider(BaseProvider):
    """One book's results, by strategy and universe, e.g. <strategy>_<universe> (eq #55; was by region)."""

    def __init__(self, strategy: BookStrategy):
        super().__init__(f"{strategy.name}_{strategy.universe.name}")
