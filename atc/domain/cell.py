"""Immutable cell model."""
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Cell:
    """A grid coordinate."""

    x: int
    y: int

    def distance(self, other: "Cell") -> int:
        """Return the Manhattan distance to another cell."""
        return abs(self.x - other.x) + abs(self.y - other.y)
