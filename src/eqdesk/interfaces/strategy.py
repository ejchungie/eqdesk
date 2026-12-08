"""StrategyInterface: the contract for a strategy a book runs."""
from abc import ABC, abstractmethod
from eqdesk.definitions.universe import Universe

class StrategyInterface(ABC):
    """A strategy over one universe (its nation is `universe.nation`). Subclasses supply `name`."""

    def __init__(self,universe:Universe):
        self.universe = universe

    @property
    @abstractmethod
    def name(self) -> str:
        """The strategy's name, e.g. "absolutes"."""
        ...