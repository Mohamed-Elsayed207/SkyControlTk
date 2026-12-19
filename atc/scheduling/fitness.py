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
    time: float


@dataclass(frozen=True)
class ScheduleResult:
    """Deterministic outcome, independent of machine timing."""

    chromosome: Chromosome
    landings: tuple[Landing, ...]
    weighted_delay: float
    violations: int
    fitness: float


def evaluate(
    scene: Scenario, code: Chromosome, rules: Rules,
) -> ScheduleResult:
    """Decode each runway in order, respecting arrival and spacing."""
    available = [0] * len(scene.runways)
    slots: list[Landing] = []
    delay = 0
    for index in code.order:
        flight = scene.aircraft[index]
        lane = code.assignment[index]
        if flight.arrivals[lane] == float("inf"):
            raise ValueError("Unreachable assignment")
        time = max(flight.arrivals[lane], available[lane])
        available[lane] = time + rules.separation
        delay += flight.priority * (time - flight.arrivals[lane])
        slots.append(Landing(flight, scene.runways[lane], time))
    return summarize(code, tuple(slots), delay, rules)


def summarize(code, slots, delay, rules):
    """Use the same fuel penalties before and after traffic separation."""
    violations = sum(s.time > s.flight.fuel for s in slots)
    late_minutes = sum(max(0, s.time-s.flight.fuel) for s in slots)
    score = (delay * rules.delay_weight + violations * rules.fuel_penalty
             + late_minutes * rules.late_weight)
    return ScheduleResult(code, slots, delay, violations, score)
