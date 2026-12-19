"""Console output from exactly the desktop experiment."""
from statistics import fmean
from atc.experiments import COLUMNS, compare
from atc.scenario import generate


def main() -> None:
    """Show fleet totals, assignments and comparable scheduling baselines."""
    results = compare(generate())
    print("Route search | assigned moves, all pairs expanded, fleet totals")
    print(" | ".join(COLUMNS))
    for data in results.values():
        print(" | ".join(data.metrics()))
    for data in results.values():
        print("\nLanding schedules", data.method, "| delay, fuel late, fitness")
        for name, plans in (("FCFS", (data.first,)), ("Random mean", data.trials),
                            ("Random best", (min(data.trials, key=lambda p: p.fitness),)),
                            ("Genetic", (data.plan,))):
            print(name, *(round(fmean(getattr(p, attr) for p in plans), 3)
                          for attr in ("weighted_delay", "violations", "fitness")))
        for slot in sorted(data.plan.landings, key=lambda s: s.time):
            flight = slot.flight
            route = data.routes[flight.id, slot.runway.id]
            print(flight.id, slot.runway.id, "moves", route.path_length,
                  "cost", round(route.cost, 2), "speed", flight.speed, "ETA", round(route.cost/flight.speed, 2),
                  "slot", round(slot.time, 2), "fuel", flight.fuel, "priority", flight.priority)
        print("No route", data.missing)
