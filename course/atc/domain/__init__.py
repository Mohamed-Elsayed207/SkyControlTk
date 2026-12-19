"""Immutable experiment inputs. Coordinates are column, row."""
from dataclasses import dataclass
from typing import Iterator

from atc.config import DIRECTIONS


@dataclass(frozen=True, slots=True)
class Cell:
    """A grid coordinate."""

    x: int
    y: int

    def distance(self, other: "Cell") -> int:
        """Return the Manhattan distance to another cell."""
        return abs(self.x - other.x) + abs(self.y - other.y)


@dataclass(frozen=True, slots=True)
class Grid:
    """Square grid with impassable cells."""

    size: int
    blocked: frozenset[Cell]

    def valid(self, cell: Cell) -> bool:
        """Check bounds and occupancy."""
        return (0 <= cell.x < self.size and 0 <= cell.y < self.size
                and cell not in self.blocked)

    def neighbors(self, cell: Cell) -> Iterator[Cell]:
        """Yield accessible neighbors in stable order."""
        for dx, dy in DIRECTIONS:
            target = Cell(cell.x + dx, cell.y + dy)
            if self.valid(target):
                yield target


@dataclass(frozen=True, slots=True)
class Runway:
    """Named runway threshold."""

    id: str
    cell: Cell


@dataclass(frozen=True, slots=True)
class Aircraft:
    """Arrival and fuel deadline in minutes from the scenario start."""

    id: str
    position: Cell
    fuel: int
    priority: int
    arrival: int


@dataclass(frozen=True, slots=True)
class Scenario:
    """Common input for the route and landing experiments."""

    grid: Grid
    runways: tuple[Runway, Runway]
    aircraft: tuple[Aircraft, ...]
