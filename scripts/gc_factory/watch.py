"""Watch a long-running job with a script, not with model turns (decision record 0055).

  gc-factory watch plan <job> --expect 24h [--started UTC-TIME] [--first-look MINUTES]
  gc-factory watch run <job>       # the lead runs it in the background; it exits on a change
  gc-factory watch status <job>    # one look: the status command's output, then the state
  gc-factory watch done <job>      # forget the job

The project's status command ([watch] status_command) answers with exit code 0 and a last
non-empty line whose first word is `running`, `finished`, `failed` or `stale`. `running` may
carry `heartbeat_age=<seconds>`, measured on the job's own machine. Anything else counts as a
failure of the command: a non-zero exit, no output, an unknown first word, or no answer
within 120 seconds.

`run` polls every [watch] interval_minutes and prints nothing while the job is running with
a fresh heartbeat. It exits with one line, and a code: 0 finished, 1 failed, 2 stale, 3
unreachable (the command failed [watch] failures_allowed times in a row).

The command is run through the shell, so it is read from the default branch's config
(`config.load_for_gate`), never from the working tree: an agent's branch could otherwise
point it at any command. If that read fails, nothing runs.

One JSON record per job lives in the main checkout's git directory, shared by every
worktree and never committed.

Requirements: Python 3.11+ (standard library only), git.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import time
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from . import config

STATES = ("running", "finished", "failed", "stale", "unreachable")
EXIT_CODES = {"finished": 0, "failed": 1, "stale": 2, "unreachable": 3}
STATUS_TIMEOUT = 120  # seconds for one status call
SHOWN_LINES = 40
JOB_NAME = re.compile(r"[A-Za-z0-9._-]+")
FIRST_WORD = re.compile(r"(running|finished|failed|stale)\b")
HEARTBEAT = re.compile(r"heartbeat_age=(\d+(?:\.\d+)?)")
DURATION = re.compile(r"(?:(\d+)h)?(?:(\d+)m)?")
TIME_FORMAT = "%Y-%m-%dT%H:%M:%SZ"


@dataclass
class Settings:
    status_command: str
    interval_minutes: float
    failures_allowed: int
    heartbeat_stale_minutes: float
    first_look_minutes: float
    late_look_minutes: float


@dataclass
class Answer:
    state: str | None  # running | finished | failed | stale; None: the command failed
    line: str  # the last non-empty line, or the error
    output: str


def settings(cfg: config.Config) -> Settings:
    """[watch] from a config; ConfigError if status_command is empty."""
    section = cfg.data["watch"]
    if not str(section["status_command"]).strip():
        raise config.ConfigError(
            "[watch] status_command is not set on the default branch: set it in "
            f"{config.CONFIG_PATH} (the owner's merge) before watching a job"
        )
    return Settings(**section)


def judge(returncode: int, stdout: str, stale_after_seconds: float) -> Answer:
    """Apply the status command's contract to one call's exit code and output."""
    lines = [ln.strip() for ln in stdout.splitlines() if ln.strip()]
    last = lines[-1] if lines else ""
    if returncode != 0:
        return Answer(None, f"exit {returncode}: {last}".rstrip(": "), stdout)
    if not last:
        return Answer(None, "no output", stdout)
    word = FIRST_WORD.match(last)
    if not word:
        return Answer(None, f"unknown state: {last}", stdout)
    state = word.group(1)
    beat = HEARTBEAT.search(last)
    if state == "running" and beat and float(beat.group(1)) > stale_after_seconds:
        state = "stale"
    return Answer(state, last, stdout)


def call_status(
    cfg: Settings,
    job: str,
    run: Callable[..., subprocess.CompletedProcess[str]] = subprocess.run,
) -> Answer:
    """Run the status command once, with {job} replaced. Never raises."""
    command = cfg.status_command.replace("{job}", job)
    try:
        result = run(
            command,
            shell=True,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=STATUS_TIMEOUT,
            check=False,
        )
    except subprocess.TimeoutExpired:
        return Answer(None, f"no answer within {STATUS_TIMEOUT}s", "")
    except OSError as err:
        return Answer(None, f"couldn't run the status command: {err}", "")
    return judge(result.returncode, result.stdout, cfg.heartbeat_stale_minutes * 60)


def watch_loop(
    cfg: Settings,
    job: str,
    call: Callable[[], Answer],
    sleep: Callable[[float], None],
    now: Callable[[], datetime],
) -> tuple[str, str]:
    """Poll until the job's state changes; returns (state, line). Silent while healthy."""
    failures = 0
    while True:
        answer = call()
        if answer.state is None:
            failures += 1
            if failures >= cfg.failures_allowed:
                return "unreachable", answer.line
        else:
            failures = 0
            if answer.state != "running":
                return answer.state, answer.line
        sleep(cfg.interval_minutes * 60)


