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
