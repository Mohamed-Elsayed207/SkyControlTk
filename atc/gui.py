"""Desktop controls. Tk owns all drawing, the worker owns calculations."""
import tkinter as tk
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from time import monotonic
from tkinter import ttk

from atc import config as cfg
from atc.domain.travel import ROOT_TWO, Travel
from atc.experiments import COLUMNS, compare, run
from atc.radar import AMBER, BG, LABEL, ACCENT, MUTED, RED, SMALL, WHITE, Scope
from atc.scenario import build, generate
from atc.search import STRATEGIES
from atc.simulation import Clock, locate
from atc.style import BODY, EDGE, MONO, PANEL, button, label, section, table, theme

LIMITS = {
    "Aircraft": (1, 12), "Runways": (1, 4),
    "Fuel · min": (0, 180), "Speed · cells/min": (.25, 5),
    "Priority": (1, 5), "Population": (8, 120), "Generations": (1, 100),
    "Delay weight": (1, 100), "Fuel penalty": (0, 100000),
    "Tournament": (1, 120), "Elites": (1, 119), "Crossover": (0., 1.),
    "Swap mutation": (0., 1.), "Runway mutation": (0., 1.),
    "Late minute": (0, 10000),
}


def calculate(setup, method, all_methods):
    """No Tk objects cross into this worker."""
    return compare(setup) if all_methods else {method: run(setup, method)}


def stamp(minute):
    seconds = int(minute*60)
    return f"{seconds//60:02}:{seconds%60:02}"


