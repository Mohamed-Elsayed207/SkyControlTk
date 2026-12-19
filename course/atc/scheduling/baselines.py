"""Arrival-order and random-order baselines."""
from random import Random

from atc.config import Rules
from atc.domain import Scenario

from .fitness import Chromosome, ScheduleResult, evaluate


def fcfs(scene: Scenario, rules: Rules) -> ScheduleResult:
    """Use stable ETA order and the earliest available runway."""
    flights = scene.aircraft
    indices = range(len(flights))
    order = tuple(sorted(indices, key=lambda i: flights[i].arrival))
    available = [0] * len(scene.runways)
    assignment = [0] * len(order)
    for i in order:
        lane = available.index(min(available))
        assignment[i] = lane
        time = max(flights[i].arrival, available[lane])
        available[lane] = time + rules.separation
    return evaluate(scene, Chromosome(order, tuple(assignment)), rules)


def random_code(scene: Scenario, rng: Random) -> Chromosome:
    """Draw an independent permutation and runway assignments."""
    size = len(scene.aircraft)
    order = tuple(rng.sample(range(size), size))
    lanes = tuple(rng.randrange(len(scene.runways)) for _ in order)
    return Chromosome(order, lanes)


def random_trials(scene: Scenario, rules: Rules, rng: Random,
                  trials: int) -> tuple[ScheduleResult, ...]:
    """Return all samples for mean and best-by-fitness reporting."""
    return tuple(evaluate(scene, random_code(scene, rng), rules)
                 for _ in range(trials))
