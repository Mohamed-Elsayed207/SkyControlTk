"""Generate the course report and its matching reference measurements."""
import json
from pathlib import Path

from atc import config as c
from atc.experiments import Experiment, run
from atc.presentation import ROOT, Table, signature, tables

START = "<!-- RESULTS:START -->"
END = "<!-- RESULTS:END -->"
TEMPLATE = """# Air Traffic Control Simulator

Compare routes and runway schedules on the same reproducible airport layout.
Use a current Python installation with Tk for the window. All commands run
from the project directory.

| Command | Purpose |
| --- | --- |
| `python main.py` | Open the window and select the route to draw. |
| `python main.py --headless` | Print the comparison tables. |
| `python -m unittest` | Run the test suite. |
| `python -m atc.report` | Rerun the experiment and refresh the results. |

## Model

Each aircraft starts on the border. The search methods use the same selected
aircraft and runway. Every move goes to an unblocked orthogonal neighbor
at unit cost. A* ranks accumulated cost plus Manhattan distance, UCS ranks
accumulated cost, and Greedy ranks Manhattan distance. Ties use insertion
order. A move is an edge along the route. An expansion is a valid queue
pop whose neighbors are examined. The goal, stale entries and duplicates
do not count. An unreachable destination displays as “No path”.

The airport uses a common release time per aircraft for either runway.
It comes from the shortest route to the reference threshold, scaled to
minutes. This simplifies the final approach and lets every scheduler use
identical arrival estimates. Fuel is a deadline measured from scenario
start. Landing exactly at the deadline is allowed.

A chromosome contains a permutation and a runway assignment indexed by
aircraft. The decoder assigns the earliest time allowed by arrival and
runway spacing in each lane. W. delay sums priority times minutes waited.
Fuel late counts arrivals landing after their deadline. Fitness combines
weighted delay and a penalty per violation. Lower is better. Deadlines
are soft constraints, so inspect the violation count even for the winner.

FCFS uses arrival order and the earliest free runway. Random samples
permutations and runway assignments. Its mean includes every trial.
Its best row is the complete plan with minimum fitness, not separate
column minima. The genetic population includes FCFS and preserves elites.
Tournament selection, order crossover, swap mutation and runway reassignment
explore alternatives without guaranteeing a global optimum.

## Measured results

<!-- RESULTS:START -->
<!-- RESULTS:END -->

## Reproducing the comparison

Edit `atc/config.py` and regenerate the report after changing the experiment.
Both interfaces recompute the decisions. For matching code and results they
show the saved report runtimes from `atc/timings.json`. Otherwise they label
fresh measurements as live. Elapsed times vary between runs. Random mean
shows time per trial and Random best shows time for the entire sampled batch.
Times cover schedule generation and evaluation, excluding layout generation
and rendering.

The domain contains immutable inputs. Search and scheduling consume those
inputs. The experiments module returns outcomes to a common table formatter.
The window test skips when Tk or a display is unavailable.
"""


def markdown(table: Table) -> str:
    """Render a Markdown table with right-aligned numerical columns."""
    separator = ("---",) + ("---:",) * (len(table.columns) - 1)
    rows = (table.columns, separator, *table.rows)
    return "\n".join("| " + " | ".join(row) + " |" for row in rows)


def results(data: Experiment) -> str:
    """Generate all numerical content from the run and its settings."""
    scene = data.scene
    grid = scene.grid
    aircraft = scene.aircraft[0]
    target = scene.runways[0]
    details = (
        f"Grid {grid.size} × {grid.size} · "
        f"{len(grid.blocked)} blocked cells · "
        f"{len(scene.aircraft)} aircraft · {len(scene.runways)} runways.\n\n"
        f"Route {aircraft.id} ({aircraft.position.x}, {aircraft.position.y}) "
        f"to runway {target.id} ({target.cell.x}, {target.cell.y}). "
        f"Minutes per move: {c.MINUTES_PER_CELL}. "
        f"Runway separation: {c.RULES.separation} min.\n\n"
        f"Seeds: layout {c.SCENARIO_SEED}, genetic {c.GA_SEED}, "
        f"random {c.RANDOM_SEED}. Random trials: {c.RANDOM_TRIALS}. "
        f"Population: {c.GA.population}. Generations: {c.GA.generations}.\n\n"
        f"Delay weight: {c.RULES.delay_weight}. "
        f"Penalty per late landing: {c.RULES.fuel_penalty}."
    )
    blocks = [details]
    for table in tables(data):
        blocks.extend((f"### {table.title}", markdown(table)))
    return "\n\n".join(blocks)


def write_report(root: Path = ROOT) -> Experiment:
    """Benchmark afresh and replace only the marked README content."""
    path = root / "README.md"
    text = path.read_text(encoding="utf-8") if path.exists() else TEMPLATE
    if (text.count(START) != 1 or text.count(END) != 1
            or text.index(END) < text.index(START)):
        raise ValueError("Expected a unique ordered pair of result markers.")
    data = run()
    before = text.split(START)[0]
    after = text.split(END)[1]
    updated = f"{before}{START}\n{results(data)}\n{END}{after}"
    timing = {"signature": signature(data), "milliseconds": data.milliseconds}
    (root / c.BENCHMARK_FILE).write_text(
        json.dumps(timing, indent=2) + "\n", encoding="utf-8")
    path.write_text(updated, encoding="utf-8")
    return data


if __name__ == "__main__":
    write_report()
