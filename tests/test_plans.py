"""Search, ETA and landing consistency checks."""
import unittest
from dataclasses import replace
from itertools import pairwise

from atc.domain import Cell, Grid
from atc.experiments import compare, run
from atc.scenario import generate
from atc.simulation import locate


class PlanTests(unittest.TestCase):
    def test_common_snapshot(self):
        setup = generate(7, 4)
        data = compare(setup)
        for key, result in data.items():
            self.assertIs(result.setup, setup)
            self.assertEqual(len(result.routes), 28)
            repeated = run(setup, key)
            self.assertEqual(repeated.routes, result.routes)
            self.assertEqual(repeated.plan, result.plan)
            self.assertEqual(repeated.trials, result.trials)
            for plan in (result.first, result.plan, *result.trials):
                self.assertCountEqual([s.flight.id for s in plan.landings],
                                      [f.id for f in setup.scene.aircraft])
                for lane in setup.scene.runways:
                    times = sorted(s.time for s in plan.landings if s.runway == lane)
                    for earlier, later in pairwise(times):
                        self.assertGreaterEqual(later-earlier+1e-9, setup.rules.separation)
                for slot in plan.landings:
                    path = result.routes[slot.flight.id, slot.runway.id].path
                    self.assertTrue(path)
                    self.assertGreaterEqual(slot.time, (len(path)-1)/slot.flight.speed)
        self.assertTrue(any(s.runway.id in ("C", "D")
                            for s in data["A*"].plan.landings))

    def test_eta_speed_priority_and_deadline(self):
        setup = generate(1, 3, ())
        first = run(setup, "A*")
        plane = setup.scene.aircraft[0]
        item = replace(plane, priority=5, speed=plane.speed*2, fuel=0)
        fast = run(replace(setup, scene=replace(setup.scene, aircraft=(item,))), "A*")
        self.assertEqual(first.routes, fast.routes)
        times = first.plan.landings[0].flight.arrivals
        self.assertGreater(len(set(times)), 1)
        self.assertEqual(fast.plan.landings[0].flight.arrivals,
                         tuple(t/2 for t in times))
        self.assertEqual(fast.plan.violations, 1)
        self.assertTrue(locate(fast, plane.id, 0).late)
        self.assertEqual(locate(fast, plane.id, 100).state, "Landed")

    def test_disconnected(self):
        setup = generate(3, 3, ())
        scene = setup.scene
        grid = scene.grid
        lost = scene.aircraft[0]
        runway = scene.runways[0]
        walls = grid.blocked.union(grid.neighbors(lost.position),
                                    grid.neighbors(runway.cell))
        restricted = replace(scene, grid=Grid(grid.size, walls))
        for data in compare(replace(setup, scene=restricted)).values():
            self.assertEqual(data.missing, (lost.id,))
            track = locate(data, lost.id, 100)
            self.assertEqual(track.state, "No route")
            self.assertFalse(track.late)
            for plan in (data.first, data.plan, *data.trials):
                self.assertEqual(len(plan.landings), 2)
                self.assertNotIn(runway, [s.runway for s in plan.landings])
        none = replace(restricted, aircraft=(lost,))
        plan = run(replace(setup, scene=none), "Greedy").plan
        self.assertEqual((plan.landings, plan.violations), ((), 0))

    def test_storms(self):
        setup = generate(storms=())
        a, b = Cell(11, 16), Cell(30, 31)
        changed = setup.toggle(a).toggle(b)
        self.assertIn(a, changed.scene.grid.blocked)
        self.assertEqual(changed.toggle(a).toggle(b), setup)
        for item in (setup.scene.aircraft[0].position, setup.scene.runways[0].cell):
            with self.assertRaises(ValueError):
                setup.toggle(item)

    def test_waiting(self):
        data = run(generate(), "A*")
        slot = next(s for s in data.plan.landings
                    if s.time > data.traffic[s.flight.id].route.cost
                    / s.flight.speed + 0.1)
        start = locate(data, slot.flight.id, 0)
        self.assertEqual(start.state, "Waiting")
        self.assertEqual((start.x, start.y), (slot.flight.position.x, slot.flight.position.y))
        self.assertEqual(locate(data, slot.flight.id, slot.time-.05).state, "Flying")
        self.assertEqual(locate(data, slot.flight.id, slot.time).state, "Landed")
