"""Sky Control X. Interactive Tk view of the course experiments."""
import tkinter as tk
from concurrent.futures import Future, ThreadPoolExecutor
from dataclasses import replace
from functools import partial
from math import atan2, cos, pi, sin
from tkinter import ttk
from typing import Callable

from atc import config as c
from atc.domain import Cell, Scenario
from atc.experiments import Experiment, routes, run
from atc.presentation import Table, display_data, tables
from atc.search import SearchResult


def frame(parent: tk.Misc, color: str = c.PANEL) -> tk.Frame:
    """Create a borderless surface."""
    return tk.Frame(parent, bg=color, bd=0)


def label(parent: tk.Misc, text: str, size: int = 13, color: str = c.TEXT,
          bold: bool = False, mono: bool = False) -> tk.Label:
    """Use pixel-sized fonts for consistent sizing across DPI settings."""
    font = ("Consolas" if mono else c.FONT, -size, "bold" if bold else "normal")
    return tk.Label(parent, text=text, bg=parent["bg"], fg=color,
                    font=font, padx=0, pady=0, anchor="w", bd=0)


def button(parent: tk.Misc, text: str,
           action: Callable[[], None]) -> tk.Button:
    """Create a keyboard-usable command with clear focus and hover states."""
    return tk.Button(parent, text=text, command=action, bg=c.SURFACE,
                     activebackground=c.HIGHLIGHT, activeforeground=c.ACCENT,
                     fg=c.TEXT, relief="flat", bd=0, highlightthickness=0,
                     cursor="hand2", font=(c.FONT, -13, "bold"), pady=6,
                     padx=9, disabledforeground=c.MUTED)


def activate(widget: tk.Button, on: bool) -> None:
    """Show the active option in a mutually exclusive group."""
    widget.configure(bg=c.ACCENT if on else c.SURFACE,
                     fg=c.BACKGROUND if on else c.TEXT)


def draw_grid(canvas: tk.Canvas, scene: Scenario, route: SearchResult,
              flight: int, lane: int) -> None:
    """Fit a square grid and clickable entry markers in the available space."""
    canvas.delete("all")
    w = max(1, canvas.winfo_width())
    h = max(1, canvas.winfo_height())
    n = scene.grid.size
    side = max(n, min(w, h) - 2 * c.MAP_GUTTER)
    step = side / n
    x0, y0 = (w - side) / 2, (h - side) / 2

    def center(cell: Cell) -> tuple[float, float]:
        """Map a cell to its center."""
        return x0 + (cell.x + .5) * step, y0 + (cell.y + .5) * step

    for i in range(n + 1):
        shade = c.GRID_LINE if i % 5 else "#245064"
        x, y = x0 + step * i, y0 + step * i
        canvas.create_line(x, y0, x, y0 + side, fill=shade)
        canvas.create_line(x0, y, x0 + side, y, fill=shade)
    for radius in (side / 8, side / 4, side * .375, side / 2):
        canvas.create_oval(w / 2 - radius, h / 2 - radius, w / 2 + radius,
                           h / 2 + radius, outline="#21505B")
    for cell in scene.grid.blocked:
        x, y = center(cell)
        r = step / 2 - 1
        canvas.create_rectangle(x - r, y - r, x + r, y + r,
                                fill=c.OBSTACLE, outline="", tags="blocked")
    if len(route.path) > 1:
        coords = [v for p in route.path for v in center(p)]
        for thickness, color, tag in ((7, "#116158", "glow"),
                                      (3, c.ACCENT, "route")):
            canvas.create_line(*coords, width=thickness, fill=color,
                               joinstyle=tk.ROUND, tags=tag)
        for p in route.path[1:-1:5]:
            x, y = center(p)
            canvas.create_oval(x-2, y-2, x+2, y+2, fill=c.TEXT, outline="")
    for i, runway in enumerate(scene.runways):
        x, y = center(runway.cell)
        tag = f"lane{i}"
        color = c.RUNWAY_COLOR if lane == i else c.MUTED
        canvas.create_rectangle(x-7, y-12, x+7, y+12, fill=c.BACKGROUND,
                                outline=color, width=2, tags=tag)
        canvas.create_text(x, y, text=runway.id, fill=color, tags=tag,
                           font=("Consolas", -13, "bold"))
    for i, aircraft in enumerate(scene.aircraft):
        cell = aircraft.position
        x, y = center(cell)
        dx = (cell.x == n - 1) - (cell.x == 0)
        dy = (cell.y == n - 1) - (cell.y == 0)
        tag = f"flight{i}"
        color = c.ACCENT if i == flight else c.AIRCRAFT
        angle = atan2(h/2-y, w/2-x) + pi/2
        if i == flight:
            canvas.create_oval(x-13, y-13, x+13, y+13, outline=color,
                               fill=c.HIGHLIGHT, tags=tag)
        shape = ((0, -10), (2, -3), (9, 2), (9, 4), (2, 2), (1, 6),
                 (4, 9), (0, 8), (-4, 9), (-1, 6), (-2, 2), (-9, 4),
                 (-9, 2), (-2, -3))
        points = [(x + a*cos(angle) - b*sin(angle),
                   y + a*sin(angle) + b*cos(angle)) for a, b in shape]
        canvas.create_polygon(points, fill=color, tags=("aircraft", tag))
        canvas.create_text(x+dx*27, y+dy*24, text=aircraft.id,
                           font=("Consolas", -11, "bold"), fill=color,
                           tags=tag)


