"""Cross-check routes on identical inputs."""
import unittest
from random import Random

from atc.domain import Cell, Grid
from atc.search import STRATEGIES, SearchResult, astar, greedy, ucs


class SearchTests(unittest.TestCase):
    """Exercise ties, path validity and unreachable endpoints."""

    def test_grids(self) -> None:
        """Check optimality and expansion bounds on seeded maps."""
        for seed in range(80):
            rng = Random(seed)
            size = 14
            start, end = Cell(0, 0), Cell(size - 1, size - 1)
            grid = Grid(size, frozenset(
                Cell(x, y) for x in range(size) for y in range(size)
                if rng.random() < .22 and Cell(x, y) not in (start, end)
            ))
            a, u, g = (fn(grid, start, end) for fn in (astar, ucs, greedy))
            self.assertEqual(a.path_length, u.path_length)
            # Consistent Manhattan and shared stable ties settle each cell
            # once. Off-goal h >= 1, so A* expands only g < optimal cost,
            # all of which UCS must expand before popping the goal.
            self.assertLessEqual(a.expanded_nodes, u.expanded_nodes)
            if not u.path:
                self.assertFalse(g.path)
                continue
            self.assertGreaterEqual(len(g.path), len(u.path))
            for result in (a, u, g):
                path = result.path
                self.assertEqual((path[0], path[-1]), (start, end))
                self.assertEqual(len(path) - 1, result.path_length)
                self.assertTrue(all(grid.valid(c) for c in path))
                for p, q in zip(path, path[1:]):
                    self.assertEqual(p.distance(q), 1)

    def test_edges(self) -> None:
        """Count neither the goal nor invalid starts as expansions."""
        a, b = Cell(0, 0), Cell(1, 1)
        grid = Grid(2, frozenset({Cell(0, 1), Cell(1, 0)}))
        for _, fn in STRATEGIES:
            self.assertEqual(fn(grid, a, b), SearchResult((), None, 1))
            self.assertEqual(fn(grid, a, a), SearchResult((a,), 0, 0))
            blocked = fn(grid, a, Cell(1, 0))
            self.assertEqual(blocked, SearchResult((), None, 0))

    def test_detour(self) -> None:
        """Greedy heads south into a second barrier, missing the short north route."""
        grid = Grid(5, frozenset({Cell(1, 2), Cell(2, 2), Cell(3, 3)}))
        start, goal = Cell(0, 2), Cell(4, 2)
        self.assertEqual([fn(grid, start, goal).path_length
                          for _, fn in STRATEGIES], [6, 6, 8])
        for x in range(grid.size):
            for y in range(grid.size):
                point = Cell(x, y)
                if grid.valid(point):
                    for other in grid.neighbors(point):
                        self.assertLessEqual(point.distance(goal),
                                             1 + other.distance(goal))
