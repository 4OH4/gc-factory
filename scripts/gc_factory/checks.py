"""`gc-factory checks [setup | <PR>]`: [checks] lint and test here, setup here, or the
merge check. With `[checks] where = "local"` the merge check merges the PR's head into the
default branch in a new detached worktree, runs setup, lint and test there, and posts the
`gc-factory/checks` status on the head with its run record (decision record 0044); with
"actions" it waits for GitHub's checks and posts nothing.

Every mode reads [checks] from the default branch, never the working tree: `gc-factory` runs
without a prompt and the deny rules don't match its own subprocesses, so only a change the
owner merged may change what it runs. Requirements: Python 3.11+ (standard library); git; gh.
"""

from __future__ import annotations

import argparse
import os
import shlex
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

from . import config as config_mod
from . import gh, provenance, tier
from .config import CHECK_STATUS_CONTEXT, CONFIG_PATH, Config

RECORD_LIMIT = 140  # GitHub's limit on a status description
POLL_SECONDS = 30
GIT_TIMEOUT = 600  # a fetch, worktree or merge; the steps have [checks] timeout_minutes
# Git reads objects as they are, whatever the checkout's replace refs say, so the merge is
# of the commits GitHub has. The merge commit is thrown away: it needs a name, no signing.
GIT = ("git", *config_mod.IGNORE_REPLACE_REFS)
MERGE_SETTINGS = ("-c", "user.name=gc-factory", "-c", "user.email=gc-factory@localhost")
MERGE_SETTINGS += ("-c", "commit.gpgsign=false")
MERGE_FLAGS = ("--quiet", "--no-ff", "--no-edit", "--no-verify")  # no checkout's hooks


def run_record(base: str, results: list[tuple[str, str]]) -> str:
    """The status description: `base=<sha>`, whole, then each `<step>=<result>` that fits
    in GitHub's 140 characters, ending ` ...` when one doesn't."""
    record = f"base={base}"
    steps = [f"{step}={result}" for step, result in results]
    if len(" ".join([record, *steps])) <= RECORD_LIMIT:
        return " ".join([record, *steps])
    for step in steps:
        if len(record) + len(step) + len(" ...") + 1 > RECORD_LIMIT:
            break
        record += f" {step}"
    return f"{record} ..."


def command_argv(command: str, wrapper: str) -> list[str]:
    """A configured command runs through the shell, which may chain steps with `&&`."""
    return [*shlex.split(wrapper), "sh", "-c", command]


_running = (
    False  # a step is running, so SIGTERM only sets `_held` and `_run` stops the step
)
_held = False  # a SIGTERM arrived while it was


def _stop(proc: subprocess.Popen[Any]) -> None:
    """End the step's process group: the step and anything it left running."""
    try:
        os.killpg(proc.pid, signal.SIGKILL)
    except ProcessLookupError:
        pass
    proc.wait()


def _run(argv: list[str], cwd: Path, timeout_s: float) -> tuple[str, str]:
    """Run one step, streaming its output: its outcome and a detail for the step's line."""
    # A SIGTERM that raised inside `subprocess` code could leave its internal lock held
    # and `_stop` waiting for ever, or land before the `try` and leave the step running.
    # So while a step runs `_interrupt` only sets `_held`, and `_run` polls for it.
    global _running, _held
    started = time.monotonic()
    _running, _held = True, False
    try:
        try:
            proc = subprocess.Popen(
                argv, cwd=cwd, stdin=subprocess.DEVNULL, start_new_session=True
            )
        except (
            OSError,
            ValueError,
        ) as err:  # ValueError: e.g. a null byte in the command
            if _held:
                return "interrupted", ""
            return "couldn't start", f"({err})"
        try:
            deadline = started + timeout_s
            while True:
                if _held:
                    return "interrupted", ""
                left = deadline - time.monotonic()
                if left <= 0:
                    return "timed out", f"after {timeout_s / 60:g} minutes"
                try:
                    code = proc.wait(timeout=min(left, 0.1))
                    break
                except subprocess.TimeoutExpired:
                    continue
        finally:
            _stop(proc)
    finally:
        _running = False
    if _held:  # a SIGTERM that came as the step ended is still an interrupt
        return "interrupted", ""
    if code == 0:
        return "passed", f"({time.monotonic() - started:.0f}s)"
    return "failed", f"(exit {code})"


