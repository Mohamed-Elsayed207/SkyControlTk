"""Experiment settings and display constants."""
from dataclasses import dataclass

GRID_SIZE = 40
RUNWAYS = (("A", 18, 20), ("B", 21, 20))
ENTRIES = (
    (6, 0), (18, 0), (32, 0), (39, 9), (39, 21), (39, 34),
    (30, 39), (19, 39), (7, 39), (0, 30), (0, 19), (0, 8),
)
OBSTACLE_DENSITY = 0.21
SCENARIO_SEED = 47
SCENARIO_ATTEMPTS = 100
MINUTES_PER_CELL = 1
FUEL_RESERVE_RANGE = (3, 15)
PRIORITY_RANGE = (1, 5)
GA_SEED = 71
RANDOM_SEED = 93
RANDOM_TRIALS = 100
STEP_COST = 1
DIRECTIONS = ((1, 0), (0, 1), (-1, 0), (0, -1))
BENCHMARK_FILE = "timings.json"
FONT = "Segoe UI"
DISPLAY_PRECISION = 3


@dataclass(frozen=True)
class Rules:
    """Time and cost parameters shared by every scheduler."""

    separation: int = 4
    delay_weight: int = 1
    fuel_penalty: int = 10000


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

BACKGROUND = "#07111D"
PANEL = "#0D1C2B"
GRID_LINE = "#1C3645"
OBSTACLE = "#36556C"
ACCENT = "#5BF2C4"
TEXT = "#E2F0FB"
MUTED = "#98B3C8"
AIRCRAFT = "#81C6FF"
RUNWAY_COLOR = "#FFBF69"
SURFACE = "#12293C"
HIGHLIGHT = "#103B39"
MAP_BG = "#071A24"
ROW_HEIGHT = 33
WINDOW_SIZE = (1400, 820)
MIN_WINDOW = (1020, 620)
MAP_GUTTER = 38
GA_CONTROLS = (
    ("population", "Population", 10, 200, 1),
    ("generations", "Generations", 1, 150, 1),
    ("tournament", "Tournament size", 2, 10, 1),
    ("elites", "Elites", 1, 9, 1),
    ("crossover", "Order crossover", 0, 1, 0.01),
    ("mutation", "Swap mutation", 0, 1, 0.01),
    ("reassign", "Runway mutation", 0, 1, 0.01),
)
