"""Tests for gc_factory.phaselog: the current phase from the plan, and the log file's summary
and notes in backlog mode (no network)."""

from __future__ import annotations

from pathlib import Path

import pytest

from gc_factory import phaselog
from support import fixture_config, git, make_repo

PLAN = """# Project plan

## Phases

### Phase 0: Foundations

- **Exit:** the repo builds.

### Phase 1: Extraction spike

- **Status (2026-10-17): done, go.** 98.9% clean on the evaluation set.

### Phase 2: Pipeline

#### Exit

- Runs hourly.
- **Status (2026-11-01): done.** Closed early by the owner.

### Phase 3: Reader client

- **Status:** in progress

### Phase 4: Personalisation

## Risks

- **Status** of each risk is done in the register.
"""


def test_phases_lists_each_phase_with_whether_it_is_done() -> None:
    assert phaselog.phases(PLAN) == [(0, False), (1, True), (2, True), (3, False), (4, False)]


def test_a_status_in_a_deeper_heading_belongs_to_its_phase() -> None:
    # Phase 2's Status sits under "#### Exit", which is still part of Phase 2.
    assert dict(phaselog.phases(PLAN))[2] is True


def test_a_status_after_the_phase_ends_does_not_count() -> None:
    # The "## Risks" section closes Phase 4, so its Status line is not Phase 4's.
    assert dict(phaselog.phases(PLAN))[4] is False


def test_the_current_phase_is_the_first_after_the_last_done() -> None:
    # Phase 0 has no Status line, but the phases after it are done: the plan moved on.
    assert phaselog.current_phase(PLAN) == 3


@pytest.mark.parametrize(
    ("plan", "expected"),
    [
        ("### Phase 0: A\n\n### Phase 1: B\n", 0),
        ("### Phase 0: A\n- **Status:** done\n### Phase 1: B\n", 1),
        ("### Phase 0: A\n- **Status:** done\n### Phase 1: B\n- **Status:** done\n", None),
        ("# A plan with no phases\n", None),
        ("## Phase 2 - Late start\n", 2),
    ],
)
def test_current_phase(plan: str, expected: int | None) -> None:
    assert phaselog.current_phase(plan) == expected


def test_phase_or_current_prefers_the_phase_given(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(phaselog, "read_plan", lambda config: PLAN)
    assert phaselog.phase_or_current(fixture_config(), 7) == 7
    assert phaselog.phase_or_current(fixture_config(), None) == 3


def test_phase_or_current_with_every_phase_done_exits(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(phaselog, "read_plan", lambda config: "### Phase 0: A\n**Status:** done\n")
    with pytest.raises(SystemExit, match="no current phase: PROJECT_PLAN.md"):
        phaselog.phase_or_current(fixture_config(), None)


# --- summary and notes --------------------------------------------------------------------

SUMMARY = phaselog.SKELETON.format(n=3).replace("## Friction\n", "## Friction\n\n- Slow CI.\n")


def test_split_notes_separates_the_summary_from_the_notes() -> None:
    text = phaselog.join_notes(SUMMARY, "### 2026-11-29 10:00 UTC\n\nFirst note.\n")
    summary, notes = phaselog.split_notes(text)
    assert summary.rstrip() == SUMMARY.rstrip()
    assert notes.strip() == "### 2026-11-29 10:00 UTC\n\nFirst note."


def test_split_and_join_round_trip() -> None:
    text = phaselog.join_notes(SUMMARY, "### a\n\nOne.\n\n### b\n\nTwo.\n")
    assert phaselog.join_notes(*phaselog.split_notes(text)) == text


def test_a_log_with_no_notes_is_all_summary() -> None:
    assert phaselog.split_notes(SUMMARY) == (SUMMARY.rstrip() + "\n", "")


def test_join_notes_puts_one_notes_heading_after_the_summary() -> None:
    text = phaselog.join_notes("# Phase 3 log\n\n\n", "\n\nA note.\n\n")
    assert text == "# Phase 3 log\n\n## Notes\n\nA note.\n"
    assert text.count(phaselog.NOTES_HEADING) == 1


def test_rewriting_the_summary_keeps_the_notes() -> None:
    old = phaselog.join_notes(SUMMARY, "### a\n\nKeep me.\n")
    _, notes = phaselog.split_notes(old)
    new = phaselog.join_notes("# Phase 3 log\n\n## What's new\n\n- Rewritten.\n", notes)
    assert "Rewritten." in new and "Keep me." in new and "Slow CI." not in new


# --- backlog mode: the log branch ---------------------------------------------------------


def test_notes_and_summary_go_to_the_log_branch_without_touching_the_checkout(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    git_env: None,
    capsys: pytest.CaptureFixture[str],
) -> None:
    root = make_repo(tmp_path)
    monkeypatch.chdir(root)
    config = fixture_config(project__tracking="backlog")
    head = git("rev-parse", "HEAD", cwd=root)

    phaselog.cmd_note(config, 3, "First note.")
    phaselog.cmd_note(config, 3, "Second note.")
    summary = tmp_path / "summary.md"
    summary.write_text("# Phase 3 log\n\n## What's new\n\n- Curated.\n", encoding="utf-8")
    phaselog.cmd_write(config, 3, summary.read_text(encoding="utf-8"))

    git("fetch", "--quiet", "origin", "factory-log", cwd=root)
    text = git("show", "origin/factory-log:phase-3.md", cwd=root)
    head_summary, notes = phaselog.split_notes(text + "\n")
    assert "- Curated." in head_summary and "## Friction" not in head_summary
    assert notes.index("First note.") < notes.index("Second note.")
    assert git("log", "--format=%s", "origin/factory-log", cwd=root).splitlines() == [
        "log: curate phase 3",
        "log: note on phase 3",
        "log: note on phase 3",
    ]
    # The working tree, index and branch are as they were.
    assert git("rev-parse", "HEAD", cwd=root) == head
    assert git("status", "--porcelain", cwd=root) == ""
    assert "noted in factory-log:phase-3.md" in capsys.readouterr().out


@pytest.mark.parametrize(
    ("line", "done"),
    [
        ("- **Status:** done.", True),
        ("- **Status (2026-10-17): done, go.**", True),
        ("- **Status:** not done yet.", False),
        ("- **Status:** in progress; done soon.", False),
    ],
)
def test_done_must_be_the_status_itself(line: str, done: bool) -> None:
    plan = f"### Phase 0: First\n{line}\n\n### Phase 1: Second\n- **Status:** not started.\n"
    assert phaselog.current_phase(plan) == (1 if done else 0)


@pytest.mark.parametrize(
    ("title", "is_log"),
    [
        ("Phase 4 log", True),
        ("  phase 12 LOG \n", True),
        ("Phase 4 log notes", False),
        ("Phase log", False),
        ("Fix the Phase 4 log", False),
    ],
)
def test_a_log_issue_is_known_by_its_title(title: str, is_log: bool) -> None:
    issue = {"number": 36, "title": title, "labels": [], "user": {"login": "owner-login"}}
    assert phaselog.is_log_issue(issue) is is_log
