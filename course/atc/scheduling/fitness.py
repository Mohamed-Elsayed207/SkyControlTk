"""A common decoder for all landing strategies."""
from dataclasses import dataclass

from atc.config import Rules
from atc.domain import Aircraft, Runway, Scenario


@dataclass(frozen=True)
class Chromosome:
    """Order holds flight indices. Assignment is indexed by flight."""

    order: tuple[int, ...]
    assignment: tuple[int, ...]


@dataclass(frozen=True)
class Landing:
    """A single decoded landing."""

    flight: Aircraft
    runway: Runway
    time: int


@dataclass(frozen=True)
class ScheduleResult:
    """Deterministic outcome, independent of machine timing."""

    chromosome: Chromosome
    landings: tuple[Landing, ...]
    weighted_delay: int
    violations: int
    fitness: int


def evaluate(
    scene: Scenario, code: Chromosome, rules: Rules,
) -> ScheduleResult:
    """Decode each runway in order, respecting arrival and spacing."""
    available = [0] * len(scene.runways)
    slots: list[Landing] = []
    delay = violations = 0
    for index in code.order:
        flight = scene.aircraft[index]
        lane = code.assignment[index]
        time = max(flight.arrival, available[lane])
        available[lane] = time + rules.separation
        delay += flight.priority * (time - flight.arrival)
        violations += time > flight.fuel
        slots.append(Landing(flight, scene.runways[lane], time))
    score = delay * rules.delay_weight + violations * rules.fuel_penalty
    return ScheduleResult(code, tuple(slots), delay, violations, score)
