from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest

from tally.loader import LoadError, load_csv

FIXTURE = Path(__file__).parent / "fixtures" / "expenses.csv"


def test_reads_every_line_and_skips_blank_ones() -> None:
    expenses = load_csv(FIXTURE)
    assert len(expenses) == 5
    assert expenses[0].day == date(2026, 1, 3)
    assert expenses[0].amount == Decimal("12.50")


def test_categories_are_lower_case() -> None:
    assert {e.category for e in load_csv(FIXTURE)} == {"food", "travel", "books"}


def test_bad_amount_names_the_line(tmp_path: Path) -> None:
    path = tmp_path / "bad.csv"
    path.write_text("date,amount,category,note\n2026-01-01,twelve,food,\n", encoding="utf-8")
    with pytest.raises(LoadError, match="line 2"):
        load_csv(path)
