"""Tests for gc_factory.checks: `gc-factory checks [setup | <PR>]`, the merge check that runs
the configured lint and test commands, locally or awaited from GitHub (no network).

GitHub is a fake `gh.run`; the fetch and merge use a local bare origin whose
`refs/pull/7/head` is the PR's head. Steps are small shell commands that append to a log
outside the repo, so a test can see which ran and where.
"""

from __future__ import annotations

import json
import os
import shlex
import signal
import subprocess
import tempfile
import time
from pathlib import Path
from typing import Any

import pytest
from gc_factory import checks, cli, gh, tier, workflow
from gc_factory import config as config_mod
from support import (
    CHECKS_PATH_RE,
    REPO,
    check_pages,
    check_run,
    checkout_refusal,
    commit_status,
    git,
    make_repo,
)

PR = 7
CONTEXT = "gc-factory/checks"
REFUSED = "HTTP 422: Validation Failed (synthetic refusal)"


class FakeGitHub:
    """`gh.run`: the PR, the head's statuses and check runs, and status posts, recorded."""

    def __init__(self) -> None:
        self.pr: dict[str, Any] = {}
        # sha -> context -> combined-status entry
        self.statuses: dict[str, dict[str, dict[str, Any]]] = {}
        # the check runs each poll answers; the last list repeats
        self.check_runs: list[list[dict[str, Any]]] = [[]]
        self.polls = 0
        self.posts: list[dict[str, str]] = []
        self.refuse: set[str] = set()  # states whose post GitHub refuses

    def __call__(
        self, *args: str, input_text: str | None = None
    ) -> subprocess.CompletedProcess[str]:
        path = next((a for a in args if a.startswith("repos/")), "")
        path = path.removeprefix(f"repos/{REPO}/")
        if "POST" in args or path.startswith("statuses/"):
            return self.post(args, path)
        if found := CHECKS_PATH_RE.search(path):
            sha, endpoint = found.groups()
            if endpoint == "check-runs":
                items = self.check_runs[min(self.polls, len(self.check_runs) - 1)]
                self.polls += 1
            else:
                items = list(self.statuses.get(sha, {}).values())
            return ok(check_pages(endpoint, items, "--paginate" in args))
        if path == f"pulls/{PR}":
            return ok(self.pr)
        return subprocess.CompletedProcess(["gh", *args], 1, "", f"not faked: {path}")

    def post(
        self, args: tuple[str, ...], path: str
    ) -> subprocess.CompletedProcess[str]:
        fields = dict(
            args[i + 1].split("=", 1)
            for i, a in enumerate(args[:-1])
            if a in ("-f", "-F", "--field", "--raw-field")
        )
        sha = path.removeprefix("statuses/")
        self.posts.append({"sha": sha, **fields})
        if fields.get("state") in self.refuse:
            return subprocess.CompletedProcess(["gh", *args], 1, "", REFUSED)
        entry = commit_status(fields.get("context", ""), fields.get("state", ""))
        entry["description"] = fields.get("description", "")
        self.statuses.setdefault(sha, {})[entry["context"]] = entry
        return ok(entry)

    def states(self) -> list[tuple[str, str]]:
        return [(p["state"], p["description"]) for p in self.posts]


def ok(data: Any) -> subprocess.CompletedProcess[str]:
    return subprocess.CompletedProcess(["gh"], 0, json.dumps(data), "")


class Project:
    """A clone of a local bare origin, its config on main, and a PR pushed to origin."""

    def __init__(self, root: Path, log: Path, github: FakeGitHub) -> None:
        self.root, self.log, self.github = root, log, github
        self.head = ""

    def commit(self, files: dict[str, str], ref: str = "HEAD:main") -> str:
        for name, text in files.items():
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
            git("add", name, cwd=self.root)
        git("commit", "--quiet", "--allow-empty", "-m", "change", cwd=self.root)
        git("push", "--quiet", "--force", "origin", ref, cwd=self.root)
        return git("rev-parse", "HEAD", cwd=self.root)

    def configure(self, **keys: Any) -> None:
        """Commit and push `.factory/config.toml` with these [checks] keys."""
        self.commit({".factory/config.toml": config_text(**keys)})

    def open_pr(
        self, files: dict[str, str] | None = None, removed: tuple[str, ...] = ()
    ) -> str:
        """Push a commit on a branch from main as `refs/pull/7/head`; the PR is open."""
        git("checkout", "--quiet", "-b", "feature", cwd=self.root)
        for name in removed:
            git("rm", "--quiet", name, cwd=self.root)
        self.head = self.commit(
            {"feature.txt": "x\n"} if files is None else files,
            f"HEAD:refs/pull/{PR}/head",
        )
        git("checkout", "--quiet", "main", cwd=self.root)
        self.github.pr = {
            "number": PR,
            "state": "open",
            "base": {"ref": "main", "repo": {"full_name": REPO}},
            "head": {"sha": self.head, "ref": "feature", "repo": {"full_name": REPO}},
        }
        return self.head

    def base(self) -> str:
        return git("rev-parse", "refs/remotes/origin/main", cwd=self.root)

    def ran(self) -> list[str]:
        return self.log.read_text(encoding="utf-8").split() if self.log.exists() else []


def config_text(**keys: Any) -> str:
    lines = [f"{k} = {json.dumps(v)}" for k, v in keys.items()]
    return (
        f'[project]\nrepo = "{REPO}"\nowner = "owner-login"\n\n[checks]\n'
        + "\n".join(lines)
        + "\n"
    )


@pytest.fixture
def project(tmp_path: Path, git_env: None, monkeypatch: pytest.MonkeyPatch) -> Project:
    monkeypatch.setenv("GIT_ALLOW_PROTOCOL", "file")
    monkeypatch.setattr(config_mod, "detect_repo", lambda cwd=None: REPO)
    monkeypatch.setattr(config_mod, "github_default_branch", lambda repo: "main")
    scratch = tmp_path / "scratch"
    scratch.mkdir()
    monkeypatch.setattr(tempfile, "tempdir", str(scratch))
    github = FakeGitHub()
    monkeypatch.setattr(gh, "run", github)
    root = make_repo(tmp_path)
    monkeypatch.chdir(root)
    monkeypatch.setattr(tier, "_CONFIG", None)  # read the rules as the command does
    return Project(root, tmp_path / "ran.log", github)


def step(name: str, check: str = "true") -> str:
    """A step command that runs `check`, then logs its name outside the repo."""
    return f"{check} && echo {name} >> {{log}}"


def local(project: Project, **overrides: Any) -> None:
    """Local mode, with setup, lint and test passing and logged unless overridden."""
    keys: dict[str, Any] = {
        "where": "local",
        "setup": step("setup"),
        "lint": step("lint"),
        "test": step("test"),
        **overrides,
    }
    for name in {"setup", "lint", "test", "docs_test"} & keys.keys():
        keys[name] = keys[name].replace("{log}", shlex.quote(str(project.log)))
    project.configure(**keys)


