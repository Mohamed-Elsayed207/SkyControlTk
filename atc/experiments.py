"""Run all origin/threshold searches before scheduling the reachable fleet."""
from dataclasses import dataclass, replace
from math import inf
from random import Random
from time import perf_counter

from atc import config as cfg
from atc.scenario import Setup
from atc.separation import FlightPath, reserve
from atc.scheduling.baselines import fcfs, random_trials
from atc.scheduling.fitness import ScheduleResult
from atc.scheduling.genetic import optimize
from atc.search import STRATEGIES, SearchResult


@dataclass(frozen=True)
class Result:
    """One complete algorithm run. Times exclude rendering and baselines."""

    setup: Setup
    method: str
    routes: dict[tuple[str, str], SearchResult]
    plan: ScheduleResult
    first: ScheduleResult
    trials: tuple[ScheduleResult, ...]
    missing: tuple[str, ...]
    search_ms: float
    ga_ms: float
    traffic: dict[str, FlightPath]
    history: tuple = ()

    def metrics(self) -> tuple[str, ...]:
        """Summarize assigned moves and all search attempts separately."""
        moves = sum(self.traffic[s.flight.id].route.path_length
                    for s in self.plan.landings)
        expanded = sum(route.expanded_nodes for route in self.routes.values())
        return (self.method, str(moves), str(expanded), f"{self.search_ms:.2f}",
                f"{self.ga_ms:.2f}", f"{self.plan.weighted_delay:.2f}",
                str(self.plan.violations), str(len(self.missing)))


COLUMNS = ("Method", "GA moves", "All expanded", "Search ms", "GA ms",
           "W. delay", "Fuel late", "No route")


def run(setup: Setup, method: str) -> Result:
    """Keep the same random streams and input objects for each strategy."""
    scene = setup.scene
    search = dict(STRATEGIES)[method]
    start = perf_counter()
    routes = {(f.id, r.id): search(scene.grid, f.position, r.cell)
              for f in scene.aircraft for r in scene.runways}
    search_ms = (perf_counter() - start) * 1000
    reachable, missing = [], []
    for flight in scene.aircraft:
        lengths = [routes[flight.id, r.id].cost for r in scene.runways]
        arrivals = tuple(inf if n is None else n / flight.speed for n in lengths)
        if min(arrivals) == inf:
            missing.append(flight.id)
        else:
            reachable.append(replace(flight, arrivals=arrivals))
    fleet = replace(scene, aircraft=tuple(reachable))
    start = perf_counter()
    history = []
    plan = optimize(fleet, setup.rules, setup.settings, Random(cfg.GA_SEED),
                    history=history)
    ga_ms = (perf_counter() - start) * 1000
    first = fcfs(fleet, setup.rules)
    trials = random_trials(fleet, setup.rules, Random(cfg.RANDOM_SEED),
                           cfg.RANDOM_TRIALS)
    plan, traffic = reserve(scene, plan, setup.rules, routes, search)
    return Result(setup, method, routes, plan, first, trials, tuple(missing),
                  search_ms, ga_ms, traffic, tuple(history))


def compare(setup: Setup) -> dict[str, Result]:
    """Run all methods on the exact same immutable snapshot."""
    return {name: run(setup, name) for name, _ in STRATEGIES}
