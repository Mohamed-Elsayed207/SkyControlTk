"""Repeatable circular sector and preflight editing."""
from dataclasses import dataclass
from math import cos, sin, tau
from random import Random

from atc import config as cfg
from atc.domain.travel import Travel
from atc.domain import Aircraft, Cell, Grid, Runway, Scenario

DEFAULT_STORMS = (Cell(11, 16), Cell(30, 31))
OUTSIDE = frozenset(Cell(x, y) for x in range(cfg.GRID_SIZE)
                    for y in range(cfg.GRID_SIZE)
                    if (x-cfg.RADIUS)**2 + (y-cfg.RADIUS)**2 > cfg.RADIUS**2)


def footprint(center: Cell) -> frozenset[Cell]:
    """One restricted area. Rendering and searches use these same cells."""
    return frozenset(Cell(center.x+x, center.y+y)
                     for x in range(-3, 4) for y in range(-3, 4)
                     if abs(x)+abs(y) <= 4)


@dataclass(frozen=True)
class Setup:
    """Editable inputs, captured together before a calculation."""

    scene: Scenario
    storms: tuple[Cell, ...]
    settings: cfg.GeneticSettings = cfg.GA
    rules: cfg.Rules = cfg.RULES

    def toggle(self, point: Cell) -> "Setup":
        """Remove an existing area or add a valid area at the pointer."""
        centers = list(self.storms)
        for center in centers:
            if point in footprint(center):
                centers.remove(center)
                break
        else:
            centers.append(point)
        return build(self.scene.aircraft, self.scene.runways, tuple(centers),
                     self.settings, self.rules, self.scene.grid.travel)


def build(flights: tuple[Aircraft, ...], runways: tuple[Runway, ...],
          storms: tuple[Cell, ...], settings: cfg.GeneticSettings = cfg.GA,
          rules: cfg.Rules = cfg.RULES, travel: Travel = Travel()) -> Setup:
    """Protect entries and runway thresholds even after a size change."""
    protected = {f.position for f in flights} | {r.cell for r in runways}
    blocked = set(OUTSIDE)
    for center in storms:
        area = footprint(center)
        if area & protected:
            raise ValueError("Storm covers an entry or runway")
        if area & blocked or any(not 0 <= v < cfg.GRID_SIZE
                                 for p in area for v in (p.x, p.y)):
            raise ValueError("Keep storms apart and inside the scope")
        blocked.update(area)
    cells = frozenset(blocked)
    grid = Grid(cfg.GRID_SIZE, OUTSIDE if travel.weighted else cells, travel,
                cells - OUTSIDE if travel.weighted else frozenset())
    return Setup(Scenario(grid, runways, flights), storms, settings, rules)


def generate(count: int = 8, lanes: int = 2,
             storms: tuple[Cell, ...] = DEFAULT_STORMS) -> Setup:
    """Distribute callsigns around the sector with deterministic attributes."""
    if not 1 <= count <= 12 or not 1 <= lanes <= len(cfg.RUNWAYS):
        raise ValueError("Aircraft 1–12, runways 1–4")
    rng = Random(cfg.SCENARIO_SEED)
    runways = tuple(Runway(name, Cell(x, y))
                    for name, x, y in cfg.RUNWAYS[:lanes])
    flights = []
    radius = cfg.RADIUS - 1
    for index in range(count):
        angle = tau * (index + .53) / count
        point = Cell(round(cfg.RADIUS + radius*cos(angle)),
                     round(cfg.RADIUS + radius*sin(angle)))
        code = f"SKC{rng.randrange(100, 999)}"
        while any(f.id == code for f in flights):
            code = f"SKC{rng.randrange(100, 999)}"
        flights.append(Aircraft(code, point,
                                rng.randint(17, 34), rng.randint(1, 5),
                                speed=rng.choice((1, 1.25, 1.5, 2))))
    return build(tuple(flights), runways, storms)
