"""Tests for gc_factory.phaselog: the current phase from the plan, and which issue is a
Phase Log (no network)."""

from __future__ import annotations

from pathlib import Path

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
        ("0", False),
        ("1", True),
        ("2", True),
        ("3", False),
        ("4", False),
    ]


def test_a_status_in_a_deeper_heading_belongs_to_its_phase() -> None:
    # Phase 2's Status sits under "#### Exit", which is still part of Phase 2.
    assert dict(phaselog.phases(PLAN))["2"] is True


def test_a_status_after_the_phase_ends_does_not_count() -> None:
    # The "## Risks" section closes Phase 4, so its Status line is not Phase 4's.
    assert dict(phaselog.phases(PLAN))["4"] is False


def test_the_current_phase_is_the_first_after_the_last_done() -> None:
    # Phase 0 has no Status line, but the phases after it are done: the plan moved on.
    assert phaselog.current_phase(PLAN) == "3"


@pytest.mark.parametrize(
    ("plan", "expected"),
    [
        ("### Phase 0: A\n\n### Phase 1: B\n", "0"),
        ("### Phase 0: A\n- **Status:** done\n### Phase 1: B\n", "1"),
        (
            "### Phase 0: A\n- **Status:** done\n### Phase 1: B\n- **Status:** done\n",
            None,
        ),
        ("# A plan with no phases\n", None),
        ("## Phase 2 - Late start\n", "2"),
    ],
)
def test_current_phase(plan: str, expected: str | None) -> None:
    assert phaselog.current_phase(plan) == expected


PLAN_8_TO_10 = """### Phase 8: A
- **Status:** done
### Phase 9: B
- **Status:** done
### Phase 10: C
"""


def test_phase_10_follows_phase_9_because_names_order_by_number_not_text() -> None:
    assert phaselog.current_phase(PLAN_8_TO_10) == "10"
    assert phaselog.current_phase(PLAN_8_TO_10 + "- **Status:** done\n") is None


