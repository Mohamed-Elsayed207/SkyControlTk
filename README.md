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

### Route search

Each algorithm searches from every aircraft entry point to every runway. A* ranks cells by accumulated cost plus estimated remaining cost. Uniform Cost Search uses accumulated cost alone. Greedy Best-First Search uses the estimate alone.

Choose a distance estimate in [Route](docs/route.png). The interface adjusts incompatible settings automatically.

| Movement | Supported estimates |
| --- | --- |
| Four directions | Manhattan, Euclidean, Chebyshev, Octile |
| Eight directions, diagonal cost 1 | Chebyshev |
| Eight directions, diagonal cost √2 | Octile, Euclidean, Chebyshev |

Horizontal and vertical moves cost 1. Diagonal moves cannot cut across blocked corners. **Blocked** storms prevent entry. **Weighted** storms add a penalty of 0–15 for each storm cell entered. The default uses four directions, Manhattan distance, and blocked storms.

**Moves** counts steps. **Cost** includes movement and weather charges. Dividing cost by speed gives flight time before any entry hold.

### Landing schedule and separation

A genetic algorithm searches for a landing order and runway assignments. It minimizes priority-weighted delay and penalties for exceeding fuel deadlines. Compare its performance with first-come, first-served and random schedules. Tune [GA settings](docs/ga.png) and [fitness weights](docs/weights.png) before running a new plan.

Before playback, the simulator checks trajectories in landing order. It tries alternate routes or delays entry to maintain two grid cells of clearance. The default interval between landings on the same runway is four simulated minutes. These are educational simulation parameters, not real-world aviation standards.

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
