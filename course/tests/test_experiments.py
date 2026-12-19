"""Cross-check computed metrics against raw schedules."""
import unittest
from random import Random
from statistics import fmean

from atc import config as c
from atc.experiments import run
from atc.scheduling.baselines import random_trials


class ExperimentTests(unittest.TestCase):
    """Experimental fairness and units."""

    def test_aggregate(self) -> None:
        """Recompute batch statistics and verify runtime conventions."""
        data = run(iter(range(0, 6000000, 1000000)).__next__)
        scene = data.scene
        trials = random_trials(scene, c.RULES, Random(c.RANDOM_SEED),
                               c.RANDOM_TRIALS)
        first, mean, best, ga = data.schedules
        self.assertEqual(mean.delay, fmean(t.weighted_delay for t in trials))
        self.assertEqual(mean.violations, fmean(t.violations for t in trials))
        self.assertEqual(best.fitness, min(t.fitness for t in trials))
        self.assertLessEqual(ga.fitness, first.fitness)
        self.assertEqual(data.milliseconds, (1, 1 / c.RANDOM_TRIALS, 1, 1))
        for _, route in data.searches:
            self.assertEqual(route.path[0], scene.aircraft[0].position)
            self.assertEqual(route.path[-1], scene.runways[0].cell)
