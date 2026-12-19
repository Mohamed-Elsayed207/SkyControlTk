"""Scheduling invariants and deterministic generation."""
import unittest
from dataclasses import replace
from random import Random

from atc import config as c
from atc.domain import Aircraft, Cell, Grid, Runway, Scenario
from atc.scenario import generate
from atc.scheduling.baselines import fcfs, random_trials
from atc.scheduling.fitness import Chromosome, evaluate
from atc.scheduling.genetic import crossover, mutate, optimize


class ScheduleTests(unittest.TestCase):
    """Check all output methods using identical aircraft."""

    def test_seed(self) -> None:
        """Repeated seeds reproduce both layout and optimized plan."""
        scene = generate(Random(c.SCENARIO_SEED))
        self.assertEqual(scene, generate(Random(c.SCENARIO_SEED)))
        a = optimize(scene, c.RULES, c.GA, Random(c.GA_SEED))
        b = optimize(scene, c.RULES, c.GA, Random(c.GA_SEED))
        self.assertEqual(a, b)
        for f in scene.aircraft:
            self.assertTrue(scene.grid.valid(f.position))
            edges = {0, scene.grid.size - 1}
            self.assertTrue(edges.intersection((f.position.x, f.position.y)))

    def test_operators(self) -> None:
        """Every child is a permutation with a lane for each flight."""
        rng = Random(11)
        cfg = replace(c.GA, mutation=1, reassign=1)
        for n in range(1, 20):
            order = tuple(range(n))
            a = Chromosome(order, (0,) * n)
            b = Chromosome(order[::-1], (1,) * n)
            for _ in range(20):
                a = mutate(crossover(a, b, rng), cfg, rng)
                self.assertEqual(sorted(a.order), list(order))
                self.assertEqual(len(a.assignment), n)
                self.assertLessEqual(set(a.assignment), {0, 1})

    def test_separation(self) -> None:
        """Verify release times, complete coverage, spacing and elitism."""
        for seed in range(6):
            scene = generate(Random(seed))
            baseline = fcfs(scene, c.RULES)
            ga = optimize(scene, c.RULES, c.GA, Random(seed))
            self.assertLessEqual(ga.fitness, baseline.fitness)
            random = random_trials(scene, c.RULES, Random(seed),
                                   c.RANDOM_TRIALS)
            for result in (baseline, ga, *random):
                free = dict.fromkeys(scene.runways, 0)
                self.assertCountEqual([s.flight for s in result.landings],
                                      scene.aircraft)
                for slot in result.landings:
                    self.assertGreaterEqual(slot.time, free[slot.runway])
                    self.assertGreaterEqual(slot.time, slot.flight.arrival)
                    free[slot.runway] = slot.time + c.RULES.separation

    def test_deadline(self) -> None:
        """Equality is allowed and a late arrival incurs a penalty."""
        p = Cell(0, 0)
        flights = (Aircraft("a", p, 0, 1, 0), Aircraft("b", p, 3, 2, 1))
        scene = Scenario(Grid(2, frozenset()), (Runway("A", p),
                         Runway("B", Cell(1, 1))), flights)
        plan = evaluate(scene, Chromosome((0, 1), (0, 0)), c.Rules())
        self.assertEqual((plan.weighted_delay, plan.violations), (6, 1))
        self.assertEqual(plan.fitness, 6 + c.Rules().fuel_penalty)