def run(capfd: pytest.CaptureFixture[str], *argv: str) -> tuple[int, str]:
    """Run `gc-factory checks <argv>`; the exit code and everything printed."""
    code: Any = 0
    try:
        cli.main(["checks", *argv])
    except SystemExit as exit_info:
        code = exit_info.code
    out, err = capfd.readouterr()
    text = out + err + (code if isinstance(code, str) else "")
    return (1 if isinstance(code, str) else int(code or 0)), text


def last_line(text: str) -> str:
    return [line for line in text.splitlines() if line.strip()][-1].strip()


# --- the run record --------------------------------------------------------------------

B = "0123456789abcdef" * 2 + "01234567"
PASSED = [("setup", "pass"), ("lint", "pass"), ("test", "pass")]
LONG = [(f"a-step-with-a-long-name-{n}", "pass") for n in range(8)]


def test_the_run_record_names_the_base_then_each_step() -> None:
    assert checks.run_record(B, PASSED) == f"base={B} setup=pass lint=pass test=pass"


def test_a_long_run_record_is_cut_after_the_whole_base() -> None:
    record = checks.run_record(B, LONG)
    assert len(record) <= 140
    assert record.startswith(f"base={B} ")
    assert record.endswith("...")


@pytest.mark.parametrize("results", [[], PASSED, [("merge", "error")], LONG])
def test_the_gates_parser_reads_every_run_record_as_passed_at_its_base(
    results: list[tuple[str, str]],
) -> None:
    status = tier.CommitStatus("success", checks.run_record(B, results))
    assert tier.run_record_failure(status, B, PR) is None


@pytest.mark.parametrize(
    ("command", "wrapper", "argv"),
    [
        ("a && b", "", ["sh", "-c", "a && b"]),
        (
            "x",
            "flock -w 3600 /tmp/gpu.lock",
            ["flock", "-w", "3600", "/tmp/gpu.lock", "sh", "-c", "x"],
        ),
    ],
)
def test_a_command_runs_through_the_shell_after_the_wrappers_words(
    command: str, wrapper: str, argv: list[str]
) -> None:
    assert checks.command_argv(command, wrapper) == argv


# --- gc-factory checks, and checks setup: the current checkout, posting nothing ---------


def test_checks_runs_lint_then_test_and_stops_at_the_failure_posting_nothing(
    project: Project, capfd: pytest.CaptureFixture[str]
) -> None:
    project.configure(lint="true", test="false")
    code, out = run(capfd)
    assert code == 1
    assert out.index("lint: passed") < out.index("test: failed")
    assert last_line(out) == "checks: failed at test"
    assert project.github.posts == []


def test_checks_runs_the_default_branchs_command_not_a_working_tree_edit(
    project: Project, capfd: pytest.CaptureFixture[str]
) -> None:
    project.configure(lint="true", test="false")
    edited = project.log.parent / "working-tree-ran"
    (project.root / ".factory/config.toml").write_text(
        config_text(lint="true", test=f"touch {shlex.quote(str(edited))}"),
        encoding="utf-8",
    )
    code, out = run(capfd)
    assert code == 1 and not edited.exists()
    assert "test: failed" in out


def test_checks_refuses_an_empty_test_command_before_running_anything(
    project: Project, capfd: pytest.CaptureFixture[str]
) -> None:
    project.configure(lint=f"echo lint >> {shlex.quote(str(project.log))}", test="")
    code, out = run(capfd)
    assert code == 1
    assert "no [checks] test command" in out and ".factory/config.toml" in out
    assert project.ran() == []


def test_checks_setup_runs_the_default_branchs_setup_command(
    project: Project, capfd: pytest.CaptureFixture[str]
) -> None:
    project.configure(setup=f"echo setup >> {shlex.quote(str(project.log))}")
    code, _ = run(capfd, "setup")
    assert code == 0 and project.ran() == ["setup"]
    assert project.github.posts == []


# --- gc-factory checks <PR>, local mode ---------------------------------------------------


def test_a_passing_merge_posts_pending_then_success_and_removes_its_folder(
    project: Project, capfd: pytest.CaptureFixture[str], tmp_path: Path
) -> None:
    where = tmp_path / "test-cwd"
    local(
        project,
        test=step("test", f"test -e feature.txt && pwd > {shlex.quote(str(where))}"),
    )
    other = tmp_path / "other-worktree"
    git("worktree", "add", "--quiet", "--detach", str(other), cwd=project.root)
    (other / "uncommitted.txt").write_text("agent work\n", encoding="utf-8")
    head = project.open_pr()
    base = project.base()

    code, out = run(capfd, str(PR))

    assert code == 0
    assert project.github.states() == [
        ("pending", f"base={base}"),
        ("success", f"base={base} setup=pass lint=pass test=pass"),
    ]
    assert {(p["sha"], p["context"]) for p in project.github.posts} == {(head, CONTEXT)}
    assert not any("target_url" in p for p in project.github.posts)
    assert project.ran() == ["setup", "lint", "test"]
    # The steps ran on the merge, in a folder it made under the temporary directory,
    # which is gone with its worktree; the other worktree is untouched.
    ran_in = Path(where.read_text(encoding="utf-8").strip())
    made = next(p for p in ran_in.parents if p.parent.name == "scratch")
    assert made.name.startswith("gc-factory-checks-")
    assert list((tmp_path / "scratch").iterdir()) == []
    listed = git("worktree", "list", "--porcelain", cwd=project.root)
    worktrees = {
        line.split(" ", 1)[1]
        for line in listed.splitlines()
        if line.startswith("worktree ")
    }
    assert {Path(w).resolve() for w in worktrees} == {
        project.root.resolve(),
        other.resolve(),
    }
    assert (other / "uncommitted.txt").exists()
    assert (
        last_line(out) == f"merge check: passed at {head[:7]} with main at {base[:7]}"
    )


def test_a_test_that_fails_only_on_the_merged_code_posts_failure(
    project: Project, capfd: pytest.CaptureFixture[str]
) -> None:
    local(project, test=step("test", "test ! -e from-main.txt"))
    head = project.open_pr()
    base = project.commit({"from-main.txt": "the default branch moved on\n"})

    code, out = run(capfd, str(PR))

    assert code == 1
    assert project.github.states()[-1] == (
        "failure",
        f"base={base} setup=pass lint=pass test=fail",
    )
    assert (
        last_line(out)
        == f"merge check: test failed at {head[:7]} with main at {base[:7]}"
    )


def test_a_conflict_posts_error_and_runs_no_step(
    project: Project, capfd: pytest.CaptureFixture[str]
) -> None:
    local(project)
    project.open_pr({"README.md": "the PR's line\n"})
    base = project.commit({"README.md": "the default branch's line\n"})

    code, _ = run(capfd, str(PR))

    assert code == 1
    assert project.github.states() == [
        ("pending", f"base={base}"),
        ("error", f"base={base} merge=error"),
    ]
    assert project.ran() == []


