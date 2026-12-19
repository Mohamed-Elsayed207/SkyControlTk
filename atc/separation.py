"""Reserve continuous trajectories in landing order before radar playback."""
from dataclasses import dataclass, replace
from itertools import pairwise

from atc.domain import Cell
from atc.search import SearchResult
from atc.scheduling.fitness import summarize

CLEARANCE = 2.0  # grid cells between aircraft centres


@dataclass(frozen=True)
class Leg:
    start: float
    end: float
    origin: Cell
    vx: float
    vy: float

    def point(self, t):
        return (self.origin.x + (t-self.start)*self.vx,
                self.origin.y + (t-self.start)*self.vy)


@dataclass(frozen=True)
class FlightPath:
    route: SearchResult
    departure: float
    legs: tuple[Leg, ...]


def trajectory(grid, route, speed, arrival):
    departure = max(0, arrival - route.cost / speed)
    t = departure
    legs = []
    for a, b in pairwise(route.path):
        duration = grid.cost(a, b) / speed
        legs.append(Leg(t, t+duration, a, (b.x-a.x)/duration, (b.y-a.y)/duration))
        t += duration
    return FlightPath(route, departure, tuple(legs))


def too_close(a, b):
    """Minimize squared relative distance over the shared time interval."""
    t = max(a.start, b.start)
    span = min(a.end, b.end) - t
    if span < 0:
        return False
    x, y = a.point(t)
    u, v = b.point(t)
    dx, dy = x-u, y-v
    vx, vy = a.vx-b.vx, a.vy-b.vy
    speed2 = vx*vx + vy*vy
    dt = min(span, max(0, -(dx*vx+dy*vy)/speed2)) if speed2 else 0
    return (dx+dt*vx)**2 + (dy+dt*vy)**2 < CLEARANCE**2 - 1e-9


def conflict(path, reserved):
    """Walk both sorted leg lists, including crossings between frames."""
    for other in reserved:
        j = 0
        for i, leg in enumerate(path.legs):
            while j < len(other.legs) and other.legs[j].end < leg.start:
                j += 1
            k = j
            while k < len(other.legs) and other.legs[k].start <= leg.end:
                if too_close(leg, other.legs[k]):
                    return i
                k += 1
    return None


def choose(grid, search, route, speed, earliest, reserved):
    """Try alternate corridors, then stagger entry if the corridor is shared."""
    def candidate(r, delay=0):
        end = max(earliest, r.cost/speed) + delay
        return end, trajectory(grid, r, speed, end)

    end, base = candidate(route)
    hit = conflict(base, reserved)
    best = (end, base) if hit is None else None
    # A simultaneous departure may conflict even if the slot already
    # provides enough slack. Try a detour within that same time budget.
    if hit is None and base.departure > 0:
        hit = conflict(trajectory(grid, route, speed, route.cost/speed), reserved)
    if hit is None:
        return end, base
    current = route
    for _ in range(5):
        if len(current.path) < 3:
            break
        cell = current.path[min(hit+1, len(current.path)-2)]
        grid = replace(grid, blocked=grid.blocked | {cell})
        current = search(grid, route.path[0], route.path[-1])
        if not current.path:
            break
        alternate = candidate(current)
        hit = conflict(alternate[1], reserved)
        if hit is None:
            if alternate[0] <= end + 1e-9:
                return alternate
            if best is None or alternate[0] < best[0]:
                best = alternate
            break
    # Once earlier traffic has landed the original route is clear.
    latest = max((p.legs[-1].end for p in reserved if p.legs), default=0)
    delay = 0.25
    while best is None or end + delay < best[0]:
        option = candidate(route, delay)
        if option[1].departure > latest or conflict(option[1], reserved) is None:
            return option
        delay += 0.25
    return best


def reserve(scene, plan, rules, routes, search):
    """Protect pending entries, including flights with no reachable runway."""
    pending = {f.id: f.position for f in scene.aircraft}
    traffic, times, available = {}, {}, {}
    for slot in sorted(plan.landings, key=lambda s: s.time):
        f, lane = slot.flight, slot.runway
        pending.pop(f.id)
        grid = scene.grid
        route = routes[f.id, lane.id]
        # A later aircraft can hold here until its assigned departure.
        protected = {Cell(p.x+x, p.y+y) for p in pending.values()
                     for x in (-1, 0, 1) for y in (-1, 0, 1)}
        if protected.intersection(route.path):
            grid = replace(grid, blocked=grid.blocked | protected)
            if not grid.valid(f.position) or not grid.valid(lane.cell):
                raise ValueError("Insufficient clearance at entry or runway")
            route = search(grid, f.position, lane.cell)
            if not route.path:
                raise ValueError(f"No separated corridor for {f.id}")
        earliest = max(slot.time, available.get(lane.id, 0))
        end, path = choose(grid, search, route, f.speed, earliest, traffic.values())
        times[f.id], traffic[f.id] = end, path
        available[lane.id] = end + rules.separation
    slots = tuple(replace(s, time=times[s.flight.id]) for s in plan.landings)
    extra = sum(s.flight.priority * (times[s.flight.id]-s.time) for s in plan.landings)
    if not extra and slots == plan.landings:
        return plan, traffic
    return summarize(plan.chromosome, slots, plan.weighted_delay + extra, rules), traffic
