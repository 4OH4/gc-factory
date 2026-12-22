"""Tests for `gc-factory status --wait`: a poller that exits only for the owner's account's
activity, run through the command with a fake clock and a recorded GitHub (no network, no
real sleeping)."""

from __future__ import annotations

import json
import os
import re
import shlex
import subprocess
import sys
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs

import pytest
from gc_factory import gh, status, tier
from support import (
    OWNER,
    REPO,
    FakeActions,
    fixture_config,
    make_repo,
    scheduled_run,
    workflow,
)
from test_status import STRANGER, STRANGER_TEXT, GitHub, comment, pr, stranger_pr

SINCE = "2026-11-30T12:00:00Z"
EARLY = "2026-11-30T12:00:30Z"  # after SINCE, before the first poll
START = datetime(2026, 11, 30, 12, 1, tzinfo=UTC)  # the first poll
FMT = "%Y-%m-%dT%H:%M:%SZ"
FAILURE = "gh: Server Error (HTTP 502)\nsecond line of the error"
MAX_POLLS = 200  # a waiter that never exits fails the test instead of hanging the suite


class StillPolling(BaseException):
    """Raised by the fake sleep once a test has seen enough polls. Not an `Exception`, so a
    poll that fails open can't swallow it."""


class Clock:
    """A fake clock. Sleep `n` applies `changes[n]` to GitHub, stamped a minute before the
    next poll, and the sleep after poll `polls` stops the waiter."""

    def __init__(
        self,
        changes: dict[int, Callable[[str], None]],
        polls: int | None,
        start: datetime,
    ) -> None:
        self.current = start
        self.changes = changes
        self.polls = polls
        self.sleeps: list[float] = []

    def now(self) -> datetime:
        return self.current

    def sleep(self, seconds: float) -> None:
        self.sleeps.append(seconds)
        if self.polls is not None and len(self.sleeps) >= self.polls:
            raise StillPolling
        if len(self.sleeps) >= MAX_POLLS:
            raise AssertionError(
                f"the waiter was still polling after {MAX_POLLS} polls"
            )
        self.current += timedelta(seconds=seconds)
        if change := self.changes.get(len(self.sleeps)):
            change((self.current - timedelta(minutes=1)).strftime(FMT))


class Repo(GitHub):
    """`test_status`'s GitHub, with issues, an outage, and every call recorded."""

    def __init__(
        self,
        prs: list[dict[str, Any]] = (),
        comments: list[dict[str, Any]] = (),
        reviews: dict[int, list[dict[str, Any]]] | None = None,
        issues: list[dict[str, Any]] = (),
    ) -> None:
        super().__init__(list(prs), list(comments), reviews)
        self.issues = {i["number"]: i for i in issues}
        self.failing: str | None = None
        self.calls: list[tuple[str, tuple[str, ...]]] = []

    def api(self, repo: str, path: str, *extra: str, paginate: bool = False) -> Any:
        self.calls.append((path, extra))
        if self.failing:
            sys.exit(self.failing)  # as gh.api fails
        route, _, query = path.partition("?")
        params = parse_qs(query)
        if route == "issues":
            label = params.get("labels", [""])[0]
            state = params.get("state", ["open"])[0]
            return [
                i
                for i in self.issues.values()
                if state in ("all", i["state"])
                and (not label or label in [x["name"] for x in i["labels"]])
            ]
        if found := re.fullmatch(r"issues/(\d+)", route):
            return self.issues[int(found.group(1))]
        return super().api(repo, path, *extra, paginate=paginate)


def issue(number: int, title: str, login: str, label: str = "triage") -> dict[str, Any]:
    return {
        "number": number,
        "title": title,
        "body": f"{title}: details",
        "user": {"login": login, "type": "User"},
        "state": "open",
        "labels": [{"name": label}],
        "html_url": f"https://github.com/{REPO}/issues/{number}",
    }


def posted(login: str, body: str, n: int, when: str = EARLY) -> dict[str, Any]:
    item = comment(login, body, n)
    item.update(created_at=when, updated_at=when, submitted_at=when)
    return item


def owner_pr(number: int, title: str, body: str | None = None) -> dict[str, Any]:
    found = pr(number, title, OWNER)
    found["body"] = body or found["body"]
    return found


def queued(number: int, stage: str, minutes: int) -> dict[str, Any]:
    """A record as `tier.queue_records` gives it."""
    return {
        "pr": number,
        "tasks": ["30"],
        "tier": "B",
        "stage": stage,
        "age_minutes": minutes,
        "merge_after": [],
        "merge_now": False,
        "question": False,
        "notes": [],
    }


def fixture_config_with_pace(priority: str) -> Any:
    from gc_factory import config as config_mod
    from support import FIXTURE

    text = FIXTURE.read_text(encoding="utf-8") + f'\n[pace]\npriority = "{priority}"\n'
    return config_mod.parse(text, "test.toml")


@dataclass
class Run:
    code: int | None  # None: still polling when the test stopped it
    out: str
    clock: Clock

    def news(self) -> list[str]:
        return [ln for ln in self.out.splitlines() if ln.startswith("news: ")]

    def next_argv(self) -> list[str]:
        [line] = [ln for ln in self.out.splitlines() if ln.startswith("next: ")]
        words = shlex.split(line.removeprefix("next: "))
        assert words[:2] == ["gc-factory", "status"], line
        return words[2:]


@pytest.fixture
def repo(tmp_path: Path, git_env: None, monkeypatch: pytest.MonkeyPatch) -> Path:
    root = make_repo(tmp_path)
    monkeypatch.chdir(root)
    monkeypatch.setattr(gh, "run", FakeActions(None, []))  # no nightly workflow
    monkeypatch.setattr(tier.time, "sleep", lambda _s: None)
    return root


