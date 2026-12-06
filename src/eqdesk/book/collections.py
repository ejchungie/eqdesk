"""Canonical MongoDB collection names used by the desk book."""

from enum import StrEnum


class Collection(StrEnum):
    INDEX = "index"
    PRICES = "prices"
    MARKET = "market"
    TICKERS = "tickers"
    FINANCIALS = "financials"
    NORMALIZED_DATA = "normalized_data"
    ALLOCATIONS = "allocations"
    PORTFOLIOS = "portfolios"
    PERFORMANCE = "performance"
    ERRORS = "errors"
    CHECKS = "checks"
