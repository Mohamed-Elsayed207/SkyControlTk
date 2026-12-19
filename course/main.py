"""Air Traffic Control Simulator."""
import argparse


def main() -> None:
    """Start the selected interface without requiring Tk in terminal mode."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--headless", action="store_true",
                        help="Print the comparison tables and exit.")
    if parser.parse_args().headless:
        from atc.cli import main as start
    else:
        from atc.gui import main as start
    start()


if __name__ == "__main__":
    main()