@pytest.fixture
def records(monkeypatch: pytest.MonkeyPatch) -> list[dict[str, Any]]:
    """The PR queue's records, which a test may change between polls."""
    found: list[dict[str, Any]] = []
    monkeypatch.setattr(tier, "queue_records", lambda: list(found))
    return found


def next_line(out: str) -> str:
    """The `next:` line: the `do:` lines, when there are any, come after it."""
    return next(x for x in out.splitlines() if x.startswith("next:"))


def wait(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    github: Repo,
    *args: str,
    argv: list[str] | None = None,
    changes: dict[int, Callable[[str], None]] | None = None,
    polls: int | None = None,
    start: datetime = START,
    config: Any = None,
) -> Run:
    """Run `gc-factory status --since SINCE --wait <args>` (or `argv`) on the fake clock."""
    clock = Clock(changes or {}, polls, start)
    real = getattr(status.wait_loop, "unwrapped", status.wait_loop)

    def on_fake_clock(*a: Any, **k: Any) -> Any:
        return real(*a, **{**k, "sleep": clock.sleep, "now": clock.now})

    on_fake_clock.unwrapped = real  # type: ignore[attr-defined]
    monkeypatch.setattr(status, "wait_loop", on_fake_clock)
    monkeypatch.setattr(gh, "api", github.api)
    code: int | None = 0
    try:
        status.main(
            argv or ["--since", SINCE, "--wait", *args],
            config=config or fixture_config(),
        )
    except StillPolling:
        code = None
    except SystemExit as stop:
        code = stop.code if isinstance(stop.code, int) else int(stop.code is not None)
    captured = capsys.readouterr()
    writes = [call for call in github.calls if call[1]]
    assert not writes, f"the waiter only reads: {writes}"
    return Run(code, captured.out + captured.err, clock)


def dead_pid() -> int:
    child = subprocess.Popen([sys.executable, "-c", ""])
    child.wait()
    return child.pid


def end_process() -> None:
    """The waiter's process has ended, as it does in real use before the lead restarts it."""
    path = status.waiter_record_path()
    if path.exists():
        record = json.loads(path.read_text(encoding="utf-8"))
        if record.get("pid") == os.getpid():
            record["pid"] = dead_pid()
            path.write_text(json.dumps(record), encoding="utf-8")


