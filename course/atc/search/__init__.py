"""Shared search interface and available strategies."""
from .astar import astar
from .base import Search, SearchResult
from .greedy import greedy
from .ucs import ucs

STRATEGIES: tuple[tuple[str, Search], ...] = (
    ("A*", astar), ("UCS", ucs), ("Greedy", greedy),
)

__all__ = ("STRATEGIES", "SearchResult", "astar", "ucs", "greedy")
