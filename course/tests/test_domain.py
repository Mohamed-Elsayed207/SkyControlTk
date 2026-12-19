"""Grid behavior."""
import unittest

from atc.domain import Cell, Grid


class GridTests(unittest.TestCase):
    """Validate movement and distances."""

    def test_corner(self) -> None:
        """A boundary and a block leave a single neighbor."""
        grid = Grid(3, frozenset({Cell(1, 0)}))
        self.assertEqual(list(grid.neighbors(Cell(0, 0))), [Cell(0, 1)])
        self.assertEqual(Cell(1, 2).distance(Cell(0, 0)), 3)
