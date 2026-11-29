"""Classify a PR into a risk tier, report its test changes, and merge it for agents.

  gc-factory tier classify 70            # print the tier and why
  gc-factory tier classify 70 --label    # ...and set the tier:A/B/C label
  gc-factory tier tests 70               # print the test change report
  gc-factory tier merge 70 --dry-run     # check the merge gate only
  gc-factory tier merge 70               # check the gate, then merge
  gc-factory tier queue [--json]         # every open PR's stage and age (read-only)

Tiers (the project's docs/AUTOMATION.md §9):

* Tier C: the human merges. The factory's own files (.factory/, .claude/, .github/,
  CLAUDE.md, .gitignore), the documents the human owns (docs/AUTOMATION.md,
  docs/PROJECT_CONCEPT.md, milestone reports), the files that define the checks
  ([tiers] check_config_names, and [tool.*] tables in the [tiers] split_toml files),
  anything in [tiers] tier_c, infrastructure that touches IAM or other access, billing,
  budgets, service accounts or delete rules, or that can destroy stored data, and any
  needs-human PR or task.
* Tier B: the delivery manager merges, with a `Confirm later` entry. Decide-and-record
  changes: the plan, the architecture, REVIEW.md, decision records, anything in [tiers]
  tier_b (dependencies, contracts), test infrastructure, the evaluation expectations and
  other infrastructure files.
* Tier A: the delivery manager merges. Everything else.

The tier comes from the diff, not from anyone's judgement. The rules come from
.factory/config.toml as merged on the default branch, which is itself Tier C, so agents
can't relax them without the human merging that. They are a safety net against mistakes,
not a security boundary.

`merge` is the only way an agent may merge a PR. That is a rule in CLAUDE.md, not a
technical barrier: `gh pr merge` is denied in the settings snippet, but the REST merge
endpoint is reachable through the allowed `gh api` prefix. It refuses unless every
condition in `gate_failures` holds, and pins the merge to the head SHA it checked.

Uses the REST API only (separate allowance from GraphQL).
Requirements: Python 3.11+ (standard library only), git, gh.
"""

from __future__ import annotations

import argparse
import base64
import json
import re
import sys
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from functools import cache
from itertools import takewhile
from typing import Any, Callable

from . import config as config_mod
from . import gh
from .config import Config, matches

TIER_LABELS = ("tier:A", "tier:B", "tier:C")
HOLD_LABEL = "hold"
MERGED_LABEL = "agent-merged"
NEEDS_HUMAN_LABEL = "needs-human"

# --- Config ----------------------------------------------------------------------

_CONFIG: Config | None = None


def use_config(config: Config) -> None:
    """Set the rules to judge by (tests, and `main` once it has loaded them)."""
    global _CONFIG
    _CONFIG = config
    _infra_patterns.cache_clear()


def cfg() -> Config:
    global _CONFIG
    if _CONFIG is None:
        _CONFIG = config_mod.load_for_gate()
    return _CONFIG


# --- Infrastructure rules ([tiers.infra]) ---------------------------------------------

# Terraform reads the files by name in one directory, and a rename's patch shows only its edits.
TF_CONFIG_PATHS = ("*.tf", "*.tf.json")
# Who can reach what, and who pays, can sit in any infra file, and a one-line change often
# names neither: `member = "allUsers"` shows as IAM only through the resource around it. So
# these two are matched against the whole patch, context lines included.
INFRA_RISK_RE = re.compile(
    r"(?<![a-z0-9])iam(?![a-z0-9])"  # `_` and `-` count as boundaries: google_iam_policy
    r"|roles/|\bmembers?\s*=|\bpolicy_data\b|\bpermissions\s*=|\bbinding\s*\{"
    r"|allUsers|allAuthenticatedUsers|service_account"
    r"|(?<![a-z0-9])acl(?![a-z0-9])|google_storage_\w*access_control"
    r"|public_access_prevention|uniform_bucket_level_access"
    r"|billing|budget",
    re.IGNORECASE,
)
# Retention sets when a delete rule fires, and a shorter `default` under a retention
# variable names it only on a context line.
DELETE_RULE_RE = re.compile(
    r'lifecycle_rule|ttl_config|retention|type"?\s*[=:]\s*"delete"', re.IGNORECASE
)
# These only matter when they change, so they're matched against changed lines. A protection
# flag counts whichever way it moves, and `force_destroy` unless it is plainly off.
DATA_LOSS_RE = re.compile(
    r"force_destroy\s*=(?!\s*false\b)"
    r"|deletion_protection|delete_protection_state|deletion_policy|prevent_destroy"
    r"|soft_delete_policy"
    r"|^\s*removed\s*\{"  # Terraform's block for dropping a resource from a configuration
    r"|\bgsutil\b.*\b(?:rm|rb)\b|\bgcloud\b.*\b(?:rm|delete)\b|\bterraform\s+destroy\b"
    r"|\baws\b.*\b(?:rm|rb|delete-\w+)\b|\baz\b.*\bdelete\b",
    re.IGNORECASE,
)
COUNT_RE = re.compile(r"^\s*(?:count|for_each)\s*=")


