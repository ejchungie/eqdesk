"""PriceProvider: a region's prices database, <REGION>_prices (prices, index, market, tickers)."""
from eqdesk.data_definitions.regions import Regions
from eqdesk.providers.base_provider import BaseProvider


class PriceProvider(BaseProvider):
    """A region's prices, e.g. UNITED_STATES_prices."""

    def __init__(self, region: Regions):
        self.region = region
        super().__init__(region.name + "_prices")
