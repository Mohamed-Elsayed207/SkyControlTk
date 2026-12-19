"""Search by g + h."""
from atc.domain import Cell, Grid

from .base import SearchResult, best_first


def astar(grid: Grid, start: Cell, goal: Cell) -> SearchResult:
    """Prioritize frontier entries by g + h."""
    return best_first(grid, start, goal, lambda g, h: g + h)
