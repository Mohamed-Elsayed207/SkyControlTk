"""Experiment settings."""
from dataclasses import dataclass

GRID_SIZE = 41
RADIUS = GRID_SIZE // 2
RUNWAYS = (("A", 14, 20), ("B", 20, 26), ("C", 26, 20), ("D", 20, 14))
SCENARIO_SEED = 47
GA_SEED = 71
RANDOM_SEED = 93
RANDOM_TRIALS = 100
DIRECTIONS = ((1, 0), (0, 1), (-1, 0), (0, -1))


@dataclass(frozen=True)
class Rules:
    """Time and cost parameters shared by every scheduler."""

    separation: int = 4
    delay_weight: int = 1
    fuel_penalty: int = 10000
    late_weight: int = 50


@dataclass(frozen=True)
class GeneticSettings:
    """Evolution settings, including the initial population."""

    population: int = 56
    generations: int = 60
    tournament: int = 4
    crossover: float = 0.9
    mutation: float = 0.2
    reassign: float = 0.15
    elites: int = 2


RULES = Rules()
GA = GeneticSettings()
