"""Tests for `gc-factory hook`: `clean-tree` sends a factory agent back once when its
worktree is dirty or mid-operation, and every error lets it through; `session-title`
names the lead's session after its repository (no network)."""

from __future__ import annotations

import io
import json
import os
import subprocess
from pathlib import Path
from typing import Any

import pytest
from gc_factory import hook
from support import git, make_repo

ROOT = Path(__file__).resolve().parent.parent
AGENT = "a1b2c3"
WORKER = "gc-factory:worker"


@pytest.fixture
def project(tmp_path: Path, git_env: None) -> Path:
    """A main checkout with a clean agent worktree at .claude/worktrees/agent-<AGENT>."""
    root = make_repo(tmp_path)
    git(
        "worktree",
        "add",
        "--quiet",
        "-b",
        "task-12-x",
        str(root / ".claude" / "worktrees" / f"agent-{AGENT}"),
        "origin/main",
        cwd=root,
    )
    return root


@pytest.fixture
def tree(project: Path) -> Path:
    return project / ".claude" / "worktrees" / f"agent-{AGENT}"


def handback(
    cwd: Path, agent_type: str = WORKER, agent_id: str = AGENT
) -> dict[str, Any]:
    return {
        "hook_event_name": "PreToolUse",
        "tool_name": "SubagentHandback",
        "agent_type": agent_type,
        "agent_id": agent_id,
        "cwd": str(cwd),
    }


def stop(cwd: Path, active: bool, agent_type: str = WORKER) -> dict[str, Any]:
    return {
        "hook_event_name": "SubagentStop",
        "agent_type": agent_type,
        "agent_id": AGENT,
        "cwd": str(cwd),
        "stop_hook_active": active,
    }


def mark_in_progress(tree: Path, name: str) -> None:
    """Leave the state git keeps for an operation in progress (a directory or a file)."""
    path = Path(
        git("rev-parse", "--path-format=absolute", "--git-path", name, cwd=tree)
    )
    if name.startswith("rebase"):
        path.mkdir(parents=True, exist_ok=True)
    else:
        path.write_text("0" * 40 + "\n", encoding="utf-8")


def test_first_handback_with_an_untracked_file_is_denied_naming_it_then_allowed(
    project: Path, tree: Path, tmp_path: Path
) -> None:
    (tree / "pr-12-body.md").write_text("draft\n", encoding="utf-8")
    markers = tmp_path / "markers"

    first = hook.decide(handback(tree), project, markers)
    second = hook.decide(handback(tree), project, markers)

    assert first is not None
    out = first["hookSpecificOutput"]
    assert out["hookEventName"] == "PreToolUse"
    assert out["permissionDecision"] == "deny"
    assert "pr-12-body.md" in out["permissionDecisionReason"]
    assert "delete scratch files" in out["permissionDecisionReason"]
    assert second is None


def test_a_clean_worktree_is_allowed(project: Path, tree: Path, tmp_path: Path) -> None:
    assert hook.decide(handback(tree), project, tmp_path / "m") is None


def test_stop_during_a_rebase_blocks_once_with_the_abort_instruction(
    project: Path, tree: Path, tmp_path: Path
) -> None:
    mark_in_progress(tree, "rebase-merge")

    blocked = hook.decide(stop(tree, False), project, tmp_path / "m")
    again = hook.decide(stop(tree, True), project, tmp_path / "m")

    assert blocked is not None
    assert blocked["decision"] == "block"
    assert "git rebase --abort" in blocked["reason"]
    assert again is None


@pytest.mark.parametrize("event", [handback, lambda cwd: stop(cwd, False)])
def test_other_agent_types_are_never_stopped(
    project: Path, tree: Path, tmp_path: Path, event: Any
) -> None:
    (tree / "scratch.txt").write_text("x\n", encoding="utf-8")
    general = event(tree)
    general["agent_type"] = "general-purpose"

    assert hook.decide(general, project, tmp_path / "m") is None


def test_a_missing_agent_folder_and_a_cwd_in_the_main_checkout_is_allowed(
    project: Path, tree: Path, tmp_path: Path
) -> None:
    (tree / "scratch.txt").write_text("x\n", encoding="utf-8")
    (project / "lead-notes.txt").write_text("x\n", encoding="utf-8")

    event = handback(project, agent_id="unknown")

    assert hook.find_worktree(project, "unknown", project) is None
    assert hook.decide(event, project, tmp_path / "m") is None