def _theme(root: tk.Tk) -> None:
    style = ttk.Style(root)
    style.theme_use("clam")
    style.configure("Treeview", background=c.PANEL, foreground=c.TEXT,
                    fieldbackground=c.PANEL, rowheight=c.ROW_HEIGHT,
                    font=("Consolas", -13), borderwidth=0, relief="flat")
    style.layout("Treeview", [("Treeview.treearea", {"sticky": "nswe"})])
    style.configure("Treeview.Heading", background=c.SURFACE,
                    foreground=c.MUTED, font=(c.FONT, -12, "bold"),
                    relief="flat", padding=(3, 6), borderwidth=0)
    style.map("Treeview.Heading", background=[("active", c.SURFACE)])
    style.map("Treeview", background=[("selected", c.HIGHLIGHT)],
              foreground=[("selected", c.ACCENT)])
    style.configure("TCombobox", arrowcolor=c.ACCENT, padding=6,
                    bordercolor=c.GRID_LINE, lightcolor=c.SURFACE,
                    darkcolor=c.SURFACE, background=c.SURFACE)
    style.map("TCombobox", fieldbackground=[("readonly", c.SURFACE)],
              foreground=[("readonly", c.TEXT)],
              selectbackground=[("readonly", c.SURFACE)],
              selectforeground=[("readonly", c.ACCENT)])
    root.option_add("*TCombobox*Listbox.background", c.SURFACE)
    root.option_add("*TCombobox*Listbox.foreground", c.TEXT)


def _table(parent: tk.Frame, table: Table) -> ttk.Treeview:
    view = ttk.Treeview(parent, columns=table.columns, show="headings",
                        height=len(table.rows), selectmode="none")
    for i, key in enumerate(table.columns):
        align = "center" if i else "w"
        view.column(key, width=58 if i else 98, anchor=align)
        view.heading(key, text=key, anchor=align)
    view.tag_configure("even", background="#102334")
    view.tag_configure("best", background=c.HIGHLIGHT, foreground=c.ACCENT)
    view.pack(fill="x")
    return view


def _update(view: ttk.Treeview, table: Table, current: int) -> None:
    view.delete(*view.get_children())
    for i, row in enumerate(table.rows):
        tag = "best" if i == current else "even" if i % 2 else "odd"
        view.insert("", "end", iid=str(i), values=row, tags=(tag,))