def nudge(moment: datetime) -> datetime:
    """Move a look off :00 and :30, where every scheduled task piles up, by one minute."""
    return moment + timedelta(minutes=1) if moment.minute in (0, 30) else moment


def cron(moment: datetime) -> str:
    return f"{moment.minute} {moment.hour} {moment.day} {moment.month} *"


def looks(
    started: datetime,
    expected: datetime,
    cfg: Settings,
    now: datetime,
    job: str = "<job>",
) -> list[tuple[str, str]]:
    """The one-shot looks still ahead, as (cron expression in local time, prompt)."""
    first = started + timedelta(minutes=cfg.first_look_minutes)
    late = expected + timedelta(minutes=cfg.late_look_minutes)
    candidates = [
        (
            first,
            (
                "Lead job check, first health check: run `gc-factory watch status "
                f"{job}` and judge from its output whether the job is progressing "
                'sensibly. If it isn\'t, act as "Cost of failure" in CLAUDE.md says.'
            ),
        ),
        (
            late,
            (
                "Lead job check, after the expected finish: if the watcher for "
                f"{job} has reported, do nothing. Otherwise run `gc-factory watch "
                f"status {job}`, act on it, and run `gc-factory watch plan {job}` "
                "again if it is still running."
            ),
        ),
    ]
    return [
        (cron(nudge(when).astimezone()), prompt)
        for when, prompt in candidates
        if when > now
    ]


# --- records ---------------------------------------------------------------------------


def record_dir(cwd: Path | None = None) -> Path:
    """<git common dir>/gc-factory/watch: the main checkout's, whichever worktree this is."""
    result = config.git(
        "rev-parse", "--path-format=absolute", "--git-common-dir", cwd=cwd
    )
    if result.returncode != 0:
        sys.exit("not in a git repository: watch records live in its git directory")
    return Path(result.stdout.strip()) / "gc-factory" / "watch"


def check_job(job: str) -> str:
    if not JOB_NAME.fullmatch(job):
        sys.exit(f"bad job name {job!r}: letters, digits, '.', '_' and '-' only")
    return job


def read_record(job: str, cwd: Path | None = None) -> dict[str, Any] | None:
    path = record_dir(cwd) / f"{job}.json"
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def write_record(job: str, record: dict[str, Any], cwd: Path | None = None) -> None:
    directory = record_dir(cwd)
    directory.mkdir(parents=True, exist_ok=True)
    (directory / f"{job}.json").write_text(
        json.dumps(record, indent=2) + "\n", encoding="utf-8"
    )


def pid_alive(pid: object) -> bool:
    if not isinstance(pid, int) or pid <= 0:
        return False
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except OSError:
        return True  # exists, owned by someone else
    return True


def parse_duration(text: str) -> timedelta:
    found = DURATION.fullmatch(text.strip())
    if not text.strip() or not found or not any(found.groups()):
        sys.exit(f"bad duration {text!r}: use forms like 24h, 90m or 1h30m")
    return timedelta(hours=int(found.group(1) or 0), minutes=int(found.group(2) or 0))


def parse_time(text: str) -> datetime:
    try:
        moment = datetime.fromisoformat(text)
    except ValueError:
        sys.exit(f"bad time {text!r}: use UTC like 2026-12-04T10:02:00Z")
    return moment if moment.tzinfo else moment.replace(tzinfo=UTC)


def describe(moment: datetime, today: datetime) -> str:
    local = moment.astimezone()
    days = (local.date() - today.astimezone().date()).days
    when = {0: "", 1: " tomorrow"}.get(days, f" on {local.day} {local:%b}")
    return f"{local:%H:%M}{when}"