@cache
def _infra_patterns(store_resources: tuple[str, ...]) -> re.Pattern[str]:
    """What holds data or the project itself: removing the block destroys it, as does
    taking its `count` or `for_each` to nothing, and a module can hold any of them.

    A name ending in `_` is a prefix (`google_firestore_` covers every Firestore resource);
    any other name is the exact resource type, so `google_storage_bucket` doesn't also catch
    `google_storage_bucket_object`."""
    parts = [
        re.escape(name) if name.endswith("_") else re.escape(name) + '"'
        for name in store_resources
    ]
    names = "|".join(parts) or r"(?!)"
    return re.compile(
        rf'^[ +-]?\s*(?:module\s+"|resource\s+"(?:{names}))', re.IGNORECASE | re.MULTILINE
    )


def store_resource_re() -> re.Pattern[str]:
    return _infra_patterns(tuple(cfg().get("tiers_infra", "store_resources")))


# --- Patterns read from the PR ----------------------------------------------------

HUNK_RE = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)")
TOML_TABLE_RE = re.compile(r"^\s*\[")
TOML_TOOL_TABLE_RE = re.compile(r"""^\s*\[\[?\s*["']?tool\b""")
# The same settings without a [tool.*] header: `tool.ruff.line-length = 100`.
TOML_TOOL_KEY_RE = re.compile(r"""^\s*["']?tool["']?\s*[.=]""")

# One line of a test, in Python or in JavaScript or TypeScript. A multi-line assert shows
# only where its first line changes.
ASSERTION_RE = re.compile(
    r"^\s*(?:assert\b|with pytest\.raises\b|pytest\.(?:raises|fail)\(|(?:async\s+)?def test_)"
    r"|\.assert_\w*\("
    r"|^\s*(?:it|test)(?:\.\w+)*\(|\bexpect\("
)
# Anything that stops a test running by default. `live` tests are deselected in CI.
SKIP_RE = re.compile(
    r"pytest\.(?:skip|xfail|importorskip)\b|\bmark\.(?:skip|skipif|xfail|live)\b"
    r"|\bunittest\.skip"
    r"|\b(?:it|test|describe)\.(?:skip|only|todo|fixme)\b|\bx(?:it|describe)\("
)
TEST_COMMIT_RE = re.compile(r"^test(?:\([^)]*\))?:")
# The test author ends its commits with this trailer (agents/test-author.md), because a
# `test:` subject alone is what a worker's own first commit looks like too.
TEST_AUTHOR_TRAILER_RE = re.compile(r"^Test-Author:[^\S\n]*\S", re.IGNORECASE | re.MULTILINE)

CLOSE_WORDS = r"\b(?:close[sd]?|fix(?:e[sd])?|resolve[sd]?)"
CLOSES_ISSUE_RE = re.compile(rf"{CLOSE_WORDS}[^\S\n]+#(\d+)", re.IGNORECASE)
CLOSES_TASK_RE = re.compile(rf"{CLOSE_WORDS}[^\S\n]+(T\d+)\b", re.IGNORECASE)
SECTION_RE = re.compile(r"^##\s+For human review\s*$(.*?)(?=^##\s|\Z)", re.MULTILINE | re.DOTALL)
SECTION_HEADING_RE = re.compile(r"^#+\s+For human review", re.MULTILINE | re.IGNORECASE)
FIRST_SECTION_RE = re.compile(r"^##\s", re.MULTILINE)
HTML_COMMENT_RE = re.compile(r"<!--.*?-->", re.DOTALL)


def _marker(word: str) -> re.Pattern[str]:
    """`**Word:**` or `**Word**:`, any case, as reviewers may type either."""
    return re.compile(rf"\*\*\s*{word}\s*(?::\s*\*\*|\*\*\s*:)", re.IGNORECASE)


DEFECT_RE = _marker("defect")
NEEDS_HUMAN_RE = _marker("needs\\s+human")
CONFIRM_LATER_RE = _marker("confirm\\s+later")
RESOLVED_RE = re.compile(r"\*\*\s*Resolved\s*\*\*\s+in\s+[0-9a-f]{7,40}\b", re.IGNORECASE)
# `[^\w\n]`, not `\W`, in everything that reads one line: `\W` and `\s` match a newline, so an
# empty field would borrow the next line's text.
VERDICT_RE = re.compile(r"^[^\w\n]*verdict[^\w\n]*merge\b", re.IGNORECASE | re.MULTILINE)

# The review's statement of the §7.3 checks: one line, naming each one. A check that doesn't
# apply says so ("red n/a, docs only"); one left undone must not pass.
CHECKS_LINE_RE = re.compile(r"^[^\w\n]*checks done\b.*$", re.IGNORECASE | re.MULTILINE)
REQUIRED_CHECK_WORDS = {
    "red": re.compile(r"\bred\b", re.IGNORECASE),
    "mutation": re.compile(r"\bmutation\b", re.IGNORECASE),
    "test change report": re.compile(r"\btest change report\b", re.IGNORECASE),
    "REVIEW.md": re.compile(r"\bREVIEW\.md\b", re.IGNORECASE),
}
# "skipped" can also be a status in a project's data, so the reviewer brief asks for status
# names in backticks. Only a fully backticked `skipped` is exempt. It is removed before the
# search, so a backtick on one side only leaves a bare "skipped" that counts as a check left
# undone. (Two lookarounds can't express "both sides", so the exemption is a removal.)
STATUS_SKIPPED_RE = re.compile(r"`skipped`", re.IGNORECASE)
CHECK_NOT_DONE_RE = re.compile(r"\bnot done\b|\bskipped\b", re.IGNORECASE)

