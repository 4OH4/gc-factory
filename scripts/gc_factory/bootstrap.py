"""Set up what the factory uses on GitHub: labels and phase milestones.

  gc-factory bootstrap --dry-run            # print what would be created; no changes
  gc-factory bootstrap                      # labels and milestones

It creates:
  * labels: agent-ready, needs-human, blocked, triage, process, tier:A/B/C,
    agent-merged, hold, merge-now;
  * one milestone per phase in docs/PROJECT_PLAN.md ("Phase 0", "Phase 1", ...).

There is no board to create: `gc-factory board show` works out each task's status from
GitHub.

Safe to re-run: labels are upserted and existing milestones are kept. It never creates
issues. It needs the owner's agreement, because it changes the repository's settings.

Requirements: Python 3.11+ (standard library only); gh, authenticated.
"""

from __future__ import annotations

import argparse
import re
import sys

from . import config as config_mod
from . import gh, phaselog
from .config import Config

BASE_LABELS: list[tuple[str, str, str]] = [
    (
        "agent-ready",
        "0E8A16",
        "Fully specified; safe for an agent to pick up unsupervised",
    ),
    ("needs-human", "D93F0B", "Needs a human decision, credentials or judgement"),
    ("blocked", "B60205", "Waiting on another task or an external factor"),
    (
        "triage",
        "C5A3F5",
        "Rough idea or bug report from the owner; agents triage it into agent-ready work",
    ),
    (
        "process",
        "5319E7",
        "A change to how the project is built, from a milestone's process review",
    ),
]
PR_LABELS: list[tuple[str, str, str]] = [
    ("tier:A", "C5DEF5", "Low risk: the delivery manager merges it (gc-factory tier)"),
    (
        "tier:B",
        "FBCA04",
        "Decide and record: agents merge it, the human confirms later",
    ),
    ("tier:C", "B60205", "Reserved area: the human merges it"),
    ("agent-merged", "5319E7", "Merged by an agent through gc-factory tier merge"),
    ("hold", "000000", "Don't merge: stops agents merging the PR"),
    ("needs-human", "D93F0B", "Needs a human decision, credentials or judgement"),
    (
        "merge-now",
        "0E8A16",
        "The owner can merge this PR right now (set by gc-factory tier queue --label)",
    ),
]
PHASE_RE = re.compile(
    rf"^#{{2,4}}[^\S\n]+Phase[^\S\n]+({phaselog.PHASE_NAME})\b(?:[^\S\n]*[:.\-–][^\S\n]*(.*?))?[^\S\n]*$",
    re.MULTILINE,
)


# relies on GH-04 (the agent-merged label is the only record of an agent merge)
def labels_for(config: Config) -> list[tuple[str, str, str]]:
    seen: set[str] = set()
    result = []
    for label in BASE_LABELS + PR_LABELS:
        if label[0] not in seen:
            seen.add(label[0])
            result.append(label)
    return result


def milestones_from_plan(plan: str) -> list[tuple[str, str]]:
    """("Phase N" or "Phase 4B", its title) for each phase heading in the plan."""
    return [
        (f"Phase {phaselog.normalise_phase(m.group(1))}", (m.group(2) or "").strip())
        for m in PHASE_RE.finditer(plan)
    ]


def gh_ok(*args: str) -> str:
    result = gh.run(*args)
    if result.returncode != 0:
        sys.exit(f"gh {' '.join(args[:3])} ... failed:\n{result.stderr.strip()}")
    return result.stdout.strip()


def ensure_labels(repo: str, labels: list[tuple[str, str, str]]) -> None:
    for name, color, desc in labels:
        gh_ok(
            "label",
            "create",
            name,
            "--repo",
            repo,
            "--color",
            color,
            "--description",
            desc,
            "--force",
        )
        print(f"  label  {name}")


def ensure_milestones(repo: str, milestones: list[tuple[str, str]]) -> None:
    existing = {
        m["title"]
        for m in gh.api(repo, "milestones?state=all&per_page=100", paginate=True)
    }
    for title, desc in milestones:
        if title in existing:
            print(f"  milestone  {title} (exists)")
            continue
        gh.api(
            repo,
            "milestones",
            "-X",
            "POST",
            "-f",
            f"title={title}",
            "-f",
            f"description={desc}",
        )
        print(f"  milestone  {title} (created)")


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        prog="gc-factory bootstrap",
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--dry-run", action="store_true", help="print what would be created"
    )
    args = parser.parse_args(argv)
    config = config_mod.load()
    if not config.repo:
        sys.exit("no repository: set [project] repo, or add an origin remote")
    labels = labels_for(config)
    milestones: list[tuple[str, str]] = []
    root = config_mod.repo_root()
    plan = root / config.doc("plan") if root else None
    if plan and plan.exists():
        milestones = milestones_from_plan(plan.read_text(encoding="utf-8"))
    else:
        print(
            f"warning: {config.doc('plan')} not found, so no milestones",
            file=sys.stderr,
        )
    if args.dry_run:
        print(f"repository: {config.repo}")
        print("labels: " + ", ".join(name for name, _, _ in labels))
        print(
            "milestones: " + (", ".join(f"{t} ({d})" for t, d in milestones) or "none")
        )
        print("(dry run: nothing changed)")
        return
    print("Labels")
    ensure_labels(config.repo, labels)
    if milestones:
        print("Milestones")
        ensure_milestones(config.repo, milestones)
    print("Done.")
