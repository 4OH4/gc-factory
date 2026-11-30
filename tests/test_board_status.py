"""Tests for task status that nothing stores: `board` has no command that moves a task."""

from __future__ import annotations

import pytest

from gc_factory import board
from gc_factory.config import Config


@pytest.mark.parametrize("argv", [["set", "12", "Ready"], ["promote"], ["promote", "--dry-run"]])
def test_board_has_no_set_or_promote(argv: list[str], project_config: Config) -> None:
    with pytest.raises(SystemExit) as raised:
        board.main(argv, project_config)
    assert raised.value.code == 2  # argparse: not a command
