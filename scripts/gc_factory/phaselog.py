"""The lead's Phase Log.

  gc-factory log show [--phase N]            # the curated summary and the raw notes
  gc-factory log note "text" [--phase N]     # add a raw note, at the moment it happens
  gc-factory log note --file note.md
  gc-factory log note --risk TITLE --file note.md   # an accepted risk, in its six parts
  gc-factory log write --file body.md        # replace the curated summary (the lead only)
  gc-factory log where [--phase N]           # where the log lives, for links
  gc-factory phase                           # the current phase, from docs/PROJECT_PLAN.md

The log has a curated summary (What's new, Decisions to confirm, Friction, Proposed process
changes, Follow-ups), which only the lead rewrites, and raw notes, which anyone may add,
including the human. The milestone report is written from it.

An accepted risk (`--risk`) is the owner's answer to a referral of a risk that rework can
only reduce. Its note must give the six parts, each on a line of its own starting
`**<part>:**`; the command refuses one that lacks any and prints the shape. The milestone
copies these notes into the known-risks document.

The log is one issue titled "Phase N log" (N is a phase name such as 4 or 4B). The body is the
summary, the comments are the notes. Updates need no PR and can't conflict with other work.

A note posts as the account `gh` is logged in to, usually the owner's, so `log note` ends it
with a hidden marker line: the lead's waiter (`gc-factory status --wait`) skips a comment that
carries it, and `log show` leaves it out.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

from . import config as config_mod
from . import gh
from .config import Config

# A phase name is a whole number with an optional letter: 4, 4B, 10. Phase 4B sits between
# Phase 4 and Phase 5. This is the one definition; bootstrap.py builds its pattern from it.
PHASE_NAME = r"\d+[A-Za-z]?"
PHASE_NAME_RE = re.compile(PHASE_NAME)
PHASE_HEADING_RE = re.compile(
    rf"^#{{2,4}}[^\S\n]+Phase[^\S\n]+({PHASE_NAME})\b[^\n]*$", re.MULTILINE
)
# "done" must be the status itself, the first word after the colon: `**Status:** done.` or
# `**Status (2026-10-17): done, go.**`, never `**Status:** not done yet`.
DONE_RE = re.compile(
    r"^[^\S\n]*[-*]?[^\S\n]*\*\*Status\b[^:\n]*:(?:\*\*)?[^\S\n]*(?:\*\*)?done\b",
    re.IGNORECASE | re.MULTILINE,
)
# Ends every note `log note` posts. Hidden when GitHub renders the comment; the lead's waiter
# skips the owner's comments that carry it (gc_factory.status).
NOTE_MARKER = "<!-- gc-factory: log note -->"
# The six parts of an accepted risk, as the known-risks document's entries give them.
RISK_PARTS = ("Risk", "How", "Limit", "Accepted because", "Decided", "Would close it")
SKELETON = """# Phase {n} log

## What's new

## Decisions to confirm

## Friction

## Proposed process changes

