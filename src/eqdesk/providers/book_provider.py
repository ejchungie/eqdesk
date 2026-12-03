"""BookProvider: the database holding one book's results, named <strategy>_<universe>."""
from eqdesk.providers.base_provider import BaseProvider
from eqdesk.strategy.afactorstrategy import AFactorStrategy


class BookProvider(BaseProvider):
    """One book's results, by strategy and universe, e.g. <strategy>_<universe> (eq #55; was by region)."""

    def __init__(self, strategy: AFactorStrategy):
        super().__init__(f"{strategy.name}_{strategy.universe.name}")
