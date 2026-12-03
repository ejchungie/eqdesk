"""Estimated cost per unit traded, by region (assumptions, stated in the report for the US, Korea and China)."""
from eqdesk.data_definitions.regions import Regions

COSTS = {
    Regions.UNITED_STATES: {"buy": 0.0005, "sell": 0.0005},  # fees and spread, each way
    Regions.SOUTH_KOREA: {"buy": 0.00015, "sell": 0.00015 + 0.002},  # broker fee each way + securities transaction tax on sales
    Regions.CHINA: {"buy": 0.00025, "sell": 0.00025 + 0.0005},  # broker fee each way + stamp duty on sales (rate since Aug 2023)
    Regions.JAPAN: {"buy": 0.0005, "sell": 0.0005},  # Claude's placeholder (2026-11-06), the US rate: not researched
}
