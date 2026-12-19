"""Shared result and route reconstruction."""
from dataclasses import dataclass, field
from typing import Callable

from atc.domain import Cell, Grid


@dataclass(frozen=True)
class SearchResult:
    """An empty route has no length. Length counts moves, not cells."""

    path: tuple[Cell, ...]
    path_length: int | None
    expanded_nodes: int
    # (expanded cell, queued neighbors) in the actual pop order.
    trace: tuple[tuple[Cell, tuple[Cell, ...]], ...] = field(
        default=(), compare=False, repr=False)
    cost: float | None = field(default=None, compare=False)


Search = Callable[[Grid, Cell, Cell], SearchResult]


def reconstruct(parent: dict[Cell, Cell], end: Cell) -> tuple[Cell, ...]:
    """Walk backwards from the reached goal."""
    cells = [end]
    while end in parent:
        end = parent[end]
        cells.append(end)
    return tuple(reversed(cells))
