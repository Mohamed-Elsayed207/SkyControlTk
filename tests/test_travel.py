"""Regression checks for editable travel costs."""
import unittest
from dataclasses import replace
from math import sqrt

from atc.domain import Cell, Grid
from atc.domain.travel import Travel
from atc.search import astar, ucs, greedy
from atc.scenario import generate, build
from atc.experiments import run
from atc.simulation import locate


class TravelTests(unittest.TestCase):
    def test_corner_and_cost(self):
        start, end = Cell(0, 0), Cell(1, 1)
        policy = Travel("Octile", sqrt(2))
        open_grid = Grid(3, frozenset(), policy)
        corner = replace(open_grid, blocked=frozenset([Cell(0, 1), Cell(1, 0)]))
        for fn in (astar, ucs, greedy):
            self.assertEqual(fn(open_grid, start, end).cost, sqrt(2))
            self.assertFalse(fn(corner, start, end).path)
        with self.assertRaises(ValueError):
            Travel("Manhattan", sqrt(2))

    def test_penalty(self):
        line = Grid(3, frozenset(), Travel(weighted=True, penalty=6),
                    frozenset([Cell(1, 1)]))
        for fn in (astar, ucs):
            route = fn(line, Cell(0, 1), Cell(2, 1))
            self.assertEqual(route.cost, 4)
            self.assertNotIn(Cell(1, 1), route.path)
            free = replace(line, travel=replace(line.travel, penalty=0))
            self.assertEqual(fn(free, Cell(0, 1), Cell(2, 1)).cost, 2)

    def test_optimality_and_motion(self):
        base = generate(4, 2)
        for name, cost in (("Manhattan", 0), ("Chebyshev", 1),
                           ("Euclidean", sqrt(2)), ("Octile", sqrt(2))):
            setup = build(base.scene.aircraft, base.scene.runways, base.storms,
                          travel=Travel(name, cost, True, 2))
            data = run(setup, "A*")
            for plane in setup.scene.aircraft:
                for lane in setup.scene.runways:
                    route = data.routes[plane.id, lane.id]
                    reference = ucs(setup.scene.grid, plane.position, lane.cell)
                    self.assertAlmostEqual(route.cost, reference.cost)
            for slot in data.plan.landings:
                path = data.traffic[slot.flight.id]
                eta = slot.time
                self.assertAlmostEqual(path.departure + path.route.cost/slot.flight.speed, eta)
                self.assertGreaterEqual(path.departure, 0)
                self.assertEqual(locate(data, slot.flight.id, eta-.001).state, "Flying")
                self.assertNotEqual(locate(data, slot.flight.id, eta).state, "Flying")
