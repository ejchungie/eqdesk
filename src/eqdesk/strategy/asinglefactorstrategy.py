"""ASingleFactorStrategy: a strategy over one SingleFactor."""
## Desk specific
from eqdesk.strategy.afactorstrategy import AFactorStrategy
from eqdesk.data_definitions.universe import Universe

## Equant Specific
from factorframe.portfolio.base_portfolio import BasePortfolio
from factorframe.utils.timeframe import TimeFrame
from factorframe.factor.single_factor import SingleFactor
from abc import abstractmethod
from typing import List
import numpy as np

class ASingleFactorStrategy(AFactorStrategy):
    """Subclass it and set `factor` (a factorframe SingleFactor instance)."""

    def __init__(self,name:str,
                portfolio:BasePortfolio,
                universe:Universe,
                timeframe:TimeFrame,
                ):
        super().__init__(name,portfolio,universe)
        self.timeframe = timeframe

    @property
    @abstractmethod
    def factor(self) -> SingleFactor:
        ...

    @property
    def factors(self) -> List:
        return [self.factor]

    def normalize_factors(self,all_ticker_finals):
        with np.errstate(invalid='ignore'):
            normalized = all_ticker_finals.groupby("date")[self.factor.name].transform(
                lambda x: (x - x.min()) / (x.max() - x.min()) if (x.max() - x.min()) != 0 else 0
            )
        all_ticker_finals[self.factor.name] = normalized.fillna(0)
        return all_ticker_finals.copy()