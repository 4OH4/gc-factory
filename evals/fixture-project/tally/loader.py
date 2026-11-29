"""Read expenses from a CSV file with the columns date, amount, category, note."""

from __future__ import annotations

import csv
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path

from .models import Expense


class LoadError(ValueError):
    """A line of the file couldn't be read; the message names the line."""


def load_csv(path: Path) -> list[Expense]:
    """Every expense in the file, in file order. Blank lines are skipped."""
    expenses: list[Expense] = []
    with path.open(newline="", encoding="utf-8") as handle:
        for number, row in enumerate(csv.DictReader(handle), start=2):
            if not any((value or "").strip() for value in row.values()):
                continue
            try:
                expenses.append(
                    Expense(
                        day=date.fromisoformat(row["date"].strip()),
                        amount=Decimal(row["amount"].strip()),
                        category=row["category"].strip().lower(),
                        note=(row.get("note") or "").strip(),
                    )
                )
            except (KeyError, ValueError, InvalidOperation) as err:
                raise LoadError(f"line {number}: {err}") from err
    return expenses
