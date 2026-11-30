"""Tests for task status that nothing stores: `board` has no command that moves a task.
Offline: a call to the real `gh` fails the test."""

from __future__ import annotations

import re
import subprocess
from pathlib import Path
from typing import Any

import pytest

from gc_factory import board
from gc_factory.config import Config


@pytest.fixture(autouse=True)
def no_real_gh(monkeypatch: pytest.MonkeyPatch) -> None:
    """Fail any test that would run the real `gh` (and so reach the network)."""
    real_run = subprocess.run

    def refuse(cmd: Any, *args: Any, **kwargs: Any) -> Any:
        assert Path(str(cmd[0])).name != "gh", f"real gh called: {cmd}"
        return real_run(cmd, *args, **kwargs)

    monkeypatch.setattr(subprocess, "run", refuse)


@pytest.mark.parametrize("argv", [["set", "12", "Ready"], ["promote"], ["promote", "--dry-run"]])
def test_board_has_no_set_or_promote(argv: list[str], project_config: Config) -> None:
    with pytest.raises(SystemExit) as raised:
        board.main(argv, project_config)
    assert raised.value.code == 2  # argparse: not a command


def test_no_brief_skill_hook_or_template_runs_set_or_promote() -> None:
    root = Path(__file__).resolve().parent.parent
    searched = [
        p
        for folder in ("agents", "skills", "hooks", "templates", "evals/fixture-project")
        for p in (root / folder).rglob("*")
        if p.is_file()
    ]
    hits = [
        str(p.relative_to(root))
        for p in searched
        if re.search(r"board (set|promote)", p.read_text(encoding="utf-8", errors="ignore"))
    ]
    assert searched and hits == []
