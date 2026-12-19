"""Search by h."""
from atc.domain import Cell, Grid

from .base import SearchResult, best_first


def greedy(grid: Grid, start: Cell, goal: Cell) -> SearchResult:
    """Prioritize frontier entries by h."""
    return best_first(grid, start, goal, lambda g, h: h)
