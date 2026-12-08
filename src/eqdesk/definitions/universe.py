"""Universe: the pool of stocks a strategy picks from, by nation and size."""
from dataclasses import dataclass
from eqdesk.definitions.nation import Nation

@dataclass(frozen=True)
class Universe:
    """A nation's stocks and how many of them the strategy looks at (`universe_size`), e.g. `Universe(korea, 40)`."""

    nation: Nation
    universe_size: int 
