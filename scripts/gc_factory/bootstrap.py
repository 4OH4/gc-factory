"""Set up what the factory uses on GitHub: labels, phase milestones and the Project board.

  gc-factory bootstrap --dry-run            # print what would be created; no changes
  gc-factory bootstrap                      # labels and milestones
  gc-factory bootstrap --create-board       # ...and a Project board with the six statuses

github mode creates:
  * labels: agent-ready, needs-human, blocked, triage, process, size:S/M/L, tier:A/B/C,
    agent-merged, hold, and area:<name> for each [project] areas entry;
  * one milestone per phase in docs/PROJECT_PLAN.md ("Phase 0", "Phase 1", ...);
  * with --create-board, a Project owned by [github] project_owner, linked to the repo, with
    the Status options the scripts use. Put the number it prints in [github] project_number.

backlog mode keeps tasks in the repo, but PRs still use labels, so it creates only tier:A/B/C,
agent-merged, hold and needs-human.

Safe to re-run: labels are upserted and existing milestones are kept. It never creates
issues. It needs the owner's agreement, because it changes the repository's settings.

Requirements: Python 3.11+ (standard library only); gh, authenticated, with the `project`
scope for --create-board (`gh auth refresh -s project`).
"""

from __future__ import annotations

import argparse
import json
import re
import sys

from . import config as config_mod
from . import gh
from .board import STATUSES
from .config import Config

BASE_LABELS: list[tuple[str, str, str]] = [
    ("agent-ready", "0E8A16", "Fully specified; safe for an agent to pick up unsupervised"),
    ("needs-human", "D93F0B", "Needs a human decision, credentials or judgement"),
    ("blocked", "B60205", "Waiting on another task or an external factor"),
    ("triage", "C5A3F5", "Rough idea or bug report from the owner; agents triage it into agent-ready work"),
    ("process", "5319E7", "A change to how the project is built, from a milestone's process review"),
    ("size:S", "C2E0C6", "Small: under a couple of hours"),
    ("size:M", "FEF2C0", "Medium: roughly half a day"),
    ("size:L", "F9D0C4", "Large: split before marking agent-ready"),
]
PR_LABELS: list[tuple[str, str, str]] = [
    ("tier:A", "C5DEF5", "Low risk: the delivery manager merges it (gc-factory tier)"),
    ("tier:B", "FBCA04", "Decide and record: agents merge it, the human confirms later"),
    ("tier:C", "B60205", "Reserved area: the human merges it"),
    ("agent-merged", "5319E7", "Merged by an agent through gc-factory tier merge"),
    ("hold", "000000", "Don't merge: stops agents merging the PR"),
    ("needs-human", "D93F0B", "Needs a human decision, credentials or judgement"),
]
PHASE_RE = re.compile(
    r"^#{2,4}[^\S\n]+Phase[^\S\n]+(\d+)\b(?:[^\S\n]*[:.\-–][^\S\n]*(.*?))?[^\S\n]*$", re.MULTILINE
)
STATUS_COLOURS = {
    "Backlog": "GRAY",
    "Ready": "BLUE",
    "In progress": "YELLOW",
    "Agent review": "ORANGE",
    "Human review": "PURPLE",
    "Done": "GREEN",
}


def labels_for(config: Config) -> list[tuple[str, str, str]]:
    if config.tracking == "backlog":
        return PR_LABELS
    areas = [(f"area:{a}", "BFD4F2", f"Area: {a}") for a in config.data["project"]["areas"]]
    seen: set[str] = set()
    result = []
    for label in BASE_LABELS + PR_LABELS + areas:
        if label[0] not in seen:
            seen.add(label[0])
            result.append(label)
    return result


def milestones_from_plan(plan: str) -> list[tuple[str, str]]:
    """("Phase N", its title) for each phase heading in the plan."""
    return [(f"Phase {m.group(1)}", (m.group(2) or "").strip()) for m in PHASE_RE.finditer(plan)]


def gh_ok(*args: str) -> str:
    result = gh.run(*args)
    if result.returncode != 0:
        sys.exit(f"gh {' '.join(args[:3])} ... failed:\n{result.stderr.strip()}")
    return result.stdout.strip()