EVAL_BEFORE_RE = re.compile(r"^[^\w\n]*before[^\w\n]+(\d+(?:\.\d+)?)", re.IGNORECASE | re.MULTILINE)
EVAL_AFTER_RE = re.compile(r"^[^\w\n]*after[^\w\n]+(\d+(?:\.\d+)?)", re.IGNORECASE | re.MULTILINE)
EVAL_REASON_RE = re.compile(r"^[^\w\n]*reason[^\w\n]+(\w.*)$", re.IGNORECASE | re.MULTILINE)

# What a required field holds when nothing was really recorded.
PLACEHOLDERS = frozenset(
    {
        "",
        "n/a",
        "na",
        "nil",
        "no",
        "no decisions",
        "none",
        "none needed",
        "none yet",
        "not applicable",
        "not needed",
        "nothing",
        "null",
        "tbd",
        "todo",
    }
)


@dataclass
class ChangedFile:
    path: str
    changes: int  # additions + deletions
    previous_path: str | None = None
    patch: str | None = None  # GitHub omits it for binary, renamed-only and huge files
    text: str | None = None  # the file at the head, fetched only for split_toml files
    removed: bool = False  # the PR deletes the file


@dataclass
class Classification:
    tier: str
    reasons: list[str] = field(default_factory=list)
    blocks: list[str] = field(default_factory=list)  # the gate refuses these at any tier
    touches_evaluation: bool = False


def changed_lines(patch: str | None) -> list[str]:
    """A patch's added and removed lines, without their +/- prefix."""
    return [ln[1:] for ln in (patch or "").splitlines() if ln[:1] in ("+", "-")]


def loses_data(patch: str) -> bool:
    """True if this infra patch can destroy stored data, or the project itself."""
    changed = changed_lines(patch)
    if any(DATA_LOSS_RE.search(ln) for ln in changed):
        return True
    store = store_resource_re()
    removed = (ln for ln in patch.splitlines() if ln.startswith("-"))
    if any(store.search(ln) for ln in removed):
        return True
    return bool(store.search(patch)) and any(COUNT_RE.search(ln) for ln in changed)


def infra_risk(f: ChangedFile) -> str | None:
    """Why this file's infra change is Tier C, if it is. An unreadable diff counts."""
    config = cfg()
    if not config.infra_enabled:
        return None
    infra_paths = config.infra_paths()
    is_infra = any(p and matches(p, infra_paths) for p in (f.path, f.previous_path))
    if not is_infra:
        return None
    if f.previous_path and any(matches(p, TF_CONFIG_PATHS) for p in (f.path, f.previous_path)):
        return f"{f.path} moves Terraform from {f.previous_path}, which can drop what it defines"
    if f.changes == 0 and not f.previous_path:
        return None
    if f.patch is None:
        return f"{f.path}: no diff available to check for IAM or billing changes"
    if INFRA_RISK_RE.search(f.patch):
        return f"{f.path} changes IAM, access, billing, budgets or service accounts"
    if DELETE_RULE_RE.search(f.patch):
        return f"{f.path} changes a delete rule, which can delete content"
    if loses_data(f.patch):
        return f"{f.path} can destroy stored data or the project"
    return None


def split_toml_paths() -> tuple[str, ...]:
    return tuple(cfg().get("tiers", "split_toml"))


def defines_checks(path: str) -> bool:
    """True if this path is a check configuration file reserved for Tier C."""
    tiers = cfg().data["tiers"]
    if path in split_toml_paths() or matches(path, tiers["test_infrastructure"]):
        return False
    return matches(path, tiers["check_config_names"])


def tool_settings_changed(patch: str, text: str) -> bool:
    """True if a patch to a TOML file changes its tables or anything in a [tool.*] table.

    `text` is the file after the patch. The patch alone can't tell: `addopts` can sit too far
    below its header for the context lines to show it, and a dependency at the end of a list
    shows a [tool.*] header it doesn't change. Any header that changes counts, as a new one
    can move the settings below it out of their table.
    """
    in_tool = []
    current = False
    for line in text.splitlines():
        if TOML_TABLE_RE.search(line):
            current = bool(TOML_TOOL_TABLE_RE.search(line))
        in_tool.append(current)

    next_line = 1  # the line in `text` that the patch has reached, counted from 1
    for line in patch.splitlines():
        if hunk := HUNK_RE.search(line):
            next_line = int(hunk.group(1))
        elif line.startswith(("+", "-")):
            content = line[1:]
            if TOML_TABLE_RE.search(content) or TOML_TOOL_KEY_RE.search(content):
                return True
            # A removed line sat in the same table as the line before it.
            index = next_line - 1 if line.startswith("+") else next_line - 2
            if 0 <= index < len(in_tool) and in_tool[index]:
                return True
            next_line += line.startswith("+")
        elif line.startswith(" "):
            next_line += 1
    return False


def split_toml_risk(f: ChangedFile) -> str | None:
    """Why this change to a split TOML file (such as pyproject.toml) is Tier C, if it is."""
    split = split_toml_paths()
    path = next((p for p in (f.path, f.previous_path) if p in split), None)
    if path is None or (f.changes == 0 and not f.previous_path):
        return None
    if f.previous_path and f.path != f.previous_path:
        # Moving the file away changes which config the tools find; moving one onto it with
        # no readable diff can't be checked.
        if f.previous_path in split or f.patch is None:
            return f"{path}: renamed, which changes the checks' configuration"
    if f.patch is None or f.text is None:
        return f"{path}: file not readable, so no way to check its [tool.*] tables"
    if tool_settings_changed(f.patch, f.text):
        return f"{path} changes a [tool.*] table, which defines the checks"
    return None


