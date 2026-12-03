"""BaseBroker: the contract every broker meets (buy, sell, positions, account, history, fills)."""
from abc import ABC, abstractmethod
from eqdesk.data_definitions.regions import Regions
from pandas import DataFrame

class BaseBroker(ABC):
    """A broker for one region. Amounts are notional (money, in the region's currency); limit is an
    optional limit price. Each method returns a DataFrame of the rows it produced or holds."""

    @property
    @abstractmethod
    def region(self) -> Regions:
        ...
    
    @property
    @abstractmethod
    def broker(self) -> str:
        ...
    
    @abstractmethod
    def buy(self,ticker,notional,limit) -> DataFrame:
        ...
    
    @abstractmethod
    def sell(self,ticker,notional,limit) -> DataFrame:
        ...
    
    @abstractmethod
    def positions(self) -> DataFrame:
        ...
    
    @abstractmethod
    def account(self) -> DataFrame:
        ...
    
    @abstractmethod
    def history(self) -> DataFrame:
        ...

    @abstractmethod
    def fills(self, since) -> DataFrame:
        """Filled orders from this date on. A real broker can fill later or in parts, so the ledger records fills."""
        ...
