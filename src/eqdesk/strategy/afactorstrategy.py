from eqdesk.data_definitions.universe import Universe
from eqdesk.strategy.constituents import held_prices, members_only, quarterly_members

from factorframe.portfolio.base_portfolio import BasePortfolio
from factorframe.backtest.backtest import Backtest

from pandas import DataFrame
from abc import ABC, abstractmethod
from typing import List

class AFactorStrategy(ABC):

    def __init__(self,name:str,
                portfolio:BasePortfolio,
                universe:Universe
                ):
        self.portfolio = portfolio
        self.name = name
        self.universe = universe  # the region and number of holdings the strategy picks from

    @property
    @abstractmethod
    def factors(self) -> List:
        """The equity factors the strategy reads."""
        ...

    @abstractmethod
    def normalize_factors(self,all_ticker_finals) -> DataFrame:
        ...

    def strategy_specific(self,data:DataFrame,prices:DataFrame,index:DataFrame) ->  tuple[DataFrame,DataFrame]:
        members = quarterly_members(index,data,self.universe.index_size,self.universe.number_of_holdings)
        return members_only(data,members), held_prices(prices,members)
    
    def historical_performance(self,data:DataFrame,prices:DataFrame,index:DataFrame):
        data, prices = self.strategy_specific(data,prices,index)
        bt = Backtest(self.portfolio)
        simulation = bt.execute(data,prices)
        # weights are set once a quarter: rescale so each quarter's members add up to 1, counting each stock once
        period = ["year","quarter"]
        totals = simulation.drop_duplicates(period+["ticker"]).groupby(period)["weight"].sum().rename("quarter_total")
        simulation = simulation.join(totals,on=period)
        simulation["weight"] = simulation["weight"] / simulation["quarter_total"]
        return simulation.drop(columns="quarter_total")

    def recommendations(self,data:DataFrame,prices:DataFrame):
        bt = Backtest(self.portfolio)
        simulation = bt.execute(data,prices)
        return simulation[simulation["date"]==simulation["date"].max()]
    