def test_a_missing_agent_folder_falls_back_to_the_worktree_holding_cwd(
    project: Path, tree: Path, tmp_path: Path
) -> None:
    (tree / "scratch.txt").write_text("x\n", encoding="utf-8")
    sub = tree / "scripts"
    sub.mkdir()

    found = hook.find_worktree(project, "unknown", sub)
    event = stop(sub, False)
    event["agent_id"] = "unknown"
    blocked = hook.decide(event, project, tmp_path / "m")

    assert found is not None and found.resolve() == tree.resolve()
    assert blocked is not None and blocked["decision"] == "block"


def test_ignored_files_do_not_count(tree: Path) -> None:
    (tree / ".gitignore").write_text(".venv/\n", encoding="utf-8")
    git("add", ".gitignore", cwd=tree)
    git("commit", "--quiet", "-m", "ignore venv", cwd=tree)
    (tree / ".venv").mkdir()
    (tree / ".venv" / "lib.py").write_text("x\n", encoding="utf-8")

    assert hook.problems(tree) == []


@pytest.mark.parametrize(
    ("setup", "phrase"),
    [
        ("untracked", "untracked files (new.txt)"),
        ("modified", "uncommitted changes"),
        ("rebase-merge", "a rebase in progress"),
        ("rebase-apply", "a rebase in progress"),
        ("MERGE_HEAD", "a merge in progress"),
        ("CHERRY_PICK_HEAD", "a cherry-pick in progress"),
    ],
)
def test_problems_names_each_kind_of_dirt(tree: Path, setup: str, phrase: str) -> None:
    if setup == "untracked":
        (tree / "new.txt").write_text("x\n", encoding="utf-8")
    elif setup == "modified":
        (tree / "README.md").write_text("changed\n", encoding="utf-8")
    else:
        mark_in_progress(tree, setup)

    assert any(phrase in p for p in hook.problems(tree))


def run_main(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    text: str,
    argv: list[str] | None = None,
) -> str:
    monkeypatch.setattr("sys.stdin", io.StringIO(text))
    try:
        hook.main(argv)
    except SystemExit as exit_:
        assert exit_.code in (0, None)
    return capsys.readouterr().out


@pytest.mark.parametrize("text", ["not json", "", "[1, 2]", '{"agent_type": 3}'])
def test_input_that_is_not_a_hook_event_prints_nothing(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], text: str
) -> None:
    assert run_main(monkeypatch, capsys, text) == ""


