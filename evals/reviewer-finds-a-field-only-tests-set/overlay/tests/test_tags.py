from datetime import date
from decimal import Decimal

from tally.models import Expense
from tally.report import render, summarise


def make(amount: str, category: str, *tags: str) -> Expense:
    return Expense(day=date(2026, 1, 3), amount=Decimal(amount), category=category, tags=tags)


def test_totals_by_tag_largest_first() -> None:
    summary = summarise([make("12.50", "food", "holiday", "family"), make("40.00", "travel", "holiday")])
    assert summary.by_tag == {"holiday": Decimal("52.50"), "family": Decimal("12.50")}
    assert list(summary.by_tag) == ["holiday", "family"]


def test_render_adds_a_by_tag_section() -> None:
    text = render(summarise([make("12.50", "food", "holiday")]))
    assert "By tag" in text
    assert "holiday" in text.split("By tag")[1]


def test_no_tags_no_section() -> None:
    assert "By tag" not in render(summarise([make("3.20", "travel")]))
