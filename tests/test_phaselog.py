"""Tests for gc_factory.phaselog: the current phase from the plan, and which issue is a
Phase Log (no network)."""

from __future__ import annotations

import pytest
from gc_factory import phaselog
from support import fixture_config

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
    assert phaselog.phases(PLAN) == [
        (0, False),
        (1, True),
        (2, True),
        (3, False),
        (4, False),
    ]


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
        (
            "### Phase 0: A\n- **Status:** done\n### Phase 1: B\n- **Status:** done\n",
            None,
        ),
        ("# A plan with no phases\n", None),
        ("## Phase 2 - Late start\n", 2),
    ],
)
def test_current_phase(plan: str, expected: int | None) -> None:
    assert phaselog.current_phase(plan) == expected


def test_phase_or_current_prefers_the_phase_given(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(phaselog, "read_plan", lambda config: PLAN)
    assert phaselog.phase_or_current(fixture_config(), 7) == 7
    assert phaselog.phase_or_current(fixture_config(), None) == 3


def test_phase_or_current_with_every_phase_done_exits(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        phaselog, "read_plan", lambda config: "### Phase 0: A\n**Status:** done\n"
    )
    with pytest.raises(SystemExit, match="no current phase: PROJECT_PLAN.md"):
        phaselog.phase_or_current(fixture_config(), None)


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
    issue = {
        "number": 36,
        "title": title,
        "labels": [],
        "user": {"login": "owner-login"},
    }
    assert phaselog.is_log_issue(issue) is is_log
