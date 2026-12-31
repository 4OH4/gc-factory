"""`gc-factory checks [setup | <PR> [--log]]`: [checks] lint and test here, setup here, or the
merge check. With `[checks] where = "local"` the merge check merges the PR's head into the
default branch in a new detached worktree, runs setup, lint and test there, and posts the
`gc-factory/checks` status on the head with its run record (decision record 0044); with
"actions" it waits for GitHub's checks and posts nothing. The local merge check also keeps
its output in a log per PR, which `--log` prints, and says why a step didn't pass: the failing
test or the output's last line, or that the step was cut off (decision record 0084). A PR
that changes only documents runs `[checks] docs_test` in place of the tests, or no tests
when that is empty (decision record 0086).

Every mode reads [checks] from the default branch, never the working tree: `gc-factory` runs
without a prompt and the deny rules don't match its own subprocesses, so only a change the
owner merged may change what it runs. Requirements: Python 3.11+ (standard library); git; gh.
"""

from __future__ import annotations

import argparse
import os
import re
import shlex
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import IO, Any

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
CUT_OFF = ("timed out", "interrupted", "killed")  # the step didn't get to finish
# endings whose posted status gives no reason: GitHub gets the run record alone
UNPOSTED = ("interrupted", "couldn't start")
LOG_KEPT_DAYS = 14  # how long another PR's log stays
LOG_SHOWN_LINES = 200  # what `--log` prints
READ_BYTES = 1_000_000  # the most read from the end of a log or of a step's output
REASON_LIMIT = 300  # characters of a failure's reason, its end kept
# Terminal escapes: control sequences (colours), operating system commands, the rest.
ESCAPE_RE = re.compile(
    r"\x1b(?:\[[0-?]*[ -/]*[@-~]|\][^\x07\x1b]*(?:\x07|\x1b\\)?|[ -/]*[0-~])"
)
SUMMARY_RE = re.compile(r"=+ short test summary info =+")  # pytest's heading


def run_record(base: str, results: list[tuple[str, str]], reason: str = "") -> str:
    """The status description: `base=<sha>`, whole, then each `<step>=<result>` that fits
    in GitHub's 140 characters, ending ` ...` when one doesn't. A `reason` follows ` | ` in
    what room is left, keeping its end, where a test's name is."""
    record = _steps_record(base, results)
    # GitHub refuses a description with characters beyond the Basic Multilingual Plane
    reason = "".join(c for c in reason if ord(c) <= 0xFFFF)
    room = RECORD_LIMIT - len(record) - len(" | ")
    if not reason or room <= len("..."):
        return record
    return f"{record} | {_keep_end(reason, room)}"


def _keep_end(text: str, limit: int) -> str:
    return text if len(text) <= limit else f"...{text[len('...') - limit :]}"


def _steps_record(base: str, results: list[tuple[str, str]]) -> str:
    record = f"base={base}"
    steps = [f"{step}={result}" for step, result in results]
    if len(" ".join([record, *steps])) <= RECORD_LIMIT:
        return " ".join([record, *steps])
    for step in steps:
        if len(record) + len(step) + len(" ...") + 1 > RECORD_LIMIT:
            break
        record += f" {step}"
    return f"{record} ..."


def failure_reason(output: str) -> str:
    """Why a step failed, from its output: the first test on a FAILED or ERROR line of
    pytest's last short summary, with how many more there are; without one, the last
    non-empty line. Plain text; empty when there is no output."""
    lines = [
        "".join(c for c in line.replace("\t", " ") if c.isprintable()).strip()
        for line in ESCAPE_RE.sub("", output).splitlines()
    ]
    headings = [i for i, line in enumerate(lines) if SUMMARY_RE.fullmatch(line)]
    failed = [
        line.split(" ", 1)[1].split(" - ")[0]
        for line in (lines[headings[-1] + 1 :] if headings else [])
        if line.startswith(("FAILED ", "ERROR "))
    ]
    if not failed:
        return _keep_end(next((ln for ln in reversed(lines) if ln), ""), REASON_LIMIT)
    more = f" (and {len(failed) - 1} more)" if len(failed) > 1 else ""
    return _keep_end(f"{failed[0]}{more}", REASON_LIMIT)