def size_blocks(files: list[ChangedFile]) -> list[str]:
    size = cfg().data["size"]
    counted = [f for f in files if not matches(f.path, size["generated"])]
    # Tests count towards the total only.
    src_lines = sum(
        f.changes
        for f in counted
        if matches(f.path, size["source"])
        and not matches(f.path, size["not_source"])
        and not matches(f.path, size["tests"])
    )
    total = sum(f.changes for f in counted)
    limit_src, limit_total = size["max_source_lines"], size["max_total_lines"]
    blocks = []
    if src_lines > limit_src:
        blocks.append(f"{src_lines} source lines changed (limit {limit_src}): split it")
    if total > limit_total:
        blocks.append(f"{total} lines changed in total (limit {limit_total}): split it")
    return blocks


def classify(files: list[ChangedFile], needs_human: bool) -> Classification:
    """Work out a PR's tier from its changed files and linked tasks."""
    config = cfg()
    evaluation = config.data["evaluation"]
    # A rename touches both paths, so check the old one too.
    paths = sorted({p for f in files for p in (f.path, f.previous_path) if p})
    touches_eval = bool(evaluation["triggers"]) and any(
        matches(p, evaluation["triggers"]) for p in paths
    )
    blocks = size_blocks(files)
    if touches_eval and any(matches(p, evaluation["expectations"]) for p in paths):
        # A score could otherwise be improved by moving the goalposts.
        blocks.append("changes the evaluation expectations or scorer alongside the code they score")

    tier_c = config.tier_c_paths()
    c_reasons = [f"touches {p}" for p in paths if matches(p, tier_c) or defines_checks(p)]
    c_reasons += [risk for f in files if (risk := infra_risk(f) or split_toml_risk(f))]
    if needs_human:
        c_reasons.insert(0, "needs-human PR or task")
    if c_reasons:
        return Classification("C", c_reasons, blocks, touches_eval)

    tier_b = config.tier_b_paths()
    b_reasons = [f"touches {p}" for p in paths if matches(p, tier_b)]
    if not files:
        b_reasons.append("no changed files")
    if b_reasons:
        return Classification("B", b_reasons, blocks, touches_eval)
    return Classification("A", ["no Tier B or C paths"], blocks, touches_eval)


def closes_re() -> re.Pattern[str]:
    """`Closes #N` in github mode, `Closes T<n>` in backlog mode."""
    return CLOSES_TASK_RE if cfg().tracking == "backlog" else CLOSES_ISSUE_RE


def closed_tasks(body: str) -> list[str]:
    """The task IDs a PR body closes, in order, as the mode writes them (`12` or `T12`)."""
    found = closes_re().findall(body)
    return sorted({f.upper() for f in found}, key=lambda t: int(t.lstrip("T")))


def human_review_section(body: str) -> str | None:
    found = SECTION_RE.search(body)
    return found.group(1) if found else None


def unresolved(section: str, marker: re.Pattern[str]) -> list[str]:
    """Items with this marker and no `**Resolved** in <sha>`."""
    return [ln for ln in section.splitlines() if marker.search(ln) and not RESOLVED_RE.search(ln)]


def heading(comment: str) -> str:
    """A comment's first line without Markdown heading or bold markers."""
    first = comment.strip().split("\n", 1)[0]
    return first.lstrip("#* ").strip()


def is_placeholder(value: str) -> bool:
    """True if a required field says nothing, whatever its case, punctuation or bold."""
    return re.sub(r"(?:[^\w/]|_)+", " ", value).strip(" /").lower() in PLACEHOLDERS


def has_confirm_later(body: str) -> bool:
    """True if the header, above the first section, records a decision on the entry's line."""
    found = FIRST_SECTION_RE.search(body)
    header = HTML_COMMENT_RE.sub("", body[: found.start()] if found else body)
    entry = CONFIRM_LATER_RE.search(header)
    if not entry:
        return False
    value = header[entry.end() :].split("\n", 1)[0].split("·", 1)[0]
    return not is_placeholder(value)


def checks_statement_failure(review: str) -> str | None:
    """Why this review doesn't state the §7.3 checks, or None if it does."""
    found = CHECKS_LINE_RE.search(review)
    if not found:
        return "the latest Independent review has no 'Checks done:' line"
    line = found.group(0)
    missing = [name for name, word in REQUIRED_CHECK_WORDS.items() if not word.search(line)]
    if missing:
        return f"'Checks done:' doesn't mention {', '.join(missing)}"
    if CHECK_NOT_DONE_RE.search(STATUS_SKIPPED_RE.sub("", line)):
        return "'Checks done:' says a check was not done"
    return None


def evaluation_failure(owned: list[str], head: str) -> str | None:
    """Why this PR has no acceptable evaluation scores, or None if it has."""
    comments = [
        c for c in owned if heading(c).lower().startswith("evaluation scores") and head[:7] in c
    ]
    if not comments:
        return (
            "touches the evaluation's trigger paths, but no 'Evaluation scores' comment names "
            f"the head SHA {head[:7]}"
        )
    latest = comments[-1]
    before, after = EVAL_BEFORE_RE.search(latest), EVAL_AFTER_RE.search(latest)
    if not before or not after:
        return "'Evaluation scores' has no 'Before:' and 'After:' lines"
    reasons = [found.group(1) for found in EVAL_REASON_RE.finditer(latest)]
    if float(after.group(1)) < float(before.group(1)) and all(map(is_placeholder, reasons)):
        return f"score fell from {before.group(1)} to {after.group(1)} with no 'Reason:'"
    return None


