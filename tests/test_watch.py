"""Tests for gc_factory.watch: the status-command contract, the polling loop, the plan's
looks and the job records (no network, no real sleeping, no ssh)."""

from __future__ import annotations

import contextlib
import json
import os
import subprocess
import time
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest
from gc_factory import cli, config, lead, watch
from support import OWNER, REPO, make_repo


def settings(**changes: Any) -> watch.Settings:
    values: dict[str, Any] = {
        "status_command": "check {job}",
        "interval_minutes": 5,
        "failures_allowed": 3,
        "heartbeat_stale_minutes": 30,
        "first_look_minutes": 50,
        "late_look_minutes": 30,
    }
    return watch.Settings(**{**values, **changes})


def answer(state: str | None, line: str = "") -> watch.Answer:
    return watch.Answer(state=state, line=line or str(state), output=line)


FAIL = answer(None, "exit 255")


class Clock:
    """A fake clock whose sleep advances it, and which records every sleep."""

    def __init__(self) -> None:
        self.current = datetime(2026, 12, 4, 10, 0, tzinfo=UTC)
        self.sleeps: list[float] = []

    def now(self) -> datetime:
        return self.current

    def sleep(self, seconds: float) -> None:
        self.sleeps.append(seconds)
        self.current += timedelta(seconds=seconds)


def loop(answers: list[watch.Answer], **changes: Any) -> tuple[tuple[str, str], int]:
    """Run watch_loop over canned answers; returns its result and the calls made."""
    queue = list(answers)
    clock = Clock()
    result = watch.watch_loop(
        settings(**changes), "job1", lambda: queue.pop(0), clock.sleep, clock.now
    )
    return result, len(answers) - len(queue)


def test_exit_codes_map_the_four_ending_states() -> None:
    assert watch.EXIT_CODES == {
        "finished": 0,
        "failed": 1,
        "stale": 2,
        "unreachable": 3,
    }


def test_loop_is_silent_while_running_then_reports_finished(
    capsys: pytest.CaptureFixture[str],
) -> None:
    running = answer("running", "running heartbeat_age=40")
    done = answer("finished", "finished loss=0.1")

    (state, line), calls = loop([running, running, running, done])

    assert (state, calls) == ("finished", 4)
    assert "finished" in line
    assert capsys.readouterr().out == ""


def test_loop_sleeps_one_interval_between_calls() -> None:
    clock = Clock()
    queue = [answer("running")] * 3 + [answer("finished")]
    watch.watch_loop(settings(), "job1", lambda: queue.pop(0), clock.sleep, clock.now)
    assert clock.sleeps == [300, 300, 300]


def test_loop_ends_failed_on_the_second_call() -> None:
    (state, _), calls = loop([answer("running"), answer("failed"), answer("running")])
    assert (state, calls) == ("failed", 2)


def test_failures_in_a_row_end_unreachable_but_a_good_answer_resets_the_count() -> None:
    running = answer("running")
    answers = [FAIL, FAIL, running, FAIL, FAIL, FAIL, running]

    (state, line), calls = loop(answers)

    assert (state, calls) == ("unreachable", 6)
    assert "255" in line


@pytest.mark.parametrize(
    ("returncode", "stdout", "state"),
    [
        (0, "running heartbeat_age=40\n", "running"),
        (0, "loss 0.3\nrunning step=5 heartbeat_age=2\n\n", "running"),
        (0, "running\n", "running"),
        (0, "finished\n", "finished"),
        (0, "step 9\nfailed: out of memory\n", "failed"),
        (0, "stale\n", "stale"),
        (0, "running heartbeat_age=2400\n", "stale"),
        (0, "warming up\n", None),
        (0, "", None),
        (0, "\n  \n", None),
        (255, "running\n", None),
        (1, "finished\n", None),
    ],
)
def test_judge_applies_the_status_command_contract(
    returncode: int, stdout: str, state: str | None
) -> None:
    assert watch.judge(returncode, stdout, 30 * 60).state == state


def test_judge_keeps_the_last_nonempty_line() -> None:
    result = watch.judge(0, "a\nrunning heartbeat_age=1\n\n", 1800)
    assert result.line == "running heartbeat_age=1"


