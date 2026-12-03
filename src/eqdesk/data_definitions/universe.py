"""The stocks a strategy holds: a region, how its stocks are ranked, the size of the index it looks at, and how many it holds."""
from dataclasses import dataclass
from enum import Enum

from eqdesk.data_definitions.regions import Regions


class UniverseType(Enum):
    """How a universe ranks its stocks (no underscores, so a universe name splits cleanly).
    Which stocks are in; how they are weighted is the portfolio's WeightingType."""
    SIZE = "size"      # by company size; no data yet
    VOLUME = "volume"  # by the prior quarter's average price x volume: the "index" collection's volume_rank
    PRICE = "price"    # by share price; no data yet


@dataclass(frozen=True)
class Universe:
    """region; index_size: the top N stocks by the universe type's rank each quarter; holdings: how many of
    them the strategy holds (None = all). name is <short>_<TYPE>_<index_size> and names the book."""
    region: Regions
    index_size: int
    universe_type: UniverseType = UniverseType.VOLUME
    holdings: int | None = None  # the same number every quarter; None holds the whole index

    @property
    def name(self) -> str:
        """Region, type and index size, e.g. <region>_<type>_<size>."""
        return f"{self.region.short}_{self.universe_type.name}_{self.index_size}"

    @property
    def number_of_holdings(self) -> int:
        return self.index_size if self.holdings is None else self.holdings