def test_a_git_failure_lets_the_agent_through(
    project: Path,
    tree: Path,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    (tree / "scratch.txt").write_text("x\n", encoding="utf-8")
    monkeypatch.setenv("PATH", str(tmp_path / "no-git-here"))
    monkeypatch.setenv("CLAUDE_PROJECT_DIR", str(project))
    monkeypatch.setenv("CLAUDE_PLUGIN_DATA", str(tmp_path / "data"))

    assert run_main(monkeypatch, capsys, json.dumps(stop(tree, False))) == ""


@pytest.mark.parametrize("argv", [["clean-tree"], [], None])
def test_main_reads_the_project_dir_and_prints_the_block_json(
    argv: list[str] | None,
    project: Path,
    tree: Path,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    (tree / "scratch.txt").write_text("x\n", encoding="utf-8")
    monkeypatch.setenv("CLAUDE_PROJECT_DIR", str(project))
    monkeypatch.setenv("CLAUDE_PLUGIN_DATA", str(tmp_path / "data"))

    printed = run_main(monkeypatch, capsys, json.dumps(stop(tree, False)), argv)

    assert json.loads(printed)["decision"] == "block"


def test_the_launcher_dispatches_hook_clean_tree() -> None:
    event = json.dumps(stop(Path("/tmp"), False))
    result = subprocess.run(
        [str(ROOT / "bin" / "gc-factory"), "hook", "clean-tree"],
        input=event,
        capture_output=True,
        text=True,
        check=False,
    )
    assert (result.returncode, result.stdout) == (0, "")


def test_hooks_json_registers_both_events_and_keeps_the_compaction_hook() -> None:
    hooks = json.loads((ROOT / "hooks" / "hooks.json").read_text(encoding="utf-8"))[
        "hooks"
    ]
    command = '"${CLAUDE_PLUGIN_ROOT}/bin/gc-factory" hook clean-tree'

    def commands(event: str, matcher: str) -> list[str]:
        return [
            h["command"]
            for entry in hooks.get(event, [])
            if entry["matcher"] == matcher
            for h in entry["hooks"]
        ]

    assert commands("PreToolUse", "SubagentHandback") == [command]
    assert commands("SubagentStop", "^gc-factory:") == [command]
    assert commands("SessionStart", "compact")


# --- session-title ----------------------------------------------------------------------

OWNER_ONLY = '[project]\nowner = "owner-login"\n'
WIDGET_SHOP = OWNER_ONLY + 'repo = "someone/widget-shop"\n'
TITLE = {
    "hookSpecificOutput": {
        "hookEventName": "UserPromptSubmit",
        "sessionTitle": "widget-shop lead",
    }
}


def titled_project(tmp_path: Path, config: str, origin: str | None = None) -> Path:
    """A checkout with this .factory/config.toml and, if given, this `origin` URL."""
    root = tmp_path / "shop"
    git("init", "--quiet", str(root), cwd=tmp_path)
    (root / ".factory").mkdir()
    (root / ".factory" / "config.toml").write_text(config, encoding="utf-8")
    if origin:
        git("remote", "add", "origin", origin, cwd=root)
    return root


def submitted(cwd: Path, prompt: Any) -> dict[str, Any]:
    return {"hook_event_name": "UserPromptSubmit", "prompt": prompt, "cwd": str(cwd)}


def launch_session_title(
    project_dir: Path, text: str
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [str(ROOT / "bin" / "gc-factory"), "hook", "session-title"],
        input=text,
        cwd=project_dir,
        env={**os.environ, "CLAUDE_PROJECT_DIR": str(project_dir)},
        capture_output=True,
        text=True,
        check=False,
    )


@pytest.mark.parametrize(
    "prompt",
    [
        "/gc-factory:lead-start",
        "/gc-factory:lead-start carry on with the batch",
        "/lead-start",
        "  \n/gc-factory:lead-start\ncarry on",
    ],
)
def test_the_lead_start_command_names_the_session_after_the_repository(
    tmp_path: Path,
    git_env: None,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    prompt: str,
) -> None:
    project = titled_project(tmp_path, WIDGET_SHOP)
    monkeypatch.setenv("CLAUDE_PROJECT_DIR", str(project))
    event = json.dumps(submitted(project, prompt))

    printed = run_main(monkeypatch, capsys, event, ["session-title"])

    assert json.loads(printed) == TITLE


@pytest.mark.parametrize(
    "prompt",
    [
        "continue",
        "/gc-factory:lead-finish",
        "/gc-factory:lead-started",
        "please run /gc-factory:lead-start",
    ],
)
def test_any_other_prompt_is_left_alone_without_reading_the_config(
    tmp_path: Path,
    git_env: None,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    prompt: str,
) -> None:
    project = titled_project(tmp_path, WIDGET_SHOP)
    monkeypatch.setenv("CLAUDE_PROJECT_DIR", str(project))
    event = submitted(project, prompt)

    assert run_main(monkeypatch, capsys, json.dumps(event), ["session-title"]) == ""
    # An invalid config would raise here if it were read before the prompt is matched.
    (project / ".factory" / "config.toml").write_text("not toml [", encoding="utf-8")
    assert hook.session_title(event, project) is None


@pytest.mark.parametrize(
    ("origin", "expected"),
    [("https://github.com/someone/widget-shop.git", TITLE), (None, None)],
)
def test_without_a_configured_repo_the_title_comes_from_the_origin_remote(
    tmp_path: Path, git_env: None, origin: str | None, expected: dict[str, Any] | None
) -> None:
    project = titled_project(tmp_path, OWNER_ONLY, origin)
    event = json.dumps(submitted(project, "/gc-factory:lead-start"))

    result = launch_session_title(project, event)

    assert result.returncode == 0, result.stderr
    assert (json.loads(result.stdout) if result.stdout else None) == expected


@pytest.mark.parametrize(
    ("config", "text"),
    [
        ("not toml [", '{"prompt": "/gc-factory:lead-start"}'),
        (WIDGET_SHOP, "not json"),
        (WIDGET_SHOP, "{}"),
        (WIDGET_SHOP, '{"prompt": 3}'),
    ],
    ids=["invalid-config", "not-json", "no-prompt", "prompt-not-a-string"],
)
def test_a_session_title_failure_prints_nothing_and_exits_zero(
    tmp_path: Path, git_env: None, config: str, text: str
) -> None:
    result = launch_session_title(titled_project(tmp_path, config), text)

    assert (result.returncode, result.stdout) == (0, ""), result.stderr


def test_an_unknown_hook_command_is_refused_naming_both_commands() -> None:
    result = subprocess.run(
        [str(ROOT / "bin" / "gc-factory"), "hook", "other"],
        input="",
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode != 0
    assert "clean-tree" in result.stderr
    assert "session-title" in result.stderr
