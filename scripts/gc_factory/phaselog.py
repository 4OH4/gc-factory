"""The lead's Phase Log, the same way in both tracking modes.

  gc-factory log show [--phase N]            # the curated summary and the raw notes
  gc-factory log note "text" [--phase N]     # add a raw note, at the moment it happens
  gc-factory log note --file note.md
  gc-factory log write --file body.md        # replace the curated summary (the lead only)
  gc-factory log where [--phase N]           # where the log lives, for links
  gc-factory phase                           # the current phase, from docs/PROJECT_PLAN.md

The log has a curated summary (What's new, Decisions to confirm, Friction, Proposed process
changes, Follow-ups), which only the lead rewrites, and raw notes, which anyone may add,
including the human. The milestone report is written from it.

github mode: one issue titled "Phase N log". The body is the summary, the comments are the
notes. Updates need no PR and can't conflict with other work.

backlog mode: a file `phase-N.md` on the branch `factory-log`, written only by the lead and
pushed straight to that branch (never to the default branch). The summary sits above a
`## Notes` heading and notes are appended below it. Like the issue, updates need no PR and
can't conflict with work branches. The human reads it on GitHub, or with `log show`.
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

from . import config as config_mod
from . import gh
from .config import Config

LOG_BRANCH = "factory-log"
NOTES_HEADING = "## Notes"
PHASE_HEADING_RE = re.compile(r"^#{2,4}[^\S\n]+Phase[^\S\n]+(\d+)\b[^\n]*$", re.MULTILINE)
# "done" must be the status itself, the first word after the colon: `**Status:** done.` or
# `**Status (2026-10-17): done, go.**`, never `**Status:** not done yet`.
DONE_RE = re.compile(
    r"^[^\S\n]*[-*]?[^\S\n]*\*\*Status\b[^:\n]*:(?:\*\*)?[^\S\n]*(?:\*\*)?done\b",
    re.IGNORECASE | re.MULTILINE,
)
SKELETON = """# Phase {n} log

## What's new

## Decisions to confirm

## Friction

## Proposed process changes

