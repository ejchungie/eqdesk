"""FactorProvider: a region's factor database, <REGION>_factors (one collection per factor)."""
from eqdesk.data_definitions.regions import Regions
from eqdesk.providers.base_provider import BaseProvider


class FactorProvider(BaseProvider):
    """A region's factors, e.g. UNITED_STATES_factors."""

    def __init__(self, region: Regions):
        self.region = region
        super().__init__(region.name + "_factors")
