"""Entry point for the desktop simulator and console."""
import argparse


def main() -> None:
    """Launch the simulator or print the comparison report."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--headless", action="store_true",
                        help="Print the comparison report without opening Tk.")
    if parser.parse_args().headless:
        from atc.cli import main as report
        report()
    else:
        from atc.gui import main as launch
        launch()


if __name__ == "__main__":
    main()
