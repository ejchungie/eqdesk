"""FinancialProvider: a region's financial statements, <REGION>_financials."""
from eqdesk.data_definitions.regions import Regions
from eqdesk.providers.base_provider import BaseProvider


class FinancialProvider(BaseProvider):
    """A region's financials, e.g. UNITED_STATES_financials."""

    def __init__(self, region: Regions):
        self.region = region
        super().__init__(region.name + "_financials")