@pytest.mark.parametrize(("current", "runs"), [(True, False), (False, True)])
def test_a_success_at_the_current_base_is_not_run_again_and_an_older_one_is(
    project: Project, capfd: pytest.CaptureFixture[str], current: bool, runs: bool
) -> None:
    local(project)
    head = project.open_pr()
    recorded = (
        project.base() if current else git("rev-parse", "HEAD~1", cwd=project.root)
    )
    project.github.statuses[head] = {
        CONTEXT: commit_status(
            CONTEXT, "success", f"base={recorded} setup=pass lint=pass test=pass"
        )
    }

    code, out = run(capfd, str(PR))

    assert code == 0
    assert ("(already run)" in out) is not runs
    assert (project.ran() == ["setup", "lint", "test"]) is runs
    assert bool(project.github.posts) is runs


@pytest.mark.parametrize(
    ("overrides", "ending"),
    [
        # A wrapper that exits 1 without running its arguments, as a lock wait that times
        # out does.
        ({"wrapper": "false"}, ("failure", "error")),
        ({"test": "sleep 5", "timeout_minutes": 0.01}, ("error",)),
    ],
    ids=["wrapper-fails", "test-times-out"],
)
def test_no_ending_but_every_step_passing_posts_success(
    project: Project,
    capfd: pytest.CaptureFixture[str],
    overrides: dict[str, Any],
    ending: tuple[str, ...],
) -> None:
    local(project, **overrides)
    project.open_pr()

    code, _ = run(capfd, str(PR))

    assert code == 1
    states = project.github.states()
    assert "success" not in [state for state, _ in states]
    assert states[-1][0] in ending
    if "timeout_minutes" in overrides:
        record = f"base={project.base()} setup=pass lint=pass test=error"
        assert states[-1][1].startswith(f"{record} | ")
        assert "after 0.01 minutes" in states[-1][1]


@pytest.mark.parametrize("refused", ["pending", "success"])
def test_a_refused_post_prints_githubs_message_and_fails(
    project: Project, capfd: pytest.CaptureFixture[str], refused: str
) -> None:
    local(project)
    project.open_pr()
    project.github.refuse = {refused}

    code, out = run(capfd, str(PR))

    assert code == 1
    assert "Validation Failed (synthetic refusal)" in out
    assert "merge check: passed" not in out


def test_post_status_from_a_checkout_of_the_project_posts_nothing_and_exits_2(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    code_in_checkout: Path,
) -> None:
    github = FakeGitHub()
    monkeypatch.setattr(gh, "run", github)
    with pytest.raises(SystemExit) as exit_info:
        checks.post_status(REPO, "f" * 40, "success", f"base={'e' * 40} test=pass")
    assert exit_info.value.code == 2
    refusal = checkout_refusal(f"posting the {CONTEXT} status", code_in_checkout)
    assert refusal in capsys.readouterr().out.splitlines()
    assert github.posts == []


@pytest.mark.parametrize(
    ("change", "words"),
    [
        ({"state": "closed"}, ("closed", "not open", "isn't open")),
        ({"base": {"ref": "develop", "repo": {"full_name": REPO}}}, ("develop",)),
        (
            {
                "head": {
                    "sha": "f" * 40,
                    "ref": "x",
                    "repo": {"full_name": "someone/app"},
                }
            },
            ("fork", "someone/app", "another repo"),
        ),
    ],
    ids=["closed", "other-base", "fork"],
)
def test_a_pr_the_check_cant_judge_is_refused_posting_nothing(
    project: Project,
    capfd: pytest.CaptureFixture[str],
    change: dict[str, Any],
    words: tuple[str, ...],
) -> None:
    local(project)
    project.open_pr()
    project.github.pr.update(change)

    code, out = run(capfd, str(PR))

    assert code == 1
    assert any(word in out for word in words), out
    assert project.github.posts == [] and project.ran() == []


# --- gc-factory checks <PR>, Actions mode -------------------------------------------------


@pytest.mark.parametrize(
    ("polls", "code", "ending"),
    [
        (
            [[check_run("ci", None, "in_progress")], [check_run("ci")]],
            0,
            "merge check: GitHub checks green at {head7}",
        ),
        (
            [[check_run("ci"), check_run("e2e", "failure")]],
            1,
            "merge check: GitHub check 'e2e' is failure at {head7}",
        ),
    ],
    ids=["green-after-waiting", "one-failed"],
)
def test_actions_mode_waits_for_githubs_checks_and_posts_nothing(
    project: Project,
    capfd: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
    polls: list[list[dict[str, Any]]],
    code: int,
    ending: str,
) -> None:
    monkeypatch.setattr(time, "sleep", lambda seconds: None)
    project.configure(where="actions")  # no lint or test command needed
    head = project.open_pr()
    project.github.check_runs = polls

    exit_code, out = run(capfd, str(PR))

    assert exit_code == code
    assert last_line(out) == ending.format(head7=head[:7])
    assert project.github.polls >= len(polls)
    assert project.github.posts == []


# --- the worker's additions ----------------------------------------------------------------


def test_local_mode_without_a_test_command_posts_error_and_runs_nothing(
    project: Project, capfd: pytest.CaptureFixture[str]
) -> None:
    local(project, test="")
    project.open_pr()

    code, out = run(capfd, str(PR))

    assert code == 1
    assert project.github.states() == [("error", f"base={project.base()} test=error")]
    assert "no [checks] test command" in out
    assert project.ran() == []


def test_an_empty_setup_is_skipped_and_left_out_of_the_run_record(
    project: Project, capfd: pytest.CaptureFixture[str]
) -> None:
    local(project, setup="")
    project.open_pr()

    code, _ = run(capfd, str(PR))

    assert code == 0
    assert project.github.states()[-1] == (
        "success",
        f"base={project.base()} lint=pass test=pass",
    )
    assert project.ran() == ["lint", "test"]


def test_a_step_interrupted_by_sigterm_posts_error_and_cleans_up(
    project: Project,
    capfd: pytest.CaptureFixture[str],
    tmp_path: Path,
    sigterm_guard: Any,
) -> None:
    # The step's parent is the command itself: SIGTERM to it is an interrupt.
    local(project, test="kill -TERM $PPID; sleep 5")
    project.open_pr()

    code, _ = run(capfd, str(PR))

    assert code == 1
    assert project.github.states()[-1] == (
        "error",
        f"base={project.base()} setup=pass lint=pass test=error",
    )
    assert list((tmp_path / "scratch").iterdir()) == []


# --- the rework's additions ----------------------------------------------------------------


@pytest.fixture
def sigterm_guard() -> Any:
    """A SIGTERM handler for the test, so a command that installs none fails the test
    instead of ending pytest; restored afterwards."""

    def reached(signum: int, frame: Any) -> None:
        raise AssertionError(
            "SIGTERM reached the test: the command installed no handler"
        )

    previous = signal.signal(signal.SIGTERM, reached)
    yield reached
    signal.signal(signal.SIGTERM, previous)


