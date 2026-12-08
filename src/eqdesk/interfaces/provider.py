"""ProviderInterface: hands out one named database, created on first use."""
from eqdesk.interfaces.database import DatabaseInterface
from abc import ABC, abstractmethod

class ProviderInterface(ABC):
    """Subclasses choose the database `name` and how to build it (`_create_database`).
    `database` builds it the first time it is read and returns the same one after that."""

    def __init__(self):
        self._database = None
        
    @property
    @abstractmethod
    def name(self) -> str:
        """The name of the database this provider hands out, e.g. "KR_prices"."""
        ...

    @abstractmethod
    def _create_database(self) -> DatabaseInterface:
        """Build the database object. Called once, on the first read of `database`."""
        ...

    @property
    def database(self) -> DatabaseInterface:
        """The provider's database, built on first use and reused after that."""
        if self._database is None:
            self._database = self._create_database()
        return self._database