"""Circular Tk Canvas display of the discrete routes and flight states."""
import tkinter as tk
from math import cos, sin, radians, tau

from atc.config import RADIUS
from atc.domain import Cell
from atc.scenario import footprint
from atc.simulation import locate

BG = "#141616"
GRID = "#414943"
ACCENT = "#ebc277"
MUTED = "#aeb6b1"
AMBER = "#ff9953"
RED = "#ff7873"
WHITE = "#f1efe8"
RUNWAY = "#a7cddd"
SMALL = ("Consolas", -11)
LABEL = ("Consolas", -13, "bold")
PLANE = ((12, 0), (8, -2), (3, -2), (-2, -10), (-4, -10),
         (-2, -2), (-8, -1), (-10, -4), (-11, -4), (-10, 0),
         (-11, 4), (-10, 4), (-8, 1), (-2, 2), (-4, 10), (-2, 10),
         (3, 2), (8, 2))


class Scope(tk.Canvas):
    """Map cell coordinates to a resizable north-up display."""

    def __init__(self, parent, clicked):
        super().__init__(parent, bg=BG, highlightthickness=0, width=1, height=1)
        self.clicked = clicked
        self.snapshot = None
        self.options = (False, False, 6)
        self.reveal_start = 0
        self.trace_key = None
        self.bind("<Button-1>", self._click)

    def _click(self, event):
        if not self.snapshot:
            return
        tag = next((t for t in self.gettags("current") if t.startswith("SKC")), None)
        point = Cell(round((event.x-self.cx)/self.unit)+RADIUS,
                     round((event.y-self.cy)/self.unit)+RADIUS)
        self.clicked(tag, point)

    def xy(self, x, y):
        return self.cx + (x-RADIUS)*self.unit, self.cy + (y-RADIUS)*self.unit

    def _base(self, setup):
        self.delete("all")
        self.trace_key = None
        self.cx, self.cy = self.winfo_width()/2, self.winfo_height()/2
        self.radius = max(1, min(self.cx-58, self.cy-19))
        self.unit = self.radius / (RADIUS + .5)
        for i in range(22, 0, -1):
            r = self.radius*i/22
            color = f"#{34-i//2:02x}{41-i//2:02x}{37-i//2:02x}"
            self.create_oval(self.cx-r, self.cy-r, self.cx+r, self.cy+r,
                             outline="", fill=color, tags="disc")
        for i in range(-20, 21):
            for j in range(-15, 16):
                x, y = self.cx+i*self.unit*2, self.cy+j*self.unit*2
                self.create_line(x, y, x+1, y, fill="#343933", tags="dots")
        for i in range(4):
            dx = self.radius*cos(i*tau/8)
            dy = self.radius*sin(i*tau/8)
            self.create_line(self.cx-dx, self.cy-dy, self.cx+dx, self.cy+dy, fill=GRID)
        for x, y, name in ((self.cx, 9, "N"), (self.cx, self.cy*2-9, "S"),
                           (14, self.cy, "W"), (self.cx*2-14, self.cy, "E")):
            self.create_text(x, y, text=name, font=SMALL, fill=ACCENT)
        for step in range(1, 5):
            r = self.radius * step / 4
            self.create_oval(self.cx-r, self.cy-r, self.cx+r, self.cy+r, outline=GRID)
        for tick in range(120):
            angle = tau * tick / 120
            dx, dy = sin(angle), -cos(angle)
            x, y = self.cx+self.radius*dx, self.cy+self.radius*dy
            size = 7 if tick % 10 == 0 else 3
            self.create_line(x, y, x-size*dx, y-size*dy, fill="#717c6e")
        for center in setup.storms:
            for point in footprint(center):
                x, y = self.xy(point.x, point.y)
                half = self.unit/2
                self.create_rectangle(x-half, y-half, x+half, y+half,
                                      fill="#744637" if setup.scene.grid.travel.weighted else "#384b57",
                                      outline="#252e30")
        for lane in setup.scene.runways:
            x, y = self.xy(lane.cell.x, lane.cell.y)
            self.create_rectangle(x-4, y-14, x+4, y+14, fill=RUNWAY, outline="")
            for shift in range(-11, 12, 5):
                self.create_rectangle(x-1, y+shift, x+1, y+shift+2, fill=BG, outline="")
            self.create_text(x, y+23, text=lane.id, fill=RUNWAY, font=LABEL)

    def _trace(self, route, seconds):
        expanded, frontier, speed = self.options
        count = int(max(0, seconds-self.reveal_start) * (speed**2 + 4))
        key = (id(route), expanded, frontier, min(count, len(route.trace)))
        if self.trace_key == key:
            return
        self.trace_key = key
        self.delete("trace")
        if not expanded and not frontier:
            return
        seen, pending = set(), set(route.path[:1])
        for cell, neighbors in route.trace[:count]:
            pending.discard(cell)
            seen.add(cell)
            pending.update(neighbors)
        if count >= len(route.trace) and route.path:
            pending.discard(route.path[-1])
        for cells, color, enabled in ((seen, "#38565c", expanded),
                                      (pending, "#c59060", frontier)):
            if enabled:
                for cell in cells:
                    x, y = self.xy(cell.x, cell.y)
                    r = self.unit*.39
                    self.create_rectangle(x-r, y-r, x+r, y+r, fill=color,
                                          outline="", tags="trace")

    def _sweep(self, seconds):
        self.delete("beam")
        angle = 90 - (seconds % 10) * 36
        for index, color in enumerate(("#232a25", "#29322a", "#303c31", "#384737")):
            r = self.radius
            self.create_arc(self.cx-r, self.cy-r, self.cx+r, self.cy+r,
                            start=angle+(3-index)*5, extent=5.2, fill=color,
                            outline="", tags="beam")
        self.create_line(self.cx, self.cy, self.cx+r*cos(radians(angle)),
                         self.cy-r*sin(radians(angle)), fill="#95b784", tags="beam")
        self.tag_raise("beam", "disc")

    def draw(self, setup, result, selected, minute, seconds):
        """Project only the selected comparison result, never rerun search."""
        key = (setup, self.winfo_width(), self.winfo_height())
        if self.snapshot != key:
            self.snapshot = key
            self._base(setup)
        self._sweep(seconds)
        self.delete("traffic")
        slot = next((s for s in result.plan.landings if s.flight.id == selected), None) if result else None
        if not slot:
            self.delete("trace")
            self.trace_key = None
        else:
            self._trace(result.traffic[selected].route, seconds)
        if not result:
            return
        tracks = []
        flights = sorted(setup.scene.aircraft, key=lambda f: f.id == selected)
        for flight in flights:
            code = flight.id
            track = locate(result, code, minute)
            x, y = self.xy(track.x, track.y)
            if track.state != "No route":
                path = result.traffic[code].route.path
                points = [self.xy(p.x, p.y) for p in path]
                passed = points[:track.index+1]+[(x, y)]
                remaining = [(x, y)]+points[track.index+1:]
                if minute and (track.state != "Landed" or code == selected):
                    self.create_line(*passed, fill="#9dc8dd" if code == selected else "#848e93",
                                     width=2, tags=("traffic", "past"))
                if len(remaining) > 1:
                    self.create_line(*remaining, fill=ACCENT if code == selected else "#899993",
                                     width=2 if code == selected else 1, dash=() if code == selected else (4, 4),
                                     tags=("traffic", "future", "route-"+code))
            if track.state != "Landed":
                tracks.append((code, track, x, y))
        occupied = []
        for code, track, x, y in reversed(tracks):
            chosen = code == selected
            color = RED if track.late else ACCENT if chosen else "#e2e4db"
            if track.state == "No route":
                color = MUTED
            tags = ("traffic", code)
            if chosen:
                self.create_oval(x-14, y-14, x+14, y+14, outline=ACCENT, tags=tags)
            if track.state == "Flying":
                dx, dy = cos(track.angle), sin(track.angle)
                points = [(x+a*dx-b*dy, y+a*dy+b*dx) for a, b in PLANE]
                self.create_polygon(*points, fill=color, tags=tags+("plane",))
            else:
                mark = {"Waiting": "W", "Landed": "L", "No route": "×"}
                self.create_text(x, y, text=mark[track.state], fill=color,
                                 font=LABEL, tags=tags)
            direction = 1 if x < self.cx else -1
            tx = max(32, min(self.cx*2-32, x-46*direction))
            for offset in (-14, 16, -39, 41, -65, 65):
                ty = max(16, min(self.cy*2-18, y+offset))
                if not any(abs(tx-u)<61 and abs(ty-v)<27 for u, v in occupied):
                    break
            occupied.append((tx, ty))
            self.create_text(tx, ty, text=code, fill=color, font=LABEL, tags=tags)
