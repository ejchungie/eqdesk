"""Default paper-trading cost assumptions by region."""

from eqdesk.data_definitions.regions import Regions


COSTS = {
    Regions.UNITED_STATES: {"buy": 0.0005, "sell": 0.0005},
    Regions.SOUTH_KOREA: {"buy": 0.00015, "sell": 0.00015 + 0.002},
    Regions.CHINA: {"buy": 0.00025, "sell": 0.00025 + 0.0005},
    Regions.JAPAN: {"buy": 0.0005, "sell": 0.0005},
}
