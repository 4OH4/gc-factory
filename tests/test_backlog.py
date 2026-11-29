"""Tests for gc_factory.backlog and the task IDs gc_factory.tasks accepts in each mode."""

from __future__ import annotations

from pathlib import Path

import pytest

from gc_factory import backlog, tasks
from support import fixture_config

TEXT = """# Backlog

The file's own explanation. Its example below is not a task:

- **Status:** agent-ready

## Format

- **Status:** one of the labels.

## T1: Write the map

- **Status:** done
- **Phase:** Phase 0
- **Depends on:** none
- **Area:** docs

### Context

Why.

- **Status:** a line in a section, not a field

## T2: Build it

- **Status:** agent-ready, needs-human
- **Phase:** Phase 1
- **Depends on:** T1

### Task

**Summary:** what.

## Notes

Text after the tasks.
"""


def test_parse_reads_each_task_and_its_fields() -> None:
    found = backlog.parse(TEXT)
    assert [t.id for t in found.tasks] == ["T1", "T2"]
    first, second = found.tasks
    assert first.title == "Write the map"
    assert first.fields == {
        "status": "done",
        "phase": "Phase 0",
        "depends on": "none",
        "area": "docs",
    }
    assert first.labels == {"done"} and first.closed
    assert first.depends_on == [] and first.phase == "Phase 0"
    assert second.labels == {"agent-ready", "needs-human"} and not second.closed
    assert second.depends_on == ["T1"]
    assert found.problems == []


def test_a_task_ends_at_the_next_level_two_heading() -> None:
    first, second = backlog.parse(TEXT).tasks
    assert "### Context" in first.body and "Build it" not in first.body
    assert second.body.endswith("**Summary:** what.")
    assert "Text after the tasks" not in second.body


def test_a_field_line_inside_a_section_is_not_a_field() -> None:
    first = backlog.parse(TEXT).tasks[0]
    assert first.fields["status"] == "done"


def test_the_heading_line_is_recorded_for_messages() -> None:
    lines = TEXT.splitlines()
    first = backlog.parse(TEXT).tasks[0]
    assert lines[first.line - 1] == "## T1: Write the map"


def test_a_task_is_looked_up_by_id_in_any_case() -> None:
    found = backlog.parse(
        "## T7:  Spaced title  \n\n- **Status:** triage\n- **Depends on:** none\n"
    )
    assert found.tasks[0].title == "Spaced title"
    assert found.get("t7") is found.tasks[0]
    assert found.get("T8") is None


def test_dropped_counts_as_closed() -> None:
    task = backlog.parse("## T1: x\n\n- **Status:** dropped\n- **Depends on:** none\n").tasks[0]
    assert task.closed


def task(n: int, status: str | None = "agent-ready", depends: str | None = "none") -> str:
    lines = [f"## T{n}: Task {n}", ""]
    if status is not None:
        lines.append(f"- **Status:** {status}")
    if depends is not None:
        lines.append(f"- **Depends on:** {depends}")
    return "\n".join(lines) + "\n\n"


@pytest.mark.parametrize(
    ("text", "problem"),
    [
        (task(1) + task(1), "T1 appears twice (lines 1 and 6)"),
        (task(1, status="ready"), "T1 has an unknown status: ready"),
        (task(1, status="agent-ready, Wip"), "T1 has an unknown status: wip"),
        (task(1, depends="T2, T3") + task(2), "T1 depends on T3, which don't exist"),
        (task(1, depends="T1"), "T1 depends on itself"),
        (task(1, status=None), "T1 has no Status"),
        (task(1, depends=None), "T1 has no 'Depends on' line (write 'none' if it has none)"),
    ],
)
def test_check_reports_each_problem(text: str, problem: str) -> None:
    assert backlog.parse(text).problems == [problem]


def test_several_statuses_are_fine_when_each_is_known() -> None:
    text = task(1, status="agent-ready, needs-human") + task(2, status="Blocked , triage")
    found = backlog.parse(text)
    assert found.problems == []
    assert found.tasks[1].labels == {"blocked", "triage"}


def test_next_id_is_one_past_the_highest_and_never_reuses_one() -> None:
    assert backlog.next_id(backlog.parse(task(1) + task(7) + task(3))) == "T8"
    assert backlog.next_id(backlog.parse("# Empty\n")) == "T1"


def test_this_repos_own_backlog_parses_cleanly() -> None:
    text = (Path(__file__).resolve().parents[1] / "docs" / "BACKLOG.md").read_text(encoding="utf-8")
    found = backlog.parse(text)
    assert found.problems == []
    assert found.tasks and found.tasks[0].id == "T1"


# --- tasks.parse_id ---------------------------------------------------------------------


@pytest.mark.parametrize(("raw", "expected"), [("12", "12"), ("#12", "12"), (" 12 ", "12")])
def test_github_mode_takes_issue_numbers(raw: str, expected: str) -> None:
    assert tasks.parse_id(fixture_config(), raw) == expected


@pytest.mark.parametrize("raw", ["T12", "twelve", ""])
def test_github_mode_refuses_anything_else(raw: str) -> None:
    with pytest.raises(SystemExit, match="not an issue number"):
        tasks.parse_id(fixture_config(), raw)


@pytest.mark.parametrize(
    ("raw", "expected"), [("T12", "T12"), ("t12", "T12"), ("12", "T12"), ("#T12", "T12")]
)
def test_backlog_mode_takes_task_ids(raw: str, expected: str) -> None:
    assert tasks.parse_id(fixture_config(project__tracking="backlog"), raw) == expected


@pytest.mark.parametrize("raw", ["Tx", "T", "T1.5", "Task12"])
def test_backlog_mode_refuses_anything_else(raw: str) -> None:
    with pytest.raises(SystemExit, match="not a task ID"):
        tasks.parse_id(fixture_config(project__tracking="backlog"), raw)
