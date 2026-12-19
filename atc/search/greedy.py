"""Frontier ordered by h, then insertion sequence."""
from heapq import heappop, heappush
from itertools import count

from atc.domain import Cell, Grid
from .base import SearchResult, reconstruct


def greedy(grid: Grid, start: Cell, goal: Cell) -> SearchResult:
    """Expand valid non-goal cells at most once."""
    if not grid.valid(start) or not grid.valid(goal):
        return SearchResult((), None, 0)
    serial = count()
    frontier = [(grid.travel.estimate(start, goal), next(serial), 0, start)]
    parent: dict[Cell, Cell] = {}
    best = {start: 0}
    expanded: set[Cell] = set()
    trace = []
    while frontier:
        _, _, cost, cell = heappop(frontier)
        if cell in expanded or cost != best[cell]:
            continue
        if cell == goal:
            path = reconstruct(parent, goal)
            return SearchResult(path, len(path) - 1, len(expanded), tuple(trace), cost)
        expanded.add(cell)
        queued = []
        for other in grid.neighbors(cell):
            new_cost = cost + grid.cost(cell, other)
            if other in expanded or new_cost >= best.get(other, float("inf")):
                continue
            best[other] = new_cost
            parent[other] = cell
            rank = grid.travel.estimate(other, goal)
            heappush(frontier, (rank, next(serial), new_cost, other))
            queued.append(other)
        trace.append((cell, tuple(queued)))
    return SearchResult((), None, len(expanded), tuple(trace))