def gone(pid: int, within: float = 5.0) -> bool:
    """Whether the process has ended (or is a zombie, or being reaped) in time."""
    deadline = time.monotonic() + within
    while True:
        try:
            os.kill(pid, 0)
            stat = Path(f"/proc/{pid}/stat").read_text(encoding="utf-8")
            if stat.rsplit(")", 1)[1].split()[0] in ("Z", "X"):
                return True
        except (ProcessLookupError, FileNotFoundError):
            return True
        if time.monotonic() >= deadline:
            return False
        time.sleep(0.05)


def kill_if_running(pid: int) -> None:
    """SIGKILL the process unless it has ended; one that goes in between is fine."""
    if not gone(pid, 0):
        try:
            os.kill(pid, signal.SIGKILL)
        except ProcessLookupError:
            pass


@pytest.mark.parametrize(
    ("state", "ended"),
    [("X", True), ("Z", True), ("S", False)],
    ids=["reaping", "zombie", "sleeping"],
)
def test_gone_reads_the_process_state(
    monkeypatch: pytest.MonkeyPatch, state: str, ended: bool
) -> None:
    monkeypatch.setattr(os, "kill", lambda pid, sig: None)
    monkeypatch.setattr(
        Path, "read_text", lambda self, **kw: f"123 (sleep) {state} 1 2 3\n"
    )

    assert gone(123, 0) is ended


