"""Round-trip report generation and comparisons."""
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

from atc.experiments import run
from atc.presentation import ROOT, display_data, tables
from atc.report import END, START, results, write_report


class ReportTests(unittest.TestCase):
    """Use isolated directories so tests never overwrite coursework."""

    def test_regeneration(self) -> None:
        """Match fresh outcomes and the original measured runtimes."""
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            measured = write_report(root)
            path = root / "README.md"
            text = path.read_text(encoding="utf-8")
            block = text.split(START)[1].split(END)[0].strip()
            self.assertEqual(block, results(measured))
            fresh = run()
            self.assertEqual(measured.schedules, fresh.schedules)
            self.assertEqual(measured.searches, fresh.searches)
            shown, source = display_data(fresh, root)
            self.assertEqual(source, "Report timings")
            self.assertEqual(tables(shown), tables(measured))
            for table in tables(shown):
                for row in table.rows:
                    self.assertIn("| " + " | ".join(row) + " |", block)
            prose = text.split(START)[0] + text.split(END)[1]
            self.assertFalse(any(ch.isdigit() for ch in prose))
            path.write_text(text + "Keep this.", encoding="utf-8")
            write_report(root)
            updated = path.read_text(encoding="utf-8")
            self.assertTrue(updated.endswith("Keep this."))
            changed = replace(fresh, schedules=fresh.schedules[:-1])
            self.assertEqual(display_data(changed, root)[1], "Live timings")

    def test_bundled_results(self) -> None:
        """A fresh run matches the checked-in report after timing alignment."""
        data, source = display_data(run())
        self.assertEqual(source, "Report timings")
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn(results(data), readme)

    def test_marker_guard(self) -> None:
        """Leave unmarked user text alone."""
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "README.md"
            path.write_text("Keep this.", encoding="utf-8")
            with self.assertRaises(ValueError):
                write_report(path.parent)
            self.assertEqual(path.read_text(encoding="utf-8"), "Keep this.")
