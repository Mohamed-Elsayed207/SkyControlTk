"""Immutable runway model."""
from dataclasses import dataclass
from .cell import Cell


@dataclass(frozen=True, slots=True)
class Runway:
    """Named runway threshold."""

    id: str
    cell: Cell
