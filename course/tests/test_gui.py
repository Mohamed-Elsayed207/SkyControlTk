"""GUI integration where a display is available."""
import unittest

from atc.experiments import run
from atc.presentation import tables


class WindowTests(unittest.TestCase):
    """Exercise a real Tk canvas without leaving windows behind."""

    def test_views(self) -> None:
        """Compare table values, including the displayed timing precision."""
        try:
            import tkinter as tk
        except ImportError:
            self.skipTest("Tk unavailable")
        try:
            root = tk.Tk()
        except tk.TclError as exc:
            self.skipTest(str(exc))
        self.addCleanup(root.destroy)
        root.withdraw()
        from atc.gui import Window

        data = run()
        window = Window(root, data, "Live timings")
        self.addCleanup(window.pool.shutdown)
        for view, table in zip(window.views, tables(data)):
            rows = tuple(tuple(view.set(i, key) for key in table.columns)
                         for i in view.get_children())
            self.assertEqual(rows, table.rows)
        for i, (_, route) in enumerate(data.searches):
            window.choice.current(i)
            window.choice.event_generate("<<ComboboxSelected>>")
            root.update()
            coords = window.canvas.coords("route")
            self.assertEqual(len(coords), len(route.path) * 2)
            self.assertEqual(len(window.canvas.find_withtag("aircraft")),
                             len(data.scene.aircraft))

        window.pick(2, 1)
        for _, result in window.data.searches:
            self.assertEqual(result.path[0], data.scene.aircraft[2].position)
            self.assertEqual(result.path[-1], data.scene.runways[1].cell)
        self.assertEqual(window.data.schedules, data.schedules)
        window.show_lab(True)
        window.inputs["generations"].set(3)
        window.apply()
        from time import monotonic
        limit = monotonic() + 10
        while str(window.run_button["state"]) == "disabled":
            root.update()
            self.assertLess(monotonic(), limit)
        self.assertEqual(window.settings.generations, 3)
        self.assertEqual(window.data.schedules[:-1], data.schedules[:-1])
        self.assertEqual(window.flight, 2)
        window.reset()
        self.assertEqual(window.data, data)
        self.assertEqual((window.flight, window.lane), (0, 0))
