"""`python -m tally <file.csv>`: print the summary of an expenses file."""

from __future__ import annotations

import sys
from pathlib import Path

from .loader import LoadError, load_csv
from .report import render, summarise


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if len(args) != 1:
        print("usage: python -m tally <expenses.csv>", file=sys.stderr)
        return 2
    try:
        expenses = load_csv(Path(args[0]))
    except (OSError, LoadError) as err:
        print(f"error: {err}", file=sys.stderr)
        return 1
    print(render(summarise(expenses)))
    return 0
