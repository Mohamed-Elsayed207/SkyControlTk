"""Tk integration on a display, skipped if Tk is unavailable."""
from time import monotonic, sleep
import unittest
import gc
from unittest.mock import patch

from atc.simulation import locate


class WindowTests(unittest.TestCase):
    def setUp(self):
        # Release earlier Tk interpreters on the owning thread.
        gc.collect()
        try:
            import tkinter as tk
            from atc.gui import Window
        except ImportError as exc:
            self.skipTest(str(exc))
        try:
            self.root = tk.Tk()
        except tk.TclError as exc:
            self.skipTest(str(exc))
        self.root.withdraw()
        self.app = Window(self.root)
        self.addCleanup(self.app.close)
        self.wait()

    def wait(self):
        limit = monotonic()+30
        self.root.update()
        while self.app.pending:
            self.assertLess(monotonic(), limit)
            self.root.update()
            sleep(.01)
        self.root.update()

    def test_comparison_and_clock(self):
        app = self.app
        self.assertEqual(len(app.results), 3)
        for method in ("UCS", "A*", "Greedy"):
            result = app.results[method]
            app.comparison.selection_set(method)
            self.root.update()
            self.assertIs(app.result, result)
            self.assertEqual(app.choice.get(), method)
        app.queue.selection_set(app.setup.scene.aircraft[1].id)
        self.root.update()
        self.assertEqual(app.selected, app.setup.scene.aircraft[1].id)
        app.start()
        app.pause()
        frozen = app.clock.minute
        app._advance(9)
        self.assertEqual(app.clock.minute, frozen)
        app.step()
        self.assertEqual(app.clock.minute, frozen+1)
        self.assertIs(app.result, result)
        app.scope.draw(app.setup, app.result, app.selected, app.clock.minute, 0)
        track = locate(result, app.selected, app.clock.minute)
        line = app.scope.coords("route-"+app.selected)
        self.assertEqual(line[:2], list(app.scope.xy(track.x, track.y)))
        slot = next(s for s in result.plan.landings if s.flight.id == app.selected)
        path = result.traffic[slot.flight.id].route.path
        self.assertEqual(line[2:], [v for p in path[track.index+1:]
                                    for v in app.scope.xy(p.x, p.y)])
        self.assertEqual(app.storm["state"], "disabled")
        app.comparison.selection_set("A*")
        self.root.update()
        self.assertIs(app.result, result)
        app.reset()
        self.wait()
        self.assertEqual((app.clock.minute, app.clock.state), (0, "Ready"))
        self.assertEqual(app.storm["state"], "normal")

    def test_editor_and_worker(self):
        app = self.app
        app.fields["Runways"][0].set("5")
        app.submit(False)
        self.assertIsNone(app.pending)
        self.assertIn("Runways", app.notice["text"])
        app.fields["Runways"][0].set("4")
        app.fields["Fuel · min"][0].set("0")
        app.choice.set("Greedy")
        app.choice.event_generate("<<ComboboxSelected>>")
        self.wait()
        self.assertEqual(len(app.result.routes), 32)
        self.assertTrue(locate(app.result, app.selected, 0).late)
        app.submit(True)
        old = app.pending
        app.reset()
        self.wait()
        current = app.result
        app._poll(old, None)
        self.assertIs(app.result, current)
        with patch("atc.gui.calculate", side_effect=ValueError("test error")):
            app.submit(False)
            self.wait()
        self.assertIn("test error", app.notice["text"])
        self.assertEqual(app.apply["state"], "normal")

    def test_dashboard(self):
        """Check that the panels display recorded engine outputs."""
        app = self.app
        for name in app.groups:
            app.groups[name].invoke()
        data = app.result
        app.nav["Genetic Lab"].invoke()
        self.root.update()
        self.assertEqual(len(data.history), app.setup.settings.generations+1)
        self.assertEqual(data.history[-1][0], data.plan)
        app.generations.selection_set("1")
        self.root.update()
        self.assertIn("GEN 1 ", app.genome["text"])
        app.nav["Black Box"].invoke()
        app.history.selection_set(str(len(app.records)-1))
        self.root.update()
        self.assertEqual(len(app.record_table.get_children()), len(data.setup.scene.aircraft))
        app.nav["Tower"].invoke()
        app.groups["Route"].invoke()
        for route in data.routes.values():
            self.assertEqual(len(route.trace), route.expanded_nodes)
            self.assertEqual(len({p for p, _ in route.trace}), route.expanded_nodes)
        app.switches["Expanded cells"].invoke()
        app.switches["Search frontier"].invoke()
        app.scope.options = (True, True, 6)
        app.scope.draw(app.setup, data, app.selected, 0, app.scope.reveal_start + .2)
        self.assertTrue(app.scope.find_withtag("trace"))

    def test_route_controls(self):
        app = self.app

        def choose(widget, value):
            widget.set(value)
            widget.event_generate("<<ComboboxSelected>>")
            self.root.update()

        choose(app.heuristic, "Octile")
        self.assertEqual(app.movement.current(), 1)
        choose(app.terrain, "Weighted")
        app.penalty.set(5)
        app.apply.invoke()
        self.wait()
        self.assertEqual(app.setup.scene.grid.travel.penalty, 5)
        self.assertTrue(app.setup.scene.grid.weather)
        app.start()
        choose(app.diagonal, "1")
        self.assertEqual(app.heuristic.get(), "Chebyshev")
        app.apply.invoke()
        self.wait()
        self.assertEqual(app.clock.minute, 0)
        self.assertEqual(app.setup.scene.grid.travel.diagonal, 1)
        choose(app.heuristic, "Euclidean")
        self.assertEqual(app.diagonal.current(), 0)
        choose(app.heuristic, "Manhattan")
        self.assertEqual(app.movement.current(), 0)
        choose(app.terrain, "Blocked storms")
        app.compare_button.invoke()
        self.wait()
        self.assertEqual(len(app.results), 3)
        self.assertFalse(app.setup.scene.grid.weather)
