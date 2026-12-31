"""Tests for `gc-factory workflow path|release|step` (gc_factory.workflow): real repositories
and worktrees in tmp_path with a bare origin; only GitHub and the usage reading are faked."""

from __future__ import annotations

import fcntl
import json
import os
import shutil
import signal
import subprocess
import sys
import threading
import time
from collections.abc import Callable, Iterator
from datetime import UTC, datetime, timedelta
from functools import partial
from pathlib import Path
from typing import Any

import pytest
from gc_factory import config, deliver, lead, provenance, tier, usage, workflow
from support import (
    checkout_refusal,
    copy_of,
    git,
    make_repo,
    push_task_branch,
    rebase_and_force_push,
)

LEFTOVER = "refs/gc-factory/leftover"


@pytest.fixture
def root(tmp_path: Path, git_env: None, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A main checkout (with origin) that the tests run from."""
    checkout = make_repo(tmp_path)
    (checkout / "scripts").mkdir()
    (checkout / "scripts" / "a.py").write_text("a = 1\n", encoding="utf-8")
    git("add", "scripts/a.py", cwd=checkout)
    git("commit", "--quiet", "-m", "add a", cwd=checkout)
    git("push", "--quiet", "origin", "HEAD:main", cwd=checkout)
    git("fetch", "--quiet", "origin", cwd=checkout)
    monkeypatch.chdir(checkout)
    return checkout


def add_worktree(
    root: Path, name: str, branch: str | None = None, pushed: bool = True
) -> Path:
    """`.claude/worktrees/<name>` on `branch` (default `worktree-<name>`) at origin/main.
    A task branch (not the placeholder) is pushed, so that it is clean."""
    branch = branch or f"worktree-{name}"
    path = root / ".claude" / "worktrees" / name
    git("worktree", "add", "--quiet", "-b", branch, str(path), "origin/main", cwd=root)
    if pushed and not branch.startswith("worktree-"):
        git("push", "--quiet", "origin", branch, cwd=path)
        git("fetch", "--quiet", "origin", cwd=root)
    return path


def run(argv: list[str], capsys: pytest.CaptureFixture[str]) -> tuple[int, str]:
    """`workflow.main(argv)`: the exit code and what it printed."""
    capsys.readouterr()
    code = 0
    try:
        workflow.main(argv)
    except SystemExit as exc:
        code = exc.code if isinstance(exc.code, int) else 0
    return code, capsys.readouterr().out


def release(
    path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> tuple[int, dict[str, Any]]:
    monkeypatch.chdir(path)
    code, printed = run(["release"], capsys)
    return code, json.loads(printed) if printed.strip() else {}


def step(argv: list[str], capsys: pytest.CaptureFixture[str]) -> dict[str, Any]:
    code, printed = run(["step", *argv], capsys)
    assert code == 0
    return json.loads(printed)


def settle(path: Path, capsys: pytest.CaptureFixture[str]) -> dict[str, Any]:
    return step(["--settle", str(path)], capsys)["settled"][0]


def detached(path: Path) -> bool:
    probe = subprocess.run(
        ["git", "symbolic-ref", "-q", "HEAD"],
        cwd=path,
        capture_output=True,
        check=False,
    )
    return probe.returncode != 0


def status(path: Path) -> str:
    return git("status", "--porcelain", cwd=path)


def make_dirty(path: Path) -> None:
    (path / "scratch.txt").write_text("scratch\n", encoding="utf-8")
    (path / "scripts" / "a.py").write_text("a = 2\n", encoding="utf-8")


def leftover_files(root: Path, ref: str) -> dict[str, str]:
    names = git("ls-tree", "-r", "--name-only", ref, cwd=root).splitlines()
    return {n: git("show", f"{ref}:{n}", cwd=root) for n in names}


# release


def test_release_of_a_clean_pushed_tree_frees_the_branch(
    root: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    path = add_worktree(root, "wf_abc-1", "task-7-x")

    code, result = release(path, monkeypatch, capsys)

    assert code == 0
    assert result["clean"] is True
    assert result["leftover"] is None
    assert result["branch"] == "task-7-x"
    assert detached(path)
    git("checkout", "-B", "task-7-x", "origin/task-7-x", cwd=root)


def test_release_saves_dirty_files_as_a_leftover_and_changes_none(
    root: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    path = add_worktree(root, "wf_abc-1", "task-7-x")
    make_dirty(path)
    before = status(path)

    code, result = release(path, monkeypatch, capsys)

    assert code == 0
    assert result["clean"] is False
    assert sorted(result["files"]) == ["scratch.txt", "scripts/a.py"]
    ref = f"{LEFTOVER}/wf_abc-1"
    assert git("rev-parse", ref, cwd=root) == result["leftover"]
    assert leftover_files(root, ref)["scratch.txt"] == "scratch"  # git() strips
    assert leftover_files(root, ref)["scripts/a.py"] == "a = 2"
    assert (path / "scratch.txt").read_text(encoding="utf-8") == "scratch\n"
    assert status(path) == before
    assert detached(path)
    git("checkout", "-B", "task-7-x", "origin/task-7-x", cwd=root)


def test_release_names_an_unpushed_commit_and_keeps_it_in_the_leftover(
    root: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    path = add_worktree(root, "wf_abc-1", "task-7-x")
    (path / "new.txt").write_text("new\n", encoding="utf-8")
    git("add", "new.txt", cwd=path)
    git("commit", "--quiet", "-m", "unpushed work", cwd=path)
    sha = git("rev-parse", "HEAD", cwd=path)

    code, result = release(path, monkeypatch, capsys)

    assert code == 0
    assert result["clean"] is False
    assert [sha.startswith(s) for s in result["unpushed"]] == [True]
    assert sha in git("rev-list", result["leftover"], cwd=root).splitlines()


def test_release_refuses_the_main_checkout_and_a_locked_worktree(
    root: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    locked = add_worktree(root, "wf_abc-1", "task-7-x")
    make_dirty(locked)
    git("worktree", "lock", "--reason", "agent running", str(locked), cwd=root)

    code_locked, _ = release(locked, monkeypatch, capsys)
    code_main, _ = release(root, monkeypatch, capsys)

    assert (code_locked, code_main) == (2, 2)
    assert not detached(locked)
    assert git("symbolic-ref", "--short", "HEAD", cwd=root) == "main"
    assert git("for-each-ref", LEFTOVER, cwd=root) == ""


# step --settle and --free


def test_settle_removes_a_clean_worktree_and_its_merged_placeholder_branch(
    root: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = add_worktree(root, "wf_abc-1")

    entry = settle(path, capsys)

    assert entry["state"] == "removed"
    assert not path.exists()
    assert "worktree-wf_abc-1" not in git("branch", cwd=root)


def test_settle_keeps_and_detaches_a_dirty_worktree_without_force(
    root: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = add_worktree(root, "wf_abc-1", "task-7-x")
    make_dirty(path)

    entry = settle(path, capsys)

    assert entry["state"] == "left"
    assert sorted(entry["files"]) == ["scratch.txt", "scripts/a.py"]
    assert git("rev-parse", f"{LEFTOVER}/wf_abc-1", cwd=root) == entry["leftover"]
    assert path.exists()
    assert detached(path)
    assert (path / "scratch.txt").exists()


def test_settle_reports_a_locked_worktree_and_leaves_it_alone(
    root: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = add_worktree(root, "wf_abc-1", "task-7-x")
    git("worktree", "lock", "--reason", "agent running", str(path), cwd=root)

    entry = settle(path, capsys)

    assert entry["state"] == "locked"
    assert path.exists()
    assert not detached(path)


def test_settle_refuses_paths_outside_the_agent_worktrees(
    root: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    outside = tmp_path / "elsewhere"
    git(
        "worktree",
        "add",
        "--quiet",
        "-b",
        "other",
        str(outside),
        "origin/main",
        cwd=root,
    )

    result = step(
        ["--settle", str(root), "--settle", str(outside), "--settle", "/no/such"],
        capsys,
    )

    assert [e["state"] for e in result["settled"]] == ["refused"] * 3
    assert outside.exists()
    assert not detached(outside)
    assert git("symbolic-ref", "--short", "HEAD", cwd=root) == "main"


def test_settle_of_an_unregistered_worktree_path_is_missing(
    root: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    entry = settle(root / ".claude" / "worktrees" / "wf_gone-1", capsys)

    assert entry["state"] == "missing"


def test_free_settles_the_worktree_holding_a_branch(
    root: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = add_worktree(root, "wf_dead-1", "task-9-y")
    make_dirty(path)

    result = step(["--free", "task-9-y"], capsys)

    assert [e["state"] for e in result["settled"]] == ["left"]
    assert detached(path)
    git("checkout", "-B", "task-9-y", "origin/task-9-y", cwd=root)


def failing_git(
    monkeypatch: pytest.MonkeyPatch, failing: str, stderr: str = "boom"
) -> None:
    """Make `workflow.git` fail the way a real failure does, for one subcommand."""
    real = workflow.git

    def fake(*args: str, **kwargs: Any) -> Any:
        if " ".join(args).startswith(failing):
            if kwargs.get("check", True):
                raise SystemExit(f"failed: git {args[0]}\n{stderr}")
            return subprocess.CompletedProcess(args, 1, "", stderr)
        return real(*args, **kwargs)

    monkeypatch.setattr(workflow, "git", fake)


def test_settle_reports_left_with_a_note_when_detaching_fails(
    root: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    path = add_worktree(root, "wf_abc-1", "task-7-x")
    make_dirty(path)
    failing_git(monkeypatch, "switch", "mid-rebase")

    entry = settle(path, capsys)

    assert entry["state"] == "left"
    assert "mid-rebase" in entry["note"]
    assert path.exists()


def test_free_reports_a_worktree_it_cannot_detach(
    root: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    make_dirty(add_worktree(root, "wf_dead-1", "task-9-y"))
    failing_git(monkeypatch, "switch")

    result = step(["--free", "task-9-y"], capsys)

    assert [e["state"] for e in result["settled"]] == ["left"]
    assert "note" in result["settled"][0]


def test_settle_keeps_a_clean_worktree_with_a_note_when_removal_fails(
    root: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    path = add_worktree(root, "wf_abc-1", "task-7-x")
    failing_git(monkeypatch, "worktree remove", "cannot remove")

    entry = settle(path, capsys)

    assert entry["state"] == "left"
    assert entry["note"] == "cannot remove"


# step --deliver


@pytest.fixture
def delivery(monkeypatch: pytest.MonkeyPatch) -> Callable[..., list[Any]]:
    """Fake the PR's queue stage and `deliver.deliver`; return the calls it gets."""

    def install(stage: str, lines: list[str] = (), code: int = 0) -> list[Any]:  # type: ignore[assignment]
        calls: list[Any] = []
        monkeypatch.setattr(tier, "fetch_pr", lambda n: {"number": n})
        monkeypatch.setattr(
            tier, "records_for", lambda prs: [{"pr": prs[0]["number"], "stage": stage}]
        )

        def fake_deliver(
            number: int, *, out: Callable[[str], None] = print, **options: Any
        ) -> int:
            calls.append((number, options.get("mark_ready", False)))
            for line in lines:
                out(line)
            return code

        monkeypatch.setattr(deliver, "deliver", fake_deliver)
        return calls

    return install


def test_deliver_waits_for_a_pr_not_yet_ready(
    delivery: Callable[..., list[Any]],
) -> None:
    calls = delivery("needs-review")

    result = workflow.deliver_when_ready(40, False)

    assert calls == []
    assert result["ran"] is False
    assert result["outcome"] is None
    assert "needs-review" in result["lastLine"]
    assert result["stage"] == "needs-review"


@pytest.mark.parametrize(
    ("stage", "lines", "code", "outcome"),
    [
        (
            "ready-for-delivery-review",
            ["merged PR #40 (Tier B)", "confirm later: keep the alias"],
            0,
            "merged",
        ),
        ("ready-to-merge", ["ready for the owner: PR #40"], 0, "ready"),
        ("ready-to-merge", ["stopped at the merge check"], 1, "stopped"),
        ("ready-to-merge", ["merged PR #40 (Tier B)"], 1, "stopped"),
    ],
)
def test_deliver_runs_at_a_ready_stage_and_reports_the_outcome(
    delivery: Callable[..., list[Any]],
    stage: str,
    lines: list[str],
    code: int,
    outcome: str,
) -> None:
    calls = delivery(stage, lines, code)

    result = workflow.deliver_when_ready(40, True)

    assert calls == [(40, True)]
    assert result["ran"] is True
    assert result["outcome"] == outcome
    assert result["lastLine"] == next(
        ln for ln in reversed(lines) if not ln.startswith("confirm later:")
    )
    assert result["confirmLater"] == (
        ["keep the alias"] if "confirm later: keep the alias" in lines else []
    )


def test_deliver_output_from_child_processes_stays_out_of_the_json(
    delivery: Callable[..., list[Any]],
    monkeypatch: pytest.MonkeyPatch,
    capfd: pytest.CaptureFixture[str],
) -> None:
    delivery("ready-to-merge")

    def noisy_deliver(
        number: int, *, out: Callable[[str], None] = print, **options: Any
    ) -> int:
        subprocess.run(["sh", "-c", "echo child-out; echo child-err >&2"], check=False)
        out("merged PR #40 (Tier B)")
        return 0

    monkeypatch.setattr(deliver, "deliver", noisy_deliver)

    result = workflow.deliver_when_ready(40, False)

    assert result["outcome"] == "merged"
    assert "child" not in "".join(capfd.readouterr())


def test_deliver_from_a_checkout_of_the_project_refuses_before_delivery_runs(
    delivery: Callable[..., list[Any]],
    code_in_checkout: Path,
) -> None:
    calls = delivery("ready-to-merge", ["merged PR #40 (Tier B)"])

    result = workflow.deliver_when_ready(40, False)

    assert calls == []
    assert result["ran"] is False
    assert result["outcome"] == "stopped"
    assert result["lastLine"] == checkout_refusal("merging PR #40", code_in_checkout)


# step --deliver as a process of its own (task 556)

TESTS = Path(__file__).resolve().parent
SCRIPTS = TESTS.parent / "scripts"
REAL_JOB_COMMAND = getattr(workflow, "job_command", None)  # before a test patches it

# A stand-in for the delivery process: it writes its answer once the file `go` exists.
FAKE_JOB = """
import os, sys, time
from pathlib import Path
result, folder, answer = sys.argv[1], Path(sys.argv[2]), sys.argv[3]
print("checking PR #40", file=sys.stderr, flush=True)
with open(folder / "started", "a") as started:
    started.write(f"{os.getpid()}\\n")
give_up = time.monotonic() + 30
while not (folder / "go").exists():
    if time.monotonic() > give_up:
        sys.exit("never told to go")
    time.sleep(0.02)
draft = folder / f"answer-{os.getpid()}"
draft.write_text(answer)
os.replace(draft, result)
"""

# The real `deliver-job`, with GitHub and `deliver.deliver` faked inside its process.
REAL_JOB = """
import subprocess, sys
scripts, tests, code_dir, calls, *argv = sys.argv[1:]
sys.path[:0] = [scripts, tests]
from pathlib import Path
from gc_factory import deliver, provenance, tier, workflow
from support import fixture_config
def fake_deliver(number, *, mark_ready=False, out=print, **options):
    with open(calls, "a") as made:
        made.write(f"{number} {mark_ready}\\n")
    subprocess.run(["sh", "-c", "echo child-out; echo child-err >&2"], check=True)
    out("ready for the owner: PR #40" if mark_ready else "merged PR #40 (Tier B)")
    out("confirm later: keep the alias")
    return 0
tier.use_config(fixture_config())
tier.fetch_pr = lambda n: {"number": n}
tier.records_for = lambda prs: [{"pr": prs[0]["number"], "stage": "ready-to-merge"}]
deliver.deliver = fake_deliver
provenance.CODE_DIR = Path(code_dir)
workflow.main(argv)
"""

# `gc-factory workflow step` in a process of its own, starting FAKE_JOB.
STEP_COMMAND = """
import json, sys
scripts, job, wait_s, *argv = sys.argv[1:]
sys.path.insert(0, scripts)
from gc_factory import tier, workflow
def no_network(number):
    sys.exit("no network in tests")
tier.fetch_pr = no_network
workflow.WAIT_SECONDS = float(wait_s)
command = json.loads(job)
workflow.job_command = lambda n, m, result: [*command[:3], str(result), *command[3:]]
workflow.main(argv)
"""


def job_answer(last_line: str, outcome: str = "merged") -> dict[str, Any]:
    return {
        "ran": True,
        "stage": "ready-to-merge",
        "outcome": outcome,
        "lastLine": last_line,
        "confirmLater": [],
        "waiting": False,
    }


class Jobs:
    """The delivery processes a test starts: FAKE_JOB, held until `go`."""

    def __init__(self, folder: Path, lock: Path) -> None:
        self.folder, self.lock = folder, lock
        self.answer = job_answer("merged PR #40 (Tier B)")

    def command(self) -> list[str]:
        """FAKE_JOB's command, less the result path that goes after the script."""
        script = [sys.executable, "-c", FAKE_JOB]
        return [*script, str(self.folder), json.dumps(self.answer)]

    def go(self) -> None:
        (self.folder / "go").touch()

    def hold(self) -> None:
        (self.folder / "go").unlink()

    def started(self) -> list[int]:
        record = self.folder / "started"
        lines = record.read_text(encoding="utf-8") if record.exists() else ""
        return [int(pid) for pid in lines.split()]

    def running(self) -> bool:
        """Whether some process holds the PR's lock, as a delivery does until it ends."""
        if not self.lock.exists():
            return False
        with self.lock.open("r+") as file:
            try:
                fcntl.flock(file, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                return True
        return False

    def wait_until(self, reached: Callable[[], bool]) -> None:
        give_up = time.monotonic() + 10
        while not reached():
            assert time.monotonic() < give_up, "the delivery process never got there"
            time.sleep(0.02)


@pytest.fixture
def jobs(root: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[Jobs]:
    """FAKE_JOB as the delivery process, with a wait long enough for it to finish. In this
    process a read of the PR fails, so no step can reach GitHub."""
    folder = tmp_path / "jobs"
    folder.mkdir()
    made = Jobs(folder, root / ".git" / "gc-factory" / "deliver" / "pr-40.lock")

    def command(number: int, mark_ready: bool, result: Path) -> list[str]:
        words = made.command()
        return [*words[:3], str(result), *words[3:]]

    def no_network(number: int) -> None:
        raise SystemExit("no network in tests")

    monkeypatch.setattr(tier, "fetch_pr", no_network)
    # not there before the change, where the tests should fail on what a step answers
    monkeypatch.setattr(workflow, "job_command", command, raising=False)
    monkeypatch.setattr(workflow, "WAIT_SECONDS", 10, raising=False)
    yield made
    made.go()
    made.wait_until(lambda: not made.running())


@pytest.fixture
def real_job(
    jobs: Jobs, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> Callable[[], list[str]]:
    """Run the real `deliver-job` instead, through REAL_JOB; returns a reader of the
    `<PR> <mark_ready>` calls that `deliver.deliver` got."""
    calls = tmp_path / "deliver-calls"

    def command(number: int, mark_ready: bool, result: Path) -> list[str]:
        words = REAL_JOB_COMMAND(number, mark_ready, result)
        given = words[words.index("deliver-job") :]
        paths = [SCRIPTS, TESTS, provenance.CODE_DIR, calls]
        return [sys.executable, "-c", REAL_JOB, *map(str, paths), *given]

    monkeypatch.setattr(workflow, "job_command", command, raising=False)
    return lambda: calls.read_text("utf-8").splitlines() if calls.exists() else []


def deliver_step(
    capsys: pytest.CaptureFixture[str], *options: str, wait_s: float | None = None
) -> dict[str, Any]:
    """What `step --deliver 40` answers, waiting up to `wait_s` for it if given."""
    with pytest.MonkeyPatch.context() as patch:
        if wait_s is not None:
            patch.setattr(workflow, "WAIT_SECONDS", wait_s, raising=False)
        return step(["--deliver", "40", *options], capsys)["deliver"]


@pytest.mark.parametrize(
    ("options", "call", "outcome", "last_line"),
    [
        ([], "40 False", "merged", "merged PR #40 (Tier B)"),
        (["--mark-ready"], "40 True", "ready", "ready for the owner: PR #40"),
    ],
)
def test_a_delivery_that_finishes_within_the_wait_answers_with_its_result(
    real_job: Callable[[], list[str]],
    capsys: pytest.CaptureFixture[str],
    options: list[str],
    call: str,
    outcome: str,
    last_line: str,
) -> None:
    result = deliver_step(capsys, *options)

    expected = {**job_answer(last_line, outcome), "confirmLater": ["keep the alias"]}
    assert result == expected
    assert real_job() == [call]


def test_a_delivery_step_from_a_checkout_of_the_project_is_refused(
    real_job: Callable[[], list[str]],
    capsys: pytest.CaptureFixture[str],
    code_in_checkout: Path,
) -> None:
    result = deliver_step(capsys)

    refusal = checkout_refusal("merging PR #40", code_in_checkout)
    assert (result["ran"], result["outcome"]) == (False, "stopped")
    assert result["lastLine"] == refusal
    assert result["waiting"] is False
    assert real_job() == []


def test_the_delivery_process_starts_from_any_folder(tmp_path: Path) -> None:
    command = workflow.job_command(40, True, tmp_path / "pr-40.json")
    launcher = command[: command.index("deliver-job")]

    found = subprocess.run(
        [*launcher, "path", "batch"],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )

    assert found.stdout.strip() == str(workflow.WORKFLOWS / "batch.js"), found.stderr


def test_a_delivery_longer_than_the_wait_runs_on_after_the_command_exits(
    jobs: Jobs, capsys: pytest.CaptureFixture[str]
) -> None:
    argv = [str(SCRIPTS), json.dumps(jobs.command()), "0.3", "step", "--deliver", "40"]
    # a delivery that held the command's output open would keep this from returning
    command = subprocess.run(
        [sys.executable, "-c", STEP_COMMAND, *argv],
        capture_output=True,
        text=True,
        timeout=20,
        start_new_session=True,
        check=False,
    )

    assert command.returncode == 0, command.stderr
    result = json.loads(command.stdout)["deliver"]
    assert result.pop("lastLine")
    assert result == {
        "ran": False,
        "stage": "running",
        "outcome": None,
        "confirmLater": [],
        "waiting": True,
    }
    jobs.wait_until(lambda: len(jobs.started()) == 1)
    [pid] = jobs.started()
    assert jobs.running()
    assert os.getsid(pid) == pid  # a session of its own, which the agent's end spares
    jobs.go()
    assert deliver_step(capsys, "--wait") == jobs.answer


def test_waiting_for_a_finished_delivery_gives_its_result_each_time(
    jobs: Jobs, capsys: pytest.CaptureFixture[str]
) -> None:
    assert deliver_step(capsys, wait_s=0.3)["waiting"] is True
    jobs.go()

    first = deliver_step(capsys, "--wait")
    second = deliver_step(capsys, "--wait")

    assert first == second == jobs.answer
    assert len(jobs.started()) == 1


def test_a_second_step_waits_for_the_running_delivery_and_starts_none(
    root: Path,
    jobs: Jobs,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    other = add_worktree(root, "wf_abc-1")
    assert deliver_step(capsys, wait_s=0.3)["waiting"] is True
    monkeypatch.chdir(other)  # the records are the repository's, not the worktree's
    release_it = threading.Timer(0.3, jobs.go)
    release_it.start()

    result = deliver_step(capsys, "--mark-ready")

    release_it.join()
    assert result == jobs.answer
    assert len(jobs.started()) == 1


def test_a_waiter_looking_at_the_lock_does_not_stop_a_new_delivery(jobs: Jobs) -> None:
    jobs.lock.parent.mkdir(parents=True)
    with jobs.lock.open("a") as looking:
        fcntl.flock(looking, fcntl.LOCK_SH)
        let_go = threading.Timer(0.05, fcntl.flock, (looking, fcntl.LOCK_UN))
        let_go.start()
        started = workflow.start_delivery(40, False)
        let_go.join()
    assert started


def test_a_new_delivery_never_answers_with_the_previous_result(
    jobs: Jobs, capsys: pytest.CaptureFixture[str]
) -> None:
    jobs.answer = job_answer("stopped at the merge check", "stopped")
    jobs.go()
    assert deliver_step(capsys) == jobs.answer
    jobs.hold()
    jobs.answer = job_answer("merged PR #40 (Tier B)")

    running = deliver_step(capsys, wait_s=0.3)
    jobs.go()
    finished = deliver_step(capsys, "--wait")

    assert (running["waiting"], running["outcome"]) == (True, None)
    assert finished == jobs.answer
    assert len(jobs.started()) == 2


def test_a_killed_delivery_is_reported_as_cut_off(
    jobs: Jobs, capsys: pytest.CaptureFixture[str]
) -> None:
    jobs.go()
    deliver_step(capsys)  # an earlier result, which must not stand in for this one
    jobs.hold()
    assert deliver_step(capsys, wait_s=0.3)["waiting"] is True
    jobs.wait_until(lambda: len(jobs.started()) == 2)
    os.kill(jobs.started()[-1], signal.SIGKILL)

    result = deliver_step(capsys, "--wait")

    assert (result["outcome"], result["waiting"]) == ("stopped", False)
    assert "cut off" in result["lastLine"]
    assert "checking PR #40" in result["lastLine"]  # the process's own last output
    assert len(jobs.started()) == 2


def test_waiting_with_no_delivery_and_no_result_is_stopped_and_starts_none(
    jobs: Jobs, capsys: pytest.CaptureFixture[str]
) -> None:
    result = deliver_step(capsys, "--wait")

    assert (result["outcome"], result["waiting"]) == ("stopped", False)
    assert jobs.started() == [] and not jobs.running()


# step --usage: from a temporary checkout, whose git folder may hold a saved threshold


@pytest.mark.usefixtures("root")
@pytest.mark.parametrize(
    ("lines", "expected"),
    [
        (
            ["5-hour: 95%", "pause: 5-hour at or above 90%", "parallel: 0"],
            {"pause": True, "unavailable": False, "parallel": 0},
        ),
        (
            ["usage unavailable (OSError)", "parallel: 3"],
            {"pause": False, "unavailable": True, "parallel": 3},
        ),
    ],
)
def test_usage_reading_reports_pause_and_unreadable_as_fields(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    lines: list[str],
    expected: dict[str, Any],
) -> None:
    monkeypatch.setattr(usage, "gate_limits", lambda: ({}, None))
    monkeypatch.setattr(usage, "apply_limits", lambda limits: None)
    monkeypatch.setattr(usage, "read_limits", lambda *a, **k: lines)

    result = step(["--usage"], capsys)["usage"]

    assert {k: result[k] for k in expected} == expected
    assert result["line"] == next(
        (ln for ln in lines if ln.startswith("pause:")), lines[0]
    )


@pytest.mark.usefixtures("root")
def test_usage_applies_the_configured_limits(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    applied: list[Any] = []
    monkeypatch.setattr(usage, "gate_limits", lambda: ({"five_hour": 80}, None))
    monkeypatch.setattr(usage, "apply_limits", applied.append)
    monkeypatch.setattr(usage, "read_limits", lambda *a, **k: ["parallel: 2"])

    step(["--usage"], capsys)

    assert applied == [{"five_hour": 80}]


def test_a_saved_weekly_threshold_reaches_the_workflows_reading(
    root: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    now = datetime(2026, 12, 22, 13, tzinfo=UTC)
    reset = now + timedelta(hours=16)
    payload = {
        "five_hour": {"utilization": 10.0, "resets_at": reset.isoformat()},
        "seven_day": {"utilization": 92.0, "resets_at": reset.isoformat()},
    }
    limits = config.defaults().data["limits"]
    monkeypatch.setattr(usage, "gate_limits", lambda: (limits, None))
    reader = partial(usage.read_limits, lambda: "invented", lambda token: payload)
    monkeypatch.setattr(usage, "read_limits", reader)
    monkeypatch.setattr(usage, "now", lambda: now, raising=False)
    assert step(["--usage"], capsys)["usage"]["pause"] is True

    usage.save_threshold(98, reset, root)
    monkeypatch.chdir(add_worktree(root, "agent-1"))
    reading = step(["--usage"], capsys)["usage"]
    assert (reading["pause"], reading["parallel"]) == (False, 10)


@pytest.mark.usefixtures("root")
@pytest.mark.parametrize(
    ("week", "pause", "parallel"), [(12.0, False, 10), (92.0, True, 0)]
)
def test_the_workflows_reading_without_a_five_hour_limit_pauses_on_weekly_only(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    week: float,
    pause: bool,
    parallel: int,
) -> None:
    now = datetime(2026, 12, 22, 13, tzinfo=UTC)
    reset = (now + timedelta(hours=16)).isoformat()
    payload = {
        "five_hour": None,
        "seven_day": {"utilization": week, "resets_at": reset},
    }
    limits = config.defaults().data["limits"]
    monkeypatch.setattr(usage, "gate_limits", lambda: (limits, None))
    reader = partial(usage.read_limits, lambda: "invented", lambda token: payload)
    monkeypatch.setattr(usage, "read_limits", reader)
    monkeypatch.setattr(usage, "now", lambda: now, raising=False)

    reading = step(["--usage"], capsys)["usage"]

    assert (reading["unavailable"], reading["pause"], reading["parallel"]) == (
        False,
        pause,
        parallel,
    )


# command line


def test_a_usage_error_exits_2(root: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert run(["step"], capsys)[0] == 2
    assert run(["step", "--deliver", "abc"], capsys)[0] == 2
    assert run(["step", "--wait"], capsys)[0] == 2
    assert run(["step", "--usage", "--wait"], capsys)[0] == 2


def test_path_of_an_unknown_workflow_exits_2(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert run(["path", "nope"], capsys)[0] == 2


def test_path_prints_the_script_in_the_workflows_folder(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    (tmp_path / "batch.js").write_text("// workflow\n", encoding="utf-8")
    monkeypatch.setattr(workflow, "WORKFLOWS", tmp_path)

    code, printed = run(["path", "batch"], capsys)

    assert code == 0
    assert printed.strip() == str(tmp_path / "batch.js")


# follow-ups from the reviews of the first version (task 271)


def stop_mid_rebase(root: Path, name: str, branch: str) -> Path:
    """A worktree on `branch` stopped by a conflicting `git rebase origin/main`."""
    path = add_worktree(root, name, branch)
    (path / "scripts" / "a.py").write_text(f"a = '{name}'\n", encoding="utf-8")
    git("commit", "--quiet", "-am", "theirs", cwd=path)
    git("push", "--quiet", "origin", branch, cwd=path)
    return path


def conflict_on_main(root: Path) -> None:
    (root / "scripts" / "a.py").write_text("a = 3\n", encoding="utf-8")
    git("commit", "--quiet", "-am", "ours", cwd=root)
    git("push", "--quiet", "origin", "HEAD:main", cwd=root)
    git("fetch", "--quiet", "origin", cwd=root)


def start_rebase(path: Path) -> None:
    stopped = subprocess.run(
        ["git", "rebase", "origin/main"], cwd=path, capture_output=True, check=False
    )
    assert stopped.returncode != 0 and detached(path)  # git lists it as detached


def test_free_finds_a_worktree_stopped_mid_rebase_and_frees_its_branch(
    root: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = stop_mid_rebase(root, "wf_dead-1", "task-9-x")
    conflict_on_main(root)
    start_rebase(path)
    conflicted = (path / "scripts" / "a.py").read_text(encoding="utf-8")

    result = step(["--free", "task-9-x"], capsys)

    assert [e["worktree"] for e in result["settled"]] == [str(path)]
    assert result["settled"][0]["state"] == "left"
    assert result["settled"][0]["leftover"]
    assert (path / "scripts" / "a.py").read_text(encoding="utf-8") == conflicted
    other = root.parent / "elsewhere"
    git("worktree", "add", "--quiet", str(other), "task-9-x", cwd=root)  # not held now


def test_free_leaves_a_mid_rebase_worktree_on_another_branch_alone(
    root: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = stop_mid_rebase(root, "wf_dead-1", "task-9-z")
    conflict_on_main(root)
    start_rebase(path)

    result = step(["--free", "task-9-x"], capsys)

    assert result["settled"] == []
    assert detached(path)


def test_free_skips_a_registered_worktree_whose_folder_is_gone(
    root: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = add_worktree(root, "wf_abc-1", "task-8-y")
    git("switch", "--detach", cwd=path)
    shutil.rmtree(path)

    result = step(["--free", "task-8-y"], capsys)

    assert result["settled"] == []


def test_settle_reports_a_removed_worktree_whose_placeholder_branch_stays(
    root: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    path = add_worktree(root, "wf_abc-1")
    failing_git(monkeypatch, "branch -D", "branch is checked out elsewhere")

    entry = settle(path, capsys)

    assert not path.exists()
    assert entry["state"] == "removed"
    assert "branch is checked out elsewhere" in entry["branch_error"]


def test_settle_reports_a_removed_worktree_when_the_placeholder_check_stops(
    root: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    path = add_worktree(root, "wf_abc-1")

    def timed_out(*args: Any, **kwargs: Any) -> bool:
        raise SystemExit("timed out after 120s: git merge-base")

    monkeypatch.setattr(workflow.lead, "is_merged", timed_out)

    entry = settle(path, capsys)

    assert not path.exists()
    assert entry["state"] == "removed"
    assert "timed out" in entry["branch_error"]


def test_deliver_prints_nothing_when_a_child_writes_to_standard_error(
    delivery: Callable[..., list[Any]],
    monkeypatch: pytest.MonkeyPatch,
    capfd: pytest.CaptureFixture[str],
) -> None:
    delivery("ready-to-merge")

    def noisy_deliver(
        number: int, *, out: Callable[[str], None] = print, **options: Any
    ) -> int:
        subprocess.run(["sh", "-c", "echo child-err >&2"], check=False)
        out("merged PR #40 (Tier B)")
        return 0

    monkeypatch.setattr(deliver, "deliver", noisy_deliver)

    result = workflow.deliver_when_ready(40, False)

    assert result["ran"] is True
    assert capfd.readouterr() == ("", "")


# leftover refs and checkouts (task 286)


def test_a_clean_release_deletes_its_own_earlier_leftover(
    root: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    path = add_worktree(root, "wf_run-1", "task-7-x")
    make_dirty(path)
    release(path, monkeypatch, capsys)
    ref = f"{LEFTOVER}/wf_run-1"
    assert git("rev-parse", ref, cwd=root)
    git("checkout", "--quiet", "-B", "task-7-x", "origin/task-7-x", cwd=path)
    git("reset", "--hard", "--quiet", cwd=path)
    (path / "scratch.txt").unlink()

    code, result = release(path, monkeypatch, capsys)

    assert code == 0
    assert result["clean"] is True
    assert result["leftover"] is None
    refs = git("for-each-ref", "--format=%(refname)", LEFTOVER, cwd=root)
    assert refs == ""


def test_step_usage_needs_no_git_checkout(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    plain = tmp_path / "plain"
    plain.mkdir()
    monkeypatch.chdir(plain)
    monkeypatch.setattr(usage, "gate_limits", lambda: ({}, None))
    monkeypatch.setattr(usage, "apply_limits", lambda limits: None)
    monkeypatch.setattr(usage, "read_limits", lambda *a, **k: ["parallel: 2"])

    result = step(["--usage"], capsys)

    assert result["usage"]["parallel"] == 2


def test_settle_and_free_act_on_the_main_checkouts_worktrees_from_another_worktree(
    root: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    first = add_worktree(root, "wf_abc-1", "task-9-y")
    second = add_worktree(root, "wf_abc-2", "task-9-z")
    monkeypatch.chdir(second)

    entry = settle(first, capsys)

    assert entry["state"] == "removed"
    assert not first.exists()

    third = add_worktree(root, "wf_abc-3", "task-9-w")
    monkeypatch.chdir(second)

    result = step(["--free", "task-9-w"], capsys)

    assert [e["worktree"] for e in result["settled"]] == [str(third)]
    assert result["settled"][0]["state"] == "removed"


# copies of pushed branches, and the agent's own lock (task 312)

OWN_LOCK = "claude agent wf_abc-1 (pid 1 start 2)"


def newest_reflog_entry(path: Path) -> str:
    return git("reflog", "show", "--format=%gs", "HEAD", cwd=path).splitlines()[0]


def locked(root: Path, path: Path) -> bool:
    entry = next(
        e
        for e in workflow.registered(root)
        if Path(e["worktree"]).resolve() == path.resolve()
    )
    return "locked" in entry


def test_a_clean_release_marks_its_detach_as_a_pushed_copy(
    root: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    path = add_worktree(root, "wf_abc-1", "task-5-x")

    code, result = release(path, monkeypatch, capsys)

    assert (code, result["clean"]) == (0, True)
    assert newest_reflog_entry(path) == "gc-factory release: pushed task-5-x"
    assert lead.pushed_copy(path) == "task-5-x"


def test_a_release_that_saves_an_unpushed_commit_detaches_with_gits_own_message(
    root: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    path = add_worktree(root, "wf_abc-1", "task-7-x")
    (path / "new.txt").write_text("new\n", encoding="utf-8")
    git("add", "new.txt", cwd=path)
    git("commit", "--quiet", "-m", "unpushed work", cwd=path)

    code, result = release(path, monkeypatch, capsys)

    assert code == 0
    assert git("rev-parse", f"{LEFTOVER}/wf_abc-1", cwd=root) == result["leftover"]
    assert newest_reflog_entry(path).startswith("checkout: moving from task-7-x to ")
    assert lead.pushed_copy(path) is None


def test_settle_removes_a_reviewers_clean_copy_of_a_branch_since_rebased(
    root: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    push_task_branch(root, "task-5-x")
    path = copy_of(root, "wf_abc-1", "origin/task-5-x")
    rebase_and_force_push(root, "task-5-x")

    entry = settle(path, capsys)

    assert entry["state"] == "removed"
    assert not path.exists()
    assert git("for-each-ref", LEFTOVER, cwd=root) == ""


def test_settle_saves_the_files_left_in_a_copy_of_a_branch_since_rebased(
    root: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    push_task_branch(root, "task-5-x")
    path = copy_of(root, "wf_abc-1", "origin/task-5-x")
    (path / "notes.md").write_text("draft\n", encoding="utf-8")
    rebase_and_force_push(root, "task-5-x")

    entry = settle(path, capsys)

    assert entry["state"] == "left"
    assert path.exists()
    assert leftover_files(root, f"{LEFTOVER}/wf_abc-1")["notes.md"] == "draft"


def test_release_goes_ahead_under_its_own_agents_lock_and_keeps_the_lock(
    root: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    path = add_worktree(root, "wf_abc-1", "task-7-x")
    (path / "scratch.txt").write_text("scratch\n", encoding="utf-8")
    git("worktree", "lock", "--reason", OWN_LOCK, str(path), cwd=root)

    code, result = release(path, monkeypatch, capsys)

    assert code == 0
    assert result["clean"] is False
    assert git("rev-parse", f"{LEFTOVER}/wf_abc-1", cwd=root) == result["leftover"]
    assert leftover_files(root, f"{LEFTOVER}/wf_abc-1")["scratch.txt"] == "scratch"
    assert detached(path)
    assert locked(root, path)


@pytest.mark.parametrize(
    "reason", ["claude agent wf_abc-10 (pid 1 start 2)", "agent running", None]
)
def test_release_refuses_any_lock_but_its_own_agents(
    root: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    reason: str | None,
) -> None:
    path = add_worktree(root, "wf_abc-1", "task-7-x")
    (path / "scratch.txt").write_text("scratch\n", encoding="utf-8")
    given = ["--reason", reason] if reason is not None else []
    git("worktree", "lock", *given, str(path), cwd=root)
    monkeypatch.chdir(path)
    capsys.readouterr()

    with pytest.raises(SystemExit) as stopped:
        workflow.main(["release"])

    assert stopped.value.code == 2
    assert capsys.readouterr().err.startswith("refused:")
    assert git("symbolic-ref", "--short", "HEAD", cwd=path) == "task-7-x"
    assert git("for-each-ref", LEFTOVER, cwd=root) == ""


def test_settle_still_leaves_a_worktree_under_its_agents_lock_alone(
    root: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = add_worktree(root, "wf_abc-1", "task-7-x")
    git("worktree", "lock", "--reason", OWN_LOCK, str(path), cwd=root)

    entry = settle(path, capsys)

    assert entry["state"] == "locked"
    assert path.exists()
    assert not detached(path)
    assert locked(root, path)


@pytest.mark.parametrize(
    ("reason", "own"),
    [
        (OWN_LOCK, True),
        ("claude agent wf_abc-1", True),
        (f"  {OWN_LOCK}\n", True),
        ("claude agent wf_abc-10 (pid 1 start 2)", False),
        ("claude agent wf_abc-1(pid 1 start 2)", False),
        ("claude agent wf_abc", False),
        ("agent running", False),
        ("", False),
    ],
)
def test_own_agent_lock_matches_only_the_folders_own_agent(
    reason: str, own: bool
) -> None:
    assert workflow.own_agent_lock(reason, "wf_abc-1") is own
