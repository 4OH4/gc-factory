"""The `backlog` tracking mode is gone: issues are the only way to track tasks (task 27)."""

from __future__ import annotations

import importlib.util
import re
from pathlib import Path

import pytest
from gc_factory import cli
from gc_factory import config as config_mod
from gc_factory.config import ConfigError, parse

ROOT = Path(__file__).resolve().parents[1]


def fresh_repo(tmp_path: Path, git_env: None) -> Path:
    from support import git

    root = tmp_path / "fresh"
    git("init", "-q", "-b", "main", str(root), cwd=tmp_path)
    git(
        "remote",
        "add",
        "origin",
        "https://github.com/example-owner/fresh.git",
        cwd=root,
    )
    return root


def run_init(root: Path, monkeypatch: pytest.MonkeyPatch, *extra: str) -> None:
    monkeypatch.chdir(root)
    cli.main(["init", "--owner", "example-owner", "--name", "Fresh", *extra])


@pytest.mark.parametrize("value", ["backlog", "github"])
def test_a_config_that_still_sets_tracking_is_told_to_delete_the_line(
    value: str,
) -> None:
    with pytest.raises(
        ConfigError, match=r"removed key project\.tracking: delete the line"
    ):
        parse(f"[project]\ntracking = '{value}'\n", "test.toml")


def test_a_command_stops_on_a_config_with_tracking(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    (tmp_path / ".factory").mkdir()
    (tmp_path / ".factory/config.toml").write_text(
        '[project]\ntracking = "backlog"\n', encoding="utf-8"
    )
    monkeypatch.chdir(tmp_path)
    with pytest.raises(
        SystemExit, match=r"removed key project\.tracking: delete the line"
    ):
        cli.main(["config", "check"])


def test_the_resolved_config_has_no_tracking_setting() -> None:
    config = parse("")
    assert "tracking" not in config.data["project"]
    assert not hasattr(config, "tracking")


def test_init_asks_no_tracking_question_and_sets_up_issues(
    tmp_path: Path, git_env: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = fresh_repo(tmp_path, git_env)
    run_init(root, monkeypatch)
    assert (root / ".github/ISSUE_TEMPLATE/agent-task.yml").exists()
    assert not (root / "docs/BACKLOG.md").exists()
    text = (root / ".factory/config.toml").read_text(encoding="utf-8")
    assert "tracking" not in text
    config_mod.parse(text)
    claude = (root / "CLAUDE.md").read_text(encoding="utf-8")
    assert not OLD_MODE.search(claude)  # "Backlog" is still the name of a status
    assert "both modes" not in claude


def test_init_no_longer_accepts_a_mode(
    tmp_path: Path, git_env: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = fresh_repo(tmp_path, git_env)
    with pytest.raises(SystemExit):
        run_init(root, monkeypatch, "--mode", "backlog")


def test_the_backlog_reader_module_is_removed() -> None:
    assert importlib.util.find_spec("gc_factory.backlog") is None


SEARCHED = [
    *sorted((ROOT / "agents").glob("*.md")),
    *sorted((ROOT / "skills").glob("*/SKILL.md")),
    *sorted(p for p in (ROOT / "templates").rglob("*") if p.is_file()),
    ROOT / "README.md",
    *(
        ROOT / "docs" / name
        for name in (
            "ADOPTION.md",
            "ARCHITECTURE.md",
            "CONFIGURATION.md",
            "EXTRACTION_MAP.md",
        )
    ),
    ROOT / "scripts/gc_factory/cli.py",
]
# Every form the old choice took: the mode's name, the option, the branch and task-ID styles.
OLD_MODE = re.compile(
    r"(?:backlog|github|tracking|either|both)[`\"' ]*modes?\b"
    r"|--mode\b|task-T\d|BACKLOG\.md|factory-log|mode-specific"
    r"|(?-i:\bT\d+\b)",
    re.IGNORECASE,
)


@pytest.mark.parametrize("path", SEARCHED, ids=lambda p: str(p.relative_to(ROOT)))
def test_no_text_mentions_the_backlog_mode(path: Path) -> None:
    hits = [m.group(0) for m in OLD_MODE.finditer(path.read_text(encoding="utf-8"))]
    assert hits == []


def test_a_config_that_still_sets_docs_backlog_is_told_to_delete_the_line() -> None:
    with pytest.raises(
        ConfigError, match=r"removed key docs\.backlog: delete the line"
    ):
        parse("[docs]\nbacklog = 'docs/BACKLOG.md'\n", "test.toml")


@pytest.mark.parametrize(
    "text",
    [
        "backlog mode", "`github` mode", "tracking modes", "either mode", "both modes", "--mode",
        "task-T12-parse", "docs/BACKLOG.md", "factory-log", "T25", "mode-specific",
    ],
)  # fmt: skip
def test_the_old_mode_pattern_finds_each_old_form(text: str) -> None:
    assert OLD_MODE.search(f"some words {text} more words")


@pytest.mark.parametrize(
    "text",
    ["Backlog", "the Backlog status", "auto mode", "Tier C", "#25", "Phase 4", "T-A"],
)
def test_the_old_mode_pattern_leaves_current_wording_alone(text: str) -> None:
    assert not OLD_MODE.search(f"some words {text} more words")
