"""Run a common experiment and keep measurement separate from decisions."""
from dataclasses import dataclass
from random import Random
from statistics import fmean
from time import perf_counter_ns
from typing import Callable, TypeVar

from atc import config as c
from atc.domain import Scenario
from atc.scenario import generate
from atc.scheduling.baselines import fcfs, random_trials
from atc.scheduling.fitness import ScheduleResult
from atc.scheduling.genetic import optimize
from atc.search import STRATEGIES, SearchResult

T = TypeVar("T")


@dataclass(frozen=True)
class Metrics:
    """A single plan or the mean over a batch of plans."""

    name: str
    delay: float
    violations: float
    fitness: float


@dataclass(frozen=True)
class Experiment:
    """Search outcomes, landing costs and measured times in row order."""

    scene: Scenario
    searches: tuple[tuple[str, SearchResult], ...]
    schedules: tuple[Metrics, ...]
    milliseconds: tuple[float, ...]
    genetic: ScheduleResult


def _timed(fn: Callable[[], T], clock: Callable[[], int]) -> tuple[T, float]:
    start = clock()
    value = fn()
    return value, (clock() - start) / 1_000_000


def _metrics(name: str, plan: ScheduleResult) -> Metrics:
    return Metrics(name, plan.weighted_delay, plan.violations, plan.fitness)


def routes(scene: Scenario, flight: int, lane: int
           ) -> tuple[tuple[str, SearchResult], ...]:
    """Compare methods on the selected endpoints of the same map."""
    source = scene.aircraft[flight].position
    target = scene.runways[lane].cell
    return tuple((name, method(scene.grid, source, target))
                 for name, method in STRATEGIES)


def run(clock: Callable[[], int] = perf_counter_ns, *,
        settings: c.GeneticSettings = c.GA, flight: int = 0,
        lane: int = 0) -> Experiment:
    """Benchmark every method on a single seeded scenario."""
    scene = generate(Random(c.SCENARIO_SEED))
    searches = routes(scene, flight, lane)
    first, first_ms = _timed(lambda: fcfs(scene, c.RULES), clock)
    rng = Random(c.RANDOM_SEED)
    trials, total_ms = _timed(
        lambda: random_trials(scene, c.RULES, rng, c.RANDOM_TRIALS), clock)
    best, ga_ms = _timed(
        lambda: optimize(scene, c.RULES, settings, Random(c.GA_SEED)), clock)
    mean = Metrics("Random mean", fmean(p.weighted_delay for p in trials),
                   fmean(p.violations for p in trials),
                   fmean(p.fitness for p in trials))
    winner = min(trials, key=lambda p: p.fitness)
    rows = (_metrics("FCFS", first), mean, _metrics("Random best", winner),
            _metrics("Genetic", best))
    times = (first_ms, total_ms / len(trials), total_ms, ga_ms)
    return Experiment(scene, searches, rows, times, best)
