"""Immutable aircraft model."""
from dataclasses import dataclass
from .cell import Cell


@dataclass(frozen=True, slots=True)
class Aircraft:
    """Arrival and fuel deadline in minutes from the scenario start."""

    id: str
    position: Cell
    fuel: int
    priority: int
    arrivals: tuple[float, ...] = ()
    speed: float = 1.0