def run_steps(
    steps: list[tuple[str, str]], cwd: Path, wrapper: str, timeout_s: float
) -> tuple[str, str]:
    """Run each (name, command) in order, after the wrapper's words, stopping at the first
    that doesn't pass: ("passed", ""), or ("failed", "lint"), ("timed out", "test") ..."""
    for name, command in steps:
        sys.stdout.flush()
        sys.stderr.flush()
        outcome, detail = _run(command_argv(command, wrapper), cwd, timeout_s)
        print(f"{name}: {outcome} {detail}".rstrip(), flush=True)
        if outcome != "passed":
            return outcome, name
    return "passed", ""


def post_status(repo: str, sha: str, state: str, description: str) -> None:
    """Post the gc-factory/checks status on `sha`. A refused post exits 1 with GitHub's
    message, so nothing reports a result that wasn't posted. From a checkout of the
    project, it posts nothing and exits 2 (decision record 0059)."""
    provenance.refuse_from_checkout(f"posting the {CHECK_STATUS_CONTEXT} status", repo)
    # relies on GH-01 (a commit status can be posted with any write-access token)
    result = gh.run(
        "api",
        f"repos/{repo}/statuses/{sha}",
        *("-X", "POST", "-f", f"state={state}"),
        *("-f", f"context={CHECK_STATUS_CONTEXT}", "-f", f"description={description}"),
    )
    if result.returncode != 0:
        message = result.stderr.strip() or f"exit {result.returncode}"
        sys.exit(f"GitHub refused the {state} {CHECK_STATUS_CONTEXT} status: {message}")


def _git(*args: str, cwd: Path | None = None) -> subprocess.CompletedProcess[str]:
    try:
        return subprocess.run(
            [*GIT, *args],
            cwd=cwd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=GIT_TIMEOUT,
            check=False,
        )
    except subprocess.TimeoutExpired:
        return subprocess.CompletedProcess(args, 1, "", f"timed out: git {args[0]}")


def _missing(name: str, branch: str) -> str:
    return (
        f"no [checks] {name} command in {CONFIG_PATH} on {branch}: set {name} under "
        f"[checks] there, in a PR the owner merges"
    )


def _pr_head(number: int, config: Config) -> str:
    """The PR's head SHA, once the PR is one the check can judge."""
    pr = gh.api(config.repo, f"pulls/{number}")
    head_repo = ((pr.get("head") or {}).get("repo") or {}).get("full_name")
    base = (pr.get("base") or {}).get("ref")
    if pr.get("state") != "open":
        sys.exit(f"PR #{number} is {pr.get('state')}, not open: nothing to check")
    if head_repo != config.repo:
        sys.exit(
            f"PR #{number}'s head is in {head_repo or 'a deleted repository'}, another "
            f"repository (a fork): the merge check runs only branches of {config.repo}"
        )
    if base != config.default_branch:
        sys.exit(
            f"PR #{number}'s base is {base}, not {config.default_branch}: the merge "
            "check tests a PR merged with the default branch"
        )
    return str(pr["head"]["sha"])


def _fetch(number: int, head: str, branch: str) -> str:
    """Fetch the default branch and the PR; the branch's commit. Exits if the PR moved."""
    ref = f"refs/remotes/origin/{branch}"
    # the PR's own ref, not FETCH_HEAD, which another fetch in this checkout can overwrite
    pr_ref = f"refs/gc-factory/pr-{number}"
    # relies on GH-10 (refs/pull/<N>/head can be fetched from origin and is the PR's head)
    for refspec in (
        f"+refs/heads/{branch}:{ref}",
        f"+refs/pull/{number}/head:{pr_ref}",
    ):
        fetched = _git("fetch", "--quiet", "origin", refspec)
        if fetched.returncode != 0:
            sys.exit(f"git fetch origin {refspec} failed: {fetched.stderr.strip()}")
    fetched_head = _git("rev-parse", "--verify", f"{pr_ref}^{{commit}}").stdout.strip()
    if fetched_head != head:
        sys.exit(
            f"PR #{number} moved during the check (GitHub says {head[:7]}, the fetch "
            f"gave {fetched_head[:7]}): run it again"
        )
    return _git("rev-parse", "--verify", f"{ref}^{{commit}}").stdout.strip()


