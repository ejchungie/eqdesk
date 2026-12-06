"""Shared value objects for enum-backed check registries."""

from dataclasses import dataclass
from typing import Any, Callable


@dataclass(frozen=True)
class CheckSpec:
    """An immutable check name and its executable strategy."""

    name: str
    function: Callable[..., Any]

    def run(self, *args: Any, **kwargs: Any):
        return self.function(*args, **kwargs)
