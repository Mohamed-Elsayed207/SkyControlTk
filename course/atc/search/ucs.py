"""Search by g."""
from atc.domain import Cell, Grid

from .base import SearchResult, best_first


def ucs(grid: Grid, start: Cell, goal: Cell) -> SearchResult:
    """Prioritize frontier entries by g."""
    return best_first(grid, start, goal, lambda g, h: g)
