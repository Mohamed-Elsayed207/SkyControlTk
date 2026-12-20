# SKY CONTROL X

SKY CONTROL X is an educational air traffic simulator built with Python and Tkinter. Plan routes around storms, assign aircraft to runways, and watch the resulting landing schedule play out on a circular radar.

![Tower view showing aircraft, routes, and the landing queue](docs/radar.png)

## Quick start

Use Python 3.10 or newer. The desktop interface and GUI tests require Tkinter. The simulator uses only the Python standard library and runs offline.

From the directory containing `main.py`, run the desktop app.

```bash
python main.py
```

To compare algorithms in the terminal without opening a window, run the headless report.

```bash
python main.py --headless
```

Run the test suite from the same directory.

```bash
python -m unittest discover -s tests
```

## Try a scenario

1. Select **Compare All** to run A*, Uniform Cost Search, and Greedy Best-First Search on the same scenario. Select a result and return to **Tower**.
2. Select an aircraft on the radar or in the landing queue. Open [World](docs/world.png) to change its speed, fuel deadline, or priority. Apply the changes before selecting another aircraft.
3. Before starting, use **Place / Remove Storm** to add a storm or click inside an existing storm to remove it. Select **Finish Storms** when done.
4. Use **Start** to run or resume, **Pause** to freeze the clock, and **Step** to advance one simulated minute. **Reset** returns to minute zero and keeps the last applied settings.

The clock shows minutes and seconds. Flight times and landing slots use decimal minutes. **W** indicates an entry hold, **✓** marks a landing, and **!** flags a slot after the fuel deadline. Aircraft marked **No route** have no reachable runway and receive no landing slot.

## How planning works

The default scenario starts with eight aircraft and two runways. Each search method solves 16 route problems, one for every aircraft–runway pair. The scheduler uses those results to choose a runway and landing time for each reachable aircraft. A final pass checks whether the aircraft can fly those routes together.

### Route search

Each search starts at the aircraft’s entry cell and ends at a runway threshold. The algorithms share the same grid and movement rules. They differ in how they choose the next cell to explore.

| Algorithm | Priority | What to look for |
| --- | --- | --- |
| [Uniform Cost Search](atc/search/ucs.py) | Cost already paid, `g` | Finds a minimum-cost route and provides a reference for checking A*. |
| [Greedy Best-First Search](atc/search/greedy.py) | Estimated cost to the goal, `h` | Can reach the goal quickly but may take an expensive route through weather. |
| [A*](atc/search/astar.py) | `g + h` | Uses the distance estimate to guide the search while accounting for costs already paid. |

The [search result](atc/search/base.py) records the final path and the cells expanded during the search. Two algorithms can find the same path while exploring very different numbers of cells. Turn on **Expanded Cells** and **Search Frontier** to see where their decisions diverge.

Choose a distance estimate in [Route](docs/route.png). The interface adjusts incompatible settings automatically.

| Movement | Supported estimates |
| --- | --- |
| Four directions | Manhattan, Euclidean, Chebyshev, Octile |
| Eight directions, diagonal cost 1 | Chebyshev |
| Eight directions, diagonal cost √2 | Octile, Euclidean, Chebyshev |

Horizontal and vertical moves cost 1. Diagonal moves cannot cut across blocked corners. **Blocked** storms prevent entry. **Weighted** storms add a penalty of 0–15 for each storm cell entered. The default uses four directions, Manhattan distance, and blocked storms.

**Moves** counts steps. **Cost** includes movement and weather charges. Dividing cost by speed gives flight time before any entry hold.

### Genetic scheduling

A candidate schedule has two parts. The **order** determines which aircraft gets first choice of a slot on a shared runway. The **assignment** maps each aircraft to a runway. Aircraft on different runways can land at the same time.

For each aircraft, the [schedule decoder](atc/scheduling/fitness.py) takes the later of its earliest arrival and the runway’s next available time. It then reserves that runway for another four minutes by default.

The [genetic algorithm](atc/scheduling/genetic.py) starts with a first-come, first-served schedule and random alternatives. Each generation keeps the best two schedules, selects parents through tournaments, and combines their landing orders. Mutation can swap two aircraft or change one runway assignment. The default run uses 56 candidates over 60 generations.

Lower scores are better. With the default [fitness weights](docs/weights.png), the score is

```text
score = sum(priority × delay in minutes)
      + 10,000 × number of aircraft landing after their fuel deadline
      +     50 × total minutes beyond fuel deadlines
```

The large penalty makes missed fuel deadlines expensive. A schedule can still contain late aircraft, so check the **!** indicators. Use [Genetic Lab](docs/lab.png) to inspect individual generations and [GA settings](docs/ga.png) to try a different population or mutation rate.

### Conflict checks before playback

Runway spacing controls when aircraft land. Two routes can still cross on approach. The [separation planner](atc/separation.py) checks the closest distance between aircraft over each overlapping pair of flight segments, including crossings between radar frames.

The planner processes flights in landing order and aims to keep aircraft centres at least two grid cells apart. It tries alternate routes around conflicts and can hold an aircraft at its entry point. If a flight needs a later slot, the planner updates subsequent runway availability and recalculates delay and fuel penalties.

### Follow one flight on the radar

With the default **A\*** scenario, select **SKC684** in **Tower**. Its route to runway B costs 19 units. At speed 2, that takes 9.5 minutes of flight. **SKC460** already has the 9.5-minute slot on B.

| Simulation clock | What happens |
| --- | --- |
| 00:00 | SKC684 waits at its entry point. |
| 04:00 | SKC684 starts flying its revised route. |
| 09:30 | SKC460 lands on B while SKC684 is still approaching. |
| 13:30 | SKC684 lands on B, four minutes after SKC460. |

This example is covered by the [separation regression tests](tests/test_separation.py). The simulator plans trajectories before playback and uses fictional grid units. It is intended for classroom experiments only.

## Explore the results

| View | What to inspect |
| --- | --- |
| [Tower](docs/radar.png) | Select an aircraft to follow its planned route and current position. |
| [Compare](docs/compare.png) | Compare moves, expanded nodes, runtime, delays, and runway alternatives. |
| [Search replay](docs/frontier.png) | Follow expanded cells and the search frontier independently of the flight clock. |
| [Genetic Lab](docs/lab.png) | Select a generation to inspect its best chromosome and decoded schedule. |
| [Black Box](docs/blackbox.png) | Inspect fleet positions at a recorded event without moving the live clock. The log lasts for the current session. |

## Project structure

| Location | Responsibility |
| --- | --- |
| [main.py](main.py) | Desktop and headless entry point |
| [atc/domain](atc/domain) | Aircraft, runways, grid cells, and movement costs |
| [atc/scenario.py](atc/scenario.py) | Scenario generation and storm editing |
| [atc/search](atc/search) | Pathfinding algorithms and route reconstruction |
| [atc/scheduling](atc/scheduling) | Genetic optimization, fitness scoring, and baselines |
| [atc/experiments.py](atc/experiments.py) | Search and scheduling comparisons |
| [atc/separation.py](atc/separation.py) | Trajectory checks, rerouting, and entry holds |
| [atc/simulation.py](atc/simulation.py) | Simulation clock and aircraft positions |
| [atc/gui.py](atc/gui.py) and [atc/radar.py](atc/radar.py) | Desktop controls and radar rendering |
| [tests](tests) | Automated tests |

Additional guides in Arabic are available in the [code walkthrough](docs/CODE_GUIDE.md) and [demo and discussion guide](docs/DEMO_AND_QA.md).
