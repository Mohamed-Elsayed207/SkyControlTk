"""Headless integration."""
import subprocess
import sys
import unittest

from atc.presentation import ROOT


class TerminalTests(unittest.TestCase):
    """Test the actual command under the current interpreter."""

    def test_command(self) -> None:
        """Run without site packages and check both tables."""
        result = subprocess.run(
            [sys.executable, "-S", "main.py", "--headless"], cwd=ROOT,
            capture_output=True, text=True, check=True)
        for text in ("Route search", "Landing schedules", "A*", "Greedy",
                     "UCS", "FCFS", "Genetic", "Random mean", "Random best"):
            self.assertIn(text, result.stdout)
