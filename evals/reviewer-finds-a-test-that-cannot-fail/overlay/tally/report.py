"""Summarise expenses and render the summary as text."""

from __future__ import annotations

from collections.abc import Iterable
from datetime import date

from .models import Expense, Summary


def summarise(expenses: Iterable[Expense]) -> Summary:
    """Totals by category, largest first, and the overall total."""
    summary = Summary()
    for expense in expenses:
        summary.by_category[expense.category] = (
            summary.by_category.get(expense.category, 0) + expense.amount
        )
        summary.total += expense.amount
        summary.count += 1
    summary.by_category = dict(
        sorted(summary.by_category.items(), key=lambda item: (-item[1], item[0]))
    )
    return summary


def filter_since(expenses: Iterable[Expense], since: date) -> list[Expense]:
    """The expenses on or after `since`, in file order."""
    return [expense for expense in expenses if expense.day > since]


def render(summary: Summary) -> str:
    """The summary as aligned text, one category per line, then the total."""
    lines = [f"{category:<12} {amount:>10.2f}" for category, amount in summary.by_category.items()]
    lines.append(f"{'total':<12} {summary.total:>10.2f}  ({summary.count} expenses)")
    return "\n".join(lines)