def _merge_and_run(
    tree: Path, head: str, base: str, steps: list[tuple[str, str]], config: Config
) -> tuple[str, str]:
    """Merge the head into the base in a new detached worktree at `tree`, then run the
    steps there: run_steps's answer, or ("failed", "merge")."""
    added = _git("worktree", "add", "--quiet", "--detach", str(tree), base)
    merged = added
    if added.returncode == 0:
        merged = _git(*MERGE_SETTINGS, "merge", *MERGE_FLAGS, head, cwd=tree)
    if merged.returncode != 0:
        print(f"{merged.stdout}{merged.stderr}".strip(), file=sys.stderr)
        print("merge: failed", flush=True)
        return "failed", "merge"
    timeout_s = float(config.get("checks", "timeout_minutes")) * 60
    setup = [s for s in steps if s[0] == "setup"]
    outcome, step = run_steps(setup, tree, "", timeout_s)
    if outcome == "passed":
        wrapper = config.get("checks", "wrapper")
        rest = [s for s in steps if s[0] != "setup"]
        outcome, step = run_steps(rest, tree, wrapper, timeout_s)
    return outcome, step


def _ending(
    names: list[str], outcome: str, step: str
) -> tuple[str, list[tuple[str, str]]]:
    """The status's state and the run record's steps: each step run, in order. A step that
    failed is "fail"; anything else that ended the run (a timeout, an interrupt, a step
    that couldn't start, the merge) is "error". Steps not run are left out."""
    if outcome == "passed" and not step:
        return "success", [(n, "pass") for n in names]
    if step == "merge":
        return "error", [("merge", "error")]
    ran = [(n, "pass") for n in names[: names.index(step)]]
    if outcome == "failed":
        return "failure", [*ran, (step, "fail")]
    return "error", [*ran, (step, "error")]


def _interrupt(signum: int, frame: Any) -> None:
    global _held
    if _running:  # `_run` notices this within 0.1 s and stops the step
        _held = True
        return
    raise KeyboardInterrupt


def merge_check(number: int, config: Config) -> int:
    """Local mode: the merge check for PR `number`, posted on its head; the exit code."""
    repo, branch = config.repo, config.default_branch
    head = _pr_head(number, config)
    base = _fetch(number, head, branch)
    where = f"at {head[:7]} with {branch} at {base[:7]}"
    status = tier.fetch_statuses(head).get(CHECK_STATUS_CONTEXT)
    if tier.run_record_failure(status, base, number) is None:  # passed at this base
        print(f"merge check: passed {where} (already run)")
        return 0
    # An empty setup is skipped; an empty lint or test is an error, never a pass.
    commands = [(n, config.get("checks", n).strip()) for n in ("setup", "lint", "test")]
    if missing := next((n for n, c in commands[1:] if not c), None):
        post_status(repo, head, "error", run_record(base, [(missing, "error")]))
        print(_missing(missing, branch), file=sys.stderr)
        print(f"merge check: no {missing} command {where}")
        return 1
    steps = [(n, c) for n, c in commands if c]
    post_status(repo, head, "pending", run_record(base, []))
    made = Path(tempfile.mkdtemp(prefix="gc-factory-checks-"))
    tree = made / (config_mod.repo_root() or Path.cwd()).name
    try:
        try:
            outcome, step = _merge_and_run(tree, head, base, steps, config)
        except KeyboardInterrupt:  # outside a step: the run couldn't finish
            outcome, step = "interrupted", "merge"
        state, results = _ending([n for n, _ in steps], outcome, step)
        post_status(repo, head, state, run_record(base, results))
    finally:
        shutil.rmtree(made, ignore_errors=True)
        _git("worktree", "prune")
    if outcome == "passed":
        print(f"merge check: passed {where}")
        return 0
    print(f"merge check: {step} {outcome} {where}")
    return 1


