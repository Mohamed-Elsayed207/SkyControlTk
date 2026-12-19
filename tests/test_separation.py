"""Regression checks for the radar trajectories, independent of frame rate."""
import unittest
from dataclasses import replace
from itertools import combinations, pairwise
from math import hypot, sqrt

from atc.domain import Cell, Grid
from atc.domain.travel import Travel
from atc.experiments import run
from atc.scenario import build, generate
from atc.search import astar
from atc.separation import CLEARANCE, Leg, choose, too_close, trajectory
from atc.simulation import locate


def minimum_spacing(data):
    minimum = float("inf")
    for a, b in combinations(data.plan.landings, 2):
        end = min(a.time, b.time)
        codes = (a.flight.id, b.flight.id)
        times = {0, end}
        for code in codes:
            times.update(l.start for l in data.traffic[code].legs if l.start < end)
        # All motion is linear between consecutive events, including holds.
        offsets = []
        for t in sorted(times):
            u, v = (locate(data, code, t) for code in codes)
            offsets.append((u.x-v.x, u.y-v.y))
        for (x, y), (u, v) in pairwise(offsets):
            dx, dy = u-x, v-y
            length = dx*dx + dy*dy
            f = min(1, max(0, -(x*dx+y*dy)/length)) if length else 0
            minimum = min(minimum, hypot(x+f*dx, y+f*dy))
    return minimum


class TrafficTests(unittest.TestCase):
    def test_threshold_regression(self):
        data = run(generate(), "A*")
        self.assertEqual(locate(data, "SKC460", 9.5).state, "Landed")
        self.assertEqual(locate(data, "SKC684", 9.5).state, "Flying")
        self.assertNotEqual(data.traffic["SKC684"].route.path,
                            data.routes["SKC684", "B"].path)
        self.assertGreaterEqual(minimum_spacing(data), CLEARANCE-1e-8)

    def test_between_frames(self):
        a = Leg(0, 1, Cell(0, 0), 4, 4)
        self.assertTrue(too_close(a, Leg(0, 1, Cell(0, 4), 4, -4)))
        self.assertTrue(too_close(a, Leg(0, 1, Cell(4, 4), -4, -4)))
        self.assertFalse(too_close(a, Leg(1, 2, Cell(0, 4), 4, -4)))

    def test_shared_corridor(self):
        grid = Grid(7, frozenset(Cell(x, y) for x in range(7) for y in range(1, 7)))
        route = astar(grid, Cell(2, 0), Cell(6, 0))
        first = trajectory(grid, route, 1, 4)
        following = astar(grid, Cell(0, 0), Cell(6, 0))
        end, path = choose(grid, astar, following, 2, 4, [first])
        self.assertGreaterEqual(end, 5)
        self.assertGreaterEqual(path.departure, 2)

    def test_dense_diagonal_weather(self):
        setup = generate(12, 4)
        setup = build(setup.scene.aircraft, setup.scene.runways, setup.storms,
                      travel=Travel("Octile", sqrt(2), True, 2))
        setup = replace(setup, rules=replace(setup.rules, separation=1))
        for method in ("A*", "Greedy", "UCS"):
            with self.subTest(method=method):
                data = run(setup, method)
                self.assertEqual(len(data.traffic), 12)
                self.assertGreaterEqual(minimum_spacing(data), CLEARANCE-1e-8)
