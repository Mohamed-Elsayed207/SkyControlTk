# Air Traffic Control Simulator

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
Grid 40 × 40 · 336 blocked cells · 12 aircraft · 2 runways.

Route AC01 (6, 0) to runway A (18, 20). Minutes per move: 1. Runway separation: 4 min.

Seeds: layout 47, genetic 71, random 93. Random trials: 100. Population: 56. Generations: 60.

Delay weight: 1. Penalty per late landing: 10000.

### Route search

| Method | Moves | Expanded |
| --- | ---: | ---: |
| A* | 32 | 110 |
| UCS | 32 | 469 |
| Greedy | 38 | 41 |

### Landing schedules

| Method | W. delay | Fuel late | Fitness | ms |
| --- | ---: | ---: | ---: | ---: |
| FCFS | 161 | 1 | 10161 | 0.068 |
| Random mean | 463.3 | 6.49 | 65363.3 | 0.026 |
| Random best | 259 | 3 | 30259 | 2.572 |
| Genetic | 125 | 1 | 10125 | 119.353 |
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
