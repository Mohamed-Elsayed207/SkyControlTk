"""Reproducible airport layouts and aircraft."""
from random import Random

from atc import config as c
from atc.domain import Aircraft, Cell, Grid, Runway, Scenario
from atc.search import astar


def generate(rng: Random) -> Scenario:
    """Keep layouts where all border entries can reach both thresholds."""
    entries = tuple(Cell(*point) for point in c.ENTRIES)
    a, b = (Runway(name, Cell(x, y)) for name, x, y in c.RUNWAYS)
    reserved = {*entries, a.cell, b.cell}
    candidates = [Cell(x, y) for x in range(c.GRID_SIZE)
                  for y in range(c.GRID_SIZE) if Cell(x, y) not in reserved]
    count = round(c.OBSTACLE_DENSITY * c.GRID_SIZE ** 2)
    for _ in range(c.SCENARIO_ATTEMPTS):
        grid = Grid(c.GRID_SIZE, frozenset(rng.sample(candidates, count)))
        if not astar(grid, a.cell, b.cell).path:
            continue
        flights: list[Aircraft] = []
        for index, entry in enumerate(entries, start=1):
            length = astar(grid, entry, a.cell).path_length
            if length is None:
                break
            arrival = length * c.MINUTES_PER_CELL
            fuel = arrival + rng.randint(*c.FUEL_RESERVE_RANGE)
            flights.append(Aircraft(f"AC{index:02}", entry, fuel,
                                    rng.randint(*c.PRIORITY_RANGE), arrival))
        else:
            return Scenario(grid, (a, b), tuple(flights))
    raise ValueError("No connected layout within the scenario attempt limit.")
