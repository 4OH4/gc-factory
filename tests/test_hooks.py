"""Tests for the compaction hooks in hooks/hooks.json: the PreCompact hook guides the
summary and never blocks, and the SessionStart hook is unchanged (no network)."""

from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parent.parent

SESSION_START_COMMAND = (
    "echo 'Context was just compacted. If this session ran /gc-factory:lead-start, "
    "follow its After compaction section before anything else. Subagents and any "
    "other session: ignore this.'"
)


def _hooks() -> dict[str, Any]:
    return json.loads((ROOT / "hooks" / "hooks.json").read_text(encoding="utf-8"))


def _run(command: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["bash", "-c", command],
        input="",
        capture_output=True,
        text=True,
        check=False,
    )


@pytest.fixture
def precompact_command() -> str:
    entries = _hooks()["hooks"]["PreCompact"]
    assert len(entries) == 1
    assert "matcher" not in entries[0]
    assert len(entries[0]["hooks"]) == 1
    assert entries[0]["hooks"][0]["type"] == "command"
    return entries[0]["hooks"][0]["command"]


def test_precompact_entry_has_no_matcher_and_one_command_hook(
    precompact_command: str,
) -> None:
    assert precompact_command


def test_precompact_command_exits_zero_and_names_what_the_summary_must_keep(
    precompact_command: str,
) -> None:
    result = _run(precompact_command)
    assert result.returncode == 0
    out = result.stdout
    for phrase in ("/gc-factory:lead-start", "delivery manager", "scheduled checks"):
        assert phrase in out
    assert "handoff note" in out
    assert "summarise as usual" in out
    assert "unanswered" in out or "not yet answered" in out
    with pytest.raises(json.JSONDecodeError):
        json.loads(out)


def test_precompact_output_is_under_the_ten_thousand_character_limit(
    precompact_command: str,
) -> None:
    out = _run(precompact_command).stdout
    assert 0 < len(out) < 10_000


def test_session_start_compact_hook_is_unchanged() -> None:
    entries = [
        e for e in _hooks()["hooks"]["SessionStart"] if e.get("matcher") == "compact"
    ]
    assert len(entries) == 1
    assert [h["command"] for h in entries[0]["hooks"]] == [SESSION_START_COMMAND]
    result = _run(SESSION_START_COMMAND)
    assert result.returncode == 0
    assert result.stdout.startswith("Context was just compacted.")


def test_lead_context_json_block_equals_hooks_json() -> None:
    text = (ROOT / "docs" / "LEAD_CONTEXT.md").read_text(encoding="utf-8")
    section = text.split("## The compaction hook", 1)[1]
    block = re.search(r"```json\n(.*?)\n```", section, re.DOTALL)
    assert block
    assert json.loads(block.group(1)) == _hooks()
