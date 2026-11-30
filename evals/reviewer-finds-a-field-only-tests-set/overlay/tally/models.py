"""The data model: one expense, and a summary of many."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal


@dataclass(frozen=True)
class Expense:
    """One line of the expenses file."""

    day: date
    amount: Decimal
    category: str
    note: str = ""
    tags: tuple[str, ...] = ()


@dataclass
class Summary:
    """Totals by category and by tag, and the overall total."""

    by_category: dict[str, Decimal] = field(default_factory=dict)
    by_tag: dict[str, Decimal] = field(default_factory=dict)
    total: Decimal = Decimal("0")
    count: int = 0
