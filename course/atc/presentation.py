"""Shared read-only table model for the terminal, report and window."""
import hashlib
import json
from dataclasses import dataclass, replace
from math import isfinite
from pathlib import Path

from atc import config as c
from atc.experiments import Experiment

ROOT = Path(__file__).resolve().parent.parent


@dataclass(frozen=True)
class Table:
    """Strings formatted once for every output surface."""

    title: str
    columns: tuple[str, ...]
    rows: tuple[tuple[str, ...], ...]


def _number(value: float) -> str:
    return f"{value:.{c.DISPLAY_PRECISION}f}".rstrip("0").rstrip(".")


def tables(data: Experiment) -> tuple[Table, Table]:
    """Represent absent paths explicitly. Preserve precision for runtimes."""
    routes = tuple(
        (name, str(r.path_length) if r.path_length is not None else "No path",
         str(r.expanded_nodes)) for name, r in data.searches
    )
    plans = tuple(
        (m.name, _number(m.delay), _number(m.violations), _number(m.fitness),
         f"{ms:.{c.DISPLAY_PRECISION}f}")
        for m, ms in zip(data.schedules, data.milliseconds, strict=True)
    )
    return (Table("Route search", ("Method", "Moves", "Expanded"), routes),
            Table("Landing schedules",
                  ("Method", "W. delay", "Fuel late", "Fitness", "ms"), plans))


def signature(data: Experiment) -> str:
    """Bind saved timings to deterministic outcomes and experiment source."""
    digest = hashlib.sha256()
    for file in sorted((ROOT / "atc").rglob("*.py")):
        digest.update(file.read_text(encoding="utf-8-sig").encode())
    digest.update(repr((data.searches, data.schedules)).encode())
    return digest.hexdigest()


def display_data(
    data: Experiment, root: Path = ROOT,
) -> tuple[Experiment, str]:
    """Use measured report times only for the same code and outcomes."""
    try:
        path = root / c.BENCHMARK_FILE
        saved = json.loads(path.read_text(encoding="utf-8"))
        times = tuple(float(t) for t in saved["milliseconds"])
        if (saved["signature"] == signature(data)
                and len(times) == len(data.schedules)
                and all(isfinite(t) and t >= 0 for t in times)):
            return replace(data, milliseconds=times), "Report timings"
    except (OSError, ValueError, KeyError, TypeError):
        pass
    return data, "Live timings"


def note(source: str) -> str:
    """Label baseline sample sizes and the timing denominator."""
    return (f"{source} | Random: {c.RANDOM_TRIALS} trials. "
            "Mean: ms/trial. Best: batch ms.")