def ensure_labels(repo: str, labels: list[tuple[str, str, str]]) -> None:
    for name, color, desc in labels:
        gh_ok("label", "create", name, "--repo", repo, "--color", color, "--description", desc, "--force")
        print(f"  label  {name}")


def ensure_milestones(repo: str, milestones: list[tuple[str, str]]) -> None:
    existing = {m["title"] for m in gh.api(repo, "milestones?state=all&per_page=100", paginate=True)}
    for title, desc in milestones:
        if title in existing:
            print(f"  milestone  {title} (exists)")
            continue
        gh.api(repo, "milestones", "-X", "POST", "-f", f"title={title}", "-f", f"description={desc}")
        print(f"  milestone  {title} (created)")


STATUS_FIELD_QUERY = """
query($id: ID!) { node(id: $id) { ... on ProjectV2 {
  field(name: "Status") { ... on ProjectV2SingleSelectField { id options { name } } } } } }"""
UPDATE_FIELD = """
mutation($field: ID!, $options: [ProjectV2SingleSelectFieldOptionInput!]!) {
  updateProjectV2Field(input: {fieldId: $field, singleSelectOptions: $options}) {
    projectV2Field { ... on ProjectV2SingleSelectField { options { name } } } } }"""


def create_board(config: Config) -> None:
    """A Project with the factory's Status options, linked to the repo.

    Uses `gh project create` and `gh project link`, then the GraphQL mutation that sets a
    single-select field's options on the built-in Status field.
    """
    owner = config.data["github"]["project_owner"] or config.owner
    if not owner:
        sys.exit("no board owner: set [github] project_owner or [project] owner")
    title = f"{config.repo.split('/', 1)[-1]} board"
    created = json.loads(gh_ok("project", "create", "--owner", owner, "--title", title, "--format", "json"))
    number, project_id = created["number"], created["id"]
    gh_ok("project", "link", str(number), "--owner", owner, "--repo", config.repo)
    field = json.loads(gh_ok("api", "graphql", "-f", f"query={STATUS_FIELD_QUERY}", "-f", f"id={project_id}"))
    field_id = field["data"]["node"]["field"]["id"]
    options = [{"name": s, "color": STATUS_COLOURS[s], "description": ""} for s in STATUSES]
    payload = json.dumps({"query": UPDATE_FIELD, "variables": {"field": field_id, "options": options}})
    result = gh.run("api", "graphql", "--input", "-", input_text=payload)
    if result.returncode != 0:
        print(
            f"  board {number} created, but setting its Status options failed:\n  {result.stderr.strip()}\n"
            f"  Set them by hand to: {', '.join(STATUSES)}",
            file=sys.stderr,
        )
    print(f"  board  {title}: number {number}. Put project_number = {number} in [github].")


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="gc-factory bootstrap", description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--dry-run", action="store_true", help="print what would be created")
    parser.add_argument("--create-board", action="store_true", help="also create the Project board")
    args = parser.parse_args(argv)
    config = config_mod.load()
    if not config.repo:
        sys.exit("no repository: set [project] repo, or add an origin remote")
    labels = labels_for(config)
    milestones: list[tuple[str, str]] = []
    if config.tracking == "github":
        root = config_mod.repo_root()
        plan = root / config.doc("plan") if root else None
        if plan and plan.exists():
            milestones = milestones_from_plan(plan.read_text(encoding="utf-8"))
        else:
            print(f"warning: {config.doc('plan')} not found, so no milestones", file=sys.stderr)
    if args.dry_run:
        print(f"repository: {config.repo} ({config.tracking} mode)")
        print("labels: " + ", ".join(name for name, _, _ in labels))
        print("milestones: " + (", ".join(f"{t} ({d})" for t, d in milestones) or "none"))
        if args.create_board:
            print("board: a new Project with statuses " + ", ".join(STATUSES))
        print("(dry run: nothing changed)")
        return
    print("Labels")
    ensure_labels(config.repo, labels)
    if milestones:
        print("Milestones")
        ensure_milestones(config.repo, milestones)
    if args.create_board:
        if config.tracking != "github":
            sys.exit("backlog mode has no board on GitHub")
        print("Project board")
        create_board(config)
    print("Done.")
