"""Tests for gc_factory.nightly: the last nightly CI result, reduced to one line (no network;
`gh.run` is a fake that answers by `api` path, with a fixed `now`)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from gc_factory import gh, nightly
from support import FakeActions, fixture_config, scheduled_run, workflow

NOW = datetime(2026, 12, 5, 12, 0, tzinfo=UTC)
HOURS = timedelta(hours=1)
LONG_AGO = NOW - timedelta(days=40)


def read(
    monkeypatch: pytest.MonkeyPatch,
    fake: FakeActions,
    where: str = "local",
    **keys: Any,
) -> nightly.Nightly:
    monkeypatch.setattr(gh, "run", fake)
    config = fixture_config(checks__where=where, **keys)
    return nightly.read_nightly(config, now=NOW)


def line(
    monkeypatch: pytest.MonkeyPatch,
    fake: FakeActions,
    where: str = "local",
    **keys: Any,
) -> str:
    return nightly.nightly_line(read(monkeypatch, fake, where, **keys), where)


def failed_fake(*, steps: bool) -> FakeActions:
    created = NOW - 8 * HOURS
    fake = FakeActions(workflow(LONG_AGO), [scheduled_run(7, created, "failure")])
    fake.jobs[7] = [{"steps": [{"name": "test"}] if steps else []}]
    return fake


def test_a_passed_run_gives_its_time_and_short_sha(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    done = datetime(2026, 12, 5, 3, 21, tzinfo=UTC)
    fake = FakeActions(workflow(LONG_AGO), [scheduled_run(7, done, "success")])
    assert (
        line(monkeypatch, fake) == "nightly: passed at 2026-12-05 03:21 UTC on abc1234"
    )
    assert nightly.LATE_AFTER == timedelta(hours=26)


def test_a_failure_in_local_mode_is_stop_the_line(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    text = line(monkeypatch, failed_fake(steps=True), "local")
    assert text.startswith("nightly: FAILED")
    assert "https://github.com/example/app/actions/runs/7" in text
    assert "Stop the line" in text and "needs-human" in text


def test_a_failure_in_actions_mode_is_a_fix_task(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    text = line(monkeypatch, failed_fake(steps=True), "actions")
    assert text.startswith("nightly: FAILED")
    assert "fix task" in text and "Stop the line" not in text


def test_a_failed_run_whose_jobs_never_ran_a_step_didnt_run(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    text = line(monkeypatch, failed_fake(steps=False))
    assert "didn't run" in text and "FAILED" not in text
    assert "billing" in text or "spending" in text


def test_a_disabled_workflow_didnt_run_and_links_the_workflow(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fake = FakeActions(workflow(LONG_AGO, state="disabled_inactivity"), [])
    text = line(monkeypatch, fake)
    assert "didn't run" in text
    assert "https://github.com/example/app/actions/workflows/ci.yml" in text


def test_a_run_over_26_hours_old_is_late_and_one_under_is_fine(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    late = FakeActions(workflow(LONG_AGO), [scheduled_run(7, NOW - 30 * HOURS)])
    assert "didn't run since 2026-12-04 06:00 UTC" in line(monkeypatch, late)
    fresh = FakeActions(workflow(LONG_AGO), [scheduled_run(7, NOW - 20 * HOURS)])
    assert line(monkeypatch, fresh).startswith("nightly: passed")


@pytest.mark.parametrize(
    ("where", "age", "expect"),
    [
        ("actions", timedelta(days=3), ""),
        ("local", timedelta(days=3), "didn't run"),
        ("local", 3 * HOURS, ""),
        ("actions", 3 * HOURS, ""),
    ],
)
def test_a_workflow_that_has_never_run(
    monkeypatch: pytest.MonkeyPatch, where: str, age: timedelta, expect: str
) -> None:
    fake = FakeActions(workflow(NOW - age), [])
    text = line(monkeypatch, fake, where)
    assert (expect in text) if expect else text == ""


def test_a_missing_workflow_in_local_mode_names_it_and_in_actions_mode_is_silent(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    text = line(monkeypatch, FakeActions(None, []), "local")
    assert "didn't run" in text and "ci.yml" in text
    assert line(monkeypatch, FakeActions(None, []), "actions") == ""


@pytest.mark.parametrize("conclusion", ["cancelled", "timed_out"])
def test_a_cancelled_or_timed_out_latest_run_is_reported_as_that_not_as_the_one_before(
    monkeypatch: pytest.MonkeyPatch, conclusion: str
) -> None:
    earlier = datetime(2026, 12, 5, 3, 21, tzinfo=UTC)
    runs = [scheduled_run(8, NOW - HOURS, conclusion), scheduled_run(7, earlier)]
    text = line(monkeypatch, FakeActions(workflow(LONG_AGO), runs))
    assert text.startswith("nightly: didn't finish at 2026-12-05 11:00 UTC")
    assert "passed" not in text and "FAILED" not in text
    assert "Tell the owner" in text
    assert ("cancelled" if conclusion == "cancelled" else "timed out") in text


def test_a_run_in_progress_is_running(monkeypatch: pytest.MonkeyPatch) -> None:
    run = scheduled_run(7, NOW - HOURS, None)
    text = line(monkeypatch, FakeActions(workflow(LONG_AGO), [run]))
    assert text.startswith("nightly: running since 2026-12-05 11:00 UTC")


def test_a_failing_read_is_unreadable_with_githubs_message(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fake = FakeActions(workflow(LONG_AGO), [])
    fake.broken = "gh: Server Error (HTTP 502)"
    result = read(monkeypatch, fake)
    assert result.kind == "unreadable"
    assert nightly.nightly_line(result, "local") == (
        "nightly: can't read: gh: Server Error (HTTP 502)"
    )


def test_the_workflow_file_comes_from_config_and_reads_are_get_only(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fake = FakeActions(workflow(LONG_AGO, name="nightly.yml"), [])
    read(monkeypatch, fake, checks__nightly_workflow="nightly.yml")
    assert fake.asked[0] == "actions/workflows/nightly.yml"
    assert all("nightly.yml" in p for p in fake.asked)
    runs = next(p for p in fake.asked if "/runs" in p)
    assert "event=schedule" in runs and "branch=main" in runs


@pytest.mark.parametrize(
    ("completed_ago", "since_ago", "news"),
    [
        (1 * HOURS, 2 * HOURS, True),
        (3 * HOURS, 2 * HOURS, False),
    ],
)
def test_a_result_is_news_only_when_the_run_completed_after_since(
    monkeypatch: pytest.MonkeyPatch,
    completed_ago: timedelta,
    since_ago: timedelta,
    news: bool,
) -> None:
    run = scheduled_run(
        7, NOW - completed_ago - HOURS, "failure", completed=NOW - completed_ago
    )
    fake = FakeActions(workflow(LONG_AGO), [run])
    fake.jobs[7] = [{"steps": [{"name": "test"}]}]
    result = read(monkeypatch, fake)
    assert nightly.is_news(result, NOW - since_ago, NOW) is news


def test_lateness_is_news_once_in_the_window_it_began(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    run = scheduled_run(7, NOW - timedelta(hours=26, minutes=10))
    result = read(monkeypatch, FakeActions(workflow(LONG_AGO), [run]))
    assert result.kind == "didnt-run"
    assert nightly.is_news(result, NOW - timedelta(minutes=15), NOW) is True
    assert nightly.is_news(result, NOW - timedelta(minutes=5), NOW) is False