def test_phase_or_current_prefers_the_phase_given(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(phaselog, "read_plan", lambda config: PLAN)
    assert phaselog.phase_or_current(fixture_config(), "7") == "7"
    assert phaselog.phase_or_current(fixture_config(), None) == "3"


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
    assert phaselog.current_phase(plan) == ("1" if done else "0")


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


PLAN_4B = """### Phase 3: Reader
- **Status:** done

### Phase 4: Personalisation
- **Status:** {four}

### Phase 4B: Lessons from the first project
- **Status:** {four_b}

### Phase 5: Automate the loop
"""


@pytest.mark.parametrize(
    ("four", "four_b", "expected"),
    [
        ("done", "not started", "4B"),
        ("done", "done", "5"),
        ("not started", "not started", "4"),
    ],
)
def test_phase_4b_sits_between_4_and_5(four: str, four_b: str, expected: str) -> None:
    plan = PLAN_4B.format(four=four, four_b=four_b)
    assert phaselog.current_phase(plan) == expected


def test_a_letter_phase_is_named_in_upper_case_without_leading_zeros() -> None:
    plan = "### Phase 4b\n\n## Phase 04B - Title\n"
    assert phaselog.phases(plan) == [("4B", False), ("4B", False)]


@pytest.mark.parametrize(
    "heading", ["### Phase 4Bonus", "### Phase B4", "### Phase five", "### Phase 4BB"]
)
def test_these_headings_are_not_phases(heading: str) -> None:
    assert phaselog.phases(heading + "\n") == []


def test_phase_key_orders_letters_between_numbers() -> None:
    names = ["5", "4B", "10", "4", "4A"]
    assert sorted(names, key=phaselog.phase_key) == ["4", "4A", "4B", "5", "10"]


def test_log_where_normalises_the_phase_and_looks_for_that_title(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(phaselog, "find_issue", lambda config, phase: None)
    phaselog.main(["where", "--phase", "4b"])
    assert "no 'Phase 4B log' issue yet" in capsys.readouterr().out


def test_log_where_refuses_two_letters(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as exit_info:
        phaselog.main(["where", "--phase", "4BB"])
    assert exit_info.value.code == 2
    assert "not a phase name: '4BB'" in capsys.readouterr().err


@pytest.mark.parametrize(
    ("title", "is_log"), [("Phase 4B log", True), ("Phase 4B logbook", False)]
)
def test_a_lettered_log_issue_is_known_by_its_title(title: str, is_log: bool) -> None:
    issue = {
        "number": 5,
        "title": title,
        "labels": [],
        "user": {"login": "owner-login"},
    }
    assert phaselog.is_log_issue(issue) is is_log


def test_gc_factory_phase_prints_the_lettered_name(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    plan = PLAN_4B.format(four="done", four_b="not started")
    monkeypatch.setattr(phaselog, "read_plan", lambda config: plan)
    phaselog.phase_main([])
    assert capsys.readouterr().out.strip() == "4B"


# --- accepted risks: `log note --risk` --------------------------------------------------

PARTS = ("Risk", "How", "Limit", "Accepted because", "Decided", "Would close it")
MARKER = "<!-- gc-factory: log note -->"


def risk_text(skip: str = "", bullet: str = "") -> str:
    return "\n".join(f"{bullet}**{p}:** x" for p in PARTS if p != skip) + "\n"


@pytest.fixture
def posted(monkeypatch: pytest.MonkeyPatch) -> list[tuple[str, ...]]:
    """Every gh call `log note` makes, with a log issue already there."""
    calls: list[tuple[str, ...]] = []
    issue = {"number": 7, "html_url": "https://example/7", "title": "Phase 4B log"}

    def fake_api(repo: str, endpoint: str, *args: str, **kwargs: object) -> object:
        calls.append((endpoint, *args))
        return issue

    monkeypatch.setattr("gc_factory.config.load", lambda *a, **k: fixture_config())
    monkeypatch.setattr(phaselog, "find_issue", lambda config, phase: issue)
    monkeypatch.setattr(phaselog.gh, "api", fake_api)
    return calls


def test_the_risk_parts_are_the_six_the_register_uses() -> None:
    assert phaselog.RISK_PARTS == PARTS


def test_a_complete_risk_note_is_posted_with_its_title(
    posted: list[tuple[str, ...]],
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    note = tmp_path / "note.md"
    note.write_text(risk_text(), encoding="utf-8")
    argv = ["note", "--risk", "Setup runs here", "--file", str(note), "--phase", "4B"]
    phaselog.main(argv)
    body = f"**Accepted risk:** Setup runs here\n\n{risk_text()}"
    sent = f"body={body}\n\n{MARKER}"
    assert posted == [("issues/7/comments", "-X", "POST", "-f", sent)]
    assert phaselog.risk_note("  Setup runs here ", risk_text()) == body
    assert "noted on https://example/7" in capsys.readouterr().out


@pytest.mark.parametrize("bullet", ["", "- ", "* ", "  - "])
def test_risk_parts_may_be_plain_lines_or_list_items(
    posted: list[tuple[str, ...]], bullet: str
) -> None:
    phaselog.main(["note", "--risk", "T", risk_text(bullet=bullet), "--phase", "4B"])
    assert len(posted) == 1


@pytest.mark.parametrize(
    ("text", "title", "missing"),
    [
        (risk_text(skip="Would close it"), "T", "Would close it"),
        (
            risk_text(skip="Limit") + "The **Limit:** is in the middle of a line.\n",
            "T",
            "Limit",
        ),
        (risk_text(), "  ", None),
    ],
)
def test_an_incomplete_risk_note_posts_nothing_and_prints_the_shape(
    posted: list[tuple[str, ...]],
    capsys: pytest.CaptureFixture[str],
    text: str,
    title: str,
    missing: str | None,
) -> None:
    with pytest.raises(SystemExit) as exit_info:
        phaselog.main(["note", "--risk", title, text, "--phase", "4B"])
    assert exit_info.value.code not in (0, None)
    assert posted == []
    err = capsys.readouterr().err
    assert "unrecognized arguments" not in err
    if missing:
        assert missing in err
        shape = [line for line in err.splitlines() if line.startswith("- **")]
        assert shape == [f"- **{p}:**" for p in PARTS]


def test_a_risk_title_with_no_text_prints_the_shape(
    posted: list[tuple[str, ...]], capsys: pytest.CaptureFixture[str]
) -> None:
    with pytest.raises(SystemExit) as exit_info:
        phaselog.main(["note", "--risk", "Setup runs here", "--phase", "4B"])
    assert exit_info.value.code == 2
    assert posted == []
    err = capsys.readouterr().err
    assert "give the text" not in err
    shape = [line for line in err.splitlines() if line.startswith("- **")]
    assert shape == [f"- **{p}:**" for p in PARTS]


def test_missing_risk_parts_come_back_in_order() -> None:
    assert phaselog.missing_risk_parts("**How:** x\n") == [
        p for p in PARTS if p != "How"
    ]
    assert phaselog.missing_risk_parts(risk_text()) == []


def test_a_note_without_risk_is_posted_with_only_the_marker_added(
    posted: list[tuple[str, ...]],
) -> None:
    phaselog.main(["note", "plain text", "--phase", "4B"])
    sent = f"body=plain text\n\n{MARKER}"
    assert posted == [("issues/7/comments", "-X", "POST", "-f", sent)]


# --- the marker: the lead's waiter skips its own notes ----------------------------------


def test_the_marker_is_a_hidden_line_the_waiter_knows() -> None:
    assert phaselog.NOTE_MARKER == MARKER
    assert phaselog.is_log_note(f"Batch 7 started.\n\n{MARKER}")
    assert not phaselog.is_log_note("Batch 7 started.")


def test_log_show_prints_each_note_without_the_marker(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    issue = {"number": 7, "html_url": "https://example/7", "body": "# Phase 4B log"}
    note = {
        "user": {"login": fixture_config().owner},
        "created_at": "2026-12-15T10:00:00Z",
        "body": f"Batch 7 started.\n\n{MARKER}",
    }
    monkeypatch.setattr(phaselog, "find_issue", lambda config, phase: issue)
    monkeypatch.setattr(phaselog.gh, "api", lambda *a, **k: [note])
    phaselog.cmd_show(fixture_config(), "4B")
    out = capsys.readouterr().out
    assert "Batch 7 started." in out
    assert MARKER not in out
