"""Travel policies shared by the independent search algorithms."""
from dataclasses import dataclass
from math import hypot, sqrt
from .cell import Cell

DIAGONALS = ((1, 1), (-1, 1), (-1, -1), (1, -1))
ROOT_TWO = sqrt(2)


@dataclass(frozen=True, slots=True)
class Travel:
    """Diagonal zero means orthogonal movement. Penalty is extra cell cost."""

    heuristic: str = "Manhattan"
    diagonal: float = 0
    weighted: bool = False
    penalty: int = 3

    def __post_init__(self):
        if self.diagonal not in (0, 1, ROOT_TWO) or self.penalty < 0:
            raise ValueError("Invalid travel costs")
        if self.heuristic not in ("Manhattan", "Octile", "Euclidean", "Chebyshev"):
            raise ValueError("Unknown distance")
        if self.diagonal and self.heuristic == "Manhattan":
            raise ValueError("Manhattan requires four directions")
        if self.diagonal == 1 and self.heuristic != "Chebyshev":
            raise ValueError("Unit diagonal requires Chebyshev")

    def estimate(self, point: Cell, goal: Cell) -> float:
        """Lower bound before obstacles and additional weather costs."""
        dx, dy = abs(point.x-goal.x), abs(point.y-goal.y)
        if self.heuristic == "Manhattan":
            return dx + dy
        if self.heuristic == "Euclidean":
            return hypot(dx, dy)
        if self.heuristic == "Octile":
            return max(dx, dy) + (ROOT_TWO-1)*min(dx, dy)
        return max(dx, dy)
