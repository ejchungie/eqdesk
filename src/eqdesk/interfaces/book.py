"""Book: the contract for a desk book, which runs one strategy."""
from abc import ABC, abstractmethod
from eqdesk.interfaces.strategy import StrategyInterface

class Book(ABC):
    """A desk book built on one strategy. Subclasses supply `name`."""

    def __init__(self, strategy: StrategyInterface):
        self.strategy = strategy

    @property
    @abstractmethod
    def name(self) -> str:
        """The book's name, which identifies its saved data."""
        ...
        