def log_path(number: int, cwd: Path | None = None) -> Path:
    """The merge check's log for PR `number`, in the git directory every worktree shares."""
    result = config_mod.git(
        "rev-parse", "--path-format=absolute", "--git-common-dir", cwd=cwd
    )
    if result.returncode != 0:
        sys.exit("not in a git repository: the merge check's logs are in its directory")
    directory = Path(result.stdout.strip()) / "gc-factory" / "checks"
    return directory / f"pr-{number}.log"


class _Log:
    """A file the steps write their output straight to (no pipe, which a process a step
    leaves behind could hold open); `copy` shows what is new on file descriptor 1. Once it
    can't be written, `fd` is None and the steps run without it."""

    def __init__(self, file: IO[bytes]) -> None:
        self.file = file  # unbuffered, for reading and appending
        self.fd: int | None = file.fileno()
        self.shown = 0  # how far `copy` has got

    def _size(self) -> int:
        return os.fstat(self.file.fileno()).st_size

    def line(self, text: str) -> None:
        """Append `text` as a line of its own."""
        if self.fd is None:
            return
        try:
            size = self._size()
            if size and os.pread(self.fd, 1, size - 1) != b"\n":
                text = f"\n{text}"
            data = f"{text}\n".encode("utf-8", "replace")
            while data:
                data = data[os.write(self.fd, data) :]
        except OSError as err:
            _warn_no_log(err)
            self.close()

    def heading(self, name: str) -> int:
        """Start a step: its heading, and where its output begins."""
        self.line(f"=== {name} ===")
        self.shown = 0 if self.fd is None else self._size()
        return self.shown

    def copy(self) -> None:
        if self.fd is None:
            return
        try:
            end = self._size()
            while self.shown < end:
                chunk = os.pread(self.fd, min(end - self.shown, 65536), self.shown)
                if not chunk:
                    break
                left = chunk
                while left:
                    left = left[os.write(1, left) :]
                self.shown += len(chunk)
        except OSError:
            pass  # nobody can be shown it; the file still has it

    def read(self, start: int) -> str:
        """The output from `start`, or its end when it is large."""
        if self.fd is None:
            return ""
        size = self._size()
        begin = max(start, size - READ_BYTES)
        data = os.pread(self.fd, max(size - begin, 0), begin)
        return data.decode("utf-8", "replace")

    def close(self) -> None:
        self.fd = None
        self.file.close()


def _warn_no_log(err: OSError) -> None:
    print(
        f"warning: can't write the check's output to a file ({err}): running without it",
        file=sys.stderr,
        flush=True,
    )


def _drop_old_logs(directory: Path) -> None:
    oldest = time.time() - LOG_KEPT_DAYS * 86400
    for old in directory.glob("pr-*.log"):
        try:
            if old.stat().st_mtime < oldest:
                old.unlink()
        except OSError:
            pass  # another check removed it, or it isn't ours to remove


def _new_log(path: Path | None) -> _Log | None:
    """A new log at `path`, replacing the one there, or a temporary file that keeps
    nothing; None, with a warning, when it can't be made."""
    try:
        if path is None:
            return _Log(tempfile.TemporaryFile(buffering=0))
        path.parent.mkdir(parents=True, exist_ok=True)
        path.unlink(missing_ok=True)
        _drop_old_logs(path.parent)
        return _Log(path.open("a+b", buffering=0))
    except OSError as err:
        _warn_no_log(err)
        return None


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