def test_call_status_substitutes_the_job_and_runs_it_through_the_shell() -> None:
    seen: list[Any] = []

    def fake_run(*args: Any, **kwargs: Any) -> subprocess.CompletedProcess[str]:
        seen.append((args, kwargs))
        return subprocess.CompletedProcess(args, 0, "running\n", "")

    result = watch.call_status(settings(), "train-7", run=fake_run)

    args, kwargs = seen[0]
    assert args[0] == "check train-7"
    assert kwargs.get("shell") is True
    assert kwargs.get("timeout") == 120
    assert result.state == "running"


def test_call_status_counts_a_timeout_as_a_failure() -> None:
    def slow(*args: Any, **kwargs: Any) -> subprocess.CompletedProcess[str]:
        raise subprocess.TimeoutExpired(args[0], 120)

    assert watch.call_status(settings(), "job1", run=slow).state is None


UTC_NOW = datetime(2026, 12, 4, 10, 2, tzinfo=UTC)


@pytest.fixture
def utc() -> Iterator[None]:
    with pytest.MonkeyPatch.context() as local:
        local.setenv("TZ", "UTC")
        time.tzset()
        yield
    time.tzset()


def test_looks_are_a_first_look_and_a_late_look_in_local_time(utc: None) -> None:
    started = UTC_NOW
    expected = started + timedelta(hours=24)

    found = watch.looks(started, expected, settings(), now=started)

    assert [cron for cron, _ in found] == ["52 10 4 12 *", "32 10 5 12 *"]
    assert "first health check" in found[0][1]
    assert "after the expected finish" in found[1][1]


def test_looks_leave_out_a_look_that_has_passed(utc: None) -> None:
    started = UTC_NOW - timedelta(hours=2)

    found = watch.looks(started, started + timedelta(hours=24), settings(), now=UTC_NOW)

    # Started 08:02 on 4 December, so the expected finish is 08:02 on the 5th.
    assert [cron for cron, _ in found] == ["32 8 5 12 *"]


@pytest.mark.parametrize("minute", [0, 30])
def test_a_look_on_the_hour_or_half_hour_is_nudged_off_it(
    utc: None, minute: int
) -> None:
    started = datetime(2026, 12, 4, 10, minute, tzinfo=UTC)
    # first look 60 min after: lands on 11:00 or 11:30.
    found = watch.looks(
        started,
        started + timedelta(hours=20),
        settings(first_look_minutes=60),
        now=started,
    )

    fields = found[0][0].split()
    landed = int(fields[1]) * 60 + int(fields[0])
    target = 11 * 60 + minute
    assert int(fields[0]) not in (0, 30)
    assert 0 < landed - target <= 5 or 0 < target - landed <= 5


# The plan, run, status and done commands, over a real git repository for the records.


def project_config(status_command: str = "check {job}", **extra: Any) -> config.Config:
    keys = {"status_command": status_command, "first_look_minutes": 50, **extra}
    body = "\n".join(f"{k} = {json.dumps(v)}" for k, v in keys.items())
    text = f'[project]\nrepo = "{REPO}"\nowner = "{OWNER}"\n\n[watch]\n{body}\n'
    return config.parse(text, "origin/main:.factory/config.toml")


@pytest.fixture
def repo(
    tmp_path: Path, git_env: None, monkeypatch: pytest.MonkeyPatch, utc: None
) -> Path:
    root = make_repo(tmp_path)
    monkeypatch.chdir(root)
    return root


def use_gate_config(monkeypatch: pytest.MonkeyPatch, cfg: config.Config) -> None:
    monkeypatch.setattr(config, "load_for_gate", lambda *a, **k: cfg)


def plan(*args: str) -> None:
    watch.main(["plan", *args])


def test_defaults_for_the_watch_section() -> None:
    cfg = config.parse(f'[project]\nrepo = "{REPO}"\nowner = "{OWNER}"\n')

    assert cfg.data["watch"] == {
        "status_command": "",
        "interval_minutes": 5,
        "failures_allowed": 3,
        "heartbeat_stale_minutes": 30,
        "first_look_minutes": 60,
        "late_look_minutes": 30,
    }


