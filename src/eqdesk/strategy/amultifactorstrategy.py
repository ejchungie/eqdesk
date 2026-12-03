"""AMultiFactorStrategy: a strategy over several factors, combined by factorframe's composites."""
## Desk specific
from eqdesk.strategy.afactorstrategy import AFactorStrategy
from eqdesk.data_definitions.universe import Universe

## Equant Specific
from factorframe.portfolio.base_portfolio import BasePortfolio
from factorframe.utils.data_processor import DataProcessor 
from factorframe.utils.timeframe import TimeFrame
from factorframe.factor.composite.corr_composite import CorrCompositeFactor
from factorframe.factor.composite.mean_composite import MeanCompositeFactor
from factorframe.factor.composite.regression_composite import RegressionCompositeFactor

from pandas import DataFrame
import pandas as pd
from abc import abstractmethod
from typing import List
import numpy as np

class AMultiFactorStrategy(AFactorStrategy):
    """Subclass it and list the factors; timeframe, delay and memory configure the composites."""

    def __init__(self,name:str,
                portfolio:BasePortfolio,
                universe:Universe,
                timeframe:TimeFrame,
                delay:int,
                memory:int
                ):
        super().__init__(name,portfolio,universe)
        self.timeframe = timeframe
        self.delay = delay
        self.memory = memory
        
    @property
    @abstractmethod
    def factors(self) -> List:
        return []
        
    def normalize_factors(self,all_ticker_finals):
            for factor in self.factors:
                with np.errstate(invalid='ignore'):
                    normalized = all_ticker_finals.groupby("date")[factor.name].transform(
                        lambda x: (x - x.min()) / (x.max() - x.min()) if (x.max() - x.min()) != 0 else 0
                    )
                all_ticker_finals[factor.name] = normalized.fillna(0)
            return all_ticker_finals.copy()
    
    def model_calculations(self,normalized_factor_dataframe:DataFrame):
        """Runs the corr, mean and regression composites on normalized factors (plus `return`); returns
        their rows stacked, with a model_name column."""
        
        models = {
             "corr":CorrCompositeFactor(self.timeframe,self.delay,self.memory),
             "mean":MeanCompositeFactor(self.timeframe,self.delay,self.memory),
             "regression":RegressionCompositeFactor(self.timeframe,self.delay,self.memory)
        }

        model_outputs = []
        for model_name in models:
             model_class = models[model_name]
             final = model_class.calculate(normalized_factor_dataframe.copy())
             final["model_name"] = model_name
             model_outputs.append(final)
        return pd.concat(model_outputs)