def is_owner(comment: dict[str, Any]) -> bool:
    """True if the configured owner's login wrote this. Agents post as the owner's account,
    and anyone can comment on a public repo, so nobody else's comments count."""
    owner = cfg().owner.lower()
    login = ((comment.get("user") or {}).get("login") or "").lower()
    return bool(owner) and login == owner


def check_failures(checks: dict[str, str]) -> list[str]:
    """Why the CI checks don't allow a merge. With none named, all reported must pass."""
    required = cfg().get("checks", "required")
    conditional = cfg().get("checks", "conditional")
    failures: list[str] = []
    if not required:
        if not checks:
            failures.append("no CI checks reported on the head commit")
        failures += [f"check '{n}' is {v}" for n, v in sorted(checks.items()) if v != "success"]
        return failures
    for name in required:
        if checks.get(name) != "success":
            failures.append(f"check '{name}' is {checks.get(name, 'missing')}")
    for name in conditional:
        if name in checks and checks[name] != "success":
            failures.append(f"check '{name}' is {checks[name]}")
    return failures


def gate_failures(
    pr: dict[str, Any],
    classification: Classification,
    checks: dict[str, str],
    comments: list[dict[str, Any]],
) -> list[str]:
    """Every reason an agent may not merge this PR. Empty means it may.

    `comments` are REST issue comments. Only the owner's count: agents post as the
    owner, and anyone can comment on a public repo.
    """
    config = cfg()
    failures: list[str] = []
    head = pr["head"]["sha"]
    labels = {label["name"] for label in pr["labels"]}

    if not config.owner:
        failures.append("no owner login in .factory/config.toml, so no review can be trusted")
    if classification.tier not in ("A", "B"):
        failures.append(f"Tier {classification.tier}: the human merges it")
    failures += classification.blocks
    if pr["state"] != "open" or pr.get("merged"):
        failures.append("PR is not open")
    if pr.get("draft"):
        failures.append("PR is a draft")
    if (pr["head"].get("repo") or {}).get("full_name") != config.repo:
        failures.append("head branch is not in this repository")
    if pr["base"]["ref"] != config.default_branch:
        failures.append(f"base is {pr['base']['ref']}, not {config.default_branch}")
    if HOLD_LABEL in labels:
        failures.append(f"'{HOLD_LABEL}' label set")
    if pr.get("mergeable_state") != "clean":
        failures.append(f"mergeable_state is {pr.get('mergeable_state')!r}, not 'clean'")

    failures += check_failures(checks)

    body = pr.get("body") or ""
    if not closes_re().search(body):
        ref = "T<n>" if config.tracking == "backlog" else "#N"
        failures.append(f"body has no 'Closes {ref}'")
    section = human_review_section(body)
    if len(SECTION_HEADING_RE.findall(body)) > 1:
        failures.append("body has more than one 'For human review' section")
    if section is None:
        failures.append("body has no '## For human review' section")
    else:
        if "pending independent review" in section.lower():
            failures.append("'For human review' is still pending")
        if unresolved(section, NEEDS_HUMAN_RE):
            failures.append("reviewer marked an item **Needs human:**")
        open_defects = unresolved(section, DEFECT_RE)
        if open_defects:
            failures.append(f"{len(open_defects)} unresolved **Defect:** item(s)")
    if classification.tier == "B" and not has_confirm_later(body):
        failures.append("Tier B, but the header has no **Confirm later:** entry")

    owned = [c.get("body") or "" for c in comments if is_owner(c)]
    reviews = [c for c in owned if heading(c).lower().startswith("independent review")]
    if not reviews:
        failures.append("no 'Independent review' comment from the owner account")
    elif problem := checks_statement_failure(reviews[-1]):
        failures.append(problem)
    delivery = [c for c in owned if heading(c).lower().startswith("delivery review")]
    if not any(head[:7] in c and VERDICT_RE.search(c) for c in delivery):
        failures.append(
            f"no 'Delivery review' with 'Verdict: merge' naming the head SHA {head[:7]}"
        )
    if classification.touches_evaluation and (problem := evaluation_failure(owned, head)):
        failures.append(problem)
    return failures


# --- Test change report ----------------------------------------------------------


def hunks(patch: str) -> list[list[str]]:
    """A patch's lines, split at each `@@` hunk header."""
    result: list[list[str]] = []
    for line in patch.splitlines():
        if line.startswith("@@") or not result:
            result.append([])
        if not line.startswith("@@"):
            result[-1].append(line)
    return result


def assertion_changes(path: str, patch: str) -> list[str]:
    """Assertions a test file's patch deletes or changes, and any skips or live marks it adds."""
    findings: list[str] = []
    for hunk in hunks(patch):
        removed = [ln[1:].strip() for ln in hunk if ln.startswith("-")]
        added = [ln[1:].strip() for ln in hunk if ln.startswith("+")]
        replaced = any(ASSERTION_RE.search(ln) for ln in added)
        for line in removed:
            # The same line on both sides is only a change of indent or a move.
            if ASSERTION_RE.search(line) and line not in added:
                findings.append(f"{path}: {'changed' if replaced else 'deleted'}: {line}")
        findings += [
            f"{path}: skip or live marker added: {ln}"
            for ln in added
            if SKIP_RE.search(ln) and ln not in removed
        ]
    return findings