def test_plan_prints_the_steps_and_records_the_job(
    repo: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    use_gate_config(monkeypatch, project_config())
    started = (datetime.now(UTC) - timedelta(minutes=1)).strftime("%Y-%m-%dT%H:%M:%SZ")

    plan("job1", "--expect", "24h", "--started", started)

    printed = capsys.readouterr().out
    assert printed.count("CronCreate, recurring: false") == 2
    assert "gc-factory watch run job1" in printed
    assert "run_in_background: true" in printed
    assert (watch.record_dir(repo) / "job1.json").is_file()


def test_plan_again_without_expect_keeps_the_times_and_drops_the_passed_look(
    repo: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    use_gate_config(monkeypatch, project_config())
    started = (datetime.now(UTC) - timedelta(hours=2)).strftime("%Y-%m-%dT%H:%M:%SZ")
    plan("job1", "--expect", "24h", "--started", started)
    capsys.readouterr()

    plan("job1")

    printed = capsys.readouterr().out
    assert printed.count("CronCreate") == 1
    assert "after the expected finish" in printed
    assert "first health check" not in printed
    assert "gc-factory watch run job1" in printed


def test_plan_refuses_a_job_name_that_is_not_safe_and_records_nothing(
    repo: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    use_gate_config(monkeypatch, project_config())

    with pytest.raises(SystemExit) as stopped:
        plan("a;rm -rf x", "--expect", "1h")

    assert stopped.value.code not in (0, None)
    directory = watch.record_dir(repo)
    assert not directory.exists() or list(directory.iterdir()) == []


def test_status_prints_the_last_40_lines_and_the_state_and_exits_zero(
    repo: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    use_gate_config(monkeypatch, project_config("seq 1 99; echo running {job}"))

    watch.main(["status", "job1"])

    lines = capsys.readouterr().out.splitlines()
    assert lines[-1] == "state: running"
    assert lines[:-1] == [str(n) for n in range(61, 100)] + ["running job1"]


@pytest.mark.parametrize("subcommand", ["run", "status"])
def test_an_empty_status_command_on_the_default_branch_refuses_and_runs_nothing(
    repo: Path, monkeypatch: pytest.MonkeyPatch, subcommand: str
) -> None:
    marker = repo / "ran"
    working = project_config(f"touch {marker}")
    monkeypatch.setattr(config, "load", lambda *a, **k: working)
    use_gate_config(monkeypatch, project_config(""))

    with pytest.raises(SystemExit) as stopped:
        watch.main([subcommand, "job1"])

    assert "status_command" in str(stopped.value.code)
    assert not marker.exists()


@pytest.mark.parametrize("subcommand", ["run", "status"])
def test_an_unreadable_default_branch_config_stops_and_runs_nothing(
    repo: Path, monkeypatch: pytest.MonkeyPatch, subcommand: str
) -> None:
    def unreadable(*args: Any, **kwargs: Any) -> config.Config:
        raise config.ConfigError("origin is unreachable")

    monkeypatch.setattr(config, "load_for_gate", unreadable)
    monkeypatch.setattr(
        config, "load", lambda *a, **k: project_config(f"touch {repo}/ran")
    )

    with pytest.raises(SystemExit) as stopped:
        watch.main([subcommand, "job1"])

    assert "origin is unreachable" in str(stopped.value.code)
    assert not (repo / "ran").exists()


def test_done_forgets_the_job_and_lead_lists_watched_jobs_by_watcher_state(
    repo: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    use_gate_config(monkeypatch, project_config())
    started = (datetime.now(UTC) - timedelta(minutes=1)).strftime("%Y-%m-%dT%H:%M:%SZ")
    plan("job1", "--expect", "24h", "--started", started)

    lines = lead.watched_jobs(repo)
    assert len(lines) == 1
    assert "job1" in lines[0]
    assert "no watcher: run gc-factory watch plan job1" in lines[0]

    path = watch.record_dir(repo) / "job1.json"
    record = json.loads(path.read_text(encoding="utf-8"))
    record["pid"] = os.getpid()
    path.write_text(json.dumps(record), encoding="utf-8")
    assert "watcher running" in lead.watched_jobs(repo)[0]

    watch.main(["done", "job1"])

    assert not path.exists()
    assert lead.watched_jobs(repo) == []


def test_the_launcher_dispatches_watch(
    repo: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    use_gate_config(monkeypatch, project_config())

    with pytest.raises(SystemExit) as stopped:
        cli.main(["watch", "plan", "bad;name", "--expect", "1h"])

    assert stopped.value.code not in (0, None)


def started_now() -> str:
    return (datetime.now(UTC) - timedelta(minutes=1)).strftime("%Y-%m-%dT%H:%M:%SZ")


@pytest.mark.parametrize("subcommand", ["plan", "run", "status"])
def test_a_working_tree_config_never_runs_its_status_command(
    repo: Path, monkeypatch: pytest.MonkeyPatch, subcommand: str
) -> None:
    marker = repo / "ran"
    fallback = project_config(f"touch {marker}")
    fallback.source = "defaults (no .factory/config.toml)"
    use_gate_config(monkeypatch, fallback)
    extra = ["--expect", "1h"] if subcommand == "plan" else []

    with pytest.raises(SystemExit) as stopped:
        watch.main([subcommand, "job1", *extra])

    assert "default branch has no config" in str(stopped.value.code)
    assert not marker.exists()


def test_run_records_the_pid_then_the_final_state_and_exits_with_its_code(
    repo: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    use_gate_config(monkeypatch, project_config())
    plan("job1", "--expect", "24h", "--started", started_now())
    seen: dict[str, Any] = {}
    replies = [answer("running"), answer("failed", "failed oom")]

    def fake_call(cfg: watch.Settings, job: str) -> watch.Answer:
        seen.setdefault("pid", watch.read_record(job, repo)["pid"])  # type: ignore[index]
        return replies.pop(0)

    clock = Clock()
    monkeypatch.setattr(watch, "call_status", fake_call)
    monkeypatch.setattr(time, "sleep", clock.sleep)

    with pytest.raises(SystemExit) as stopped:
        watch.main(["run", "job1"])

    assert stopped.value.code == 1
    assert seen["pid"] == os.getpid()
    record = watch.read_record("job1", repo)
    assert record is not None
    assert (record["pid"], record["state"], record["line"]) == (
        None,
        "failed",
        "failed oom",
    )
    assert "watch job1: failed after" in capsys.readouterr().out
    # The record's `git rev-parse` runs with a timeout, and when git hasn't exited by the
    # time its output closes, subprocess's own wait polls time.sleep in steps from 1 ms
    # (seen on CI): only the watcher's own interval counts here.
    assert [s for s in clock.sleeps if s >= 1] == [300]


def test_run_keeps_a_replan_made_while_it_ran(
    repo: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    use_gate_config(monkeypatch, project_config())
    plan("job1", "--expect", "24h", "--started", started_now())

    def replan(cfg: watch.Settings, job: str) -> watch.Answer:
        plan(job, "--expect", "48h")
        return answer("finished")

    monkeypatch.setattr(watch, "call_status", replan)

    with pytest.raises(SystemExit):
        watch.main(["run", "job1"])

    record = watch.read_record("job1", repo)
    assert record is not None
    started = datetime.fromisoformat(record["started"])
    # A re-plan keeps the start and measures the new expectation from now.
    gap = datetime.fromisoformat(record["expected"]) - started
    assert abs(gap - timedelta(hours=48)) <= timedelta(minutes=2)


def test_the_stale_heartbeat_setting_is_converted_to_seconds() -> None:
    def fake_run(*args: Any, **kwargs: Any) -> subprocess.CompletedProcess[str]:
        return subprocess.CompletedProcess(args, 0, "running heartbeat_age=1000\n", "")

    cfg = settings(heartbeat_stale_minutes=30)
    assert watch.call_status(cfg, "j", run=fake_run).state == "running"
    cfg = settings(heartbeat_stale_minutes=10)
    assert watch.call_status(cfg, "j", run=fake_run).state == "stale"


def test_a_status_command_that_prints_non_utf8_bytes_still_gives_its_state() -> None:
    result = watch.call_status(
        settings(status_command="printf 'loss \\377\\nrunning heartbeat_age=5\\n'"), "j"
    )

    assert result.state == "running"


def test_plan_says_a_watcher_is_running_instead_of_starting_a_second(
    repo: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    use_gate_config(monkeypatch, project_config())
    plan("job1", "--expect", "24h", "--started", started_now())
    record = watch.read_record("job1", repo)
    assert record is not None
    watch.write_record("job1", {**record, "pid": os.getpid()}, repo)
    capsys.readouterr()

    plan("job1")

    printed = capsys.readouterr().out
    assert "watcher running" in printed
    assert "gc-factory watch run job1" not in printed
    assert "--expect <time remaining>" in printed


# Task 221: re-planning keeps the start, the first look is saved, records are written whole.


def stamp(moment: datetime) -> str:
    return moment.strftime(watch.TIME_FORMAT)


def record_of(job: str, repo: Path) -> dict[str, Any]:
    record = watch.read_record(job, repo)
    assert record is not None
    return record


def test_replanning_an_overrun_job_keeps_its_start_and_drops_the_first_look(
    repo: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    use_gate_config(monkeypatch, project_config())
    started = stamp(datetime.now(UTC) - timedelta(hours=25))
    plan("job1", "--expect", "24h", "--started", started)
    capsys.readouterr()

    plan("job1", "--expect", "2h")

    record = record_of("job1", repo)
    printed = capsys.readouterr().out
    assert record["started"] == started
    left = datetime.fromisoformat(record["expected"]) - datetime.now(UTC)
    assert timedelta(hours=2) - timedelta(minutes=1) < left <= timedelta(hours=2)
    assert printed.count("CronCreate") == 1
    assert "after the expected finish" in printed
    assert "first health check" not in printed


def test_the_final_line_of_a_replanned_job_counts_from_the_original_start(
    repo: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    use_gate_config(monkeypatch, project_config())
    plan(
        "job1",
        "--expect",
        "24h",
        "--started",
        stamp(datetime.now(UTC) - timedelta(hours=26)),
    )
    plan("job1", "--expect", "2h")
    monkeypatch.setattr(watch, "call_status", lambda cfg, job: answer("finished"))
    capsys.readouterr()

    with pytest.raises(SystemExit):
        watch.main(["run", "job1"])

    assert "watch job1: finished after 26h" in capsys.readouterr().out


def test_planning_a_job_whose_last_run_ended_starts_a_new_run(
    repo: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    use_gate_config(monkeypatch, project_config())
    old_start = stamp(datetime.now(UTC) - timedelta(hours=30))
    plan("job1", "--expect", "24h", "--started", old_start)
    watch.write_record("job1", {**record_of("job1", repo), "state": "finished"}, repo)

    plan("job1", "--expect", "1h")

    began = datetime.fromisoformat(record_of("job1", repo)["started"])
    assert abs(datetime.now(UTC) - began) < timedelta(minutes=1)


def test_the_recorded_first_look_is_used_when_a_later_plan_gives_none(
    repo: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    use_gate_config(monkeypatch, project_config())  # its default first look is 50
    started = stamp(datetime.now(UTC) - timedelta(minutes=10))
    plan("job1", "--expect", "24h", "--started", started, "--first-look", "90")
    capsys.readouterr()

    plan("job1", "--expect", "24h", "--started", started)

    begun = watch.parse_time(started)
    first = watch.looks(
        begun,
        begun + timedelta(hours=24),
        settings(first_look_minutes=90),
        datetime.now(UTC),
    )[0][0]
    assert f'cron "{first}"' in capsys.readouterr().out


def test_a_first_look_without_expect_is_saved_to_the_record(
    repo: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    use_gate_config(monkeypatch, project_config())
    plan("job1", "--expect", "24h", "--started", started_now())

    plan("job1", "--first-look", "45")

    assert record_of("job1", repo)["first_look_minutes"] == 45


def test_pid_alive_is_false_for_an_exited_process_and_true_for_this_one() -> None:
    child = subprocess.Popen(["true"])
    child.wait()

    assert watch.pid_alive(child.pid) is False
    assert watch.pid_alive(os.getpid()) is True


@pytest.mark.parametrize("pid", [0, -1, None, "1"])
def test_pid_alive_is_false_for_a_value_that_is_not_a_process_id(pid: object) -> None:
    assert watch.pid_alive(pid) is False


def test_a_failed_write_leaves_the_old_record_whole_and_no_temporary_file(
    repo: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    watch.write_record("job1", {"job": "job1", "n": 1}, repo)

    def refuse(*args: Any, **kwargs: Any) -> None:
        raise OSError("disk full")

    monkeypatch.setattr(os, "replace", refuse)
    with contextlib.suppress(OSError):
        watch.write_record("job1", {"job": "job1", "n": 2}, repo)

    assert watch.read_record("job1", repo) == {"job": "job1", "n": 1}
    assert [p.name for p in watch.record_dir(repo).iterdir()] == ["job1.json"]