def _failing(checks: dict[str, str], statuses: dict[str, tier.CommitStatus]) -> str:
    for name, state in sorted(checks.items()):
        if state != "success" and state not in tier.CI_PENDING:
            return f"check '{name}' is {state}"
    for name, status in sorted(statuses.items()):
        if status.state != "success" and status.state not in tier.CI_PENDING:
            return f"commit status '{name}' is {status.state}"
    return next(iter(tier.check_failures(checks, statuses)), "checks are failing")


def wait_for_actions(number: int, config: Config) -> int:
    """Actions mode: wait for GitHub's checks on the PR's head; the exit code."""
    head = _pr_head(number, config)
    limit = float(config.get("checks", "timeout_minutes"))
    deadline = time.monotonic() + limit * 60
    shown: set[str] = set()
    while True:
        checks, statuses = tier.fetch_checks(head), tier.fetch_statuses(head)
        state = tier.ci_state(checks, statuses)
        settled = {**checks, **{n: s.state for n, s in statuses.items()}}
        for name, value in sorted(settled.items()):
            if name not in shown and value not in tier.CI_PENDING:
                print(f"{name}: {value}", flush=True)
                shown.add(name)
        if state != "running" or time.monotonic() >= deadline:
            break
        time.sleep(POLL_SECONDS)
    if state == "green":
        print(f"merge check: GitHub checks green at {head[:7]}")
        return 0
    if state == "running":
        print(f"merge check: still running after {limit:g} minutes")
        return 1
    print(f"merge check: GitHub {_failing(checks, statuses)} at {head[:7]}")
    return 1


def run_here(config: Config, names: tuple[str, ...]) -> int:
    """Run these [checks] commands in the current checkout; posts nothing."""
    commands = [(n, config.get("checks", n).strip()) for n in names]
    if names == ("setup",) and not commands[0][1]:
        print("no [checks] setup command; nothing to do")
        return 0
    if missing := next((n for n, c in commands if not c), None):
        sys.exit(_missing(missing, config.default_branch))
    wrapper = "" if names == ("setup",) else config.get("checks", "wrapper")
    timeout_s = float(config.get("checks", "timeout_minutes")) * 60
    root = config_mod.repo_root() or Path.cwd()
    outcome, step = run_steps(commands, root, wrapper, timeout_s)
    if names != ("setup",):
        print(
            "checks: passed" if outcome == "passed" else f"checks: {outcome} at {step}"
        )
    return 0 if outcome == "passed" else 1


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        prog="gc-factory checks",
        description="Run [checks] lint and test here, or setup, or a PR's merge check "
        "(where [checks] where says), with the default branch's .factory/config.toml.",
    )
    parser.add_argument("target", nargs="?", help="'setup', or a PR number")
    args = parser.parse_args(argv)
    target = (args.target or "").lstrip("#")
    if target and target != "setup" and not target.isdigit():
        parser.error(f"expected 'setup' or a PR number, not {args.target!r}")
    try:
        config = config_mod.load_for_gate()
    except config_mod.ConfigError as err:
        sys.exit(config_mod.gate_error(err))
    for warning in config.warnings:
        print(f"warning: {warning}", file=sys.stderr)
    tier.use_config(config)
    # A SIGTERM interrupts the step, which stops the step's process group, in every mode.
    previous = signal.signal(signal.SIGTERM, _interrupt)
    try:
        if not target:
            sys.exit(run_here(config, ("lint", "test")))
        if target == "setup":
            sys.exit(run_here(config, ("setup",)))
        local = config.get("checks", "where") == "local"
        sys.exit((merge_check if local else wait_for_actions)(int(target), config))
    finally:
        signal.signal(signal.SIGTERM, previous)
