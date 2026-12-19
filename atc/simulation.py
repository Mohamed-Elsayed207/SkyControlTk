"""Time-based motion, independent of Tk and the decorative sweep."""
from dataclasses import dataclass
from math import atan2
from atc.experiments import Result


@dataclass(frozen=True)
class Track:
    """Current coordinates, heading in radians and last passed waypoint."""

    x: float
    y: float
    angle: float
    index: int
    state: str
    late: bool


def locate(result: Result, code: str, minute: float) -> Track:
    """Follow the same timed legs used to check separation."""
    slot = next((s for s in result.plan.landings if s.flight.id == code), None)
    if slot is None:
        cell = next(f.position for f in result.setup.scene.aircraft if f.id == code)
        return Track(cell.x, cell.y, 0, 0, "No route", False)
    path = result.traffic[code]
    late = slot.time > slot.flight.fuel
    if minute < slot.time and path.legs:
        for index, leg in enumerate(path.legs):
            if minute < leg.end:
                x, y = leg.point(max(minute, leg.start))
                state = "Waiting" if minute < path.departure else "Flying"
                return Track(x, y, atan2(leg.vy, leg.vx), index, state, late)
    cell = slot.runway.cell
    state = "Landed" if minute >= slot.time else "Flying"
    return Track(cell.x, cell.y, 0, len(path.route.path)-1, state, late)


class Clock:
    """Each step advances one simulated minute. Reset unlocks editing."""

    def __init__(self) -> None:
        self.reset()

    def reset(self) -> None:
        """Return to the planning phase."""
        self.minute = 0.0
        self.state = "Ready"

    def start(self) -> None:
        """Start or resume a planned run."""
        if self.state in ("Ready", "Paused"):
            self.state = "Running"

    def pause(self) -> None:
        """Freeze flight positions."""
        if self.state == "Running":
            self.state = "Paused"

    def advance(self, elapsed: float, end: float, step: bool = False) -> None:
        """Integrate elapsed time only while running or explicitly stepping."""
        if step and self.state != "Complete":
            self.state = "Paused"
        elif self.state != "Running":
            return
        self.minute = min(end, self.minute + (1 if step else elapsed))
        if self.minute >= end:
            self.state = "Complete"
