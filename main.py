"""Entry point for the desktop simulator and console."""
import argparse
from pathlib import Path
import subprocess
import sys


def main() -> None:
    """Keep the earlier coursework isolated in its own interpreter."""
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--headless", action="store_true")
    mode.add_argument("--course", action="store_true")
    args = parser.parse_args()
    if args.course:
        folder = Path(__file__).resolve().parent / "course"
        subprocess.run([sys.executable, "main.py"], cwd=folder, check=True)
    elif args.headless:
        from atc.cli import main as report
        report()
    else:
        from atc.gui import main as launch
        launch()


if __name__ == "__main__":
    main()