def human_duration(delta: timedelta) -> str:
    minutes = max(int(delta.total_seconds() // 60), 0)
    hours, minutes = divmod(minutes, 60)
    return f"{hours}h{minutes:02d}m" if hours else f"{minutes}m"


# --- commands --------------------------------------------------------------------------


def gate_settings() -> Settings:
    """[watch] from the default branch's config only; stops if it can't be read or set."""
    try:
        cfg = config.load_for_gate()
        if any("using the working tree's" in w for w in cfg.warnings):
            raise config.ConfigError(
                "the default branch has no config yet, so [watch] status_command is not "
                "set there: the working tree's never runs"
            )
        return settings(cfg)
    except config.ConfigError as err:
        sys.exit(" ".join(str(err).split()))


def cmd_plan(args: argparse.Namespace) -> None:
    job = check_job(args.job)
    cfg = gate_settings()
    now = datetime.now(UTC)
    old = read_record(job)
    if args.first_look is not None:
        cfg.first_look_minutes = args.first_look
    elif old and "first_look_minutes" in old:
        cfg.first_look_minutes = old["first_look_minutes"]
    if args.expect:
        started = parse_time(args.started) if args.started else now
        expected = started + parse_duration(args.expect)
        record = {
            "job": job,
            "started": started.strftime(TIME_FORMAT),
            "expected": expected.strftime(TIME_FORMAT),
            "first_look_minutes": cfg.first_look_minutes,
            "pid": (old or {}).get("pid"),
            "state": (old or {}).get("state", "running"),
            "line": (old or {}).get("line", ""),
        }
        write_record(job, record)
    elif old:
        record = old
        started, expected = parse_time(old["started"]), parse_time(old["expected"])
    else:
        sys.exit(f"no recorded job {job}: give --expect <duration>, such as 24h")
    print(
        f"job {job}: started {describe(started, now)}, expected finish "
        f"{describe(expected, now)} (local time)"
    )
    steps = [
        f'CronCreate, recurring: false, cron "{expr}", prompt: "{prompt}"'
        for expr, prompt in looks(started, expected, cfg, now, job)
    ]
    steps.append(
        f"Run in the background (run_in_background: true): gc-factory watch run {job}"
    )
    for number, text in enumerate(steps, 1):
        print(f"{number}. {text}")
    print(
        "When the watcher exits: delete the late check with CronDelete. finished: tell the "
        "owner, and start any task waiting on the job. failed, stale or unreachable: look "
        f"with `gc-factory watch status {job}` and tell the owner. Then run "
        f"`gc-factory watch done {job}`. If a check is refused as too far ahead, skip "
        "it and note the expected finish in the handoff note."
    )


def cmd_run(args: argparse.Namespace) -> None:
    job = check_job(args.job)
    cfg = gate_settings()
    record = read_record(job)
    if record is None:
        sys.exit(
            f"no recorded job {job}: run `gc-factory watch plan {job} --expect ...`"
        )
    record["pid"] = os.getpid()
    write_record(job, record)
    state, line = watch_loop(
        cfg,
        job,
        lambda: call_status(cfg, job),
        time.sleep,
        lambda: datetime.now(UTC),
    )
    record.update(pid=None, state=state, line=line)
    write_record(job, record)
    took = human_duration(datetime.now(UTC) - parse_time(record["started"]))
    print(f"watch {job}: {state} after {took}: {line}")
    sys.exit(EXIT_CODES[state])


def cmd_status(args: argparse.Namespace) -> None:
    job = check_job(args.job)
    cfg = gate_settings()
    answer = call_status(cfg, job)
    shown = answer.output.splitlines()[-SHOWN_LINES:]
    if answer.state is None:
        shown.append(answer.line)
    if shown:
        print("\n".join(shown))
    state = answer.state or "unreachable"
    record = read_record(job)
    if record is not None:
        record.update(state=state, line=answer.line)
        write_record(job, record)
    print(f"state: {state}")


def cmd_done(args: argparse.Namespace) -> None:
    job = check_job(args.job)
    (record_dir() / f"{job}.json").unlink(missing_ok=True)
    print(f"forgot job {job}")


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        prog="gc-factory watch",
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    sub = parser.add_subparsers(dest="command", required=True)
    plan = sub.add_parser("plan", help="record a job and print the lead's steps")
    plan.add_argument("job")
    plan.add_argument("--expect", help="how long the job should take: 24h, 90m, 1h30m")
    plan.add_argument("--started", help="when it started, in UTC (default: now)")
    plan.add_argument("--first-look", type=float, help="minutes after the start")
    for name, text in (
        ("run", "poll until the job's state changes (run in the background)"),
        ("status", "run the status command once and print the state"),
        ("done", "forget the job"),
    ):
        sub.add_parser(name, help=text).add_argument("job")
    args = parser.parse_args(argv)
    {"plan": cmd_plan, "run": cmd_run, "status": cmd_status, "done": cmd_done}[
        args.command
    ](args)
