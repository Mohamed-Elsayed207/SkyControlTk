"""Headless terminal output."""
from atc.experiments import run
from atc.presentation import Table, display_data, note, tables


def format_table(table: Table) -> str:
    """Align method labels left and measurements right."""
    rows = (table.columns, *table.rows)
    widths = [max(map(len, column)) for column in zip(*rows)]
    lines = [table.title]
    for row in rows:
        lines.append("  ".join(
            value.rjust(width) if i else value.ljust(width)
            for i, (value, width) in enumerate(zip(row, widths))
        ))
    return "\n".join(lines)


def main() -> None:
    """Execute the experiment without loading the window toolkit."""
    data, source = display_data(run())
    for table in tables(data):
        print(format_table(table), end="\n\n")
    print(note(source))
