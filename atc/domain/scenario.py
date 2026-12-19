"""Immutable scenario model."""
from dataclasses import dataclass
from .aircraft import Aircraft
from .grid import Grid
from .runway import Runway


@dataclass(frozen=True, slots=True)
class Scenario:
    """Common input for the route and landing experiments."""

    grid: Grid
    runways: tuple[Runway, ...]
    aircraft: tuple[Aircraft, ...]
