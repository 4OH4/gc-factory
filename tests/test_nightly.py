"""Tests for gc_factory.nightly: the last nightly CI result, reduced to one line (no network;
`gh.run` is a fake that answers by `api` path, with a fixed `now`)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from gc_factory import gh, nightly, status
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


WORKFLOW_URL = "https://github.com/example/app/actions/workflows/ci.yml"
RUN_URL = "https://github.com/example/app/actions/runs/7"
BILLING = "https://github.com/settings/billing"


def run_fake(
    conclusion: str | None, created: timedelta = 5 * HOURS, state: str = "active"
) -> FakeActions:
    return FakeActions(
        workflow(LONG_AGO, state=state), [scheduled_run(7, NOW - created, conclusion)]
    )


def test_a_billing_stop_gives_the_billing_fix_and_the_run_not_a_reenable_link(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fake = run_fake("failure")
    fake.jobs[7] = [{"steps": []}]
    result = read(monkeypatch, fake)
    text = nightly.nightly_line(result, "local")
    assert result.cause == "billing"
    assert "didn't run" in text and BILLING in text and RUN_URL in text
    assert "re-enable" not in text


def test_a_disabled_workflow_with_a_recent_passing_run_says_disabled(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    result = read(monkeypatch, run_fake("success", state="disabled_inactivity"))
    text = nightly.nightly_line(result, "local")
    assert result.cause == "disabled"
    assert "disabled" in text and f"re-enable the workflow at {WORKFLOW_URL}" in text
    assert BILLING not in text


def test_a_passing_run_27_hours_old_is_late_and_names_both_places_to_look(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    result = read(monkeypatch, run_fake("success", 27 * HOURS))
    text = nightly.nightly_line(result, "local")
    assert result.cause == "late"
    assert "over 26 hours ago" in text and WORKFLOW_URL in text and BILLING in text


def test_a_startup_failure_is_not_a_billing_stop_and_reads_no_jobs(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fake = run_fake("startup_failure")
    result = read(monkeypatch, fake)
    text = nightly.nightly_line(result, "local")
    assert result.cause == "startup"
    assert "didn't run" in text and "couldn't start the run" in text
    assert "startup_failure" in text and f"read the run at {RUN_URL}" in text
    assert "spending" not in text and BILLING not in text
    assert not any("/jobs" in path for path in fake.asked)


def test_a_conclusion_that_is_neither_pass_nor_fail_didnt_finish(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    result = read(monkeypatch, run_fake("action_required"))
    text = nightly.nightly_line(result, "local")
    assert result.cause == "ended"
    assert "didn't finish" in text and "action_required" in text


def test_a_failed_run_with_one_job_that_ran_steps_is_failed_not_billing(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fake = run_fake("failure")
    fake.jobs[7] = [{"steps": [{"name": "test"}]}, {"steps": []}]
    result = read(monkeypatch, fake)
    assert result.cause == ""
    assert nightly.nightly_line(result, "local").startswith("nightly: FAILED")


def test_a_gh_timeout_is_unreadable_with_its_message(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def timed_out(*_: Any, **__: Any) -> Any:
        raise SystemExit("timed out after 120s")

    monkeypatch.setattr(gh, "run", timed_out)
    result = nightly.read_nightly(fixture_config(checks__where="local"), now=NOW)
    assert result.kind == "unreadable"
    assert (
        nightly.nightly_line(result, "local")
        == "nightly: can't read: timed out after 120s"
    )


@pytest.mark.parametrize("conclusion", ["failure", "cancelled", "startup_failure"])
def test_a_finished_problem_is_not_news_again_when_the_run_turns_26_hours_old(
    monkeypatch: pytest.MonkeyPatch, conclusion: str
) -> None:
    fake = run_fake(conclusion, timedelta(hours=26, minutes=5))
    fake.jobs[7] = [{"steps": [{"name": "test"}]}]
    result = read(monkeypatch, fake)
    assert result.late_at is None
    assert nightly.is_news(result, NOW - timedelta(minutes=15), NOW) is False


def test_a_billing_stop_is_not_news_again_at_26_hours(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fake = run_fake("failure", timedelta(hours=26, minutes=5))
    fake.jobs[7] = [{"steps": []}]
    result = read(monkeypatch, fake)
    assert nightly.is_news(result, NOW - timedelta(minutes=15), NOW) is False


def test_a_run_stuck_for_26_hours_is_reported_once_when_it_became_stuck(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fake = run_fake(None, 27 * HOURS)
    fake.runs[0]["status"] = "queued"
    result = read(monkeypatch, fake)
    text = nightly.nightly_line(result, "local")
    assert result.cause == "stuck" and result.kind == "didnt-finish"
    assert "didn't finish" in text and "still queued after 26 hours" in text
    assert RUN_URL in text
    assert nightly.is_news(result, NOW - 2 * HOURS, NOW) is True
    assert nightly.is_news(result, NOW - timedelta(minutes=30), NOW) is False


def test_a_run_in_progress_for_two_hours_is_still_running(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    text = line(monkeypatch, run_fake(None, 2 * HOURS))
    assert text == "nightly: running since 2026-12-05 10:00 UTC"


def test_status_help_lists_the_nightly_result(
    capsys: pytest.CaptureFixture[str],
) -> None:
    with pytest.raises(SystemExit):
        status.main(["--help"])
    assert "nightly" in capsys.readouterr().out


def history_fake(*runs: tuple[timedelta, str | None]) -> FakeActions:
    """Scheduled runs newest first, as (age, conclusion); a None conclusion is queued."""
    made = []
    for number, (age, conclusion) in enumerate(runs, 1):
        run = scheduled_run(number, NOW - age, conclusion)
        if conclusion is None:
            run["status"] = "queued"
        made.append(run)
    return FakeActions(workflow(LONG_AGO), made)


STUCK_RUNS = (
    (2 * HOURS, None),
    (26 * HOURS, "cancelled"),
    (50 * HOURS, "cancelled"),
    (74 * HOURS, "success"),
)


def test_a_queued_run_with_no_pass_or_failure_for_52_hours_is_stuck(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    result = read(monkeypatch, history_fake(*STUCK_RUNS))
    text = nightly.nightly_line(result, "local")
    assert result.kind == "didnt-finish" and result.cause == "stuck"
    assert "the run created at 2026-12-05 10:00 UTC" in text
    assert "https://github.com/example/app/actions/runs/1" in text
    assert "cancel or re-run" in text
    clock = NOW - 74 * HOURS
    assert f"no scheduled run has passed or failed since {nightly.show(clock)}" in text
    assert "still queued" in text
    assert result.late_at == clock + 2 * nightly.LATE_AFTER


def test_a_run_stuck_by_history_is_news_once_at_52_hours_after_the_clock(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    result = read(monkeypatch, history_fake(*STUCK_RUNS))
    moment = NOW - 74 * HOURS + 2 * nightly.LATE_AFTER
    assert nightly.is_news(result, moment - timedelta(minutes=30), NOW) is True
    assert nightly.is_news(result, moment + timedelta(minutes=30), NOW) is False


@pytest.mark.parametrize(
    ("runs", "expect"),
    [
        (((2 * HOURS, None), (26 * HOURS, "success")), "running since"),
        (
            ((2 * HOURS, None), (25 * HOURS, "cancelled"), (49 * HOURS, "success")),
            "running",
        ),
        (((2 * HOURS, None),), "running since"),
    ],
)
def test_a_run_in_progress_is_not_stuck_while_a_run_passed_or_failed_within_52_hours(
    monkeypatch: pytest.MonkeyPatch,
    runs: tuple[tuple[timedelta, str | None], ...],
    expect: str,
) -> None:
    result = read(monkeypatch, history_fake(*runs))
    assert result.kind == "running"
    assert (
        nightly.nightly_line(result, "local")
        == "nightly: running since 2026-12-05 10:00 UTC"
    )
    assert expect in nightly.nightly_line(result, "local")


def test_with_no_pass_or_failure_among_ten_runs_the_oldest_is_the_clock(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    runs = [(2 * HOURS, None)] + [
        (timedelta(hours=26 + 24 * day), "cancelled") for day in range(9)
    ]
    result = read(monkeypatch, history_fake(*runs))
    oldest = NOW - timedelta(hours=26 + 24 * 8)
    assert result.cause == "stuck"
    text = nightly.nightly_line(result, "local")
    assert f"no scheduled run has passed or failed since {nightly.show(oldest)}" in text


def test_a_failed_newest_run_is_failed_whatever_the_run_before_it(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fake = history_fake((5 * HOURS, "failure"), (35 * HOURS, "cancelled"))
    fake.jobs[1] = [{"steps": [{"name": "test"}]}]
    assert line(monkeypatch, fake).startswith("nightly: FAILED")


def test_the_nightly_reads_one_workflow_and_the_ten_newest_runs(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fake = history_fake(*STUCK_RUNS)
    read(monkeypatch, fake)
    assert nightly.RECENT_RUNS == 10
    assert len(fake.asked) == 2
    assert "per_page=10" in fake.asked[1] and "/runs" in fake.asked[1]


def test_a_stuck_run_in_progress_gets_the_stuck_fix_not_the_time_limit_one(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    text = line(monkeypatch, run_fake(None, 27 * HOURS))
    assert "the run created at" in text and "cancel or re-run" in text
    assert "raise its time limit" not in text


def test_a_never_ran_workflow_in_local_mode_gives_the_check_runs_and_billing_fix(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fake = FakeActions(workflow(NOW - 30 * HOURS), [])
    text = line(monkeypatch, fake, "local")
    assert WORKFLOW_URL in text and BILLING in text
    assert "install" not in text


@pytest.mark.parametrize(
    "stamp",
    [
        "2026-11-30T22:24:08Z",
        "2026-11-30T22:24:08.000+00:00",
        "2026-11-30T23:24:08+01:00",
    ],
)
def test_parse_reads_every_iso_layout_githubs_api_returns_as_utc(stamp: str) -> None:
    assert nightly.parse(stamp) == datetime(2026, 11, 30, 22, 24, 8, tzinfo=UTC)
    assert nightly.parse(stamp).utcoffset() == timedelta(0)


def test_a_run_with_millisecond_offset_timestamps_is_read_as_usual(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    run = scheduled_run(7, NOW - 2 * HOURS)
    run["created_at"] = (NOW - 2 * HOURS).strftime("%Y-%m-%dT%H:%M:%S.000+00:00")
    run["updated_at"] = run["created_at"]
    flow = workflow(LONG_AGO)
    flow["created_at"] = LONG_AGO.strftime("%Y-%m-%dT%H:%M:%S.000+00:00")
    text = line(monkeypatch, FakeActions(flow, [run]))
    assert text == "nightly: passed at 2026-12-05 10:00 UTC on abc1234"


def test_a_timestamp_that_cannot_be_read_makes_the_nightly_unreadable(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    run = scheduled_run(7, NOW - 2 * HOURS)
    run["created_at"] = "not a time"
    result = read(monkeypatch, FakeActions(workflow(LONG_AGO), [run]))
    assert result.kind == "unreadable"
    assert nightly.nightly_line(result, "local").startswith("nightly: can't read")
