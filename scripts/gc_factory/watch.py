"""Watch a long-running job with a script, not with model turns (decision record 0055).

  gc-factory watch plan <job> --expect 24h [--started UTC-TIME] [--first-look MINUTES]
  gc-factory watch run <job>       # run in the background; exits when the job's state changes
  gc-factory watch status <job>    # one look: the status command's output, then the state
  gc-factory watch done <job>      # forget the job

The status command ([watch] status_command, docs/CONFIGURATION.md) exits 0 and ends with a
line whose first word is running (maybe with heartbeat_age=<seconds>), finished, failed or
stale; anything else counts as a failure of the command. `run` exits with one line and a code:
0 finished, 1 failed, 2 stale, 3 unreachable. It runs through the shell, so the config is read
from the default branch only (`config.load_for_gate`); if that fails, nothing runs. One JSON
record per job lives in the main checkout's git directory, never committed.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from . import config

# relies on CC-03 and CC-04 (docs/DEPENDENCY_ASSUMPTIONS.md)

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
    section = cfg.data["watch"]
    if not str(section["status_command"]).strip():
        raise config.ConfigError(
            f"[watch] status_command is not set on the default branch ({config.CONFIG_PATH})"
        )
    return Settings(**section)


def judge(returncode: int, stdout: str, stale_after_seconds: float) -> Answer:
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
        )
    except (subprocess.TimeoutExpired, OSError) as err:
        return Answer(None, f"the status command failed: {err}", "")
    return judge(result.returncode, result.stdout, cfg.heartbeat_stale_minutes * 60)


def watch_loop(
    cfg: Settings,
    job: str,
    call: Callable[[], Answer],
    sleep: Callable[[float], None],
    now: Callable[[], datetime],
) -> tuple[str, str]:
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


def looks(
    started: datetime,
    expected: datetime,
    cfg: Settings,
    now: datetime,
    job: str = "<job>",
) -> list[tuple[str, str]]:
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
                f"status {job}`, act on it, and if it is still running run `gc-factory watch "
                f"plan {job} --expect <time remaining>` to schedule another look."
            ),
        ),
    ]
    found = []
    for when, prompt in candidates:
        if when > now:
            # One minute off :00 and :30, where every scheduled task piles up.
            local = when.astimezone() + timedelta(minutes=when.minute in (0, 30))
            found.append(
                (f"{local.minute} {local.hour} {local.day} {local.month} *", prompt)
            )
    return found


def record_dir(cwd: Path | None = None) -> Path:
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
    # Atomic: the lead and its watcher both write this file.
    fd, tmp = tempfile.mkstemp(dir=directory, prefix=f".{job}.", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(json.dumps(record, indent=2) + "\n")
        os.replace(tmp, directory / f"{job}.json")
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise


def pid_alive(pid: object) -> bool:
    if not isinstance(pid, int) or pid <= 0:
        return False
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except OSError:
        pass  # exists, owned by someone else
    return True


def parse_duration(text: str) -> timedelta:
    found = DURATION.fullmatch(text.strip())
    if not found or not any(found.groups()):
        sys.exit(f"bad duration {text!r}: use forms like 24h, 90m or 1h30m")
    return timedelta(hours=int(found.group(1) or 0), minutes=int(found.group(2) or 0))


def parse_time(text: str) -> datetime:
    try:
        moment = datetime.fromisoformat(text)
    except ValueError:
        sys.exit(f"bad time {text!r}: use UTC like 2026-12-04T10:02:00Z")
    return moment if moment.tzinfo else moment.replace(tzinfo=UTC)


def describe(moment: datetime, today: datetime | None = None) -> str:
    local = moment.astimezone()
    days = (local.date() - (today or datetime.now(UTC)).astimezone().date()).days
    return f"{local:%H:%M}" + (
        " tomorrow" if days == 1 else f" on {local:%d %b}" * bool(days)
    )


def gate_settings() -> Settings:
    try:
        cfg = config.load_for_gate()
        if not cfg.source.startswith("origin/"):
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
        replan = False
        running_job = old if old and old.get("state") is None else None
        if args.started:
            started = parse_time(args.started)
        elif running_job and "started" in running_job:
            started = parse_time(running_job["started"])  # re-plan of an overrun
            replan = True
        else:
            started = now
        base = running_job or {}  # a finished job's new run starts clean
        expected = (now if replan else started) + parse_duration(args.expect)
        write_record(
            job,
            {
                **base,
                "job": job,
                "started": started.strftime(TIME_FORMAT),
                "expected": expected.strftime(TIME_FORMAT),
                "first_look_minutes": cfg.first_look_minutes,
            },
        )
    elif old:
        started, expected = parse_time(old["started"]), parse_time(old["expected"])
        if args.first_look is not None:
            write_record(job, {**old, "first_look_minutes": cfg.first_look_minutes})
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
    running = pid_alive((old or {}).get("pid"))
    steps.append(
        f"watcher running (process {old['pid']}): don't start another"
        if running and old
        else f"Run in the background (run_in_background: true): gc-factory watch run {job}"
    )
    print("\n".join(f"{n}. {text}" for n, text in enumerate(steps, 1)))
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
        cfg, job, lambda: call_status(cfg, job), time.sleep, lambda: datetime.now(UTC)
    )
    record = read_record(job) or record  # keeps a re-plan made meanwhile
    record.update(pid=None, state=state, line=line)
    write_record(job, record)
    minutes = int(
        (datetime.now(UTC) - parse_time(record["started"])).total_seconds() // 60
    )
    took = f"{minutes // 60}h{minutes % 60:02d}m"
    print(f"watch {job}: {state} after {took}: {line}")
    sys.exit(EXIT_CODES[state])


def cmd_status(args: argparse.Namespace) -> None:
    job = check_job(args.job)
    cfg = gate_settings()
    answer = call_status(cfg, job)
    shown = answer.output.splitlines()[-SHOWN_LINES:]
    if answer.state is None:
        shown.append(answer.line)
    print("\n".join(shown + [f"state: {answer.state or 'unreachable'}"]))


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
    plan.add_argument("--expect", help="how long the job should take: 24h, 90m, 1h30m")
    plan.add_argument("--started", help="when it started, in UTC (default: now)")
    plan.add_argument("--first-look", type=float, help="minutes after the start")
    for name in ("run", "status", "done"):
        sub.add_parser(name)
    for each in sub.choices.values():
        each.add_argument("job")
    args = parser.parse_args(argv)
    {"plan": cmd_plan, "run": cmd_run, "status": cmd_status, "done": cmd_done}[
        args.command
    ](args)