class Window:
    """Keep the scenario fixed while selecting routes or tuning the GA."""

    def __init__(self, root: tk.Tk, data: Experiment, source: str) -> None:
        self.root = root
        self.data = self.original = data
        self.source = self.original_source = source
        self.flight = self.lane = 0
        self.settings = c.GA
        self.inputs: dict[str, tk.Scale] = {}
        self.job = 0
        self.pool = ThreadPoolExecutor(max_workers=1)
        root.protocol("WM_DELETE_WINDOW", self.close)
        root.title("SKY CONTROL X   /   Air Traffic Control Simulator")
        root.configure(bg=c.BACKGROUND)
        root.minsize(*c.MIN_WINDOW)
        width = min(c.WINDOW_SIZE[0], root.winfo_screenwidth() - 56)
        height = min(c.WINDOW_SIZE[1], root.winfo_screenheight() - 108)
        root.geometry(f"{width}x{height}")
        _theme(root)
        self._header(root)
        desk = frame(root, c.GRID_LINE)
        desk.pack(fill="both", expand=True, padx=12, pady=(0, 12))
        desk.rowconfigure(0, weight=1)
        desk.columnconfigure(0, minsize=190, weight=1)
        desk.columnconfigure(1, minsize=410, weight=7)
        desk.columnconfigure(2, minsize=390, weight=2)
        left, middle, right = (frame(desk) for _ in range(3))
        for i, panel in enumerate((left, middle, right)):
            panel.grid(row=0, column=i, sticky="nsew", padx=(1, 1), pady=1)
            panel.grid_propagate(False)
            panel.pack_propagate(False)
        self._roster(left)
        self._map(middle)
        self._comparisons(right)
        self._controls(right)
        self.show_lab(False)
        self.draw()

    def _header(self, root: tk.Tk) -> None:
        bar = frame(root, c.BACKGROUND)
        bar.pack(fill="x", padx=16, pady=11)
        icon = tk.Canvas(bar, width=36, height=36, bg=c.BACKGROUND,
                         highlightthickness=0)
        icon.pack(side="left")
        for r in (10, 16):
            icon.create_oval(18-r, 18-r, 18+r, 18+r, outline=c.ACCENT)
        icon.create_line(18, 18, 31, 5, fill=c.ACCENT, width=2)
        icon.create_oval(15, 15, 21, 21, fill=c.ACCENT, outline="")
        label(bar, " SKY CONTROL", 20, bold=True).pack(side="left")
        label(bar, " X", 20, c.ACCENT, True).pack(side="left", padx=(0, 30))
        self.tower = button(bar, "Control tower", partial(self.show_lab, False))
        self.lab = button(bar, "Genetic lab", partial(self.show_lab, True))
        self.tower.pack(side="left")
        self.lab.pack(side="left", padx=6)
        button(bar, "↺  Reset", self.reset).pack(side="right")
        self.status = label(bar, "", 12, c.ACCENT, True, True)
        self.status.pack(side="right", padx=15)

    def _roster(self, panel: tk.Frame) -> None:
        panel.configure(padx=10, pady=13)
        flights = self.data.scene.aircraft
        label(panel, f"INBOUND   /   {len(flights):02}", 14, c.ACCENT,
              True, True).pack(anchor="w")
        label(panel, "Select an aircraft", 12, c.MUTED).pack(anchor="w")
        label(panel, " ID     ETA  FUEL PRI", 13, c.MUTED, mono=True).pack(
            anchor="w", pady=(12, 5))
        self.flights = []
        for i, f in enumerate(flights):
            text = f" {f.id}   {f.arrival:>3}   {f.fuel:>3}   {f.priority:>2}"
            row = button(panel, text, partial(self.pick, i, None))
            row.configure(font=("Consolas", -13), anchor="w", pady=2, padx=1)
            row.pack(fill="both", expand=True, pady=1)
            self.flights.append(row)
        label(panel, "ETA & fuel in minutes", 12, c.MUTED).pack(
            anchor="w", pady=(10, 0))
        label(panel, "ROUTE TARGET", 12, c.MUTED, True, True).pack(
            anchor="w", pady=(14, 5))
        lanes = frame(panel)
        lanes.pack(fill="x")
        self.lanes = []
        for i, runway in enumerate(self.data.scene.runways):
            key = button(lanes, "RWY " + runway.id, partial(self.pick, None, i))
            key.pack(side="left", fill="x", expand=True, padx=2)
            self.lanes.append(key)

    def _map(self, parent: tk.Frame) -> None:
        line = frame(parent)
        line.pack(fill="x", padx=14, pady=10)
        self.title = label(line, "", 16, bold=True)
        self.title.pack(side="left")
        self.choice = ttk.Combobox(line, state="readonly", width=9,
                                   font=(c.FONT, -14, "bold"),
                                   values=[k for k, _ in self.data.searches])
        self.choice.pack(side="right")
        self.choice.current(0)
        self.choice.bind("<<ComboboxSelected>>", self.draw)
        stats = frame(parent, c.SURFACE)
        stats.pack(side="bottom", fill="x")
        self.values = []
        for text in ("MOVES", "EXPANDED", "GA SLOT"):
            box = frame(stats)
            box.pack(side="left", expand=True, fill="both", padx=1, pady=1)
            label(box, text, 11, c.MUTED, True, True).pack(pady=(6, 0))
            value = label(box, "", 19, c.ACCENT, True, True)
            value.pack(pady=(0, 5))
            self.values.append(value)
        legend = frame(parent)
        legend.pack(side="bottom", fill="x", pady=8)
        for text, col in (("▲ Aircraft", c.AIRCRAFT), ("■ Blocked", c.MUTED),
                          ("━ Path", c.ACCENT), ("▥ Runway", c.RUNWAY_COLOR)):
            label(legend, text, 12, col).pack(side="left", expand=True)
        self.canvas = tk.Canvas(parent, bg=c.MAP_BG, highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)
        self.canvas.bind("<Configure>", self._paint)
        self.canvas.bind("<Button-1>", self._map_click)

    def _map_click(self, event: tk.Event) -> None:
        for tag in self.canvas.gettags("current"):
            if tag.startswith("flight"):
                self.pick(int(tag[6:]), None)
            elif tag.startswith("lane"):
                self.pick(None, int(tag[4:]))

    def _paint(self, event: tk.Event | None = None) -> None:
        route = self.data.searches[self.choice.current()][1]
        draw_grid(self.canvas, self.data.scene, route, self.flight, self.lane)

    def _comparisons(self, parent: tk.Frame) -> None:
        self.results = frame(parent)
        panel = self.results
        panel.configure(padx=10, pady=12)
        search, schedules = tables(self.data)
        label(panel, search.title, 17, bold=True).pack(anchor="w")
        label(panel, "Select a row to draw its path", 12, c.MUTED).pack(
            anchor="w", pady=(0, 7))
        search_view = _table(panel, search)
        search_view.configure(cursor="hand2")
        search_view.bind("<Button-1>", self._select_method)
        self.formula = label(panel, "", 13, c.ACCENT, True, True)
        self.formula.pack(anchor="w", pady=(8, 15))
        label(panel, schedules.title, 17, bold=True).pack(anchor="w")
        label(panel, "All aircraft   /   Lower fitness is better",
              12, c.MUTED).pack(anchor="w", pady=(0, 7))
        self.views = search_view, _table(panel, schedules)
        self.timing = label(panel, "", 12, c.MUTED)
        self.timing.pack(anchor="w", pady=(8, 2))
        label(panel, "W. delay = priority-weighted minutes", 12,
              c.MUTED).pack(anchor="w")
        label(panel, "Fuel late = landings past the fuel deadline",
              12, c.MUTED).pack(anchor="w")
        label(panel, "Random mean: ms per trial   /   Best: batch ms",
              12, c.MUTED).pack(anchor="w")

        self.order = frame(panel, c.SURFACE)
        self.order.pack(fill="x", pady=(15, 0))
        label(self.order, "GA LANDING ORDER", 12, c.ACCENT, True, True).pack(
            anchor="w", padx=10, pady=(8, 2))
        self.order_lines = []
        for _ in self.data.scene.runways:
            line = label(self.order, "", 12, c.TEXT, mono=True)
            line.pack(anchor="w", padx=10, pady=3)
            self.order_lines.append(line)
        panel.bind("<Configure>", self._fit_order)

    def _fit_order(self, event: tk.Event) -> None:
        if event.height < 615:
            self.order.pack_forget()
        elif not self.order.winfo_manager():
            self.order.pack(fill="x", pady=(15, 0))

    def _select_method(self, event: tk.Event) -> str:
        row = self.views[0].identify_row(event.y)
        if row:
            self.choice.current(int(row))
            self.draw()
        return "break"

    def _controls(self, parent: tk.Frame) -> None:
        self.controls = frame(parent)
        panel = self.controls
        panel.configure(padx=16, pady=12)
        label(panel, "Genetic algorithm", 18, bold=True).pack(anchor="w")
        label(panel, f"Order crossover   /   Fixed seed {c.GA_SEED}",
              13, c.MUTED).pack(anchor="w", pady=(0, 5))
        for key, text, low, high, resolution in c.GA_CONTROLS:
            line = frame(panel)
            line.pack(fill="both", expand=True)
            label(line, text, 13, bold=True).pack(side="left")
            scale = tk.Scale(line, from_=low, to=high, resolution=resolution,
                             orient="horizontal", length=175, width=7,
                             bg=c.PANEL, fg=c.ACCENT, troughcolor=c.GRID_LINE,
                             activebackground=c.ACCENT, highlightthickness=0,
                             bd=0, sliderlength=16, font=("Consolas", -12))
            scale.set(getattr(self.settings, key))
            scale.pack(side="right")
            self.inputs[key] = scale
        self.run_button = button(panel, "Run & compare", self.apply)
        activate(self.run_button, True)
        self.run_button.pack(fill="x", pady=9)
        label(panel, "Custom settings affect this window only.", 12,
              c.MUTED).pack(anchor="w")

    def show_lab(self, enabled: bool) -> None:
        """Switch the right panel without changing the route."""
        activate(self.tower, not enabled)
        activate(self.lab, enabled)
        self.controls.pack_forget()
        self.results.pack_forget()
        panel = self.controls if enabled else self.results
        panel.pack(fill="both", expand=True)

    def pick(self, flight: int | None, lane: int | None) -> None:
        """Recalculate all searches while preserving airport-wide schedules."""
        if flight is not None:
            self.flight = flight
        if lane is not None:
            self.lane = lane
        paths = routes(self.data.scene, self.flight, self.lane)
        self.data = replace(self.data, searches=paths)
        self.draw()

    def apply(self) -> None:
        """Run an isolated comparison without blocking the Tk event loop."""
        cfg = c.GeneticSettings(**{k: v.get() for k, v in self.inputs.items()})
        self.job += 1
        self.run_button.configure(state="disabled", text="Optimizing…")
        task = self.pool.submit(run, settings=cfg)
        self._poll(task, self.job, cfg)

    def _poll(self, task: Future[Experiment], job: int,
              cfg: c.GeneticSettings) -> None:
        if job != self.job:
            return
        if not task.done():
            self.root.after(50, self._poll, task, job, cfg)
            return
        self.run_button.configure(state="normal", text="Run & compare")
        self.settings = cfg
        self.data = task.result()
        self.source = "Live timings"
        self.pick(None, None)
        self.show_lab(False)

    def reset(self) -> None:
        """Restore the original report inputs and recorded times."""
        self.job += 1
        self.run_button.configure(state="normal", text="Run & compare")
        self.settings = c.GA
        for k, v in self.inputs.items():
            v.set(getattr(c.GA, k))
        self.data = self.original
        self.source = self.original_source
        self.flight = self.lane = 0
        self.choice.current(0)
        self.show_lab(False)
        self.draw()

    def close(self) -> None:
        """Discard queued experiments and release the window."""
        self.job += 1
        self.pool.shutdown(wait=False, cancel_futures=True)
        self.root.destroy()

    def draw(self, event: tk.Event | None = None) -> None:
        """Refresh map, active indicators and measured comparisons."""
        index = self.choice.current()
        name, route = self.data.searches[index]
        scene = self.data.scene
        flight = scene.aircraft[self.flight]
        target = scene.runways[self.lane]
        self.title.configure(text=f"{flight.id}   →   RWY {target.id}")
        for i, b in enumerate(self.flights):
            activate(b, i == self.flight)
        for i, b in enumerate(self.lanes):
            activate(b, i == self.lane)
        selected = next(s for s in self.data.genetic.landings
                        if s.flight == flight)
        moves = route.path_length
        self.values[0].configure(text="No path" if moves is None else moves)
        self.values[1].configure(text=route.expanded_nodes)
        self.values[2].configure(
            text=f"{selected.runway.id} · {selected.time} min",
            fg=c.RUNWAY_COLOR if selected.time > flight.fuel else c.ACCENT)
        custom = self.flight or self.lane or self.settings != c.GA
        mode = "CUSTOM" if custom else "DEFAULT"
        self.status.configure(text=f"{mode}   /   {scene.grid.size} × "
                              f"{scene.grid.size}   /   SEED {c.SCENARIO_SEED}")
        self.timing.configure(text=f"{self.source}   ·   {c.RANDOM_TRIALS} "
                              "random trials")
        formula = {"A*": "g + h", "UCS": "g", "Greedy": "h"}[name]
        self.formula.configure(text=f"{name}   /   f = {formula}   ·   "
                               + ("Manhattan" if name != "UCS" else "Unit cost"))
        search, schedules = tables(self.data)
        _update(self.views[0], search, index)
        best = min(range(len(self.data.schedules)),
                   key=lambda i: self.data.schedules[i].fitness)
        _update(self.views[1], schedules, best)
        for runway, line in zip(scene.runways, self.order_lines):
            ids = [slot.flight.id for slot in self.data.genetic.landings
                   if slot.runway == runway]
            line.configure(text=runway.id + "   " + " > ".join(ids),
                           wraplength=max(330, self.results.winfo_width()-45))
        self._paint()


def main() -> None:
    """Open the simulator window."""
    data, source = display_data(run())
    root = tk.Tk()
    Window(root, data, source)
    root.mainloop()

