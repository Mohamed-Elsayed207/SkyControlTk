"""Immutable grid model."""
from dataclasses import dataclass
from typing import Iterator

from atc.config import DIRECTIONS
from .cell import Cell
from .travel import DIAGONALS, Travel


@dataclass(frozen=True, slots=True)
class Grid:
    """Square grid with impassable cells."""

    size: int
    blocked: frozenset[Cell]
    travel: Travel = Travel()
    weather: frozenset[Cell] = frozenset()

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
        if self.travel.diagonal:
            for dx, dy in DIAGONALS:
                target = Cell(cell.x + dx, cell.y + dy)
                if (self.valid(target) and self.valid(Cell(cell.x, target.y))
                        and self.valid(Cell(target.x, cell.y))):
                    yield target

    def cost(self, start: Cell, end: Cell) -> float:
        """Travel effort on an edge, including the destination weather charge."""
        diagonal = start.x != end.x and start.y != end.y
        base = self.travel.diagonal if diagonal else 1
        return base + (self.travel.penalty if end in self.weather else 0)