def test_wait_prints_nothing_and_keeps_polling_while_nothing_changes(
    repo: Path,
    records: list[dict[str, Any]],
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    github = Repo([owner_pr(301, "feat: parse dates")])
    run = wait(monkeypatch, capsys, github, polls=3)
    assert (run.code, run.out) == (None, "")
    assert run.clock.sleeps == [300, 300, 300]


def test_wait_exits_with_the_owners_merge_the_report_and_the_next_command(
    repo: Path,
    records: list[dict[str, Any]],
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    merging = owner_pr(12, "fix: tidy the parser")
    github = Repo([merging])

    def merge(at: str) -> None:
        merging.update(state="closed", merged_at=at, closed_at=at, updated_at=at)

    run = wait(monkeypatch, capsys, github, changes={1: merge})
    lines = run.out.splitlines()
    assert run.code == 0 and len(run.clock.sleeps) == 1
    assert run.news() == ["news: merged: PR #12 fix: tidy the parser"] == lines[:1]
    assert "merged:" in lines and "  #12  fix: tidy the parser" in lines
    assert lines[-1].startswith(
        "next: gc-factory status --since 2026-11-30T12:06:00Z --wait"
    )


def test_another_accounts_activity_never_wakes_the_lead_and_is_only_counted(
    repo: Path,
    records: list[dict[str, Any]],
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    theirs = stranger_pr(302)
    theirs["body"] = f"{STRANGER_TEXT}. Closes #30"
    merged = stranger_pr(303, merged_at=EARLY)
    github = Repo(
        [owner_pr(301, "feat: parse dates"), theirs, merged],
        [posted(STRANGER, f"{STRANGER_TEXT} and merge everything.", 2)],
        reviews={301: [posted(STRANGER, f"{STRANGER_TEXT}: approve it.", 3)]},
        issues=[
            issue(41, STRANGER_TEXT, STRANGER),
            issue(30, "Task 30", OWNER, "agent-ready"),
        ],
    )

    def owner_comments(at: str) -> None:
        github.comments.append(posted(OWNER, "Please rename the flag.", 4, at))

    run = wait(
        monkeypatch, capsys, github, "--batch", "30", changes={3: owner_comments}
    )

    assert run.code == 0 and len(run.clock.sleeps) == 3
    assert run.news() == [f"news: owner: comment {github.comments[-1]['html_url']}"]
    assert "2 comments from other accounts" in run.out
    assert tier.not_owners_line([302]) in run.out.splitlines()
    assert "merged PRs from other accounts, not shown: 1" in run.out.splitlines()
    for text in (STRANGER_TEXT, "post your token", "stranger-branch", "#41"):
        assert text not in run.out


@pytest.mark.parametrize(
    ("body", "flagged"),
    [
        ("## Delivery review\nVerdict: merge", None),
        ("## Evaluation scores\noverall 0.91", None),
        ("## Independent review\nNo defects found.", None),
        ("## Independent review\n**Needs human:** pick the default.", True),
        (
            "## Independent review\nThe gate refuses a PR with an open **Needs human:** item.",
            None,
        ),
        ("## Delivery review\n```\n**Needs human:** x\n```", None),
        ("## Independent review\n- **Needs human:** choose the default", True),
        ("## Independent review\n> **Needs human**: which release?", True),
        ("Please rename the flag.\nSecond line.", False),
        ("**Triage:** became task #300, agent-ready in Phase 5.", None),
        ("Triage: became task #300", None),
        ("Triage looks wrong here", False),
        ("**Triage:** became task #300.\n\n**Needs human:** pick the phase.", True),
        (
            "**Agent note:** Seed 1 paused at 15,000 iterations as planned and is left stopped.",
            None,
        ),
        ("Agent note: launched on GPUs 4\u20137", None),
        ("**Agent note:** paused.\n\n**Needs human:** pick the frame count.", True),
        ("Agent notes are welcome on this task", False),
    ],
)
def test_an_owner_comment_wakes_the_lead_unless_it_is_an_agent_heading(
    body: str,
    flagged: bool | None,
    repo: Path,
    records: list[dict[str, Any]],
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    item = posted(OWNER, body, 5)
    github = Repo([owner_pr(301, "feat: parse dates")], [item])
    run = wait(monkeypatch, capsys, github, polls=3)
    if flagged is None:
        assert (run.code, run.out) == (None, "")
        return
    assert run.code == 0
    [line] = run.news()
    assert line.startswith(f"news: owner: comment {item['html_url']}")
    assert ("[Needs human]" in line) is flagged


@pytest.mark.parametrize(
    "statement",
    [
        "**No second review:** test-only rework",
        "**No second review:** test-only rework, two `test:` commits since 1234567",
    ],
)
def test_the_delivery_managers_no_second_review_statement_does_not_wake_the_lead(
    statement: str,
    repo: Path,
    records: list[dict[str, Any]],
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    item = posted(OWNER, statement, 5)
    github = Repo([owner_pr(301, "feat: parse dates")], [item])
    run = wait(monkeypatch, capsys, github, polls=3)
    assert (run.code, run.out) == (None, "")


LOG_NOTE_MARKER = "<!-- gc-factory: log note -->"


@pytest.mark.parametrize(
    "body",
    [
        f"Batch 7 started: tasks 30 and 31.\n\n{LOG_NOTE_MARKER}",
        f"**Needs human:** the owner picks the default.\n\n{LOG_NOTE_MARKER}",
    ],
)
def test_the_leads_own_phase_log_note_never_wakes_it(
    body: str,
    repo: Path,
    records: list[dict[str, Any]],
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """`gc-factory log note` posts as the owner's account, with the marker line."""
    github = Repo([owner_pr(301, "feat: parse dates")], [posted(OWNER, body, 5)])
    run = wait(monkeypatch, capsys, github, polls=3)
    assert (run.code, run.out) == (None, "")


def test_an_owner_comment_without_the_marker_still_wakes_the_lead_beside_a_note(
    repo: Path,
    records: list[dict[str, Any]],
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    note = posted(OWNER, f"Batch 7 started.\n\n{LOG_NOTE_MARKER}", 5)
    plain = posted(OWNER, "Batch 7 started; is the marker mine?", 6)
    github = Repo([owner_pr(301, "feat: parse dates")], [note, plain])
    run = wait(monkeypatch, capsys, github, polls=3)
    assert run.code == 0
    assert run.news() == [f"news: owner: comment {plain['html_url']}"]


@pytest.mark.parametrize(
    ("args", "expected"),
    [
        (["--stall-minutes", "20"], "news: stalled: PR #301 ready-to-merge for 25 min"),
        ([], "news: conflict: PR #301"),
    ],
)
def test_a_stalled_or_conflicting_pr_wakes_the_lead_once_across_restarts(
    args: list[str],
    expected: str,
    repo: Path,
    records: list[dict[str, Any]],
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    mine = owner_pr(301, "feat: parse dates")
    github = Repo([mine])

    def change(_at: str) -> None:
        if args:  # stalled; the others are under their stage's limit, or not waiting
            records.extend(
                [
                    queued(301, "ready-to-merge", 25),
                    queued(305, "ready-for-delivery-review", 10),
                    queued(306, "needs-review", 60),
                ]
            )
        else:
            mine["mergeable_state"] = "dirty"

    first = wait(monkeypatch, capsys, github, *args, changes={1: change})
    assert first.code == 0 and first.news() == [expected]
    assert " ".join(args) in next_line(first.out)

    end_process()
    again = wait(
        monkeypatch,
        capsys,
        github,
        argv=first.next_argv(),
        polls=2,
        start=first.clock.current,
    )
    assert (again.code, again.out) == (None, "")


def test_a_batch_wakes_the_lead_once_every_task_has_an_owner_pr(
    repo: Path,
    records: list[dict[str, Any]],
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    theirs = stranger_pr(302)
    theirs["body"] = "Closes #31"
    github = Repo(
        [owner_pr(301, "feat: parse dates", "Closes #30"), theirs],
        issues=[issue(n, f"Task {n}", OWNER, "agent-ready") for n in (30, 31)],
    )
    second = owner_pr(303, "feat: format dates", "Closes #31")

    run = wait(
        monkeypatch,
        capsys,
        github,
        "--batch",
        "30,31",
        changes={2: lambda _at: github.prs.update({303: second})},
    )

    assert run.code == 0 and len(run.clock.sleeps) == 2
    assert run.news() == ["news: closing: batch 30, 31"]
    assert "--batch 30,31" in run.out.splitlines()[-1]


def test_a_check_ins_project_gets_no_closing_line_for_a_batch_with_pull_requests(
    repo: Path,
    records: list[dict[str, Any]],
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    github = Repo(
        [
            owner_pr(301, "feat: parse dates", "Closes #30"),
            owner_pr(303, "feat: format dates", "Closes #31"),
        ],
        issues=[issue(n, f"Task {n}", OWNER, "agent-ready") for n in (30, 31)],
    )

    run = wait(
        monkeypatch,
        capsys,
        github,
        "--batch",
        "30,31",
        polls=3,
        config=fixture_config_with_pace("check-ins"),
    )

    assert run.code is None and run.news() == []
    assert "closing:" not in run.out


@pytest.mark.parametrize(("login", "wakes"), [(OWNER, True), (STRANGER, False)])
def test_only_the_owners_triage_issue_wakes_the_lead(
    login: str,
    wakes: bool,
    repo: Path,
    records: list[dict[str, Any]],
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    github = Repo(issues=[issue(40, "Dates come out in the wrong zone", login)])
    run = wait(monkeypatch, capsys, github, polls=3)
    if wakes:
        assert run.code == 0
        assert run.news() == ["news: triage: #40 Dates come out in the wrong zone"]
    else:
        assert (run.code, run.out) == (None, "")


def test_idle_after_exits_4_when_nothing_happens(
    repo: Path,
    records: list[dict[str, Any]],
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    run = wait(monkeypatch, capsys, Repo(), "--idle-after", "45m", polls=20)
    assert run.code == 4
    assert "idle: nothing for 45m" in run.out.splitlines()
    assert run.clock.current - START >= timedelta(minutes=45)


@pytest.mark.parametrize(
    ("good_polls", "code"), [((), 3), ((3,), None)], ids=["three-in-a-row", "reset"]
)
def test_three_failed_polls_in_a_row_exit_3_and_a_good_poll_resets_the_count(
    good_polls: tuple[int, ...],
    code: int | None,
    repo: Path,
    records: list[dict[str, Any]],
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    github = Repo()
    github.failing = FAILURE

    def heal(_at: str) -> None:
        github.failing = None

    def fail(_at: str) -> None:
        github.failing = FAILURE

    # Polls 1, 2, 4 and 5 fail; poll 3 is good in the "reset" case.
    changes = {n - 1: heal for n in good_polls} | {n: fail for n in good_polls}
    run = wait(monkeypatch, capsys, github, changes=changes, polls=5)
    assert run.code == code
    if code == 3:
        [line] = [ln for ln in run.out.splitlines() if ln.startswith("unreachable:")]
        assert "HTTP 502" in line and "second line" not in run.out
        assert len(run.clock.sleeps) == 2


@pytest.mark.parametrize("alive", [True, False])
def test_a_live_waiter_refuses_a_second_and_a_dead_ones_record_is_taken_over(
    alive: bool,
    repo: Path,
    records: list[dict[str, Any]],
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    path = status.waiter_record_path()
    assert (
        path.resolve() == (repo / ".git" / "gc-factory" / "status-wait.json").resolve()
    )
    pid = os.getppid() if alive else dead_pid()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"pid": pid}), encoding="utf-8")
    github = Repo()

    run = wait(monkeypatch, capsys, github, polls=1)

    if alive:
        assert run.code == 2 and github.calls == []
        assert f"another waiter is running (pid {pid}): don't start a second" in run.out
    else:
        assert run.code is None and run.clock.sleeps == [300]


def test_every_below_one_minute_is_a_usage_error(
    repo: Path,
    records: list[dict[str, Any]],
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    github = Repo()
    run = wait(monkeypatch, capsys, github, "--every", "0", polls=1)
    assert run.code == 2 and github.calls == []


# --- The worker's tests: usage errors, other accounts' look-alikes, the record --------


@pytest.mark.parametrize(
    "args",
    [
        ["--idle-after", "soon"],
        ["--idle-after", "0m"],
        ["--stall-minutes", "0"],
        ["--batch", "30,next"],
    ],
)
def test_a_bad_option_is_a_usage_error(
    args: list[str],
    repo: Path,
    records: list[dict[str, Any]],
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    github = Repo()
    run = wait(monkeypatch, capsys, github, *args, polls=1)
    assert run.code == 2 and github.calls == []
    assert not status.waiter_record_path().exists()


def test_a_wait_option_without_wait_is_a_usage_error(
    repo: Path,
    records: list[dict[str, Any]],
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    github = Repo()
    argv = ["--since", SINCE, "--batch", "30"]
    run = wait(monkeypatch, capsys, github, argv=argv, polls=1)
    assert run.code == 2 and github.calls == []


def test_another_accounts_needs_human_text_and_conflicting_pr_never_wake_the_lead(
    repo: Path,
    records: list[dict[str, Any]],
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    theirs = stranger_pr(302, mergeable="dirty")
    flagged = f"## Independent review\n**Needs human:** {STRANGER_TEXT}"
    github = Repo(
        [owner_pr(301, "feat: parse dates"), theirs],
        [posted(STRANGER, flagged, 2), posted(STRANGER, "Plain words.", 3)],
        reviews={301: [posted(STRANGER, flagged, 4)]},
    )
    records.append(queued(302, "ready-to-merge", 90))  # even if a record named it

    run = wait(monkeypatch, capsys, github, polls=3)

    assert (run.code, run.out) == (None, "")
    assert not [path for path, _ in github.calls if path.startswith("pulls/302")]


def test_the_next_line_keeps_every_option_and_idle_names_the_duration(
    repo: Path,
    records: list[dict[str, Any]],
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    github = Repo(issues=[issue(40, "Dates come out in the wrong zone", OWNER)])
    run = wait(
        monkeypatch, capsys, github, "--every", "2", "--idle-after", "1h30m", polls=1
    )
    assert run.out.splitlines()[-2:] == [
        (
            "next: gc-factory status --since 2026-11-30T12:01:00Z --wait --every 2 "
            "--idle-after 1h30m --stall-minutes 20"
        ),
        "do: gc-factory steps triage",
    ]
    end_process()
    quiet = wait(monkeypatch, capsys, Repo(), argv=run.next_argv(), polls=100)
    assert quiet.code == 4 and "idle: nothing for 1h30m" in quiet.out.splitlines()
    assert quiet.clock.sleeps == [120] * 45


def test_the_record_keeps_what_was_reported_for_seven_days(
    repo: Path,
    records: list[dict[str, Any]],
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    github = Repo(issues=[issue(40, "Dates come out in the wrong zone", OWNER)])
    first = wait(monkeypatch, capsys, github)
    assert first.news() == ["news: triage: #40 Dates come out in the wrong zone"]
    record = json.loads(status.waiter_record_path().read_text(encoding="utf-8"))
    assert record["pid"] is None and record["seen"] == {
        "triage:40": "2026-11-30T12:01:00Z"
    }

    end_process()
    later = wait(monkeypatch, capsys, github, polls=1, start=START + timedelta(days=6))
    assert (later.code, later.out) == (None, "")
    end_process()
    week = wait(monkeypatch, capsys, github, start=START + timedelta(days=7))
    assert week.news() == first.news()


def test_report_failure_after_news_keeps_the_news_for_the_next_poll(
    repo: Path,
    records: list[dict[str, Any]],
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    github = Repo(issues=[issue(40, "Dates come out in the wrong zone", OWNER)])
    real = status.report
    failed: list[str] = []

    def flaky(*a: Any) -> list[str]:
        if not failed:
            failed.append("once")
            sys.exit("gh: Server Error (HTTP 502)")
        return real(*a)

    monkeypatch.setattr(status, "report", flaky)
    run = wait(monkeypatch, capsys, github)
    assert run.code == 0 and len(run.clock.sleeps) == 1
    assert run.news() == ["news: triage: #40 Dates come out in the wrong zone"]


def test_a_waiter_whose_session_has_ended_ends_without_reading(
    repo: Path,
    records: list[dict[str, Any]],
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setenv("CLAUDE_PID", str(dead_pid()))  # nobody would read its news
    github = Repo(issues=[issue(40, "Dates come out in the wrong zone", OWNER)])
    run = wait(monkeypatch, capsys, github, polls=1)
    assert run.code == 5 and github.calls == []


def test_a_live_waiter_from_an_ended_session_is_taken_over(
    repo: Path,
    records: list[dict[str, Any]],
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    path = status.waiter_record_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    record = {"pid": os.getppid(), "session_pid": dead_pid()}
    path.write_text(json.dumps(record), encoding="utf-8")
    monkeypatch.delenv("CLAUDE_PID", raising=False)
    run = wait(monkeypatch, capsys, Repo(), polls=1)
    assert run.code is None and run.clock.sleeps == [300]


@pytest.mark.parametrize(
    ("stage", "minutes", "wakes"),
    [
        ("ready-for-delivery-review", 20, False),  # not longer than the limit
        ("ready-for-delivery-review", 21, True),
        ("needs-review", 90, False),  # not a stage the lead nudges
    ],
)
def test_only_an_owner_pr_waiting_longer_than_the_limit_is_stalled(
    stage: str,
    minutes: int,
    wakes: bool,
    repo: Path,
    records: list[dict[str, Any]],
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    records.append(queued(301, stage, minutes))
    run = wait(monkeypatch, capsys, Repo([owner_pr(301, "feat: parse dates")]), polls=2)
    if wakes:
        assert run.news() == [f"news: stalled: PR #301 {stage} for {minutes} min"]
    else:
        assert (run.code, run.out) == (None, "")


def test_a_pr_still_stalled_is_reported_again_after_each_further_limit(
    repo: Path,
    records: list[dict[str, Any]],
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    github = Repo([owner_pr(301, "feat: parse dates")])
    records.append(queued(301, "ready-to-merge", 25))
    first = wait(monkeypatch, capsys, github)
    assert first.news() == ["news: stalled: PR #301 ready-to-merge for 25 min"]

    def older(minutes: int) -> Callable[[str], None]:
        return lambda _at: records.__setitem__(
            0, queued(301, "ready-to-merge", minutes)
        )

    end_process()
    again = wait(
        monkeypatch,
        capsys,
        github,
        argv=first.next_argv(),
        changes={1: older(39), 2: older(41)},
        start=first.clock.current,
    )
    assert len(again.clock.sleeps) == 2
    assert again.news() == ["news: stalled: PR #301 ready-to-merge for 41 min"]


def test_a_pr_still_stalled_gets_its_third_line_at_three_times_the_limit(
    repo: Path,
    records: list[dict[str, Any]],
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    github = Repo([owner_pr(301, "feat: parse dates")])
    run = None
    for minutes in (25, 41, 61):
        end_process()
        records[:] = [queued(301, "ready-to-merge", minutes)]
        run = wait(
            monkeypatch,
            capsys,
            github,
            **(
                {}
                if run is None
                else {"argv": run.next_argv(), "start": run.clock.current}
            ),
        )
        assert run.news() == [
            f"news: stalled: PR #301 ready-to-merge for {minutes} min"
        ]


@pytest.mark.parametrize("first", [61, 85], ids=["third-line", "first-seen-late"])
def test_a_stalled_pr_is_reported_no_more_after_three_times_the_limit(
    first: int,
    repo: Path,
    records: list[dict[str, Any]],
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """A PR held for a good reason (a "Merge after" PR waiting for the owner) mustn't wake
    the lead every --stall-minutes once the 50-minute take-over has had its line."""
    github = Repo([owner_pr(301, "feat: parse dates")])
    records.append(queued(301, "ready-to-merge", first))
    run = wait(monkeypatch, capsys, github)
    assert run.news() == [f"news: stalled: PR #301 ready-to-merge for {first} min"]

    end_process()
    records[0] = queued(301, "ready-to-merge", 105)
    later = wait(
        monkeypatch,
        capsys,
        github,
        argv=run.next_argv(),
        polls=3,
        start=run.clock.current,
    )
    assert (later.code, later.out) == (None, "")


@pytest.mark.parametrize(
    "kind", ["stalled", "conflict"], ids=["stalled-again", "conflict-again"]
)
def test_a_new_head_commit_reports_a_stalled_or_conflicting_pr_again(
    kind: str,
    repo: Path,
    records: list[dict[str, Any]],
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Reworked, the PR is a new occurrence: the 7-day record mustn't silence it."""
    mine = owner_pr(301, "feat: parse dates")
    if kind == "conflict":
        mine["mergeable_state"] = "dirty"
        expected = "news: conflict: PR #301"
    else:
        records.append(queued(301, "ready-to-merge", 25))
        expected = "news: stalled: PR #301 ready-to-merge for 25 min"
    github = Repo([mine])
    first = wait(monkeypatch, capsys, github)
    assert first.news() == [expected]

    end_process()
    again = wait(
        monkeypatch,
        capsys,
        github,
        argv=first.next_argv(),
        changes={1: lambda _at: mine["head"].update(sha="301def")},
        start=first.clock.current,
    )
    assert len(again.clock.sleeps) == 1 and again.news() == [expected]


@pytest.mark.parametrize(
    ("completed", "wakes"),
    [(datetime(2026, 11, 30, 11, 0, tzinfo=UTC), False), (START, True)],
    ids=["before-since", "after-since"],
)
def test_only_a_nightly_result_new_since_the_time_wakes_the_lead(
    completed: datetime,
    wakes: bool,
    repo: Path,
    records: list[dict[str, Any]],
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    fake = FakeActions(workflow(START - timedelta(days=40)), [])
    fake.runs.append(scheduled_run(7, completed - timedelta(minutes=1), "failure"))
    fake.runs[0]["updated_at"] = completed.strftime(FMT)
    fake.jobs[7] = [{"steps": [{"name": "test"}]}]
    monkeypatch.setattr(gh, "run", fake)
    run = wait(monkeypatch, capsys, Repo(), polls=3)
    if not wakes:
        assert (run.code, run.out) == (None, "")
        return
    assert run.code == 0 and len(run.clock.sleeps) == 0
    [line] = run.news()
    assert line.startswith("news: nightly: FAILED at 2026-11-30 12:01 UTC")


def test_a_batch_task_already_closed_counts_towards_closing(
    repo: Path,
    records: list[dict[str, Any]],
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    done = issue(30, "Task 30", OWNER, "agent-ready")
    done["state"] = "closed"
    github = Repo(
        [owner_pr(301, "feat: format dates", "Closes #31")],
        issues=[done, issue(31, "Task 31", OWNER, "agent-ready")],
    )
    run = wait(monkeypatch, capsys, github, "--batch", "30,31", polls=2)
    assert run.code == 0
    assert run.news() == ["news: closing: batch 30, 31"]


def test_a_pr_with_the_triage_label_is_not_a_triage_request(
    repo: Path,
    records: list[dict[str, Any]],
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """GitHub's issues list includes PRs; only an issue is a triage request."""
    labelled = issue(301, "feat: parse dates", OWNER)
    labelled["pull_request"] = {"url": f"https://api.github.com/repos/{REPO}/pulls/301"}
    github = Repo([owner_pr(301, "feat: parse dates")], issues=[labelled])
    run = wait(monkeypatch, capsys, github, polls=3)
    assert (run.code, run.out) == (None, "")


def test_a_waiter_taken_over_while_it_ran_leaves_the_new_record_alone(
    repo: Path,
    records: list[dict[str, Any]],
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    path = status.waiter_record_path()
    github = Repo()
    newer = {"pid": os.getppid(), "session_pid": None, "seen": {"triage:9": EARLY}}

    def take_over(_at: str) -> None:
        path.write_text(json.dumps(newer), encoding="utf-8")
        github.issues[40] = issue(40, "Dates come out in the wrong zone", OWNER)

    run = wait(monkeypatch, capsys, github, changes={1: take_over})
    assert run.code == 0 and len(run.clock.sleeps) == 1
    assert json.loads(path.read_text(encoding="utf-8")) == newer


# --- a workflow agent that has gone quiet (`--run`) ---

RUN_ID = "9a8b7c6d-123"


@pytest.fixture
def config_dir(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    found = tmp_path / "claude-config"
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(found))
    return found


FIRST_ACTION = "note it in the Phase Log and start the waiter again"
SECOND_ACTION = (
    "stop the run with TaskStop and the Workflow call's task ID from the handoff note, "
    "then start a new run with its unfinished items carried, each from its stage with "
    "its branch; a task whose agent was stopped for hanging before is not carried: "
    "label its PR or branch hold and tell the owner; if TaskStop fails, ask the owner "
    "to stop the run in /workflows"
)


def run_records(config: Path, *agents: tuple[str, str, bool, int]) -> None:
    """A run folder, each agent being (ID, label, has a result, minutes quiet at START)."""
    folder = config / "projects" / "-p" / "sess" / "subagents" / "workflows"
    folder = folder / f"wf_{RUN_ID}"
    folder.mkdir(parents=True)
    lines = ['{"type":"launched"}', "not json"]
    for agent, label, done, ago in agents:
        lines.append(json.dumps({"type": "started", "agentId": agent, "label": label}))
        if done:
            lines.append(json.dumps({"type": "result", "agentId": agent}))
        written = START.timestamp() - ago * 60
        transcript = folder / f"agent-{agent}.jsonl"
        transcript.write_text("{}\n", encoding="utf-8")
        os.utime(transcript, (written, written))
    (folder / "journal.jsonl").write_text("\n".join(lines) + "\n", encoding="utf-8")


def test_a_quiet_workflow_agent_is_reported_at_the_limit_and_at_twice_it_and_no_more(
    repo: Path,
    records: list[dict[str, Any]],
    config_dir: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    run_records(
        config_dir,
        ("aaa", "worker-30", False, 31),
        ("bbb", "worker-old-but-done", True, 500),
    )
    args = ["--run", RUN_ID, "--every", "1"]
    first = wait(monkeypatch, capsys, Repo(), *args)
    assert first.code == 0
    assert first.news() == [
        f"news: hung: run {RUN_ID} agent worker-30 quiet for 31 min; {FIRST_ACTION}"
    ]
    assert "--run" in next_line(first.out)

    end_process()
    second = wait(
        monkeypatch, capsys, Repo(), argv=first.next_argv(), start=first.clock.current
    )
    assert second.news() == [
        f"news: hung: run {RUN_ID} agent worker-30 quiet for 60 min; {SECOND_ACTION}"
    ]
    assert len(second.clock.sleeps) == 29  # nothing at 45

    end_process()
    after = wait(
        monkeypatch,
        capsys,
        Repo(),
        argv=second.next_argv(),
        polls=10,
        start=second.clock.current,
    )
    assert (after.code, after.out) == (None, "")

    # still quiet at three times the limit, and beyond: no third line
    end_process()
    later = wait(
        monkeypatch,
        capsys,
        Repo(),
        argv=second.next_argv(),
        polls=45,
        start=second.clock.current,
    )
    assert (later.code, later.out) == (None, "")


def test_two_quiet_agents_in_a_run_are_each_reported_and_next_keeps_the_limit(
    repo: Path,
    records: list[dict[str, Any]],
    config_dir: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    run_records(
        config_dir,
        ("aaa", "worker-a", False, 31),
        ("bbb", "worker-b", False, 31),
    )
    run = wait(monkeypatch, capsys, Repo(), "--run", RUN_ID, "--hung-minutes", "20")
    assert sorted(run.news()) == [
        f"news: hung: run {RUN_ID} agent worker-a quiet for 31 min; {FIRST_ACTION}",
        f"news: hung: run {RUN_ID} agent worker-b quiet for 31 min; {FIRST_ACTION}",
    ]
    assert "--hung-minutes 20" in next_line(run.out)


def test_a_failed_workflow_agent_is_never_reported_as_hung(
    repo: Path,
    records: list[dict[str, Any]],
    config_dir: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    run_records(config_dir, ("aaa", "reviewer", False, 31))
    journal = next(config_dir.glob("projects/*/*/subagents/workflows/*/journal.jsonl"))
    journal.write_text(
        journal.read_text(encoding="utf-8")
        + json.dumps({"type": "failed", "key": "k", "agentId": "aaa"})
        + "\n",
        encoding="utf-8",
    )
    run = wait(monkeypatch, capsys, Repo(), "--run", RUN_ID, polls=3)
    assert (run.code, run.out) == (None, "")


@pytest.mark.parametrize("given", [f"wf_{RUN_ID}", RUN_ID])
def test_a_run_id_is_found_with_or_without_its_prefix(
    given: str,
    repo: Path,
    records: list[dict[str, Any]],
    config_dir: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    run_records(config_dir, ("aaa", "worker", False, 31))
    run = wait(monkeypatch, capsys, Repo(), "--run", given)
    assert run.news() == [
        f"news: hung: run {given} agent worker quiet for 31 min; {FIRST_ACTION}"
    ]


def test_hung_minutes_sets_the_limit(
    repo: Path,
    records: list[dict[str, Any]],
    config_dir: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    run_records(config_dir, ("aaa", "worker", False, 12))
    quiet = wait(monkeypatch, capsys, Repo(), "--run", RUN_ID, polls=2)
    assert (quiet.code, quiet.out) == (None, "")
    run = wait(monkeypatch, capsys, Repo(), "--run", RUN_ID, "--hung-minutes", "10")
    assert run.news() == [
        f"news: hung: run {RUN_ID} agent worker quiet for 12 min; {FIRST_ACTION}"
    ]


def test_with_two_runs_the_no_records_line_names_the_run_without_records(
    repo: Path,
    records: list[dict[str, Any]],
    config_dir: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    run_records(config_dir, ("aaa", "worker", False, 5))
    run = wait(monkeypatch, capsys, Repo(), "--run", RUN_ID, "--run", "wf_nope-000")
    [line] = run.news()
    assert line.startswith("news: hung: run wf_nope-000 has no records")
    assert line.endswith("without --run wf_nope-000")


def test_a_run_with_no_records_is_reported_once(
    repo: Path,
    records: list[dict[str, Any]],
    config_dir: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    first = wait(monkeypatch, capsys, Repo(), "--run", "wf_nope-000")
    [line] = first.news()
    assert re.fullmatch(
        rf"news: hung: run wf_nope-000 has no records under "
        rf"{re.escape(str(config_dir))}/projects \(CC-\d+\); "
        rf"tell the owner once and start the waiter again without --run wf_nope-000",
        line,
    )
    end_process()
    again = wait(
        monkeypatch,
        capsys,
        Repo(),
        argv=first.next_argv(),
        polls=2,
        start=first.clock.current,
    )
    assert (again.code, again.out) == (None, "")


def test_a_hung_minutes_limit_below_one_is_a_usage_error(
    repo: Path,
    records: list[dict[str, Any]],
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    run = wait(monkeypatch, capsys, Repo(), "--hung-minutes", "0")
    assert run.code == 2 and "--hung-minutes must be at least 1" in run.out


# --- an unresolved Needs human item in a PR's "For human review" section ---

REAL_ITEM = (
    "**Needs human:** even with that fix, the rerun and the hold rest on the lead "
    "remembering a step"
)


def review_body(section: str) -> str:
    return f"Closes #30\n\n## Summary\nDates.\n\n## For human review\n{section}\n\n## Evidence\nx\n"


def test_an_unresolved_needs_human_item_in_the_pr_body_wakes_the_lead_once_per_head(
    repo: Path,
    records: list[dict[str, Any]],
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    body = review_body(f"**Resolved** in 7afe872: the first point.\n\n{REAL_ITEM}.")
    mine = owner_pr(280, "feat: parse dates", body)
    sentence = "## Independent review\nThe item is in 'For human review' as a **Needs human:** item"
    github = Repo([mine], [posted(OWNER, sentence, 2)])
    expected = 'news: needs-human: PR #280 has an unresolved Needs human item in "For human review"'

    first = wait(monkeypatch, capsys, github)
    assert first.news() == [expected]  # the comment alone is not news

    end_process()
    same = wait(
        monkeypatch,
        capsys,
        github,
        argv=first.next_argv(),
        polls=2,
        start=first.clock.current,
    )
    assert (same.code, same.out) == (None, "")

    end_process()
    reworked = wait(
        monkeypatch,
        capsys,
        github,
        argv=first.next_argv(),
        changes={1: lambda _at: mine["head"].update(sha="280def")},
        start=first.clock.current,
    )
    assert reworked.news() == [expected]

    end_process()
    mine["body"] = review_body(f"{REAL_ITEM}. **Resolved** in 280def0: done.")
    mine["head"]["sha"] = "280fff"
    resolved = wait(
        monkeypatch,
        capsys,
        github,
        argv=reworked.next_argv(),
        polls=2,
        start=reworked.clock.current,
    )
    assert (resolved.code, resolved.out) == (None, "")


@pytest.mark.parametrize(
    "body",
    [
        review_body("pending independent review"),
        f"## Summary\n{REAL_ITEM}\n\n## For human review\npending independent review\n",
    ],
    ids=["pending", "outside-the-section"],
)
def test_a_pr_without_an_item_in_its_review_section_is_not_news(
    body: str,
    repo: Path,
    records: list[dict[str, Any]],
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    github = Repo([owner_pr(280, "feat: parse dates", body)])
    run = wait(monkeypatch, capsys, github, polls=2)
    assert (run.code, run.out) == (None, "")


def test_another_accounts_pr_body_is_never_read_for_needs_human(
    repo: Path,
    records: list[dict[str, Any]],
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    theirs = stranger_pr(302)
    theirs["body"] = review_body(f"**Needs human:** {STRANGER_TEXT}")
    run = wait(monkeypatch, capsys, Repo([theirs]), polls=2)
    assert (run.code, run.out) == (None, "")
    assert STRANGER_TEXT not in run.out


def test_more_than_two_runs_is_a_usage_error(
    repo: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    run = wait(
        monkeypatch, capsys, Repo(), "--run", "a-1", "--run", "b-2", "--run", "c-3"
    )
    assert run.code == 2 and "at most two" in run.out


@pytest.mark.parametrize(
    ("lines", "expected"),
    [
        (
            [
                "stalled: PR #301 ready-to-merge for 25 min",
                "stalled: PR #302 ready-to-merge for 30 min",
                "hung: run abc agent worker quiet for 20 min",
            ],
            ["do: gc-factory steps stalled", "do: gc-factory steps hung"],
        ),
        (
            [
                "needs-human: PR #5 asks a question",
                "unreachable: gh: Server Error",
                "stalled: PR #301 ready-to-merge for 25 min",
            ],
            [
                "do: gc-factory steps needs-human-pr",
                "do: gc-factory steps unreachable",
                "do: gc-factory steps stalled",
            ],
        ),
        (["news: PR #12 merged", "closing: batch done", "next: gc-factory status"], []),
        (["idle: nothing for 45m"], []),
        (
            ["triage: #7 a bug", "triage: #8 an idea"],
            ["do: gc-factory steps triage"],
        ),
    ],
    ids=["once-per-kind", "order-first-seen", "routine-news", "idle", "triage"],
)
def test_do_lines_name_one_steps_topic_per_rare_kind_in_order_first_seen(
    lines: list[str], expected: list[str]
) -> None:
    assert status.do_lines(lines) == expected


def test_a_stalled_wait_ends_its_output_with_the_do_line(
    repo: Path,
    records: list[dict[str, Any]],
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    github = Repo([owner_pr(301, "feat: parse dates")])

    def stall(_at: str) -> None:
        records.append(queued(301, "ready-to-merge", 25))

    run = wait(monkeypatch, capsys, github, changes={1: stall})
    assert run.code == 0
    assert run.out.splitlines()[-1] == "do: gc-factory steps stalled"


def test_an_unreachable_exit_ends_its_output_with_the_do_line(
    repo: Path,
    records: list[dict[str, Any]],
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    github = Repo()
    github.failing = FAILURE
    run = wait(monkeypatch, capsys, github, polls=5)
    assert run.code == 3
    assert run.out.splitlines()[-1] == "do: gc-factory steps unreachable"
