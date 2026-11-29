from decimal import Decimal
from pathlib import Path

from tally.loader import load_csv
from tally.report import render, summarise

FIXTURE = Path(__file__).parent / "fixtures" / "expenses.csv"


def test_totals_by_category_largest_first() -> None:
    summary = summarise(load_csv(FIXTURE))
    assert list(summary.by_category) == ["food", "books", "travel"]
    assert summary.by_category["travel"] == Decimal("6.40")
    assert summary.total == Decimal("74.65")
    assert summary.count == 5


def test_render_ends_with_the_total() -> None:
    text = render(summarise(load_csv(FIXTURE)))
    assert text.splitlines()[-1].startswith("total")
    assert "74.65" in text.splitlines()[-1]