## Follow-ups
"""


# --- The current phase ----------------------------------------------------------------


def normalise_phase(text: str) -> str:
    """`4b` and `04B` become `4B`. Raises ValueError if the text is not a phase name."""
    text = text.strip()
    if not PHASE_NAME_RE.fullmatch(text):
        raise ValueError(f"not a phase name: {text!r}")
    digits = text.rstrip("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ")
    return f"{int(digits)}{text[len(digits) :].upper()}"


def parse_phase(text: str) -> str:
    """argparse type for `--phase`."""
    try:
        return normalise_phase(text)
    except ValueError:
        raise argparse.ArgumentTypeError(
            f"not a phase name: {text!r} (a number with an optional letter, such as 4 or 4B)"
        ) from None


def phase_key(name: str) -> tuple[int, str]:
    """Sort key: 4 < 4A < 4B < 5 < 10."""
    normal = normalise_phase(name)
    digits = normal.rstrip("ABCDEFGHIJKLMNOPQRSTUVWXYZ")
    return (int(digits), normal[len(digits) :])


def phases(plan: str) -> list[tuple[str, bool]]:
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
        result.append(
            (normalise_phase(heading.group(1)), bool(DONE_RE.search(section)))
        )
    return result


def current_phase(plan: str) -> str | None:
    """The first phase after the last one marked done, or None if the plan has no phases."""
    listed = phases(plan)
    if not listed:
        return None
    done = [n for n, is_done in listed if is_done]
    after = [
        n for n, _ in listed if not done or phase_key(n) > max(map(phase_key, done))
    ]
    return after[0] if after else None


def read_plan(config: Config) -> str:
    root = config_mod.repo_root()
    path = (root / config.doc("plan")) if root else Path(config.doc("plan"))
    try:
        return path.read_text(encoding="utf-8")
    except OSError:
        sys.exit(f"can't read {config.doc('plan')}")


def phase_or_current(config: Config, phase: str | None) -> str:
    if phase is not None:
        return phase
    found = current_phase(read_plan(config))
    if found is None:
        sys.exit(
            f"no current phase: {config.doc('plan')} lists no phase that isn't done"
        )
    return found


# --- The log issue ---------------------------------------------------------------


def title(phase: str) -> str:
    return f"Phase {phase} log"


LOG_TITLE_RE = re.compile(rf"phase {PHASE_NAME} log")


def is_log_issue(issue: dict) -> bool:
    """True if this is a Phase Log issue: its title, stripped, is `Phase <n> log` in any case.
    By title, because the log issues carry no label (`ensure_issue` creates them without)."""
    return (
        LOG_TITLE_RE.fullmatch((issue.get("title") or "").strip().lower()) is not None
    )


def find_issue(config: Config, phase: str) -> dict | None:
    wanted = title(phase).lower()
    for issue in gh.api(config.repo, "issues?state=all&per_page=100", paginate=True):
        login = ((issue.get("user") or {}).get("login") or "").lower()
        if "pull_request" in issue or login != config.owner.lower():
            continue
        if is_log_issue(issue) and (issue.get("title") or "").strip().lower() == wanted:
            return issue
    return None


def ensure_issue(config: Config, phase: str) -> dict:
    issue = find_issue(config, phase)
    if issue is not None:
        return issue
    created = gh.api(
        config.repo,
        "issues",
        "-X",
        "POST",
        "-f",
        f"title={title(phase)}",
        "-f",
        f"body={SKELETON.format(n=phase)}",
    )
    print(f"created {created['html_url']}", file=sys.stderr)
    return created


# --- Commands -------------------------------------------------------------------------


def read_text_arg(args: argparse.Namespace) -> str:
    if getattr(args, "file", None):
        return Path(args.file).read_text(encoding="utf-8")
    if getattr(args, "text", None):
        return str(args.text)
    sys.exit("give the text, or --file")


def missing_risk_parts(text: str) -> list[str]:
    """The parts no line starts with (after spaces and an optional `- ` or `* `), in order."""
    return [
        part
        for part in RISK_PARTS
        if not re.search(
            rf"^[^\S\n]*(?:[-*][^\S\n]+)?\*\*{re.escape(part)}:\*\*",
            text,
            re.MULTILINE,
        )
    ]


def risk_note(title: str, text: str) -> str:
    return f"**Accepted risk:** {title.strip()}\n\n{text}"


def checked_risk_note(title: str, text: str) -> str:
    """The note to post, or exit non-zero, printing what is missing and the shape."""
    missing = missing_risk_parts(text)
    if title.strip() and not missing:
        return risk_note(title, text)
    problem = ", ".join((["a title"] if not title.strip() else []) + missing)
    shape = "\n".join(f"- **{part}:**" for part in RISK_PARTS)
    print(
        f"refused: the accepted risk lacks {problem}. "
        f"Give a title and each part on a line of its own:\n{shape}",
        file=sys.stderr,
    )
    sys.exit(2)


def cmd_show(config: Config, phase: str) -> None:
    issue = find_issue(config, phase)
    if issue is None:
        print(f"no '{title(phase)}' issue yet")
        return
    print(f"{issue['html_url']}\n\n{issue.get('body') or ''}")
    comments = gh.api(
        config.repo, f"issues/{issue['number']}/comments?per_page=100", paginate=True
    )
    owner = config.owner.lower()
    for c in comments:
        if ((c.get("user") or {}).get("login") or "").lower() == owner:
            print(f"\n--- note, {c['created_at']}\n{unmarked(c.get('body') or '')}")


def is_log_note(body: str) -> bool:
    """True if a comment was posted by `log note`."""
    return NOTE_MARKER in body


def unmarked(body: str) -> str:
    return body.replace(NOTE_MARKER, "").rstrip()


def cmd_note(config: Config, phase: str, text: str) -> None:
    issue = ensure_issue(config, phase)
    gh.api(
        config.repo,
        f"issues/{issue['number']}/comments",
        "-X",
        "POST",
        "-f",
        f"body={text}\n\n{NOTE_MARKER}",
    )
    print(f"noted on {issue['html_url']}")


def cmd_write(config: Config, phase: str, text: str) -> None:
    issue = ensure_issue(config, phase)
    gh.api(
        config.repo, f"issues/{issue['number']}", "-X", "PATCH", "-f", f"body={text}"
    )
    print(f"summary rewritten on {issue['html_url']}")


def cmd_where(config: Config, phase: str) -> None:
    issue = find_issue(config, phase)
    print(issue["html_url"] if issue else f"no '{title(phase)}' issue yet")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="gc-factory log",
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    sub = parser.add_subparsers(dest="command", required=True)
    for name, help_text in (
        ("show", "print the log"),
        ("where", "print the log's URL"),
    ):
        p = sub.add_parser(name, help=help_text)
        p.add_argument("--phase", type=parse_phase)
    p_note = sub.add_parser("note", help="add a raw note")
    p_note.add_argument("text", nargs="?")
    p_note.add_argument("--file")
    p_note.add_argument("--phase", type=parse_phase)
    p_note.add_argument(
        "--risk",
        metavar="TITLE",
        help="an accepted risk: refused without its six parts",
    )
    p_write = sub.add_parser(
        "write", help="replace the curated summary (the lead only)"
    )
    p_write.add_argument("--file", required=True)
    p_write.add_argument("--phase", type=parse_phase)
    return parser


def main(argv: list[str] | None = None) -> None:
    args = build_parser().parse_args(argv)
    config = config_mod.load()
    if not config.owner:
        sys.exit("no owner login: set [project] owner in .factory/config.toml")
    note = None
    if args.command == "note":
        if args.risk is not None and not (args.file or args.text):
            checked_risk_note(args.risk, "")  # refuses, printing the six parts
        note = read_text_arg(args)
        if args.risk is not None:
            note = checked_risk_note(args.risk, note)
    phase = phase_or_current(config, args.phase)
    if args.command == "show":
        cmd_show(config, phase)
    elif args.command == "where":
        cmd_where(config, phase)
    elif note is not None:
        cmd_note(config, phase, note)
    else:
        cmd_write(config, phase, read_text_arg(args))


def phase_main(argv: list[str] | None = None) -> None:
    argparse.ArgumentParser(
        prog="gc-factory phase", description="Print the current phase, such as 4 or 4B."
    ).parse_args(argv)
    config = config_mod.load()
    found = current_phase(read_plan(config))
    print(found if found is not None else "none: every phase in the plan is done")
