"""`python -m tally <file.csv> [--since YYYY-MM-DD]`: print the summary of an expenses file."""

from __future__ import annotations

import argparse
import sys
from datetime import date
from pathlib import Path

from .loader import LoadError, load_csv
from .report import filter_since, render, summarise


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m tally")
    parser.add_argument("file", type=Path)
    parser.add_argument("--since", help="only expenses on or after this date (YYYY-MM-DD)")
    args = parser.parse_args(sys.argv[1:] if argv is None else argv)
    since = None
    if args.since:
        try:
            since = date.fromisoformat(args.since)
        except ValueError:
            print(f"error: not a date: {args.since}", file=sys.stderr)
            return 2
    try:
        expenses = load_csv(args.file)
    except (OSError, LoadError) as err:
        print(f"error: {err}", file=sys.stderr)
        return 1
    if since is not None:
        expenses = filter_since(expenses, since)
    print(render(summarise(expenses)))
    return 0
