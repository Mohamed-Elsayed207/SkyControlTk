"""Best-first traversal with stable insertion order for ties."""
from dataclasses import dataclass
from heapq import heappop, heappush
from itertools import count
from typing import Callable

from atc.config import STEP_COST
from atc.domain import Cell, Grid


@dataclass(frozen=True)
class SearchResult:
    """An empty route has no length. Length counts moves, not cells."""

    path: tuple[Cell, ...]
    path_length: int | None
    expanded_nodes: int


Search = Callable[[Grid, Cell, Cell], SearchResult]
Priority = Callable[[int, int], int]


def _route(parent: dict[Cell, Cell], end: Cell) -> tuple[Cell, ...]:
    cells = [end]
    while end in parent:
        end = parent[end]
        cells.append(end)
    return tuple(reversed(cells))


def best_first(grid: Grid, start: Cell, goal: Cell,
               priority: Priority) -> SearchResult:
    """Count a valid pop only when its neighbors are examined."""
    if not grid.valid(start) or not grid.valid(goal):
        return SearchResult((), None, 0)
    serial = count()
    frontier = [(priority(0, start.distance(goal)), next(serial), 0, start)]
    parent: dict[Cell, Cell] = {}
    best = {start: 0}
    expanded: set[Cell] = set()
    while frontier:
        _, _, cost, cell = heappop(frontier)
        if cell in expanded or cost != best[cell]:
            continue
        if cell == goal:
            path = _route(parent, goal)
            return SearchResult(path, len(path) - 1, len(expanded))
        expanded.add(cell)
        for other in grid.neighbors(cell):
            new_cost = cost + STEP_COST
            if other in expanded or new_cost >= best.get(other, float("inf")):
                continue
            best[other] = new_cost
            parent[other] = cell
            rank = priority(new_cost, other.distance(goal))
            heappush(frontier, (rank, next(serial), new_cost, other))
    return SearchResult((), None, len(expanded))