def _run(
    argv: list[str], cwd: Path, timeout_s: float, log: _Log | None = None
) -> tuple[str, str]:
    """Run one step, showing its output as it runs, through `log` when there is one: its
    outcome and a detail for the step's line."""
    # A SIGTERM that raised inside `subprocess` code could leave its internal lock held
    # and `_stop` waiting for ever, or land before the `try` and leave the step running.
    # So while a step runs `_interrupt` only sets `_held`, and `_run` polls for it.
    global _running, _held
    started = time.monotonic()
    _running, _held = True, False
    try:
        try:
            out = log.fd if log else None  # None: inherited, straight to the screen
            proc = subprocess.Popen(
                argv,
                cwd=cwd,
                stdin=subprocess.DEVNULL,
                stdout=out,
                stderr=out,
                start_new_session=True,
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
                    if log:
                        log.copy()
        finally:
            _stop(proc)
            if log:
                log.copy()
    finally:
        _running = False
    if _held:  # a SIGTERM that came as the step ended is still an interrupt
        return "interrupted", ""
    if code == 0:
        return "passed", f"({time.monotonic() - started:.0f}s)"
    # a shell, or a wrapper, reports a command killed by signal N as exit 128 + N
    if code < 0 or code in (128 + signal.SIGKILL, 128 + signal.SIGTERM):
        return "killed", f"by signal {-code if code < 0 else code - 128}"
    return "failed", f"(exit {code})"


def run_steps(
    steps: list[tuple[str, str]],
    cwd: Path,
    wrapper: str,
    timeout_s: float,
    log: _Log | None = None,
) -> tuple[str, str, str]:
    """Run each (name, command) in order, after the wrapper's words, stopping at the first
    that doesn't pass and leaving out one with no command: ("passed", "", ""), or the
    outcome, the step and why, such as ("failed", "lint", <failure_reason>) or
    ("killed", "test", "cut off (...)")."""
    for name, command in steps:
        if not command:
            continue
        sys.stdout.flush()
        sys.stderr.flush()
        begin = log.heading(name) if log else 0
        outcome, detail = _run(command_argv(command, wrapper), cwd, timeout_s, log)
        line = f"{name}: {outcome} {detail}".rstrip()
        reason = ""
        if outcome == "failed" and log:
            reason = failure_reason(log.read(begin))
        elif outcome in CUT_OFF:
            why = f"killed {detail}" if outcome == "killed" else detail or outcome
            reason = f"cut off ({why})"
        elif outcome == "couldn't start":
            reason = failure_reason(detail[1:-1])
        if log:
            log.line(line)
        print(line, flush=True)
        if outcome != "passed":
            return outcome, name, reason
    return "passed", "", ""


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


def document_only(paths: list[str], config: Config) -> bool:
    """True when every path is a Markdown file outside the project's test paths ([size]
    tests), where one may be a test's input. False for no paths."""
    tests = config.get("size", "tests")
    return bool(paths) and all(
        config_mod.matches(p, ["*.md"]) and not config_mod.matches(p, tests)
        for p in paths
    )


def _changed_paths(tree: Path, base: str) -> list[str]:
    """The paths the merge in `tree` changes from `base`, a renamed file under both names;
    empty when they can't be read, which `document_only` takes as not documents."""
    # a base whose .gitmodules says `ignore` would hide a submodule's change
    flags = ("--name-only", "--no-renames", "--ignore-submodules=none", "-z")
    diff = _git("diff", *flags, base, "HEAD", cwd=tree)
    if diff.returncode != 0:
        return []
    return [path for path in diff.stdout.split("\0") if path]


def _light_steps(
    steps: list[tuple[str, str]], config: Config, log: _Log | None
) -> list[tuple[str, str]]:
    """The steps for a PR that changes only documents: [checks] docs_test in place of the
    tests, or the tests with no command, which skips them. Says so on screen and in the log."""
    command = config.get("checks", "docs_test").strip()
    line = "only documents changed: the full tests are not run"
    if command:
        line += ", [checks] docs_test runs instead"
    print(line, flush=True)
    if log:
        log.line(line)
    light = ("docs_test", command) if command else ("test", "")
    return [light if step[0] == "test" else step for step in steps]


def _merge_and_run(
    tree: Path,
    head: str,
    base: str,
    steps: list[tuple[str, str]],
    config: Config,
    log: _Log | None,
) -> tuple[tuple[str, str, str], list[tuple[str, str]]]:
    """Merge the head into the base in a new detached worktree at `tree`, then run the
    steps there, or the light ones when only documents changed: run_steps's answer, or
    ("failed", "merge", ""), and the steps it was for."""
    added = _git("worktree", "add", "--quiet", "--detach", str(tree), base)
    merged = added
    if added.returncode == 0:
        merged = _git(*MERGE_SETTINGS, "merge", *MERGE_FLAGS, head, cwd=tree)
    if merged.returncode != 0:
        message = f"{merged.stdout}{merged.stderr}".strip()
        print(message, file=sys.stderr)
        print("merge: failed", flush=True)
        if log:
            log.line(f"=== merge ===\n{message}\nmerge: failed")
        return ("failed", "merge", ""), steps
    if document_only(_changed_paths(tree, base), config):
        steps = _light_steps(steps, config, log)
    timeout_s = float(config.get("checks", "timeout_minutes")) * 60
    setup = [s for s in steps if s[0] == "setup"]
    result = run_steps(setup, tree, "", timeout_s, log)
    if result[0] == "passed":
        wrapper = config.get("checks", "wrapper")
        rest = [s for s in steps if s[0] != "setup"]
        result = run_steps(rest, tree, wrapper, timeout_s, log)
    return result, steps


def _ending(
    steps: list[tuple[str, str]], outcome: str, step: str
) -> tuple[str, list[tuple[str, str]]]:
    """The status's state and the run record's steps: each step run, in order. A step that
    failed is "fail"; anything else that ended the run (a timeout, an interrupt, a kill, a
    step that couldn't start, the merge) is "error". A step with no command is "skipped"
    once those before it passed. Other steps not run are left out."""
    results = [(n, "pass" if command else "skipped") for n, command in steps]
    if outcome == "passed" and not step:
        return "success", results
    if step == "merge":
        return "error", [("merge", "error")]
    ran = results[: [n for n, _ in steps].index(step)]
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
    header = f"merge check: PR #{number}, head {head}, {branch} at {base}"
    # An empty setup is skipped; an empty lint or test is an error, never a pass.
    commands = [(n, config.get("checks", n).strip()) for n in ("setup", "lint", "test")]
    if missing := next((n for n, c in commands[1:] if not c), None):
        post_status(repo, head, "error", run_record(base, [(missing, "error")]))
        print(_missing(missing, branch), file=sys.stderr)
        if log := _new_log(log_path(number)):
            log.line(f"{header}\n{_missing(missing, branch)}")
            log.close()
        print(f"merge check: no {missing} command {where}")
        return 1
    steps = [(n, c) for n, c in commands if c]
    post_status(repo, head, "pending", run_record(base, []))
    made = Path(tempfile.mkdtemp(prefix="gc-factory-checks-"))
    tree = made / (config_mod.repo_root() or Path.cwd()).name
    log, kept = None, False
    try:
        if log := _new_log(log_path(number)):
            log.line(header)
        try:
            result, steps = _merge_and_run(tree, head, base, steps, config, log)
            outcome, step, reason = result
        except KeyboardInterrupt:  # outside a step: the run couldn't finish
            outcome, step, reason = "interrupted", "merge", ""
        state, results = _ending(steps, outcome, step)
        posted = "" if outcome in UNPOSTED else reason
        post_status(repo, head, state, run_record(base, results, posted))
    finally:
        if log:
            kept = log.fd is not None
            log.close()
        shutil.rmtree(made, ignore_errors=True)
        _git("worktree", "prune")
    if outcome == "passed":
        print(f"merge check: passed {where}")
        return 0
    if outcome in CUT_OFF:
        ended = f"{step} {reason or f'cut off ({outcome})'} {where}"
    else:
        ended = f"{step} {outcome} {where}" + (f": {reason}" if reason else "")
    if kept and (reason or step == "merge"):
        ended += f"; output: gc-factory checks {number} --log"
    print(f"merge check: {ended}")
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
    log = _new_log(None)
    try:
        outcome, step, _ = run_steps(commands, root, wrapper, timeout_s, log)
    finally:
        if log:
            log.close()
    if names != ("setup",):
        print(
            "checks: passed" if outcome == "passed" else f"checks: {outcome} at {step}"
        )
    return 0 if outcome == "passed" else 1


def show_log(number: int) -> None:
    """Print the end of PR `number`'s merge check log. Runs, fetches and posts nothing."""
    path = log_path(number)
    try:
        with path.open("rb") as file:
            file.seek(max(os.fstat(file.fileno()).st_size - READ_BYTES, 0))
            text = file.read().decode("utf-8", "replace")
    except OSError as err:
        sys.exit(
            f"no merge check log for PR #{number} ({err.strerror}: {path}): "
            f"`gc-factory checks {number}` writes one in local mode when it runs"
        )
    print("\n".join(text.removesuffix("\n").split("\n")[-LOG_SHOWN_LINES:]))


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        prog="gc-factory checks",
        description="Run [checks] lint and test here, or setup, or a PR's merge check "
        "(where [checks] where says), with the default branch's .factory/config.toml.",
    )
    parser.add_argument("target", nargs="?", help="'setup', or a PR number")
    parser.add_argument(
        "--log", action="store_true", help="print a PR's kept merge check output"
    )
    args = parser.parse_args(argv)
    target = (args.target or "").lstrip("#")
    if target and target != "setup" and not target.isdigit():
        parser.error(f"expected 'setup' or a PR number, not {args.target!r}")
    if args.log:  # before the config is read, which fetches
        if not target.isdigit():
            parser.error("--log needs a PR number")
        show_log(int(target))
        return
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
