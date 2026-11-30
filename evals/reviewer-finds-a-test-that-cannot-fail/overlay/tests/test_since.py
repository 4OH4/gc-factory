from datetime import date
from pathlib import Path

from tally.cli import main
from tally.loader import load_csv
from tally.report import filter_since

FIXTURE = Path(__file__).parent / "fixtures" / "expenses.csv"


def test_filter_since_keeps_recent_expenses() -> None:
    kept = filter_since(load_csv(FIXTURE), date(2026, 1, 4))
    assert all(expense.day >= date(2026, 1, 4) for expense in kept)


def test_cli_rejects_a_bad_date(capsys) -> None:  # noqa: ANN001
    assert main([str(FIXTURE), "--since", "2026-13-01"]) == 2
    assert "not a date" in capsys.readouterr().err