## Follow-ups
"""


# --- The current phase ----------------------------------------------------------------


def phases(plan: str) -> list[tuple[int, bool]]:
    """Each phase in the plan with whether its Status line says done, in order."""
    found = list(PHASE_HEADING_RE.finditer(plan))
    result = []
    for i, heading in enumerate(found):
        end = found[i + 1].start() if i + 1 < len(found) else len(plan)
        section = plan[heading.end() : end]
        # A phase's section ends at the next heading of the same or a higher level.
        level = len(heading.group(0)) - len(heading.group(0).lstrip("#"))
        stop = re.search(rf"^#{{1,{level}}}[^#]", section, re.MULTILINE)
        if stop:
            section = section[: stop.start()]
        result.append((int(heading.group(1)), bool(DONE_RE.search(section))))
    return result


def current_phase(plan: str) -> int | None:
    """The first phase after the last one marked done, or None if the plan has no phases."""
    listed = phases(plan)
    if not listed:
        return None
    done = [n for n, is_done in listed if is_done]
    after = [n for n, _ in listed if not done or n > max(done)]
    return after[0] if after else None


def read_plan(config: Config) -> str:
    root = config_mod.repo_root()
    path = (root / config.doc("plan")) if root else Path(config.doc("plan"))
    try:
        return path.read_text(encoding="utf-8")
    except OSError:
        sys.exit(f"can't read {config.doc('plan')}")


def phase_or_current(config: Config, phase: int | None) -> int:
    if phase is not None:
        return phase
    found = current_phase(read_plan(config))
    if found is None:
        sys.exit(f"no current phase: {config.doc('plan')} lists no phase that isn't done")
    return found


# --- github mode: an issue ---------------------------------------------------------------


def title(phase: int) -> str:
    return f"Phase {phase} log"


LOG_TITLE_RE = re.compile(r"phase (\d+) log")


def is_log_issue(issue: dict) -> bool:
    """True if this is a Phase Log issue: its title, stripped, is `Phase <n> log` in any case.
    By title, because the log issues carry no label (`ensure_issue` creates them without)."""
    return LOG_TITLE_RE.fullmatch((issue.get("title") or "").strip().lower()) is not None


def find_issue(config: Config, phase: int) -> dict | None:
    wanted = title(phase).lower()
    for issue in gh.api(config.repo, "issues?state=all&per_page=100", paginate=True):
        login = ((issue.get("user") or {}).get("login") or "").lower()
        if "pull_request" in issue or login != config.owner.lower():
            continue
        if is_log_issue(issue) and (issue.get("title") or "").strip().lower() == wanted:
            return issue
    return None


def ensure_issue(config: Config, phase: int) -> dict:
    issue = find_issue(config, phase)
    if issue is not None:
        return issue
    created = gh.api(
        config.repo, "issues", "-X", "POST", "-f", f"title={title(phase)}",
        "-f", f"body={SKELETON.format(n=phase)}",
    )
    print(f"created {created['html_url']}", file=sys.stderr)
    return created


# --- backlog mode: a file on the log branch ---------------------------------------------


def git_ok(*args: str, input_text: str | None = None) -> str:
    result = subprocess.run(
        ["git", *args], input=input_text, capture_output=True, text=True,
        encoding="utf-8", timeout=config_mod.TIMEOUT, check=False,
    )
    if result.returncode != 0:
        sys.exit(f"failed: git {' '.join(args)}\n{result.stderr.strip()}")
    return result.stdout.strip()


def read_branch_file(name: str) -> tuple[str | None, str | None]:
    """The file's text on origin/factory-log and that branch's head, or Nones."""
    config_mod.git("fetch", "--quiet", "origin", LOG_BRANCH)
    head = config_mod.git("rev-parse", "--verify", "--quiet", f"refs/remotes/origin/{LOG_BRANCH}")
    if head.returncode != 0:
        return None, None
    sha = head.stdout.strip()
    shown = config_mod.git("show", f"{sha}:{name}")
    return (shown.stdout if shown.returncode == 0 else None), sha


def write_branch_file(name: str, text: str, message: str, parent: str | None) -> None:
    """Commit one file to the log branch without a checkout, and push it there.

    Plumbing only, so the lead's working tree and index are never touched.
    """
    blob = git_ok("hash-object", "-w", "--stdin", input_text=text)
    entries = []
    if parent:
        for line in git_ok("ls-tree", parent).splitlines():
            if not line.endswith(f"\t{name}"):
                entries.append(line)
    entries.append(f"100644 blob {blob}\t{name}")
    tree = git_ok("mktree", input_text="\n".join(entries) + "\n")
    args = ["commit-tree", tree, "-m", message]
    if parent:
        args[2:2] = ["-p", parent]
    commit = git_ok(*args)
    pushed = config_mod.git("push", "--quiet", "origin", f"{commit}:refs/heads/{LOG_BRANCH}")
    if pushed.returncode != 0:
        sys.exit(
            f"push to {LOG_BRANCH} refused (someone else wrote the log?): run the command again\n"
            f"{pushed.stderr.strip()}"
        )


def split_notes(text: str) -> tuple[str, str]:
    """(summary, notes) of a log file."""
    index = text.find(f"\n{NOTES_HEADING}\n")
    if index < 0:
        return text.rstrip() + "\n", ""
    return text[: index + 1], text[index + len(NOTES_HEADING) + 2 :]


def join_notes(summary: str, notes: str) -> str:
    return f"{summary.rstrip()}\n\n{NOTES_HEADING}\n\n{notes.strip()}\n".replace("\n\n\n", "\n\n")


def stamp() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")


# --- Commands -------------------------------------------------------------------------


def read_text_arg(args: argparse.Namespace) -> str:
    if getattr(args, "file", None):
        return Path(args.file).read_text(encoding="utf-8")
    if getattr(args, "text", None):
        return str(args.text)
    sys.exit("give the text, or --file")


def cmd_show(config: Config, phase: int) -> None:
    if config.tracking == "backlog":
        text, _ = read_branch_file(f"phase-{phase}.md")
        print(text if text is not None else f"no log for phase {phase} yet")
        return
    issue = find_issue(config, phase)
    if issue is None:
        print(f"no '{title(phase)}' issue yet")
        return
    print(f"{issue['html_url']}\n\n{issue.get('body') or ''}")
    comments = gh.api(config.repo, f"issues/{issue['number']}/comments?per_page=100", paginate=True)
    owner = config.owner.lower()
    for c in comments:
        if ((c.get("user") or {}).get("login") or "").lower() == owner:
            print(f"\n--- note, {c['created_at']}\n{c.get('body') or ''}")


def cmd_note(config: Config, phase: int, text: str) -> None:
    if config.tracking == "backlog":
        name = f"phase-{phase}.md"
        current, parent = read_branch_file(name)
        summary, notes = split_notes(current or SKELETON.format(n=phase))
        notes = f"{notes.rstrip()}\n\n### {stamp()}\n\n{text.strip()}\n"
        write_branch_file(name, join_notes(summary, notes), f"log: note on phase {phase}", parent)
        print(f"noted in {LOG_BRANCH}:{name}")
        return
    issue = ensure_issue(config, phase)
    gh.api(config.repo, f"issues/{issue['number']}/comments", "-X", "POST", "-f", f"body={text}")
    print(f"noted on {issue['html_url']}")


def cmd_write(config: Config, phase: int, text: str) -> None:
    if config.tracking == "backlog":
        name = f"phase-{phase}.md"
        current, parent = read_branch_file(name)
        _, notes = split_notes(current or "")
        write_branch_file(name, join_notes(text, notes), f"log: curate phase {phase}", parent)
        print(f"summary rewritten in {LOG_BRANCH}:{name}")
        return
    issue = ensure_issue(config, phase)
    gh.api(config.repo, f"issues/{issue['number']}", "-X", "PATCH", "-f", f"body={text}")
    print(f"summary rewritten on {issue['html_url']}")


def cmd_where(config: Config, phase: int) -> None:
    if config.tracking == "backlog":
        print(f"https://github.com/{config.repo}/blob/{LOG_BRANCH}/phase-{phase}.md")
        return
    issue = find_issue(config, phase)
    print(issue["html_url"] if issue else f"no '{title(phase)}' issue yet")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="gc-factory log", description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    for name, help_text in (("show", "print the log"), ("where", "print the log's URL")):
        p = sub.add_parser(name, help=help_text)
        p.add_argument("--phase", type=int)
    p_note = sub.add_parser("note", help="add a raw note")
    p_note.add_argument("text", nargs="?")
    p_note.add_argument("--file")
    p_note.add_argument("--phase", type=int)
    p_write = sub.add_parser("write", help="replace the curated summary (the lead only)")
    p_write.add_argument("--file", required=True)
    p_write.add_argument("--phase", type=int)
    return parser


def main(argv: list[str] | None = None) -> None:
    args = build_parser().parse_args(argv)
    config = config_mod.load()
    if config.tracking == "github" and not config.owner:
        sys.exit("no owner login: set [project] owner in .factory/config.toml")
    phase = phase_or_current(config, args.phase)
    if args.command == "show":
        cmd_show(config, phase)
    elif args.command == "where":
        cmd_where(config, phase)
    elif args.command == "note":
        cmd_note(config, phase, read_text_arg(args))
    else:
        cmd_write(config, phase, read_text_arg(args))


def phase_main(argv: list[str] | None = None) -> None:
    argparse.ArgumentParser(prog="gc-factory phase",
                            description="Print the current phase number.").parse_args(argv)
    config = config_mod.load()
    found = current_phase(read_plan(config))
    print(found if found is not None else "none: every phase in the plan is done")