class Window:
    """Controller for an immutable preflight snapshot and one active plan."""

    def __init__(self, root):
        self.root = root
        root.title("SKY CONTROL X   /   Educational ATC simulator")
        root.configure(bg=EDGE)
        root.minsize(1100, 650)
        width = min(1366, root.winfo_screenwidth()-18)
        height = min(768, root.winfo_screenheight()-90)
        root.geometry(f"{width}x{height}")
        theme(root)
        self.clock = Clock()
        self.setup = generate()
        self.selected = self.setup.scene.aircraft[4].id
        self.pool = ThreadPoolExecutor(max_workers=1)
        self.pending = None
        self.results = {}
        self.method = "A*"
        self.storm_mode = False
        self.fields = {}
        self.states = {}
        self.last = monotonic()
        self._header()
        self._bottom()
        desk = tk.Frame(root, bg=EDGE)
        desk.pack(fill="both", expand=True)
        desk.rowconfigure(0, weight=1)
        desk.columnconfigure(1, weight=1)
        for index, width in enumerate((210, 1, 234)):
            panel = tk.Frame(desk, bg=PANEL, width=width, padx=11 if width > 1 else 0)
            panel.grid(row=0, column=index, sticky="nsew", padx=(0, 1))
            panel.pack_propagate(False)
            (self._left, self._center, self._right)[index](panel)
        self._load()
        self.log("Sector loaded · start T+00:00")
        self.submit(True)
        root.protocol("WM_DELETE_WINDOW", self.close)
        self.tick()

    @property
    def result(self):
        return self.results.get(self.method)

    def _header(self):
        self.records = []
        self.page = "Tower"
        bar = tk.Frame(self.root, bg=BG, padx=16, pady=10)
        bar.pack(fill="x", pady=(0, 1))
        logo = tk.Canvas(bar, bg=BG, width=31, height=31, highlightthickness=0)
        logo.pack(side="left")
        for radius in (7, 13):
            logo.create_oval(15-radius, 15-radius, 15+radius, 15+radius,
                             outline=ACCENT)
        logo.create_line(15, 15, 24, 6, fill=ACCENT, width=2)
        logo.create_oval(13, 13, 17, 17, fill=ACCENT)
        brand = ("Segoe UI", -16, "bold")
        label(bar, "  SKY CONTROL ", WHITE, brand).pack(side="left")
        label(bar, "X", ACCENT, brand).pack(side="left")
        self.elapsed = label(bar, "", ACCENT, LABEL)
        self.elapsed.pack(side="right", padx=10)
        self.nav = {}
        for name in reversed(("Tower", "Compare", "Genetic Lab", "Black Box")):
            widget = button(bar, name, lambda key=name: self.show(key))
            widget.pack(side="right", padx=3)
            self.nav[name] = widget

    def _bottom(self):
        bar = tk.Frame(self.root, bg=BG, padx=14, pady=9)
        bar.pack(side="bottom", fill="x", pady=(1, 0))
        self.actions = {}
        for text, command in (("START", self.start), ("PAUSE", self.pause),
                              ("STEP", self.step), ("RESET", self.reset)):
            widget = button(bar, text.title(), command, text == "START")
            widget.pack(side="left", padx=3)
            self.actions[text] = widget
        self.compare_button = button(bar, "Compare All", self._compare, True)
        self.compare_button.pack(side="right", padx=4)
        self.notice = label(bar, "", MUTED, LABEL)
        self.notice.pack(side="left", padx=18)
        self.summary = label(bar, "", ACCENT, LABEL)
        self.summary.pack(side="right", padx=12)

    def _compare(self):
        self.show("Compare")
        self.submit(True)

    @staticmethod
    def _highlight(widgets, name):
        for key, item in widgets.items():
            item.configure(bg=ACCENT if key == name else "#2a2e2e",
                           fg=BG if key == name else WHITE)

    def show(self, name):
        """Switch the center workspace, preserving selection and simulation."""
        if name == "Tower" and self.page != name:
            self._reveal()
        self.page = name
        self._highlight(self.nav, name)
        self.pages[name].tkraise()
        if name == "Genetic Lab":
            self.panel("GA")
        if name == "Black Box":
            self._inspect()

    def panel(self, name):
        self._highlight(self.groups, name)
        self.forms[name].tkraise()
        if name != "World" and self.storm_mode:
            self._storm()

    def _fields(self, parent, names):
        for key in names:
            row = tk.Frame(parent, bg=PANEL)
            row.pack(fill="x", pady=5)
            label(row, key, WHITE, BODY).pack(side="left")
            var = tk.StringVar(self.root)
            entry = tk.Entry(row, textvariable=var, font=MONO, justify="right",
                             bg=BG, fg=WHITE, insertbackground=ACCENT, relief="flat",
                             highlightthickness=1, highlightbackground=EDGE,
                             highlightcolor=ACCENT, width=7, disabledbackground=PANEL,
                             disabledforeground=MUTED)
            entry.pack(side="right", ipady=4)
            entry.bind("<Return>", lambda e: self.submit(False))
            self.fields[key] = var, entry

    def _left(self, panel):
        keys = list(LIMITS)
        section(panel, "CONFIGURATION")
        tabs = tk.Frame(panel, bg=PANEL)
        tabs.pack(fill="x", pady=(4, 8))
        tabs.columnconfigure((0, 1), weight=1, uniform="control")
        self.groups, self.forms = {}, {}
        self.apply = button(panel, "Apply settings", self._apply_settings)
        self.apply.pack(side="bottom", fill="x", pady=9)
        host = tk.Frame(panel, bg=PANEL)
        host.pack(fill="both", expand=True)
        for i, title in enumerate(("Route", "GA", "Weights", "World")):
            item = button(tabs, title, lambda key=title: self.panel(key))
            item.grid(row=i//2, column=i%2, sticky="ew", padx=2, pady=2)
            self.groups[title] = item
            self.forms[title] = tk.Frame(host, bg=PANEL)
            self.forms[title].place(relwidth=1, relheight=1)
        route, ga, weights, world = self.forms.values()
        label(route, "Search algorithm", WHITE, BODY).pack(anchor="w", pady=4)
        self.choice = ttk.Combobox(route, values=[k for k, _ in STRATEGIES],
                                   state="readonly", font=BODY)
        self.choice.set(self.method)
        self.choice.pack(fill="x")
        self.choice.bind("<<ComboboxSelected>>", self._change_method)
        self.route_boxes = {}
        for name, choices in (
            ("Distance · h(n)", ("Manhattan", "Octile", "Euclidean", "Chebyshev")),
            ("Movement", ("4 directions", "8 directions")),
            ("Diagonal cost", ("√2", "1")),
            ("Terrain", ("Blocked storms", "Weighted")),
        ):
            label(route, name, WHITE, BODY).pack(anchor="w", pady=(3, 1))
            box = ttk.Combobox(route, values=choices, state="readonly", font=BODY)
            box.current(0)
            box.pack(fill="x")
            box.bind("<<ComboboxSelected>>", lambda event, key=name: self._route_edit(key))
            self.route_boxes[name] = box
        self.heuristic, self.movement, self.diagonal, self.terrain = self.route_boxes.values()
        self.penalty_text = label(route, "Weather penalty", WHITE, BODY)
        self.penalty_text.pack(anchor="w", pady=(4, 0))
        self.penalty = tk.Scale(route, from_=0, to=15, orient="horizontal",
                                showvalue=False, bg=ACCENT, troughcolor="#414844",
                                activebackground=WHITE, bd=0, width=8, sliderlength=15,
                                highlightthickness=0)
        self.penalty.set(3)
        self.penalty.configure(command=lambda value: self._route_edit("Penalty"))
        self.penalty.pack(fill="x", pady=2)
        self.switches = {}
        self.flags = {}
        for key in ("Expanded cells", "Search frontier", "Show path cost"):
            flag = tk.BooleanVar(self.root, key == "Show path cost")
            item = tk.Checkbutton(route, text=key, variable=flag, font=BODY,
                                  fg=WHITE, bg=PANEL, activebackground=PANEL,
                                  selectcolor="#735d37", activeforeground=ACCENT,
                                  command=self._reveal, highlightthickness=0)
            item.pack(anchor="w", pady=1)
            self.switches[key], self.flags[key] = item, flag
        self.speed_text = label(route, "Search reveal speed", WHITE, BODY)
        self.speed_text.pack(anchor="w", pady=(4, 0))
        self.speed = tk.Scale(route, from_=1, to=10, orient="horizontal",
                              showvalue=False, bg=ACCENT, troughcolor="#414844",
                              activebackground=WHITE, bd=0, width=8, sliderlength=15,
                              highlightthickness=0, command=self._speed)
        self.speed.set(6)
        self.speed.pack(fill="x", pady=4)
        self.formula = label(route, "", MUTED, BODY)
        self.formula.pack(anchor="w", pady=3)
        self._fields(ga, keys[5:7]+keys[9:14])
        label(ga, "Probabilities range from 0 to 1.", MUTED, SMALL).pack(anchor="w", pady=10)
        self._fields(weights, keys[7:9]+keys[14:])
        label(weights, "SCHEDULING COST", ACCENT, LABEL).pack(anchor="w", pady=(18, 6))
        label(weights, "Delay × priority × weight\n+ late flights × penalty\n+ late minutes × weight",
              MUTED, BODY).pack(anchor="w")
        self._fields(world, keys[:2])
        self.storm = button(world, "+  Place / remove storm", self._storm)
        self.storm.pack(fill="x", pady=8)
        self.flight_label = section(world, "FLIGHT")
        self.flight_box = ttk.Combobox(world, state="readonly", font=BODY)
        self.flight_box.pack(fill="x", pady=5)
        self.flight_box.bind("<<ComboboxSelected>>", self._choose_code)
        self._fields(world, keys[2:5])
        self.details = label(world, "", ACCENT, LABEL)
        self.details.configure(justify="left")
        self.details.pack(fill="x", pady=7)
        self.panel("Route")

    def _travel(self):
        cost = (ROOT_TWO if self.diagonal.current() == 0 else 1)
        return Travel(self.heuristic.get(), cost if self.movement.current() else 0,
                      self.terrain.current() == 1, self.penalty.get())

    def _sync_route(self):
        active = self.terrain.current() == 1
        self.penalty_text.configure(text=f"Weather penalty      +{self.penalty.get()}" if active
                                    else "Weather penalty     Off", fg=WHITE if active else MUTED)
        state = "normal" if active and not self.pending else "disabled"
        if str(self.penalty["state"]) != state:
            self.penalty.configure(state=state, bg=ACCENT if active else EDGE)

    def _route_edit(self, key):
        """Keep estimates consistent by pairing diagonal and heuristic costs."""
        if key == "Distance · h(n)":
            if self.heuristic.get() == "Manhattan":
                self.movement.current(0)
            elif self.heuristic.get() == "Octile":
                self.movement.current(1)
                self.diagonal.current(0)
            elif self.heuristic.get() == "Euclidean" and self.movement.current():
                self.diagonal.current(0)
        if key == "Diagonal cost":
            self.movement.current(1)
        if self.movement.current():
            if self.diagonal.current():
                self.heuristic.set("Chebyshev")
            elif self.heuristic.get() == "Manhattan":
                self.heuristic.set("Octile")
        self._sync_route()
        if self._travel() != self.setup.scene.grid.travel or self.choice.get() != self.method:
            self.notice.configure(text="Apply settings to recalculate" if self.clock.state == "Ready"
                                  else "Apply & reset starts a new plan at 00:00")

    def _apply_settings(self):
        if self.pending:
            return
        try:
            setup = self._inputs()
        except ValueError as exc:
            self.notice.configure(text=str(exc))
            return
        if self.clock.state != "Ready":
            self.clock.reset()
            self.states.clear()
            self.log("New settings · clock reset")
        self.method = self.choice.get()
        self.submit(False, snapshot=setup)

    def _choose_code(self, event):
        self._select(self.flight_box.get())
        self.flight_box.set(self.selected)

    def _speed(self, value):
        self.speed_text.configure(text=f"Search reveal speed       {value}")
        self._reveal()

    def _reveal(self):
        self.scope.reveal_start = monotonic()

    def _center(self, panel):
        self.pages = {}
        for key in self.nav:
            page = tk.Frame(panel, bg=BG)
            page.place(relwidth=1, relheight=1)
            self.pages[key] = page
        tower = self.pages["Tower"]
        bar = tk.Frame(tower, bg=BG, padx=12, pady=9)
        bar.pack(fill="x")
        self.sector = label(bar, "", MUTED, LABEL)
        self.sector.pack(side="left")
        self.state = label(bar, "", ACCENT, LABEL)
        self.state.pack(side="right")
        self.cost = label(bar, "", ACCENT, LABEL)
        self.cost.pack(side="right", padx=24)
        tk.Frame(tower, bg=EDGE, height=1).pack(fill="x")
        self.scope = Scope(tower, self._clicked)
        self.scope.pack(fill="both", expand=True)
        self._workspaces()
        self.show("Tower")

    def _workspaces(self):
        def heading(page, title, caption):
            label(page, title, WHITE, ("Segoe UI", -21, "bold")).pack(
                anchor="w", padx=20, pady=(20, 4))
            label(page, caption, MUTED, BODY).pack(anchor="w", padx=20, pady=(0, 12))

        page = self.pages["Compare"]
        heading(page, "Fleet comparison", "Select a run before Start. Moves use assigned routes. Expanded counts all flight–runway pairs.")
        self.comparison = table(page, COLUMNS, (80, 77, 103, 90, 68, 76, 80, 79), 3)
        self.comparison.pack(fill="x", padx=20)
        self.comparison.bind("<<TreeviewSelect>>", self._pick_method)
        heading(page, "Landing schedules", "Same fleet and rules   /   Lower cost is better")
        self.baselines = table(page, ("Method", "W. delay", "Fuel late", "Fitness"),
                               (150, 110, 110, 110), 4)
        self.baselines.pack(fill="x", padx=20)
        self.route_label = label(page, "", ACCENT, MONO)
        self.route_label.pack(anchor="w", padx=20, pady=15)
        self.pairs = table(page, ("Runway", "Moves", "Cost", "Expanded", "Flight min"),
                           (90, 90, 90, 105, 105), 4)
        self.pairs.pack(fill="x", padx=20)

        page = self.pages["Genetic Lab"]
        heading(page, "Generation explorer", "Select a generation to inspect its best schedule. Generation 0 is the initial population.")
        self.lab_title = label(page, "", ACCENT, MONO)
        self.lab_title.pack(anchor="w", padx=20, pady=(0, 12))
        group = tk.Frame(page, bg=BG)
        group.pack(fill="both", expand=True, padx=20)
        self.generations = table(group, ("Generation", "Best", "Mean", "Worst"),
                                 (106, 95, 95, 95), 7)
        bar = ttk.Scrollbar(group, command=self.generations.yview)
        bar.pack(side="right", fill="y")
        self.generations.configure(yscrollcommand=bar.set)
        self.generations.pack(fill="both", expand=True)
        self.generations.bind("<<TreeviewSelect>>", self._generation)
        self.genome = label(page, "", ACCENT, LABEL)
        self.genome.configure(wraplength=580, justify="left")
        self.genome.pack(anchor="w", padx=20, pady=14)
        slots = tk.Frame(page, bg=BG)
        slots.pack(fill="x", padx=20, pady=(0, 18))
        self.gen_slots = table(slots, ("Flight", "Runway", "Slot", "Fuel deadline"),
                               (115, 110, 95, 123), 6)
        self._scrollable(slots, self.gen_slots)

        page = self.pages["Black Box"]
        heading(page, "Black Box", "Session history   /   Select an event to inspect the recorded fleet without changing the live clock.")
        log = tk.Frame(page, bg=BG)
        log.pack(fill="both", expand=True, padx=20)
        self.history = table(log, ("Time", "Search", "Event"), (78, 80, 440), 7)
        self._scrollable(log, self.history)
        self.history.bind("<<TreeviewSelect>>", self._inspect)
        self.record_label = label(page, "", ACCENT, MONO)
        self.record_label.pack(anchor="w", padx=20, pady=14)
        records = tk.Frame(page, bg=BG)
        records.pack(fill="x", padx=20, pady=(0, 18))
        self.record_table = table(records, ("Flight", "X", "Y", "State", "RWY", "Slot"),
                                  (95, 60, 60, 110, 65, 75), 8)
        self._scrollable(records, self.record_table)

    @staticmethod
    def _scrollable(parent, view):
        bar = ttk.Scrollbar(parent, command=view.yview)
        bar.pack(side="right", fill="y")
        view.configure(yscrollcommand=bar.set)
        view.pack(side="left", fill="both", expand=True)

    def _inspect(self, event=None):
        selected = self.history.selection()
        if not selected:
            return
        minute, data = self.records[int(selected[0])]
        view = self.record_table
        view.delete(*view.get_children())
        self.record_label.configure(text=f"T+{stamp(minute)}    /    " +
                                    (data.method+"   ·   recorded positions" if data else "No plan yet"))
        if data:
            for flight in data.setup.scene.aircraft:
                pos = locate(data, flight.id, minute)
                slot = next((s for s in data.plan.landings if s.flight.id == flight.id), None)
                view.insert("", "end", values=(flight.id, f"{pos.x:.2f}", f"{pos.y:.2f}",
                            pos.state, slot.runway.id if slot else "—",
                            f"{slot.time:.2f}" if slot else "—"))

    def _analytics(self):
        data = self.result
        for view in (self.baselines, self.generations, self.gen_slots):
            view.delete(*view.get_children())
        for name, plans in (("FCFS", (data.first,)), ("Random mean", data.trials),
                            ("Random best", (min(data.trials, key=lambda p: p.fitness),)),
                            ("Genetic", (data.history[-1][0],))):
            means = [sum(getattr(p, k) for p in plans)/len(plans)
                     for k in ("weighted_delay", "violations", "fitness")]
            self.baselines.insert("", "end", values=(name, *(f"{n:.2f}" for n in means)))
        config = data.setup.settings
        self.lab_title.configure(text=f"{data.method}    /    Population {config.population}    /    Seed {cfg.GA_SEED}")
        for index, (best, mean, worst) in enumerate(data.history):
            self.generations.insert("", "end", iid=str(index), values=(
                index, f"{best.fitness:.2f}", f"{mean:.2f}", f"{worst:.2f}"))
        if data.history:
            last = str(len(data.history)-1)
            self.generations.selection_set(last)
            self.generations.see(last)
            self._generation()
        else:
            self.genome.configure(text="Fewer than two reachable flights · no evolution required")

    def _generation(self, event=None):
        selected = self.generations.selection()
        if not selected or not self.result:
            return
        self.generations.see(selected[0])
        index = int(selected[0])
        best = self.result.history[index][0]
        genes = "   ".join(f"{s.flight.id}/{s.runway.id}" for s in best.landings)
        self.genome.configure(text=f"GEN {index}   /   ORDER + RUNWAY\n{genes}")
        self.gen_slots.delete(*self.gen_slots.get_children())
        for s in sorted(best.landings, key=lambda item: item.time):
            self.gen_slots.insert("", "end", values=(s.flight.id, s.runway.id,
                                                     f"{s.time:.2f}", s.flight.fuel))

    def _right(self, panel):
        self.active = section(panel, "LANDING QUEUE")
        queue_box = tk.Frame(panel, bg=PANEL)
        queue_box.pack(fill="x")
        self.queue = table(queue_box, ("Flight", "RWY", "Fuel", "Slot"),
                           (65, 39, 42, 60), 8)
        self.queue_bar = tk.Scrollbar(queue_box, command=self.queue.yview,
                                      width=11, bg=EDGE, troughcolor=BG)
        self.queue.configure(yscrollcommand=self.queue_bar.set)
        self.queue.pack(side="left", fill="x", expand=True)
        self.queue.bind("<MouseWheel>", self._scroll_queue)
        self.queue.tag_configure("late", foreground=RED)
        self.queue.tag_configure("gone", foreground=MUTED)
        self.queue.tag_configure("hold", foreground=AMBER)
        self.queue.bind("<<TreeviewSelect>>", self._pick_flight)
        self.lanes = label(panel, "", WHITE, BODY)
        self.lanes.pack(fill="x", pady=10)
        self.log_header = section(panel, "DECISION LOG")
        self.events = tk.Text(panel, bg=PANEL, fg=MUTED, font=BODY,
                              height=1, width=1, wrap="word", bd=0, spacing3=10,
                              highlightthickness=0, state="disabled")
        self.events.pack(fill="both", expand=True)
        for color in (ACCENT, MUTED, RED, AMBER):
            self.events.tag_configure(color, foreground=color)

    def log(self, message, color=MUTED):
        key = str(len(self.records))
        self.records.append((self.clock.minute, self.result))
        self.history.insert("", "end", iid=key,
                            values=(stamp(self.clock.minute), self.method, message))
        if self.page != "Black Box" or not self.history.selection():
            self.history.selection_set(key)
            self.history.see(key)
        self.events.configure(state="normal")
        self.events.insert("end", stamp(self.clock.minute)+"  "+message+"\n", color)
        self.events.see("end")
        self.events.configure(state="disabled")

    def _load(self):
        scene = self.setup.scene
        flight = next(f for f in scene.aircraft if f.id == self.selected)
        settings, rules = self.setup.settings, self.setup.rules
        values = (len(scene.aircraft), len(scene.runways), flight.fuel,
                  flight.speed, flight.priority, settings.population,
                  settings.generations, rules.delay_weight, rules.fuel_penalty,
                  settings.tournament, settings.elites, settings.crossover,
                  settings.mutation, settings.reassign, rules.late_weight)
        travel = scene.grid.travel
        self.choice.set(self.method)
        self.heuristic.set(travel.heuristic)
        self.movement.current(int(bool(travel.diagonal)))
        self.diagonal.current(int(travel.diagonal == 1))
        self.terrain.current(int(travel.weighted))
        self.penalty.set(travel.penalty)
        self._sync_route()
        self.flight_box.configure(values=[f.id for f in scene.aircraft])
        self.flight_box.set(self.selected)
        self.lanes.configure(text="    ".join(r.id+" · Open" for r in scene.runways))
        self.sector.configure(text=f"SECTOR 01  /  {scene.grid.size} × {scene.grid.size}")
        for key, value in zip(LIMITS, values):
            self.fields[key][0].set(str(value))
        self.flight_label.configure(text=self.selected, fg=AMBER)

    def _inputs(self):
        values = []
        for name, (low, high) in LIMITS.items():
            try:
                value = float(self.fields[name][0].get())
                if not low <= value <= high or (isinstance(low, int)
                                               and not value.is_integer()):
                    raise ValueError
            except ValueError:
                kind = "integer" if isinstance(low, int) else "number"
                raise ValueError(f"{name} needs a {kind} in {low}–{high}")
            values.append(int(value) if isinstance(low, int) else value)
        (count, lanes, fuel, speed, priority, pop, gens, weight, penalty,
         tournament, elites, cross, mutation, reassign, late) = values
        if tournament > pop or elites >= pop:
            raise ValueError("Tournament ≤ population and elites < population required")
        fresh = generate(count, lanes, self.setup.storms).scene
        old = {f.id: f for f in self.setup.scene.aircraft}
        flights = []
        for flight in fresh.aircraft:
            item = replace(old.get(flight.id, flight), position=flight.position)
            if item.id == self.selected:
                item = replace(item, fuel=fuel, speed=speed, priority=priority)
            flights.append(item)
        return build(tuple(flights), fresh.runways, self.setup.storms,
                     replace(cfg.GA, population=pop, generations=gens,
                             tournament=tournament, elites=elites, crossover=cross,
                             mutation=mutation, reassign=reassign),
                     replace(cfg.RULES, delay_weight=weight, fuel_penalty=penalty, late_weight=late),
                     self._travel())

    def _lock(self):
        busy = self.pending is not None
        ready = self.clock.state == "Ready"
        edit = "normal" if ready and not busy else "disabled"
        for _, entry in self.fields.values():
            entry.configure(state=edit)
        for btn in (self.storm, self.compare_button):
            btn.configure(state=edit)
        self.flight_box.configure(state="disabled" if busy else "readonly")
        self.apply.configure(state="disabled" if busy else "normal",
                             text="Apply settings" if ready else "Apply & reset")
        for box in (self.choice, *self.route_boxes.values()):
            box.configure(state="disabled" if busy else "readonly")
        self._sync_route()
        for name, btn in self.actions.items():
            enabled = name == "RESET" or (not busy and self.result and
                      (self.clock.state == "Running" if name == "PAUSE" else
                       self.clock.state in ("Ready", "Paused", "Running")
                       and (name != "START" or self.clock.state != "Running")))
            btn.configure(state="normal" if enabled else "disabled")

    def submit(self, all_methods, action=None, snapshot=None):
        """Commit one valid setup and schedule a background comparison."""
        if self.pending or self.clock.state != "Ready":
            return
        try:
            setup = snapshot or self._inputs()
        except ValueError as exc:
            self.notice.configure(text=str(exc))
            self.choice.set(self.method)
            self.log(str(exc), RED)
            return
        self.method = self.choice.get()
        if setup != self.setup:
            self.results.clear()
            self.setup = setup
            if self.selected not in {f.id for f in setup.scene.aircraft}:
                self.selected = setup.scene.aircraft[0].id
            self._load()
            self.details.configure(text="Calculating…")
            self.comparison.delete(*self.comparison.get_children())
            self.queue.delete(*self.queue.get_children())
        self.notice.configure(text="Computing routes and schedules…")
        self.pending = self.pool.submit(calculate, setup, self.method, all_methods)
        self._lock()
        self.root.after(35, self._poll, self.pending, action)

    def _poll(self, job, action):
        if job is not self.pending:
            return
        if not job.done():
            self.root.after(35, self._poll, job, action)
            return
        self.pending = None
        try:
            self.results.update(job.result())
        except Exception as exc:
            self.notice.configure(text=f"Error · {exc}")
            self.log(str(exc), RED)
            self._lock()
            return
        self._activate()
        if action:
            action()

    def _activate(self):
        self.choice.set(self.method)
        self.states.clear()
        self.comparison.delete(*self.comparison.get_children())
        for key, _ in STRATEGIES:
            if key in self.results:
                row = self.results[key].metrics()
                self.comparison.insert("", "end", iid=key, values=row)
        self.comparison.selection_set(self.method)
        self.queue.delete(*self.queue.get_children())
        data = self.result
        self.queue.configure(height=min(9, len(self.setup.scene.aircraft)))
        if len(self.setup.scene.aircraft) > 9:
            self.queue_bar.pack(before=self.queue, side="right", fill="y")
        else:
            self.queue_bar.pack_forget()
        for slot in sorted(data.plan.landings, key=lambda s: s.time):
            self.queue.insert("", "end", iid=slot.flight.id)
        for code in data.missing:
            self.queue.insert("", "end", iid=code)
        self.queue.selection_set(self.selected)
        self.queue.see(self.selected)
        self.log(f"{self.method} · {len(data.routes)} routes · {data.metrics()[2]} expanded")
        self.log(f"GA {data.history[-1][0].fitness:.1f} · FCFS {data.first.fitness:.1f}", ACCENT)
        mean = sum(p.fitness for p in data.trials) / len(data.trials)
        self.log(f"Random mean {mean:.1f} · {len(data.trials)} trials")
        for slot in data.plan.landings:
            path = data.traffic[slot.flight.id]
            if path.route.path != data.routes[slot.flight.id, slot.runway.id].path:
                self.log(f"{slot.flight.id} rerouted for spacing", AMBER)
            if path.departure > 1e-8:
                self.log(f"{slot.flight.id} entry hold {path.departure:.2f} min", AMBER)
            if slot.time > slot.flight.fuel:
                self.log(f"{slot.flight.id} slot {slot.time:.2f} > fuel {slot.flight.fuel}", RED)
        for code in data.missing:
            self.log(f"{code} · no reachable runway", AMBER)
        self._analytics()
        self._selection()
        self._queue()
        self._lock()
        self.notice.configure(text="Click scope to add or remove" if self.storm_mode
                              else "Ready · edit inputs or press Start")

    def _selection(self):
        self._reveal()
        formulas = {"A*": "g(n) + h(n)", "Greedy": "h(n)", "UCS": "g(n)"}
        self.formula.configure(text="UCS uses g(n) only" if self.method == "UCS" else f"{self.method} uses {formulas[self.method]}")
        self.route_label.configure(text=f"{self.selected}    /    {self.method}   ·   initial runway alternatives")
        self.pairs.delete(*self.pairs.get_children())
        flight = next(f for f in self.setup.scene.aircraft if f.id == self.selected)
        for runway in self.setup.scene.runways:
            route = self.result.routes[self.selected, runway.id]
            distance = route.path_length
            self.pairs.insert("", "end", values=(runway.id, distance if distance is not None else "—",
                              f"{route.cost:.2f}" if route.path else "—",
                              route.expanded_nodes, f"{route.cost/flight.speed:.2f}" if route.path else "No route"))
        slot = next((s for s in self.result.plan.landings
                     if s.flight.id == self.selected), None)
        if slot:
            route = self.result.traffic[self.selected].route
            eta = slot.time
            self.details.configure(text=f"RWY {slot.runway.id}   /   ETA {eta:.2f}\nEntry {self.result.traffic[self.selected].departure:.2f} min")
            self.log(f"{self.selected} → {slot.runway.id} · {route.path_length} moves · ETA {eta:.2f}", ACCENT)
        else:
            self.details.configure(text="No route")

    def _pick_method(self, event):
        items = self.comparison.selection()
        if not items or items[0] == self.method:
            return
        if self.pending or self.clock.state != "Ready":
            if self.comparison.exists(self.method):
                self.comparison.selection_set(self.method)
            return
        try:
            if self._inputs() != self.setup:
                raise ValueError("Apply settings before choosing a row")
        except ValueError as exc:
            self.notice.configure(text=str(exc))
            self.comparison.selection_set(self.method)
            return
        self.method = items[0]
        self._activate()

    def _change_method(self, event):
        if self.clock.state != "Ready" or self.pending:
            self._route_edit("Algorithm")
            return
        try:
            setup = self._inputs()
        except ValueError as exc:
            self.choice.set(self.method)
            self.notice.configure(text=str(exc))
            return
        self.method = self.choice.get()
        self.submit(False, snapshot=setup)

    def _scroll_queue(self, event):
        self.queue.yview_scroll(-1 if event.delta > 0 else 1, "units")
        return "break"

    def _pick_flight(self, event):
        items = self.queue.selection()
        if items and items[0] != self.selected:
            self._select(items[0])

    def _select(self, code):
        if not self.result or not self.queue.exists(code):
            return
        try:
            if self.pending or self._inputs() != self.setup:
                raise ValueError("Apply settings before changing flight")
        except ValueError as exc:
            self.notice.configure(text=str(exc))
            self.queue.selection_set(self.selected)
            return
        self.selected = code
        if self.queue.selection() != (code,):
            self.queue.selection_set(code)
        self.queue.see(code)
        self._load()
        self._selection()

    def _storm(self):
        if not self.storm_mode:
            self.show("Tower")
        self.storm_mode = not self.storm_mode
        self.storm.configure(text="✓   FINISH STORMS" if self.storm_mode
                             else "+   PLACE / REMOVE STORM")
        self.scope.configure(cursor="crosshair" if self.storm_mode else "")
        self.notice.configure(text="Click scope to add or remove" if self.storm_mode else "")

    def _clicked(self, code, point):
        if self.pending:
            return
        if self.storm_mode and self.clock.state == "Ready":
            try:
                snapshot = self._inputs().toggle(point)
            except ValueError as exc:
                self.notice.configure(text=str(exc))
                return
            self.log(f"Weather updated · {len(snapshot.storms)} areas", AMBER)
            self.submit(False, snapshot=snapshot)
        elif code:
            self._select(code)

    def _queue(self):
        active = 0
        for code in self.queue.get_children():
            track = locate(self.result, code, self.clock.minute)
            active += track.state in ("Flying", "Waiting")
            if track.state == self.states.get(code):
                continue
            if code in self.states:
                self.log(f"{code} · {track.state}", ACCENT)
            self.states[code] = track.state
            slot = next((s for s in self.result.plan.landings if s.flight.id == code), None)
            lane, minute = (slot.runway.id, f"{slot.time:.2f}") if slot else ("—", "—")
            tag = ("late" if track.late else "hold" if track.state == "Waiting"
                   else "gone" if track.state in ("Landed", "No route") else "")
            fuel = slot.flight.fuel if slot else "—"
            if track.late:
                fuel = f"!{fuel}"
            if track.state == "No route":
                minute = "No route"
            elif track.state == "Landed":
                lane = "✓" + lane
            elif track.state == "Waiting":
                lane = "W " + lane
            self.queue.item(code, values=(code, lane, fuel, minute), tags=(tag,))
        self.active.configure(text=f"{active} ACTIVE")

    def start(self):
        self._begin(False)

    def step(self):
        self._begin(True)

    def _begin(self, step):
        if self.pending or not self.result:
            return
        if self.clock.state == "Ready":
            try:
                snapshot = self._inputs()
            except ValueError as exc:
                self.notice.configure(text=str(exc))
                return
            if snapshot != self.setup:
                self.submit(False, self.step if step else self.start, snapshot)
                return
        if self.storm_mode:
            self._storm()
        if self.clock.state == "Ready":
            self.states.clear()
        self.last = monotonic()
        self.notice.configure(text="Route changes need Apply & reset")
        if step:
            self._advance(0, True)
        else:
            self.clock.start()
        self.log("Step +1 min" if step else "Simulation running")
        self._lock()

    def pause(self):
        self.clock.pause()
        self.log("Simulation paused")
        self._lock()

    def reset(self):
        if self.pending:
            self.pending.cancel()
            self.pending = None
        self.clock.reset()
        if self.storm_mode:
            self._storm()
        self.states.clear()
        self._load()
        self.log("Reset · setup unlocked")
        self.submit(True)

    def _advance(self, elapsed, step=False):
        end = max((slot.time for slot in self.result.plan.landings), default=0)
        self.clock.advance(elapsed, end, step)
        self._queue()
        if self.clock.state == "Complete":
            self.notice.configure(text="Complete · Reset to edit")
            self._lock()

    def tick(self):
        """Advance one simulated minute per wall second, then repaint."""
        now = monotonic()
        if self.clock.state == "Running":
            self._advance(now-self.last)
        self.last = now
        state = "Planning" if self.pending else self.clock.state
        self.elapsed.configure(text=stamp(self.clock.minute))
        self.state.configure(text=state.upper())
        self.summary.configure(text=f"{self.method}  /  {len(self.setup.scene.aircraft)} ACFT  /  {state.upper()}")
        self.log_header.configure(text=stamp(self.clock.minute))
        if self.page == "Tower":
            slot = next((s for s in self.result.plan.landings
                         if s.flight.id == self.selected), None) if self.result else None
            text = self.selected
            if slot:
                route = self.result.traffic[self.selected].route
                phase = "Planned" if self.clock.state == "Ready" else locate(self.result, self.selected, self.clock.minute).state
                text += f" → {slot.runway.id}   ·   {phase}"
                if self.flags["Show path cost"].get():
                    text += f"   /   COST {route.cost:.2f}"
            elif self.result:
                text += "   /   No route"
            self.cost.configure(text=text)
            self.scope.options = (self.flags["Expanded cells"].get(),
                                  self.flags["Search frontier"].get(), self.speed.get())
            self.scope.draw(self.setup, self.result, self.selected, self.clock.minute, now)
        self.timer = self.root.after(50, self.tick)

    def close(self):
        self.root.after_cancel(self.timer)
        self.pool.shutdown(wait=False, cancel_futures=True)
        self.fields.clear()
        self.flags.clear()
        self.root.destroy()


def main():
    """Open the Tk desktop simulator."""
    root = tk.Tk()
    Window(root)
    root.mainloop()
