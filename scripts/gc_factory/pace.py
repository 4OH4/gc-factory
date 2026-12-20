"""What the project's priority (`[pace] priority`) means for the run count, the batch size
and the phase size (decision record 0067).

The choice is a setup question stored in config; this command prints what it means at the
moments the lead and the architect need it, so no brief or skill carries both versions. It
reads the default branch's config, as `[limits]` is read, so an uncommitted edit can't change
it. It makes no network call of its own beyond that read.
"""

from __future__ import annotations

import sys
from dataclasses import dataclass

from . import tier
from .config import Config


@dataclass(frozen=True)
class Pace:
    priority: str  # "parallel" or "check-ins"
    runs: int  # batch runs allowed at once: 2 or 1


def pace_for(config: Config) -> Pace:
    priority = str(config.get("pace", "priority"))
    return Pace(priority, 1 if priority == "check-ins" else 2)


def lines(pace: Pace) -> list[str]:
    """The four printed lines, in order."""
    if pace.priority == "check-ins":
        return [
            (
                "priority: check-ins: a milestone for the owner to review more often, "
                "less work at once"
            ),
            (
                "runs: 1 at a time: start the next run when this one ends; "
                "the waiter prints no closing: line"
            ),
            "batch: about 3 to 4 tasks and about 1 hour of work",
            (
                "phase: about ten tasks at most, as one epic; split a larger phase into "
                "consecutive phases in the plan, each with its own exit and demo, and list "
                "the split as a Confirm later item"
            ),
        ]
    return [
        "priority: parallel work (the default): more work at once, milestones further apart",
        (
            "runs: up to 2 at once: you may start a second run when the waiter prints "
            "closing: for the first"
        ),
        "batch: about 5 to 8 tasks and about 2 hours of work",
        (
            "phase: a phase with several distinct features, usually more than about ten "
            "tasks, gets named epics, each demo-able by itself"
        ),
    ]


def main(argv: list[str] | None = None) -> None:
    if argv:
        sys.exit("usage: gc-factory pace")
    try:
        config = tier.cfg()
    except SystemExit as err:
        print(err.code, file=sys.stderr)
        sys.exit(2)
    print("\n".join(lines(pace_for(config))))