def diff_findings(files: list[ChangedFile]) -> list[str]:
    """The test change report's first part, from the PR's whole diff."""
    tests = cfg().get("size", "tests")
    findings: list[str] = []
    for f in files:
        if not matches(f.path, tests):
            continue
        if f.patch is not None:
            findings += assertion_changes(f.path, f.patch)
        elif f.changes:
            findings.append(f"{f.path}: no diff available, so check it by hand")
    return findings


def is_test_commit(commit: dict[str, Any]) -> bool:
    message: str = commit["commit"]["message"]
    return bool(TEST_COMMIT_RE.match(message))


def has_test_author_trailer(commit: dict[str, Any]) -> bool:
    """True if the message's last paragraph, where trailers go, has the trailer."""
    message: str = commit["commit"]["message"]
    return bool(TEST_AUTHOR_TRAILER_RE.search(message.rstrip().rsplit("\n\n", 1)[-1]))


def test_author_commits(commits: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """The `test:` commits with the trailer at the start of the branch."""
    return list(takewhile(lambda c: is_test_commit(c) and has_test_author_trailer(c), commits))


def test_author_edits(commits: list[dict[str, Any]]) -> list[str]:
    """Lines that later commits removed from files in the test author's commits.

    `commits` are REST commit objects, oldest first. Adding to their files is fine, so
    only removed lines are listed; a changed line shows as removed.
    """
    authored = test_author_commits(commits)
    their_files = {f["filename"] for c in authored for f in c.get("files", [])}
    findings: list[str] = []
    for commit in commits[len(authored) :]:
        for f in commit.get("files", []):
            if f["filename"] not in their_files or not f.get("deletions"):
                continue
            where = f"{commit['sha'][:7]} {f['filename']}"
            if "patch" not in f:
                findings.append(f"{where}: no diff available, so check it by hand")
            findings += [
                f"{where}: {ln[1:].strip()}"
                for ln in (f.get("patch") or "").splitlines()
                if ln.startswith("-") and ln[1:].strip()
            ]
    return findings


def authorship_notes(commits: list[dict[str, Any]]) -> list[str]:
    """Commits whose author the report can't tell for certain, so a reviewer checks them."""
    rest = commits[len(test_author_commits(commits)) :]
    unmarked = list(takewhile(is_test_commit, rest))
    notes = [
        f"{c['sha'][:7]}: a leading test: commit with no Test-Author trailer. Counted as the "
        "worker's, so the report can't tell whether it holds a test author's tests"
        for c in unmarked
    ]
    notes += [
        f"{c['sha'][:7]}: has the Test-Author trailer, but not as a test: commit at the start "
        "of the branch. Counted as the worker's"
        for c in rest
        if has_test_author_trailer(c)
    ]
    return notes


# --- GitHub (REST) -------------------------------------------------------------


def gh_api(path: str, *extra: str, paginate: bool = False) -> Any:
    return gh.api(cfg().repo, path, *extra, paginate=paginate)


def fetch_files(number: int) -> list[ChangedFile]:
    return [
        ChangedFile(
            f["filename"],
            f["additions"] + f["deletions"],
            f.get("previous_filename"),
            f.get("patch"),
            removed=f.get("status") == "removed",
        )
        for f in gh_api(f"pulls/{number}/files?per_page=100", paginate=True)
    ]


def fetch_text(path: str, sha: str) -> str | None:
    """A file's text at a commit, or None if GitHub doesn't send it inline."""
    data = gh_api(f"contents/{path}?ref={sha}")
    if not isinstance(data, dict) or data.get("encoding") != "base64":
        return None
    return base64.b64decode(data["content"]).decode("utf-8", errors="replace")


def linked_task_labels(body: str) -> list[set[str]]:
    """The labels (github) or statuses (backlog) of each task the PR body closes."""
    ids = closed_tasks(body)
    if cfg().tracking == "backlog":
        from . import tasks  # here, so tier works without a backlog file in github mode

        found = tasks.load_backlog()
        return [(found.get(t).labels if found.get(t) else set()) for t in ids]
    return [{label["name"] for label in gh_api(f"issues/{n}")["labels"]} for n in ids]


def classify_pr(pr: dict[str, Any]) -> Classification:
    labels = {label["name"] for label in pr["labels"]}
    linked = linked_task_labels(pr.get("body") or "")
    needs_human = NEEDS_HUMAN_LABEL in labels or any(NEEDS_HUMAN_LABEL in t for t in linked)
    files = fetch_files(pr["number"])
    for f in files:
        if f.path in split_toml_paths() and not f.removed:
            f.text = fetch_text(f.path, pr["head"]["sha"])
    return classify(files, needs_human)


def fetch_checks(sha: str) -> dict[str, str]:
    runs = gh_api(f"commits/{sha}/check-runs?per_page=100")["check_runs"]
    latest: dict[str, dict[str, Any]] = {}
    for run in runs:  # a re-run leaves the older run in the list; keep the newest
        name = run["name"]
        if name not in latest or run["started_at"] > latest[name]["started_at"]:
            latest[name] = run
    return {name: run["conclusion"] or run["status"] for name, run in latest.items()}


def fetch_pr(number: int) -> dict[str, Any]:
    pr: dict[str, Any] = gh_api(f"pulls/{number}")
    # GitHub computes mergeable_state lazily; "unknown" just means "ask again".
    if pr.get("mergeable_state") == "unknown":
        time.sleep(3)
        pr = gh_api(f"pulls/{number}")
    return pr


def set_tier_label(number: int, tier: str, current: set[str]) -> None:
    wanted = f"tier:{tier}"
    for label in (current & set(TIER_LABELS)) - {wanted}:
        gh_api(f"issues/{number}/labels/{label.replace(':', '%3A')}", "-X", "DELETE")
    if wanted not in current:
        gh_api(f"issues/{number}/labels", "-X", "POST", "-f", f"labels[]={wanted}")


def fetch_commits(number: int) -> list[dict[str, Any]]:
    """The PR's commits, oldest first, each with its files."""
    listed = gh_api(f"pulls/{number}/commits?per_page=100", paginate=True)
    return [gh_api(f"commits/{c['sha']}") for c in listed]


def print_warnings() -> None:
    for warning in cfg().warnings:
        print(f"warning: {warning}", file=sys.stderr)


def cmd_classify(number: int, label: bool) -> None:
    pr = fetch_pr(number)
    result = classify_pr(pr)
    print(f"PR #{number}: Tier {result.tier}")
    for reason in result.reasons:
        print(f"  - {reason}")
    if result.touches_evaluation:
        print("  - touches the evaluation's trigger paths: the lead runs the evaluation")
    for block in result.blocks:
        print(f"  ! merge blocked: {block}")
    if label:
        set_tier_label(number, result.tier, {lb["name"] for lb in pr["labels"]})
        print(f"label tier:{result.tier} set")


def cmd_tests(number: int) -> None:
    deleted = diff_findings(fetch_files(number))
    commits = fetch_commits(number)
    edits = test_author_edits(commits)
    notes = authorship_notes(commits)
    print(f"PR #{number}: test change report")
    print("Assertions deleted or changed, and skips or live markers added:")
    print("\n".join(f"  - {ln}" for ln in deleted) or "  none")
    print("Edits to the test author's tests:")
    print("\n".join(f"  - {ln}" for ln in edits) or "  none")
    if notes:
        print("Check by hand:")
        print("\n".join(f"  - {ln}" for ln in notes))


def merge_message(pr: dict[str, Any]) -> list[str]:
    """Extra merge arguments. In backlog mode the merge commit names the tasks it closes,
    which is how `gc-factory board` tells a task is done from git alone."""
    if cfg().tracking != "backlog":
        return []
    ids = closed_tasks(pr.get("body") or "")
    title = f"{pr.get('title') or 'Merge'} (#{pr['number']})"
    message = "\n".join(f"Closes {t}" for t in ids)
    return ["-f", f"commit_title={title}", "-f", f"commit_message={message}"]


def cmd_merge(number: int, dry_run: bool) -> None:
    pr = fetch_pr(number)
    result = classify_pr(pr)
    comments = gh_api(f"issues/{number}/comments?per_page=100", paginate=True)
    failures = gate_failures(pr, result, fetch_checks(pr["head"]["sha"]), comments)
    if failures:
        print(f"PR #{number}: not merging")
        for reason in failures:
            print(f"  - {reason}")
        sys.exit(1)
    sha = pr["head"]["sha"]
    if dry_run:
        print(f"PR #{number}: gate passes at {sha[:7]} (dry run, not merged)")
        return
    gh_api(
        f"pulls/{number}/merge",
        "-X",
        "PUT",
        "-f",
        "merge_method=merge",
        "-f",
        f"sha={sha}",
        *merge_message(pr),
    )
    gh_api(f"issues/{number}/labels", "-X", "POST", "-f", f"labels[]={MERGED_LABEL}")
    print(f"PR #{number}: merged at {sha[:7]} and labelled {MERGED_LABEL}")


# --- Queue: where each open PR stands ----------------------------------------------

CI_PENDING = frozenset({"queued", "in_progress", "pending", "waiting", "requested", "missing"})
SHA_LEN = 7


def parse_time(stamp: str) -> datetime:
    return datetime.strptime(stamp, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)


def ci_state(checks: dict[str, str]) -> str:
    """`failing`, `running` or `green`, for the checks the gate requires."""
    required = cfg().get("checks", "required")
    conditional = cfg().get("checks", "conditional")
    if required:
        values = [checks.get(n, "missing") for n in required]
        values += [checks[n] for n in conditional if n in checks]
    else:
        values = list(checks.values()) or ["missing"]
    if any(v != "success" and v not in CI_PENDING for v in values):
        return "failing"
    return "running" if any(v in CI_PENDING for v in values) else "green"


def review_covers(
    review: dict[str, Any], head: str, commits: list[dict[str, Any]], section: str | None
) -> bool:
    """True if this review comment covers the head commit.

    It was posted after the head commit (real reviews rarely name a SHA, and a rebase sets a
    new committer date, so a rebased head is reviewed again), or it names the head SHA, or it
    names an earlier commit and the commits after that are only rework whose notes are marked
    Resolved at the head.
    """
    text = review["body"]
    if commits and parse_time(review["created_at"]) >= parse_time(
        commits[-1]["commit"]["committer"]["date"]
    ):
        return True
    if head[:SHA_LEN] in text:
        return True
    named = [i for i, c in enumerate(commits) if c["sha"][:SHA_LEN] in text]
    if not named:
        return False
    later = commits[max(named) + 1 :]
    resolved_at_head = any(
        head[:SHA_LEN] in ln and RESOLVED_RE.search(ln) for ln in (section or "").splitlines()
    )
    return resolved_at_head and not any(c["commit"]["message"].startswith("feat") for c in later)


def queue_stage(
    pr: dict[str, Any],
    classification: Classification,
    checks: dict[str, str],
    comments: list[dict[str, Any]],
    commits: list[dict[str, Any]],
    merge_view: Callable[[], dict[str, Any]],
) -> tuple[str, datetime]:
    """A PR's stage and when it entered it, using the merge gate's own functions.

    The list endpoint omits `mergeable_state`, so `merge_view` fetches the full PR (once
    per PR, for the conflict check and the gate).
    """
    head = pr["head"]["sha"]
    since = [parse_time(commits[-1]["commit"]["committer"]["date"])] if commits else []
    owned = [c for c in comments if is_owner(c)]
    reviews = [c for c in owned if heading(c.get("body") or "").lower().startswith("independent review")]
    deliveries = [
        c
        for c in owned
        if heading(c.get("body") or "").lower().startswith("delivery review")
        and head[:SHA_LEN] in c["body"]
        and VERDICT_RE.search(c["body"])
    ]
    section = human_review_section(pr.get("body") or "")

    def entered(stage: str) -> tuple[str, datetime]:
        return stage, max(since) if since else datetime.now(timezone.utc)

    if HOLD_LABEL in {label["name"] for label in pr["labels"]}:
        return entered("held")
    # A conflicting head gets no CI run, so it would otherwise read as `ci-running` for ever.
    if merge_view().get("mergeable_state") == "dirty":
        return entered("rework")
    ci = ci_state(checks)
    if ci != "green":
        return entered(f"ci-{ci}")
    latest = reviews[-1] if reviews else None
    covered = latest is not None and review_covers(latest, head, commits, section)
    if latest is not None and covered:
        since.append(parse_time(latest["created_at"]))
    if (
        latest is None
        or not covered
        or checks_statement_failure(latest["body"]) is not None
        or section is None
        or "pending independent review" in section.lower()
    ):
        return entered("needs-review")
    if unresolved(section, DEFECT_RE) or unresolved(section, NEEDS_HUMAN_RE):
        return entered("rework")
    if not deliveries:
        return entered("ready-for-delivery-review")
    since.append(parse_time(deliveries[-1]["created_at"]))
    if classification.tier == "C":
        return entered("ready-for-delivery-review" if pr.get("draft") else "awaiting-owner")
    if not gate_failures(merge_view(), classification, checks, comments):
        return entered("ready-to-merge")
    return entered("ready-for-delivery-review")


def format_age(minutes: int) -> str:
    return f"{minutes}m" if minutes < 60 else f"{minutes // 60}h{minutes % 60:02d}m"


def cmd_queue(as_json: bool) -> None:
    now = datetime.now(timezone.utc)
    records: list[dict[str, Any]] = []

    def cached(n: int) -> Callable[[], dict[str, Any]]:
        """Fetch the full PR (with `mergeable_state`) at most once."""
        full: list[dict[str, Any]] = []

        def get() -> dict[str, Any]:
            if not full:
                full.append(fetch_pr(n))
            return full[0]

        return get

    for pr in gh_api("pulls?state=open&per_page=100", paginate=True):
        number = pr["number"]
        classification = classify_pr(pr)
        checks = fetch_checks(pr["head"]["sha"])
        comments = gh_api(f"issues/{number}/comments?per_page=100", paginate=True)
        commits = gh_api(f"pulls/{number}/commits?per_page=100", paginate=True)
        stage, since = queue_stage(pr, classification, checks, comments, commits, cached(number))
        records.append(
            {
                "pr": number,
                "tasks": closed_tasks(pr.get("body") or ""),
                "tier": classification.tier,
                "stage": stage,
                "age_minutes": max(0, int((now - since).total_seconds() // 60)),
            }
        )
    records.sort(key=lambda r: r["age_minutes"], reverse=True)
    if as_json:
        print(json.dumps(records, indent=2))
        return
    prefix = "" if cfg().tracking == "backlog" else "#"
    for r in records:
        closes = ",".join(f"{prefix}{n}" for n in r["tasks"]) or "-"
        age = format_age(r["age_minutes"])
        print(f"#{r['pr']}  closes {closes}  {r['tier']}  {r['stage']}  {age}")
    if not records:
        print("no open PRs")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="gc-factory tier",
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    sub = parser.add_subparsers(dest="command", required=True)
    p_classify = sub.add_parser("classify", help="print a PR's tier and the reasons")
    p_classify.add_argument("pr", type=int)
    p_classify.add_argument("--label", action="store_true", help="set the tier:X label")
    p_tests = sub.add_parser("tests", help="print the test change report")
    p_tests.add_argument("pr", type=int)
    p_merge = sub.add_parser("merge", help="merge a Tier A or B PR if the gate passes")
    p_merge.add_argument("pr", type=int)
    p_merge.add_argument("--dry-run", action="store_true", help="check the gate only")
    p_queue = sub.add_parser("queue", help="list every open PR's stage and age (read-only)")
    p_queue.add_argument("--json", action="store_true", help="print JSON records")
    return parser


def main(argv: list[str] | None = None) -> None:
    args = build_parser().parse_args(argv)
    print_warnings()
    if args.command == "classify":
        cmd_classify(args.pr, args.label)
    elif args.command == "tests":
        cmd_tests(args.pr)
    elif args.command == "queue":
        cmd_queue(args.json)
    else:
        cmd_merge(args.pr, args.dry_run)
