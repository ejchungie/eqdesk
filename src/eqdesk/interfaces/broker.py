"""BrokerInterface: the contract every broker meets (buy, sell, positions, account, history, fills)."""
from abc import ABC, abstractmethod
from eqdesk.definitions.nation import Nation
from pandas import DataFrame

class BrokerInterface(ABC):
    """A broker for one nation. Amounts are notional (money, in the nation's currency); limit is an
    optional limit price. Each method returns a DataFrame of the rows it produced or holds."""

    @property
    @abstractmethod
    def nation(self) -> Nation:
        """The market this broker trades."""
        ...

    @property
    @abstractmethod
    def broker(self) -> str:
        """The broker's name, e.g. "paper"."""
        ...

    @abstractmethod
    def buy(self,ticker,notional,limit) -> DataFrame:
        """Buy `notional` worth of `ticker`, at no more than `limit` when given. Returns the order rows."""
        ...

    @abstractmethod
    def sell(self,ticker,notional,limit) -> DataFrame:
        """Sell `notional` worth of `ticker`, at no less than `limit` when given. Returns the order rows."""
        ...

    @abstractmethod
    def positions(self) -> DataFrame:
        """The shares held now, one row per ticker."""
        ...

    @abstractmethod
    def account(self) -> DataFrame:
        """The account now: cash and total value."""
        ...

    @abstractmethod
    def history(self) -> DataFrame:
        """The account's value over time, one row per day."""
        ...

    @abstractmethod
    def fills(self, since) -> DataFrame:
        """Filled orders from this date on. A real broker can fill later or in parts, so the ledger records fills."""
        ...
