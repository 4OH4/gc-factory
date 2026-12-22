"""Tests for hooks in hooks/hooks.json: the PreCompact hook guides the summary and never
blocks, the SessionStart hook is unchanged, and the UserPromptSubmit hook names the lead's
session without ever blocking a prompt (no network)."""

from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path
from typing import Any

import pytest
from support import git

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
    for phrase in ("/gc-factory:lead-start", "workflow run", "scheduled checks"):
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


def _run_prompt_hook(
    plugin_root: Path, project: Path, prompt: str
) -> subprocess.CompletedProcess[str]:
    """Run the one UserPromptSubmit command as Claude Code would, for this prompt."""
    entries = _hooks()["hooks"]["UserPromptSubmit"]
    assert len(entries) == 1
    (command,) = entries[0]["hooks"]
    assert (command["type"], command["timeout"]) == ("command", 10)
    env = {
        **os.environ,
        "CLAUDE_PLUGIN_ROOT": str(plugin_root),
        "CLAUDE_PROJECT_DIR": str(project),
    }
    return subprocess.run(
        ["bash", "-c", command["command"]],
        input=json.dumps({"prompt": prompt, "cwd": str(project)}),
        cwd=project,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )


def test_the_prompt_hook_names_the_lead_session(tmp_path: Path, git_env: None) -> None:
    git("init", "--quiet", cwd=tmp_path)
    (tmp_path / ".factory").mkdir()
    (tmp_path / ".factory" / "config.toml").write_text(
        '[project]\nrepo = "someone/widget-shop"\nowner = "owner-login"\n',
        encoding="utf-8",
    )

    result = _run_prompt_hook(ROOT, tmp_path, "/gc-factory:lead-start")

    assert result.returncode == 0, result.stderr
    output = json.loads(result.stdout)["hookSpecificOutput"]
    assert output["sessionTitle"] == "widget-shop lead"


def test_the_prompt_hook_exits_zero_when_the_launcher_is_missing(
    tmp_path: Path,
) -> None:
    result = _run_prompt_hook(tmp_path / "no-plugin", tmp_path, "continue")

    assert result.returncode == 0