def test_kill_if_running_ignores_a_process_that_exits_before_the_signal(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def fake_kill(pid: int, sig: int) -> None:
        if sig == signal.SIGKILL:
            raise ProcessLookupError

    monkeypatch.setattr(os, "kill", fake_kill)
    monkeypatch.setattr(Path, "read_text", lambda self, **kw: "123 (sleep) S 1 2 3\n")

    kill_if_running(123)


def test_kill_if_running_ends_a_running_child() -> None:
    proc = subprocess.Popen(["sleep", "30"])
    try:
        kill_if_running(proc.pid)
        assert gone(proc.pid)
    finally:
        proc.kill()
        proc.wait()


def test_a_failing_setup_posts_failure_and_runs_no_lint_or_test(
    project: Project, capfd: pytest.CaptureFixture[str]
) -> None:
    local(project, setup=step("setup", "false"), lint="echo lint >> {log}")
    head = project.open_pr()
    base = project.base()

    code, out = run(capfd, str(PR))

    assert code == 1
    assert project.github.states() == [
        ("pending", f"base={base}"),
        ("failure", f"base={base} setup=fail"),
    ]
    assert project.ran() == []
    assert (
        last_line(out)
        == f"merge check: setup failed at {head[:7]} with main at {base[:7]}"
    )


def test_a_sigterm_during_the_merge_posts_error_and_cleans_up(
    project: Project,
    capfd: pytest.CaptureFixture[str],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    sigterm_guard: Any,
) -> None:
    local(project)
    project.open_pr()
    base = project.base()
    real_git = checks._git

    def git_then_sigterm(*args: str, cwd: Path | None = None) -> Any:
        result = real_git(*args, cwd=cwd)
        if "merge" in args:
            os.kill(os.getpid(), signal.SIGTERM)
            time.sleep(5)  # the handler ends this sleep
        return result

    monkeypatch.setattr(checks, "_git", git_then_sigterm)

    code, _ = run(capfd, str(PR))

    assert code == 1
    assert project.github.states() == [
        ("pending", f"base={base}"),
        ("error", f"base={base} merge=error"),
    ]
    assert project.ran() == []
    assert list((tmp_path / "scratch").iterdir()) == []
    assert signal.getsignal(signal.SIGTERM) is sigterm_guard


def test_a_pr_that_moved_after_github_answered_is_refused_posting_nothing(
    project: Project, capfd: pytest.CaptureFixture[str]
) -> None:
    local(project)
    project.open_pr()
    project.github.pr["head"]["sha"] = project.base()  # not what refs/pull/7/head holds

    code, out = run(capfd, str(PR))

    assert code == 1
    assert "moved during the check" in out
    assert project.github.posts == [] and project.ran() == []


def test_another_fetch_overwriting_fetch_head_mid_run_doesnt_stop_the_check(
    project: Project, capfd: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    # A second merge check in the same checkout fetches between this run's fetch of the
    # PR and its read of the head, leaving FETCH_HEAD at the default branch.
    local(project)
    project.open_pr()
    real_git = checks._git

    def git_with_a_fetch_alongside(*args: str, cwd: Path | None = None) -> Any:
        result = real_git(*args, cwd=cwd)
        if "fetch" in args and any("refs/pull/" in a for a in args):
            real_git("fetch", "--quiet", "origin", "main", cwd=cwd)
        return result

    monkeypatch.setattr(checks, "_git", git_with_a_fetch_alongside)

    code, out = run(capfd, str(PR))

    assert "moved during the check" not in out
    assert code == 0
    assert project.github.states()[-1] == (
        "success",
        f"base={project.base()} setup=pass lint=pass test=pass",
    )


def test_a_run_leaves_the_prs_head_in_its_own_ref(
    project: Project, capfd: pytest.CaptureFixture[str]
) -> None:
    local(project)
    head = project.open_pr()

    code, _ = run(capfd, str(PR))

    assert code == 0
    assert git("rev-parse", f"refs/gc-factory/pr-{PR}", cwd=project.root) == head


def test_a_rebased_prs_second_check_replaces_its_ref_and_posts_on_the_new_head(
    project: Project, capfd: pytest.CaptureFixture[str]
) -> None:
    local(project)
    old = project.open_pr()
    code, _ = run(capfd, str(PR))
    assert code == 0

    git("checkout", "--quiet", "feature", cwd=project.root)
    (project.root / "feature.txt").write_text("rewritten\n", encoding="utf-8")
    git("add", "feature.txt", cwd=project.root)
    git("commit", "--quiet", "--amend", "-m", "rewritten", cwd=project.root)
    new = git("rev-parse", "HEAD", cwd=project.root)
    git(
        "push",
        "--quiet",
        "--force",
        "origin",
        f"HEAD:refs/pull/{PR}/head",
        cwd=project.root,
    )
    git("checkout", "--quiet", "main", cwd=project.root)
    project.github.pr["head"]["sha"] = new
    assert new != old

    code, _ = run(capfd, str(PR))

    assert code == 0
    assert project.github.posts[-1]["sha"] == new
    assert project.github.posts[-1]["state"] == "success"
    assert git("rev-parse", f"refs/gc-factory/pr-{PR}", cwd=project.root) == new


def test_a_step_ends_with_everything_it_left_running(tmp_path: Path) -> None:
    pid_file = tmp_path / "pid"
    command = f"sleep 30 & echo $! > {shlex.quote(str(pid_file))}"

    ended = checks.run_steps([("lint", command)], tmp_path, "", 60)

    pid = int(pid_file.read_text(encoding="utf-8"))
    try:
        assert ended == ("passed", "", "")
        assert gone(pid)
    finally:
        kill_if_running(pid)


def test_sigterm_to_checks_here_stops_the_step_and_what_it_started(
    project: Project,
    capfd: pytest.CaptureFixture[str],
    tmp_path: Path,
    sigterm_guard: Any,
) -> None:
    pid_file = tmp_path / "pid"
    lint = f"sleep 30 & echo $! > {shlex.quote(str(pid_file))}; kill -TERM $PPID; wait"
    project.configure(lint=lint, test=f"echo test >> {shlex.quote(str(project.log))}")

    code, out = run(capfd)

    pid = int(pid_file.read_text(encoding="utf-8"))
    try:
        assert code == 1
        assert "lint: interrupted" in out
        assert last_line(out) == "checks: interrupted at lint"
        assert project.ran() == []
        assert gone(pid)
        assert signal.getsignal(signal.SIGTERM) is sigterm_guard
    finally:
        kill_if_running(pid)


def test_a_sigterm_while_the_step_is_starting_still_stops_the_step(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # The window between the step starting and its wait beginning is a few instructions
    # wide, so the signal is sent from inside it here instead of left to chance.
    real_popen = subprocess.Popen
    started: list[Any] = []

    def popen_then_sigterm(*args: Any, **kwargs: Any) -> Any:
        proc = real_popen(*args, **kwargs)
        started.append(proc)
        os.kill(os.getpid(), signal.SIGTERM)
        return proc

    monkeypatch.setattr(subprocess, "Popen", popen_then_sigterm)
    previous = signal.signal(signal.SIGTERM, checks._interrupt)
    try:
        outcome = checks._run(["sh", "-c", "sleep 30"], tmp_path, 60)
    except KeyboardInterrupt:
        pytest.fail("the interrupt escaped _run")
    finally:
        signal.signal(signal.SIGTERM, previous)
        for proc in started:
            if proc.poll() is None:
                os.killpg(proc.pid, signal.SIGKILL)
                proc.wait()
        checks._running = checks._held = False

    assert outcome == ("interrupted", "")
    assert started[0].poll() is not None  # the step was stopped, not left running


def test_a_sigterm_as_the_step_exits_is_still_an_interrupt(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # SIGTERM reaches the command and the step together, and the step exits within the
    # same 0.1 s slice of the wait. The signal is sent here, after the step has ended
    # and before its exit is read, so the test doesn't depend on timing.
    real_popen = subprocess.Popen

    def popen_whose_wait_is_signalled(*args: Any, **kwargs: Any) -> Any:
        proc = real_popen(*args, **kwargs)
        real_wait = proc.wait
        signalled: list[bool] = []

        def wait(timeout: float | None = None) -> int:
            if not signalled:
                signalled.append(True)
                os.waitid(os.P_PID, proc.pid, os.WEXITED | os.WNOWAIT)  # it has exited
                os.kill(os.getpid(), signal.SIGTERM)
            return real_wait(timeout)

        proc.wait = wait  # type: ignore[method-assign]
        return proc

    monkeypatch.setattr(subprocess, "Popen", popen_whose_wait_is_signalled)
    previous = signal.signal(signal.SIGTERM, checks._interrupt)
    try:
        outcome = checks._run(["sh", "-c", "exit 0"], tmp_path, 60)
    except KeyboardInterrupt:
        pytest.fail("the interrupt escaped _run")
    finally:
        signal.signal(signal.SIGTERM, previous)
        checks._running = checks._held = False

    assert outcome == ("interrupted", "")


def test_a_command_that_signals_itself_and_exits_is_an_interrupt(
    tmp_path: Path,
) -> None:
    previous = signal.signal(signal.SIGTERM, checks._interrupt)
    try:
        outcomes = {
            checks._run(["sh", "-c", "kill -TERM $PPID; exit 0"], tmp_path, 60)
            for _ in range(20)
        }
    except KeyboardInterrupt:
        pytest.fail("the interrupt escaped _run")
    finally:
        signal.signal(signal.SIGTERM, previous)
        checks._running = checks._held = False

    assert outcomes == {("interrupted", "")}


class _Hung(Exception):
    pass


class _SigtermAfterAcquire:
    """Stands in for `Popen._waitpid_lock`: the first non-blocking acquire that succeeds
    is followed at once by SIGTERM, so the handler runs with the lock held, before the
    caller's `try` can release it. The real race is a few bytecodes wide."""

    def __init__(self, lock: Any) -> None:
        self.lock = lock
        self.sent = False

    def acquire(self, *args: Any, **kwargs: Any) -> bool:
        got = self.lock.acquire(*args, **kwargs)
        if got and not self.sent:
            self.sent = True
            os.kill(os.getpid(), signal.SIGTERM)
        return got

    def release(self) -> None:
        self.lock.release()

    def __enter__(self) -> Any:
        return self.lock.__enter__()

    def __exit__(self, *exc: object) -> Any:
        return self.lock.__exit__(*exc)


def test_a_sigterm_inside_the_steps_wait_doesnt_leave_stop_waiting_for_ever(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    real_popen = subprocess.Popen
    started: list[Any] = []

    def popen_with_wrapped_lock(*args: Any, **kwargs: Any) -> Any:
        proc = real_popen(*args, **kwargs)
        proc._waitpid_lock = _SigtermAfterAcquire(proc._waitpid_lock)
        started.append(proc)
        return proc

    def watchdog(signum: int, frame: Any) -> None:
        raise _Hung

    monkeypatch.setattr(subprocess, "Popen", popen_with_wrapped_lock)
    previous = signal.signal(signal.SIGTERM, checks._interrupt)
    previous_alarm = signal.signal(signal.SIGALRM, watchdog)
    outcome: Any = None
    problem = ""
    signal.setitimer(signal.ITIMER_REAL, 10)  # a hang fails the test, not the suite
    try:
        outcome = checks._run(["sh", "-c", "sleep 30"], tmp_path, 60)
    except _Hung:
        problem = "_run hung waiting for the step's process"
    except KeyboardInterrupt:
        problem = "the interrupt escaped _run"
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, previous_alarm)
        signal.signal(signal.SIGTERM, previous)
        for proc in started:  # don't leave the step or a held lock behind
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            if proc._waitpid_lock.lock.locked():
                proc._waitpid_lock.release()
            proc.wait()

    assert not problem, problem
    assert outcome == ("interrupted", "")


def test_the_checkouts_git_hooks_dont_run_on_the_throwaway_merge(
    project: Project, capfd: pytest.CaptureFixture[str]
) -> None:
    local(project)
    project.open_pr()
    for name in ("pre-merge-commit", "commit-msg"):
        hook = project.root / ".git" / "hooks" / name
        hook.write_text("#!/bin/sh\nexit 1\n", encoding="utf-8")
        hook.chmod(0o755)

    code, _ = run(capfd, str(PR))

    assert code == 0
    assert project.github.states()[-1][0] == "success"


# --- the second rework's additions ---------------------------------------------------------


def test_local_mode_without_a_lint_command_posts_error_and_runs_nothing(
    project: Project, capfd: pytest.CaptureFixture[str]
) -> None:
    local(project, lint="")
    project.open_pr()

    code, out = run(capfd, str(PR))

    assert code == 1
    assert project.github.states() == [("error", f"base={project.base()} lint=error")]
    assert "no [checks] lint command" in out
    assert project.ran() == []


def test_a_wrapper_naming_a_missing_program_posts_error_never_success(
    project: Project, capfd: pytest.CaptureFixture[str]
) -> None:
    # The wrapper goes before lint and test only; setup runs without it.
    local(project, wrapper="no-such-wrapper-xyz -w 1")
    project.open_pr()

    code, out = run(capfd, str(PR))

    assert code == 1
    assert "success" not in [state for state, _ in project.github.states()]
    assert project.github.states()[-1] == (
        "error",
        f"base={project.base()} setup=pass lint=error",
    )
    assert "lint: couldn't start" in out
    assert project.ran() == ["setup"]


def test_a_rewritten_origin_main_is_fetched_over_the_stale_local_copy(
    project: Project, monkeypatch: pytest.MonkeyPatch
) -> None:
    # `gc-factory checks` loads its config first, and that load's own forced fetch would
    # update the ref, so the merge check's fetch is called directly.
    local(project)
    head = project.open_pr()
    old_main = project.base()
    git("commit", "--quiet", "--amend", "-m", "rewritten", cwd=project.root)
    new_main = git("rev-parse", "HEAD", cwd=project.root)
    git("push", "--quiet", "--force", "origin", "HEAD:main", cwd=project.root)
    git("update-ref", "refs/remotes/origin/main", old_main, cwd=project.root)
    assert new_main != old_main
    monkeypatch.chdir(project.root)

    assert checks._fetch(PR, head, "main") == new_main


@pytest.mark.parametrize(
    "error", [FileNotFoundError("no such file"), ValueError("nul")]
)
def test_a_step_that_cant_start_leaves_sigterm_interrupting_again(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, error: Exception
) -> None:
    def fails(*args: Any, **kwargs: Any) -> Any:
        raise error

    monkeypatch.setattr(subprocess, "Popen", fails)
    try:
        outcome = checks._run(["nothing"], tmp_path, 60)
        assert outcome[0] == "couldn't start"
        assert checks._running is False  # outside a step SIGTERM raises, as before
        with pytest.raises(KeyboardInterrupt):
            checks._interrupt(signal.SIGTERM, None)
    finally:
        checks._running = checks._held = False


def test_a_sigterm_while_the_step_cant_start_is_an_interrupt(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def fails_after_sigterm(*args: Any, **kwargs: Any) -> Any:
        checks._interrupt(signal.SIGTERM, None)  # as the handler would, mid-start
        raise FileNotFoundError("no such file")

    monkeypatch.setattr(subprocess, "Popen", fails_after_sigterm)
    try:
        outcome = checks._run(["nothing"], tmp_path, 60)
    except KeyboardInterrupt:
        pytest.fail("the interrupt escaped _run")
    finally:
        checks._running = checks._held = False
    assert outcome == ("interrupted", "")


# --- why a step didn't pass, and the kept output (task #559) -------------------------------

LOG_COMMAND = f"gc-factory checks {PR} --log"
TWO_FAILURES = """\
=================================== FAILURES ===================================
assert 1 == 2
=========================== short test summary info ============================
FAILED tests/test_a.py::test_b - assert 1 == 2
FAILED tests/test_c.py::test_d - AssertionError: invented
========================= 2 failed, 3 passed in 0.10s ==========================
"""


def printing(
    project: Project, output: str, name: str = "test", exit_code: int = 1
) -> tuple[str, str]:
    """A PR whose `name` step prints `output` and exits; its head and base."""
    local(project, **{name: f"cat output.txt; exit {exit_code}"})
    head = project.open_pr({"output.txt": output})
    return head, project.base()


def test_a_failing_test_run_names_the_first_failing_test_and_how_to_see_the_output(
    project: Project, capfd: pytest.CaptureFixture[str]
) -> None:
    head, base = printing(project, TWO_FAILURES)

    code, out = run(capfd, str(PR))

    assert code == 1
    reason = "tests/test_a.py::test_b (and 1 more)"
    assert project.github.states()[-1] == (
        "failure",
        f"base={base} setup=pass lint=pass test=fail | {reason}",
    )
    assert last_line(out) == (
        f"merge check: test failed at {head[:7]} with main at {base[:7]}: "
        f"{reason}; output: {LOG_COMMAND}"
    )


@pytest.mark.parametrize(
    ("overrides", "why"),
    [
        ({"test": "sleep 5", "timeout_minutes": 0.01}, "after 0.01 minutes"),
        ({"test": "kill -9 $$"}, "killed by signal 9"),
        ({"test": "exit 137"}, "killed by signal 9"),
        ({"test": "exit 143"}, "killed by signal 15"),
    ],
    ids=["timed-out", "signal-9", "exit-137", "exit-143"],
)
def test_a_step_that_was_cut_off_says_so_and_why_and_posts_error(
    project: Project,
    capfd: pytest.CaptureFixture[str],
    overrides: dict[str, Any],
    why: str,
) -> None:
    local(project, **overrides)
    head = project.open_pr()
    base = project.base()

    code, out = run(capfd, str(PR))

    assert code == 1
    state, description = project.github.states()[-1]
    assert state == "error"
    assert description.startswith(f"base={base} setup=pass lint=pass test=error | ")
    assert why in description
    assert last_line(out) == (
        f"merge check: test cut off ({why}) at {head[:7]} with main at {base[:7]}; "
        f"output: {LOG_COMMAND}"
    )


def test_a_failing_command_that_isnt_pytest_gives_its_last_non_empty_line(
    project: Project, capfd: pytest.CaptureFixture[str]
) -> None:
    head, base = printing(project, "checking\nfound 2 invented problems\n\n", "lint")

    code, out = run(capfd, str(PR))

    assert code == 1
    assert project.github.states()[-1] == (
        "failure",
        f"base={base} setup=pass lint=fail | found 2 invented problems",
    )
    assert last_line(out) == (
        f"merge check: lint failed at {head[:7]} with main at {base[:7]}: "
        f"found 2 invented problems; output: {LOG_COMMAND}"
    )


def test_a_long_test_name_keeps_its_end_and_the_status_keeps_the_record(
    project: Project, capfd: pytest.CaptureFixture[str]
) -> None:
    name = "tests/test_a.py::test_" + "very_long_" * 15 + "name_ending_here"
    _, base = printing(
        project, f"== short test summary info ==\nFAILED {name} - boom\n"
    )

    run(capfd, str(PR))

    state, description = project.github.states()[-1]
    assert state == "failure"
    assert len(description) <= 140
    assert description.startswith(f"base={base} setup=pass lint=pass test=fail | ...")
    assert description.endswith("name_ending_here")


@pytest.mark.parametrize(
    ("output", "reason"),
    [
        (
            (
                "\x1b[36m== short test summary info ==\x1b[0m\n"
                "\x1b[31mFAILED\x1b[0m tests/test_a.py::\x1b[1mtest_b\x1b[0m - boom\n"
            ),
            "tests/test_a.py::test_b",
        ),
        ("working\n\x1b[31;1mbroke\x1b[0m\x07\r\n", "broke"),
        (
            (
                "== short test summary info ==\nFAILED tests/old.py::test_old - x\n"
                "== short test summary info ==\nERROR tests/test_e.py::test_f - x\n"
            ),
            "tests/test_e.py::test_f",
        ),
        ("", ""),
    ],
    ids=["coloured-summary", "coloured-line", "error-after-last-heading", "no-output"],
)
def test_the_failure_reason_is_plain_text_from_the_last_summary_or_line(
    output: str, reason: str
) -> None:
    assert checks.failure_reason(output) == reason


def test_the_kept_output_prints_from_another_worktree_without_calling_github(
    project: Project,
    capfd: pytest.CaptureFixture[str],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # The arithmetic keeps each step's output different from its command's text.
    local(
        project,
        setup="echo setup-says-$((6*7))",
        lint="echo lint-says-$((6*7)) >&2",
        test=step("test", "echo test-says-$((6*7))"),
    )
    head = project.open_pr()
    base = project.base()
    code, shown = run(capfd, str(PR))
    assert code == 0
    said = ("setup-says-42", "lint-says-42", "test-says-42")
    assert all(text in shown for text in said)  # still shown as it runs
    assert project.github.states()[-1] == (
        "success",
        f"base={base} setup=pass lint=pass test=pass",
    )
    posts = list(project.github.posts)
    other = tmp_path / "other-worktree"
    git("worktree", "add", "--quiet", "--detach", str(other), cwd=project.root)
    monkeypatch.chdir(other)
    # A fetch would move this stale remote-tracking ref back to origin's main.
    stale = git("rev-parse", "HEAD~1", cwd=project.root)
    git("update-ref", "refs/remotes/origin/main", stale, cwd=project.root)
    called: list[tuple[str, ...]] = []
    monkeypatch.setattr(gh, "run", lambda *args, **kwargs: called.append(args))

    code, out = run(capfd, str(PR), "--log")

    assert code == 0
    assert all(text in out for text in said)
    assert head[:7] in out and base[:7] in out
    assert called == [] and project.github.posts == posts
    assert project.ran() == ["test"]
    assert git("rev-parse", "refs/remotes/origin/main", cwd=project.root) == stale
    kept = project.root / ".git" / "gc-factory" / "checks" / f"pr-{PR}.log"
    assert checks.log_path(PR).resolve() == kept.resolve()


def test_a_second_run_replaces_the_log_and_drops_only_old_logs_of_other_prs(
    project: Project, capfd: pytest.CaptureFixture[str], tmp_path: Path
) -> None:
    count = shlex.quote(str(tmp_path / "count"))
    local(project, test=f"echo x >> {count}; echo run-number-$(wc -l < {count}); false")
    project.open_pr()
    run(capfd, str(PR))
    log = checks.log_path(PR)
    old, recent = log.with_name("pr-98.log"), log.with_name("pr-99.log")
    for path, days in ((old, 15), (recent, 13)):
        path.write_text("another PR's output\n", encoding="utf-8")
        then = time.time() - days * 86400
        os.utime(path, (then, then))

    run(capfd, str(PR))
    code, out = run(capfd, str(PR), "--log")

    assert code == 0
    assert "run-number-2" in out and "run-number-1" not in out
    assert not old.exists() and recent.exists()


def test_log_prints_the_last_200_lines(
    project: Project, capfd: pytest.CaptureFixture[str]
) -> None:
    local(project)
    log = checks.log_path(PR)
    log.parent.mkdir(parents=True)
    log.write_text("".join(f"line-{n}\n" for n in range(1, 251)), encoding="utf-8")

    code, out = run(capfd, str(PR), "--log")

    assert code == 0
    assert out.split() == [f"line-{n}" for n in range(51, 251)]


def test_log_for_a_pr_with_no_log_exits_1_with_a_message(
    project: Project, capfd: pytest.CaptureFixture[str]
) -> None:
    local(project)

    code, out = run(capfd, str(PR), "--log")

    assert code == 1
    assert "log" in out and "unrecognized" not in out


def test_the_log_keeps_the_output_when_the_delivery_step_hides_it(
    project: Project, capfd: pytest.CaptureFixture[str]
) -> None:
    local(project, test="echo hidden-$((6*7)); echo then-it-failed; false")
    project.open_pr()

    with workflow.silenced(), pytest.raises(SystemExit):
        cli.main(["checks", str(PR)])

    assert "hidden-42" not in capfd.readouterr().out
    assert "hidden-42" in checks.log_path(PR).read_text(encoding="utf-8")


def test_a_merge_conflict_keeps_gits_message_in_the_log(
    project: Project, capfd: pytest.CaptureFixture[str]
) -> None:
    local(project)
    project.open_pr({"README.md": "the PR's line\n"})
    base = project.commit({"README.md": "the default branch's line\n"})

    run(capfd, str(PR))

    assert project.github.states()[-1] == ("error", f"base={base} merge=error")
    kept = checks.log_path(PR).read_text(encoding="utf-8")
    assert "CONFLICT" in kept and "README.md" in kept


def test_a_process_that_leaves_the_steps_group_doesnt_hold_the_check_open(
    project: Project, capfd: pytest.CaptureFixture[str], tmp_path: Path
) -> None:
    # `setsid` escapes the group the check kills, still holding the step's output.
    pid_file = tmp_path / "pid"
    leave = f"setsid sleep 30 & echo $! > {shlex.quote(str(pid_file))}; sleep 0.5"
    local(project, test=f"{leave}; echo step-done-$((6*7))")
    project.open_pr()
    started = time.monotonic()

    try:
        code, _ = run(capfd, str(PR))

        assert code == 0
        assert time.monotonic() - started < 20
        assert "step-done-42" in checks.log_path(PR).read_text(encoding="utf-8")
    finally:
        kill_if_running(int(pid_file.read_text(encoding="utf-8")))


def test_a_failed_status_whose_reason_looks_like_a_pass_is_still_refused(
    project: Project, capfd: pytest.CaptureFixture[str]
) -> None:
    local(project, test="cat output.txt; exit 1")
    base = project.base()
    reason = f"success base={base}"
    head = project.open_pr({"output.txt": f"{reason}\n"})

    run(capfd, str(PR))

    statuses = tier.fetch_statuses(head)
    assert statuses[CONTEXT].description.endswith(f" | {reason}")
    assert tier.run_record_failure(statuses[CONTEXT], base, PR) is not None
    assert tier.check_failures({}, statuses, base, PR)


# --- the light check for a PR that changes only documents (task #567) ----------------------

DOC, CODE = "docs/a.md", "src/a.py"
ON_MAIN = {DOC: "invented text\n" * 5, CODE: "x = 1\n" * 5}


@pytest.mark.parametrize(
    ("paths", "expected"),
    [
        (["README.md", "docs/deep/é a.md"], True),
        ([], False),
        ([DOC, CODE], False),
        (["docs/a.txt"], False),
        ([DOC, "specs/a.md"], False),
    ],
    ids=["documents", "none", "code", "not-markdown", "the-projects-test-path"],
)
def test_document_only_needs_every_path_to_be_markdown_outside_the_test_paths(
    paths: list[str], expected: bool
) -> None:
    config = config_mod.parse('[size]\ntests = ["specs/*"]\n', "test.toml")
    assert checks.document_only(paths, config) is expected


@pytest.mark.parametrize(
    ("files", "removed"),
    [({DOC: "new\n"}, ()), ({}, (DOC,)), ({"docs/é a.md": "new\n"}, ())],
    ids=["edited", "deleted", "space-and-non-ascii"],
)
def test_a_document_only_pr_skips_the_tests_and_the_gate_accepts_it(
    project: Project,
    capfd: pytest.CaptureFixture[str],
    files: dict[str, str],
    removed: tuple[str, ...],
) -> None:
    project.commit(ON_MAIN)
    local(project)
    head = project.open_pr(files, removed)
    base = project.base()

    code, out = run(capfd, str(PR))

    assert code == 0
    assert project.ran() == ["setup", "lint"]
    assert project.github.states()[-1] == (
        "success",
        f"base={base} setup=pass lint=pass test=skipped",
    )
    statuses = tier.fetch_statuses(head)
    assert tier.run_record_failure(statuses[CONTEXT], base, PR) is None
    assert tier.check_failures({}, statuses, base, PR) == []
    for text in (out, checks.log_path(PR).read_text(encoding="utf-8")):
        assert [
            line
            for line in text.lower().splitlines()
            if "only documents" in line and "tests" in line and "not run" in line
        ], text


@pytest.mark.parametrize(
    ("files", "removed"),
    [
        ({DOC: "new\n", CODE: "x = 2\n"}, ()),
        ({"docs/b.md": ON_MAIN[CODE]}, (CODE,)),
        ({DOC: "new\n"}, (CODE,)),
        ({"tests/data/a.md": "new\n"}, ()),
        ({}, ()),
    ],
    ids=["code-too", "code-renamed", "code-deleted", "test-input", "no-paths"],
)
def test_any_other_pr_runs_the_full_tests_and_not_docs_test(
    project: Project,
    capfd: pytest.CaptureFixture[str],
    files: dict[str, str],
    removed: tuple[str, ...],
) -> None:
    project.commit(ON_MAIN)
    local(project, docs_test=step("docs"))
    project.open_pr(files, removed)

    code, _ = run(capfd, str(PR))

    assert code == 0
    assert project.ran() == ["setup", "lint", "test"]
    assert project.github.states()[-1] == (
        "success",
        f"base={project.base()} setup=pass lint=pass test=pass",
    )


def test_changed_paths_that_cant_be_read_run_the_full_tests(
    project: Project, capfd: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    local(project, docs_test=step("docs"))
    project.open_pr({DOC: "new\n"})
    real_run = subprocess.run
    failed: list[Any] = []

    def run_with_a_failing_diff(argv: Any, *args: Any, **kwargs: Any) -> Any:
        result = real_run(argv, *args, **kwargs)
        if "diff" in argv:  # it fails after listing the document
            failed.append(argv)
            result.returncode = 128
        return result

    monkeypatch.setattr(subprocess, "run", run_with_a_failing_diff)

    code, _ = run(capfd, str(PR))

    assert code == 0 and failed
    assert project.ran() == ["setup", "lint", "test"]


def test_a_submodule_change_the_project_ignores_still_runs_the_full_tests(
    project: Project, capfd: pytest.CaptureFixture[str]
) -> None:
    def submodule_at(sha: str) -> None:
        entry = f"160000,{sha},vendor"
        git("update-index", "--add", "--cacheinfo", entry, cwd=project.root)

    submodule_at("a" * 40)
    modules = '[submodule "vendor"]\n\tpath = vendor\n\turl = ./v\n\tignore = all\n'
    project.commit({".gitmodules": modules})
    local(project)
    submodule_at("b" * 40)  # staged, so the PR's commit takes it
    project.open_pr({DOC: "new\n"})

    code, _ = run(capfd, str(PR))

    assert code == 0
    assert project.ran() == ["setup", "lint", "test"]


def test_a_prs_own_docs_test_is_not_used_and_the_full_tests_run(
    project: Project, capfd: pytest.CaptureFixture[str]
) -> None:
    local(project, docs_test=step("docs"))
    own = f"echo from-the-pr >> {shlex.quote(str(project.log))}"
    config = config_text(where="local", lint=own, test=own, docs_test=own)
    project.open_pr({DOC: "new\n", ".factory/config.toml": config})

    code, _ = run(capfd, str(PR))

    assert code == 0
    assert project.ran() == ["setup", "lint", "test"]


def test_docs_test_runs_in_place_of_test_after_the_wrapper(
    project: Project, capfd: pytest.CaptureFixture[str]
) -> None:
    local(project, wrapper="env VIA=wrapped", docs_test="echo docs-$VIA >> {log}")
    project.open_pr({DOC: "new\n"})

    code, _ = run(capfd, str(PR))

    assert code == 0
    assert project.ran() == ["setup", "lint", "docs-wrapped"]
    assert project.github.states()[-1] == (
        "success",
        f"base={project.base()} setup=pass lint=pass docs_test=pass",
    )


@pytest.mark.parametrize(
    ("overrides", "ran", "state", "record"),
    [
        ({"docs_test": "false"}, ["setup", "lint"], "failure", "docs_test=fail"),
        (
            {"docs_test": "sleep 5", "timeout_minutes": 0.01},
            ["setup", "lint"],
            "error",
            "docs_test=error",
        ),
        (
            {"docs_test": step("docs"), "lint": "false"},
            ["setup"],
            "failure",
            "lint=fail",
        ),
        ({"docs_test": step("docs"), "test": ""}, [], "error", "test=error"),
    ],
    ids=["docs-test-fails", "docs-test-times-out", "lint-fails", "no-test-command"],
)
def test_a_document_only_pr_fails_at_the_step_that_didnt_pass(
    project: Project,
    capfd: pytest.CaptureFixture[str],
    overrides: dict[str, Any],
    ran: list[str],
    state: str,
    record: str,
) -> None:
    local(project, **overrides)
    project.open_pr({DOC: "new\n"})

    code, _ = run(capfd, str(PR))

    assert code == 1
    assert project.ran() == ran
    posted, description = project.github.states()[-1]
    passed = [f"{name}=pass" for name in ran]
    assert posted == state
    assert description.split(" | ")[0] == " ".join(
        [f"base={project.base()}", *passed, record]
    )
