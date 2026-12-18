"""Classify a PR into a risk tier, report its test changes, and merge it for agents.

  gc-factory tier classify 70            # print the tier and why
  gc-factory tier classify 70 --label    # ...and set the tier:A/B/C label
  gc-factory tier classify HEAD     # the local branch, before it is pushed
  gc-factory tier tests 70               # print the test change report
  gc-factory tier merge 70 --dry-run     # check the merge gate only
  gc-factory tier merge 70               # check the gate, then merge
  gc-factory tier queue [--json] [--label]  # the owner's open PRs' stages and ages; --label sets merge-now

Tiers (the project's docs/AUTOMATION.md §9):

* Tier C: the human merges. The factory's own files (.factory/, .claude/, .github/,
  CLAUDE.md, CLAUDE.local.md, .mcp.json, .gitignore), the documents the human owns
  (docs/AUTOMATION.md, docs/PROJECT_CONCEPT.md, and the milestone reports unless
  [milestones] sign_off is "none"), the files that define the checks ([tiers] check_config_names, and [tool.*]
  tables in the [tiers] split_toml files), anything in [tiers] tier_c, every
  infrastructure file ([tiers.infra] paths), a change to the operating notes
  (docs/OPERATING.md) that could bring other text into every agent's context
  (`operating_notes_risk`), and any needs-human PR or task.
* Tier B: the delivery manager merges, with a `Confirm later` entry. Decide-and-record
  changes: the plan, the architecture, REVIEW.md, decision records, the operating notes,
  anything in [tiers] tier_b (dependencies, contracts), test infrastructure and the
  evaluation expectations.
  Two owner-set settings add to it, and each reason they give names the setting:
  [milestones] sign_off "none" adds the milestone reports; [tiers] early_project adds the
  files that define the checks, .gitignore and the plugin's default [tiers] tier_c
  entries (Dockerfile, .dockerignore) (`Config.early_project_tier_b`), but no CI
  workflow. Neither releases a file another Tier C rule still matches.
* Tier A: the delivery manager merges. Everything else.

The tier comes from the diff, not from anyone's judgement. The rules come from
.factory/config.toml as merged on the default branch, which is itself Tier C, so agents
can't relax them without the human merging that. They are a safety net against mistakes,
not a security boundary.

`merge` is the only way an agent may merge a PR. That is a rule in CLAUDE.md, which the
settings snippet backs up: it allows no `gh api` command, and denies `gh pr merge`, any
`gh api` command that names a merge and any that names commit statuses (rules that match
the command's text, so a command that hides the endpoint can still get past them). It
refuses unless every condition in `gate_failures` holds, and pins the merge to the head SHA
it checked. It refuses first when its own code sits in a git checkout of the project
(`provenance`, decision record 0059); a dry run still runs.

Uses the REST API only (separate allowance from GraphQL).
Requirements: Python 3.11+ (standard library only), git, gh.
"""

from __future__ import annotations

import argparse
import base64
import json
import re
import subprocess
import sys
import time
from collections.abc import Callable, Iterator, Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime
from itertools import takewhile
from pathlib import Path
from typing import Any, NoReturn

from . import config as config_mod
from . import gh, provenance
from .config import CONFIG_PATH, Config, matches

# relies on CC-09 (deny rules match command text, so `merge` is the one route the rules leave)
TIER_LABELS = ("tier:A", "tier:B", "tier:C")
HOLD_LABEL = "hold"
# relies on GH-04 (the label is the only record of an agent merge)
MERGED_LABEL = "agent-merged"
NEEDS_HUMAN_LABEL = "needs-human"
# The ending of a Tier B reason that an owner-set autonomy setting gives.
EARLY_PROJECT = "(Tier B: [tiers] early_project)"
SIGN_OFF_NONE = '(Tier B: [milestones] sign_off is "none")'
# The ending of the operating notes' Tier B reason: the reviewer's instruction, where it applies.
OPERATING_NOTES = (
    "(Tier B: operating notes, in every agent's context: check each change against "
    "CLAUDE.md)"
)
# relies on CC-22 (Claude Code expands an @ import in CLAUDE.md and in the files it imports)
# An `@` followed by a non-space character: Claude Code imports `@path`, in an imported
# file too. A mention or an email address matches as well, which costs an owner's merge.
IMPORT_RE = re.compile(r"@\S")

# --- Config ----------------------------------------------------------------------

_CONFIG: Config | None = None


def use_config(config: Config) -> None:
    """Set the rules to judge by (tests, and `main` once it has loaded them)."""
    global _CONFIG
    _CONFIG = config


def cfg() -> Config:
    """The gate's rules, from GitHub's default branch. When they can't be read, the command
    stops with a one-line error: nothing is judged by the working tree's copy instead."""
    global _CONFIG
    if _CONFIG is None:
        try:
            _CONFIG = config_mod.load_for_gate()
        except config_mod.ConfigError as err:
            sys.exit(config_mod.gate_error(err))
    return _CONFIG


# --- Patterns read from the PR ----------------------------------------------------

HUNK_RE = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)")
TOML_TABLE_RE = re.compile(r"^\s*\[")
TOML_TOOL_TABLE_RE = re.compile(r"""^\s*\[\[?\s*["']?tool\b""")
# The same settings without a [tool.*] header: `tool.ruff.line-length = 100`.
TOML_TOOL_KEY_RE = re.compile(r"""^\s*["']?tool["']?\s*[.=]""")

# One line of a test, in Python or in JavaScript or TypeScript. The test change report
# lists a change to any line of a multi-line assertion under its first line, which
# `enclosing_assertion` finds (`ASSERTION_START_RE`), above the hunk too when it can read
# the head's file.
ASSERTION_RE = re.compile(
    r"^\s*(?:assert\b|with pytest\.raises\b|pytest\.(?:raises|fail)\(|(?:async\s+)?def test_)"
    r"|\.assert_\w*\("
    r"|^\s*(?:it|test)(?:\.\w+)*\(|\bexpect\("
)
# The first line of an assertion, for the test change report's walk up from a change
# inside one: `ASSERTION_RE` without a test's own first line (`def test_`, `it(`, `test(`).
ASSERTION_START_RE = re.compile(
    r"^\s*(?:assert\b|with pytest\.raises\b|pytest\.(?:raises|fail)\()"
    r"|\.assert_\w*\(|\bexpect\("
)
DEF_OR_CLASS_RE = re.compile(r"(?:async\s+)?(?:def|class)\b")
# Any added line that switches a test off, so the test change report (`gc-factory tier
# tests`) and the test-only rework route (`more_than_added_tests`) both flag it: a skip,
# `xfail` or `live` mark (`live` tests are deselected in CI), a call whose name starts
# `skip`, an exit call, bare, imported under its own name or by way of an `os`, `posix` or
# `sys` alias, an alias of `pytest`, `unittest`, `os`, `posix` or `sys` (`import unittest
# as u`, which a later `u.skip` would hide), also one in a comma list (`import json, pytest
# as p`), any bracketed import from them and a `skip`, `exit` or like name followed by `as`
# on a line of its own (`    exit as stop,`), a name bound to one of them or to an
# attribute path of one (`m = pytest.mark`, `ex = os._exit`), any `pytestmark`, anything
# from `_pytest`, `Skipped`, `__test__`, a `del` of a test, an expected failure, a
# collection hook or ignore list, an empty `parametrize` list on one line (it skips the
# test, and through a fixture of the same name another test), and Jest's and Vitest's
# `xtest(`, `fit(`, `test.skip(` and `test.skipIf(` forms. The look-behinds keep a method
# call such as `model.fit(` from matching, and `a == sys.argv` from reading as a binding.
_ALIASED = r"(?:pytest|_pytest|unittest|os|posix|sys)"
SKIP_RE = re.compile(
    r"pytest\.(?:skip|xfail|importorskip)\b|\bmark\.(?:skip|skipif|xfail|live)\b"
    r"|\bunittest\.skip|\bskipTest\(|\bSkipTest\b|\bpytest\.exit\(|pytest\.exit\b"
    r"|\bSkipped\b|\b__test__\b|^\s*del\b[^#\n]*\b[Tt]est|\bexpectedFailure\b"
    r"|\bcollect_ignore(?:_glob)?\b|\bpytest_ignore_collect\b"
    r"|\bpytest_collection_modifyitems\b"
    r"|\b(?:skip\w*|xfail|importorskip)\(|(?<![\w.])exit\(|\bos\._exit\(|\b_exit\("
    r"|\bfrom\s+(?:pytest|unittest)\s+import\b[^#\n]*"
    r"\b(?:skip\w*|xfail|exit|importorskip|expectedFailure|SkipTest)\b"
    r"|\bfrom\s+(?:os|posix|sys)\s+import\b[^#\n]*\b_?exit\b"
    r"|\bimport\s+(?:pytest|_pytest|unittest|os|posix|sys)\b[^#\n]*\bas\b"
    r"|\bfrom\s+(?:pytest|_pytest|unittest|os|posix|sys)\b[^#\n]*\bimport\b[^#\n]*\bas\b"
    rf"|\bimport\s[^#\n]*(?:\b{_ALIASED}\b[^#\n]*\bas\b|\bas\b[^#\n]*\b{_ALIASED}\b)"
    rf"|\bfrom\s+{_ALIASED}\b[^#\n]*\bimport\s*\("
    r"|^\s*(?:skip\w*|xfail|exit|_exit|importorskip|expectedFailure|SkipTest)\s+as\b"
    rf"|(?<![=!<>])=\s*{_ALIASED}(?:\s*\.\s*\w+)*\s*(?:#|$)|:=\s*{_ALIASED}\b"
    r"|\bpytestmark\b"
    r"|\b_pytest\b|\bparametrize\([^\n]*,\s*(?:\[\s*\]|\(\s*\))"
    r"|\bx(?:it|test|describe)\(|(?<![\w.])f(?:it|test|describe)\("
    r"|\b(?:it|test|describe)(?:\.\w+)*\."
    r"(?:skip|only|todo|fixme|failing|skipIf|runIf)\b"
)
TEST_COMMIT_RE = re.compile(r"^test(?:\([^)]*\))?:")
# The test author ends its commits with this trailer (agents/test-author.md), because a
# `test:` subject alone is what a worker's own first commit looks like too. The tool looks
# in every trailer-only paragraph at the end of the message, not only the last as git does,
# because the attribution line agents add is often set off by its own blank line, which
# would otherwise hide the trailer above it.
TRAILER_LINE_RE = re.compile(r"^[A-Za-z0-9-]+:[^\S\n]*\S")
TEST_AUTHOR_TRAILER_RE = re.compile(
    r"^Test-Author:[^\S\n]*\S", re.IGNORECASE | re.MULTILINE
)

CLOSE_WORDS = r"\b(?:close[sd]?|fix(?:e[sd])?|resolve[sd]?)"
CLOSES_ISSUE_RE = re.compile(rf"{CLOSE_WORDS}[^\S\n]+#(\d+)", re.IGNORECASE)
SECTION_RE = re.compile(
    r"^##\s+For human review\s*$(.*?)(?=^##\s|\Z)", re.MULTILINE | re.DOTALL
)
SECTION_HEADING_RE = re.compile(r"^#+\s+For human review", re.MULTILINE | re.IGNORECASE)
FIRST_SECTION_RE = re.compile(r"^##\s", re.MULTILINE)
HTML_COMMENT_RE = re.compile(r"<!--.*?-->", re.DOTALL)


def _marker(word: str) -> re.Pattern[str]:
    """`**Word:**` or `**Word**:`, any case, as reviewers may type either."""
    return re.compile(rf"\*\*\s*{word}\s*(?::\s*\*\*|\*\*\s*:)", re.IGNORECASE)


DEFECT_RE = _marker("defect")
NEEDS_HUMAN_RE = _marker("needs\\s+human")
# `**Confirm later:**` or `**Confirm later**:`, any case, also with a short count or note in
# parentheses before the colon (`**Confirm later (2):**`).
CONFIRM_LATER_RE = re.compile(
    r"\*\*[^\S\n]*confirm[^\S\n]+later[^\S\n]*(?:\([^()\n]{0,30}\)[^\S\n]*)?"
    r"(?::[^\S\n]*\*\*|\*\*[^\S\n]*:)",
    re.IGNORECASE,
)
SECTION_TITLE_RE = re.compile(r"^##[^\S\n]+(.*\S)", re.MULTILINE)
LIST_BULLET_RE = re.compile(r"^(?:[-*+]|\d+[.)])(?:[^\S\n]+|$)")
RESOLVED_RE = re.compile(
    r"\*\*\s*Resolved\s*\*\*\s+in\s+[0-9a-f]{7,40}\b", re.IGNORECASE
)
# `[^\w\n]`, not `\W`, in everything that reads one line: `\W` and `\s` match a newline, so an
# empty field would borrow the next line's text.
VERDICT_RE = re.compile(
    r"^[^\w\n]*verdict[^\w\n]*merge\b", re.IGNORECASE | re.MULTILINE
)

# The review's statement of the §7.3 checks: one line, naming each one. A check that doesn't
# apply says so ("red n/a, docs only"); one left undone must not pass.
CHECKS_LINE_RE = re.compile(r"^[^\w\n]*checks done\b.*$", re.IGNORECASE | re.MULTILINE)
CHECK_NAMES = {
    "red": r"\bred\b",
    "mutation": r"\bmutation\b",
    "test change report": r"\btest change report\b",
    "REVIEW.md": r"\bREVIEW\.md\b",
}
REQUIRED_CHECK_WORDS = {
    name: re.compile(word, re.IGNORECASE) for name, word in CHECK_NAMES.items()
}
# "not done" refuses anywhere on the line. "skipped" also describes test output and project
# data ("8 tests skipped", a `skipped` status), so it refuses only in the same clause as a
# check's name, before or after it: nothing between them is a comma, a semicolon, a
# parenthesis, a digit or "n/a". So "mutation was deliberately skipped" and "skipped a
# mutation spot-check" refuse, and "mutation, skipped", "mutation (skipped)", "red 8 tests
# skipped" and "red n/a due to skipped run" don't. The rule says what ends a clause rather
# than which words may join the two, because that list never ends. A fully backticked
# `skipped` is removed first. (Two lookarounds can't express "both sides", so the
# exemption is a removal.)
CHECK_NOT_DONE_RE = re.compile(r"\bnot done\b", re.IGNORECASE)
STATUS_SKIPPED_RE = re.compile(r"`skipped`", re.IGNORECASE)
_CLAUSE = r"(?:(?!n/a)[^,;()\d\n])*?"
SKIP_NAMES = {**CHECK_NAMES, "mutation": r"\bmutations?\b"}
CHECK_SKIPPED_RES = {
    name: re.compile(
        rf"{word}{_CLAUSE}\bskipped\b|\bskipped\b{_CLAUSE}{word}",
        re.IGNORECASE,
    )
    for name, word in SKIP_NAMES.items()
}
QUOTE_LEN = 40  # the most of a refused line a message quotes

# The review's confirmation that the PR's first commit only reformats (it re-ran the
# project's formatter on its parent and got exactly that commit), read like `Checks done:`:
# one line, any case, bold or bullet tolerated, with the colon. A quoted line doesn't count.
FORMATTING_RE = re.compile(
    r"^(?![^\S\n]*>)[^\w\n]*formatting[^\S\n]+only[^\w:\n]*:[^\w\n]*(.*)$",
    re.IGNORECASE | re.MULTILINE,
)
SHORT_SHA_RE = re.compile(r"[0-9a-f]{7,40}", re.IGNORECASE)  # main's SHA_RE takes 40

# The review's `Checked at <sha>` line: the full head SHA the reviewer checked, on the same
# line (bold or backticks around it allowed). A quoted line doesn't count.
CHECKED_AT_RE = re.compile(
    r"^(?![^\S\n]*>)[^\w\n]*checked[^\S\n]+at[^\w\n]*([0-9a-f]{40})(?!\w)",
    re.IGNORECASE | re.MULTILINE,
)
# One `git range-diff` line pairing two commits whose patches are the same:
# `1:  abc1234 = 1:  def5678 subject`.
RANGE_DIFF_SAME_RE = re.compile(
    r"^[^\S\n]*(\d+):[^\S\n]+[0-9a-f]+[^\S\n]+=[^\S\n]+(\d+):[^\S\n]+[0-9a-f]+(?:[^\S\n].*)?$"
)

EVAL_BEFORE_RE = re.compile(
    r"^[^\w\n]*before[^\w\n]+(\d+(?:\.\d+)?)", re.IGNORECASE | re.MULTILINE
)
EVAL_AFTER_RE = re.compile(
    r"^[^\w\n]*after[^\w\n]+(\d+(?:\.\d+)?)", re.IGNORECASE | re.MULTILINE
)
EVAL_REASON_RE = re.compile(
    r"^[^\w\n]*reason[^\w\n]+(\w.*)$", re.IGNORECASE | re.MULTILINE
)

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
    added: bool = False  # the PR adds the file (GitHub status "added")
    deletions: int = 0  # the part of `changes` that is removed lines; 0 when unknown
    # Whether the path at the head is a regular file reached through folders only; read
    # only for the operating notes. None when unknown.
    regular: bool | None = None


@dataclass(frozen=True)
class SizeCount:
    source: int  # lines counted towards [size] max_source_lines
    total: int  # lines counted towards [size] max_total_lines


@dataclass
class Classification:
    tier: str
    reasons: list[str] = field(default_factory=list)
    blocks: list[str] = field(
        default_factory=list
    )  # the gate refuses these at any tier
    touches_evaluation: bool = False
    size: SizeCount | None = None
    settings_change: bool = False  # changes the config, and isn't the setup PR
    settings_mix: list[str] = field(default_factory=list)  # unrelated paths beside it
    # The short SHA of the confirmed reformat the size leaves out, and a note for each named
    # SHA that still counted.
    not_counted: str | None = None
    size_notes: list[str] = field(default_factory=list)


def settings_related(path: str) -> bool:
    """True for the config file and the documents a settings question may carry."""
    config = cfg()
    return path == CONFIG_PATH or matches(
        path,
        (
            config.doc("narrative"),
            config.doc_pattern("narrative_entries"),
            config.doc_pattern("decisions"),
        ),
    )


def settings_mix(files: list[ChangedFile]) -> tuple[bool, list[str]]:
    """Whether the PR changes the config (it is not the PR that adds it), and the unrelated
    paths it carries alongside."""
    config_files = [f for f in files if CONFIG_PATH in (f.path, f.previous_path)]
    if not config_files or any(f.added for f in config_files):
        return False, []
    paths = {p for f in files for p in (f.path, f.previous_path) if p}
    return True, sorted(p for p in paths if not settings_related(p))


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
    # Moving the file away changes which config the tools find; moving one onto it with no
    # readable diff can't be checked.
    moved = f.previous_path and f.path != f.previous_path
    if moved and (f.previous_path in split or f.patch is None):
        return f"{path}: renamed, which changes the checks' configuration"
    if f.patch is None or f.text is None:
        return f"{path}: file not readable, so no way to check its [tool.*] tables"
    if tool_settings_changed(f.patch, f.text):
        return f"{path} changes a [tool.*] table, which defines the checks"
    return None


def operating_notes_risk(f: ChangedFile) -> str | None:
    """Why this change to the operating notes is Tier C, if it is: it could bring text the
    gate doesn't see into every agent's context (decision record 0060)."""
    notes = config_mod.OPERATING_NOTES_PATH
    if notes not in (f.path, f.previous_path):
        return None
    # Every added line, a `+++` one too: a file header names a path, which holds no import,
    # while skipping it would hide an added line that starts with `++`.
    added = [line for line in (f.patch or "").splitlines() if line.startswith("+")]
    if any(IMPORT_RE.search(line) for line in added):
        return (
            f"{notes} adds an @ import, which would bring another file into every "
            "agent's context"
        )
    if f.previous_path and f.previous_path != f.path:
        return f"{notes}: renamed onto or off it, which changes what every agent reads"
    if f.removed:
        return (
            f"{notes}: deleted, which takes the notes out of every agent's context and "
            "frees the path"
        )
    if f.regular is not True:
        return (
            f"{notes}: not a regular file at the head (a symlink, or a path through "
            "one), so the notes could come from a file the gate doesn't hold"
        )
    if f.patch is None:  # binary, too large, or a mode change: GitHub sends no patch
        return f"{notes}: not readable, so no way to check it for imports"
    return None


def size_counts(files: list[ChangedFile]) -> SizeCount:
    size = cfg().data["size"]
    counted = [f for f in files if not matches(f.path, size["generated"])]
    # Removed lines and tests count towards the total only.
    src_lines = sum(
        f.changes - f.deletions
        for f in counted
        if matches(f.path, size["source"])
        and not matches(f.path, size["not_source"])
        and not matches(f.path, size["tests"])
    )
    return SizeCount(src_lines, sum(f.changes for f in counted))


def size_blocks(files: list[ChangedFile]) -> list[str]:
    return count_blocks(size_counts(files))


def count_blocks(counts: SizeCount) -> list[str]:
    """The gate's size refusals for one count, so the size line and the gate agree."""
    size = cfg().data["size"]
    limit_src, limit_total = size["max_source_lines"], size["max_total_lines"]
    blocks = []
    if counts.source > limit_src:
        blocks.append(
            f"{counts.source} source lines added (limit {limit_src}): split it"
        )
    if counts.total > limit_total:
        blocks.append(
            f"{counts.total} lines changed in total (limit {limit_total}): split it"
        )
    return blocks


def settings_block(mix: list[str]) -> str:
    """The merge block for a PR that changes the config alongside unrelated files."""
    return (
        f"changes {CONFIG_PATH} alongside other work "
        f"({', '.join(mix)}): a setting change is a question for the "
        "owner, in a PR of its own with only its narrative entry or decision record. "
        "Take the setting change out of this PR; the lead opens a task for it"
    )


def classify(
    files: list[ChangedFile],
    needs_human: bool,
    size_files: list[ChangedFile] | None = None,
) -> Classification:
    """Work out a PR's tier from its changed files and linked tasks. The size is counted
    once, from `size_files` when given (what changed after a confirmed reformat), else from
    `files`."""
    result = _classify(files, needs_human, size_files)
    result.settings_change, result.settings_mix = settings_mix(files)
    if result.settings_mix:
        result.blocks.append(settings_block(result.settings_mix))
    return result


def _classify(
    files: list[ChangedFile],
    needs_human: bool,
    size_files: list[ChangedFile] | None = None,
) -> Classification:
    config = cfg()
    evaluation = config.data["evaluation"]
    # A rename touches both paths, so check the old one too.
    paths = sorted({p for f in files for p in (f.path, f.previous_path) if p})
    touches_eval = bool(evaluation["triggers"]) and any(
        matches(p, evaluation["triggers"]) for p in paths
    )
    size = size_counts(files if size_files is None else size_files)
    blocks = count_blocks(size)
    if touches_eval and any(matches(p, evaluation["expectations"]) for p in paths):
        # A score could otherwise be improved by moving the goalposts.
        blocks.append(
            "changes the evaluation expectations or scorer alongside the code they score"
        )

    # With [tiers] early_project on, the files it releases are Tier B, each reason naming it.
    early = config.early_project
    c_reasons: list[str] = []
    released: list[str] = []  # paths the setting moves to Tier B
    for p in paths:
        if config.is_tier_c_path(p):
            c_reasons.append(f"touches {p}")
        elif config.early_project_tier_b(p) or (early and defines_checks(p)):
            released.append(p)
        elif defines_checks(p):
            c_reasons.append(f"touches {p}")
    b_reasons = [f"touches {p} {EARLY_PROJECT}" for p in released]
    for f in files:
        if risk := split_toml_risk(f):
            if early:
                b_reasons.append(f"{risk} {EARLY_PROJECT}")
            else:
                c_reasons.append(risk)
        if risk := operating_notes_risk(f):
            c_reasons.append(risk)
    if needs_human:
        c_reasons.insert(0, "needs-human PR or task")
    if c_reasons:
        return Classification("C", c_reasons, blocks, touches_eval, size)

    # With [milestones] sign_off "none", the reports folder is in tier_b_paths.
    reports = config.doc_pattern("milestones") if config.sign_off == "none" else None
    tier_b = config.tier_b_paths()
    for p in paths:
        if p in released or not matches(p, tier_b):
            continue
        named = reports is not None and matches(p, (reports,))
        if named:
            b_reasons.append(f"touches {p} {SIGN_OFF_NONE}")
        elif p == config_mod.OPERATING_NOTES_PATH:
            b_reasons.append(f"touches {p} {OPERATING_NOTES}")
        else:
            b_reasons.append(f"touches {p}")
    if not files:
        b_reasons.append("no changed files")
    if b_reasons:
        return Classification("B", b_reasons, blocks, touches_eval, size)
    return Classification("A", ["no Tier B or C paths"], blocks, touches_eval, size)


def closed_tasks(body: str) -> list[str]:
    """The issue numbers a PR body closes (`Closes #12`), in order."""
    return sorted(set(CLOSES_ISSUE_RE.findall(body)), key=int)


def human_review_section(body: str) -> str | None:
    found = SECTION_RE.search(body)
    return found.group(1) if found else None


def unresolved(section: str, marker: re.Pattern[str]) -> list[str]:
    """Items with this marker and no `**Resolved** in <sha>`."""
    return [
        ln
        for ln in section.splitlines()
        if marker.search(ln) and not RESOLVED_RE.search(ln)
    ]


def heading(comment: str) -> str:
    """A comment's first line without Markdown heading or bold markers."""
    first = comment.strip().split("\n", 1)[0]
    return first.lstrip("#* ").strip()


def is_placeholder(value: str) -> bool:
    """True if a required field says nothing, whatever its case, punctuation or bold."""
    return re.sub(r"(?:[^\w/]|_)+", " ", value).strip(" /").lower() in PLACEHOLDERS


def has_confirm_later(body: str) -> bool:
    """True if the header, above the first section, records a decision."""
    return confirm_later_failure(body) is None


def confirm_later_failure(body: str) -> str | None:
    """Why a Tier B PR's header has no usable `**Confirm later:**` entry, or None if it has.

    The header is the body above the first `## ` heading, without HTML comments. The entry is
    the rest of the marker's line, up to a `·`. Only when the marker is alone on its line (a
    list bullet aside) is it the lines below the marker, up to the first blank line. It counts unless every line is a placeholder.
    """
    text = HTML_COMMENT_RE.sub("", body)
    first = FIRST_SECTION_RE.search(text)
    header = text[: first.start()] if first else text
    marker = CONFIRM_LATER_RE.search(header)
    if not marker:
        below = CONFIRM_LATER_RE.search(text)
        if below:
            titles = SECTION_TITLE_RE.findall(text[: below.start()]) or [""]
            return (
                f"Tier B, but the **Confirm later:** entry is below the '## {titles[-1]}' "
                "heading: move it into the header, above the first section"
            )
        return (
            "Tier B, but the header has no **Confirm later:** entry: add one directly below "
            "the header line, with what was decided, the reason and how to undo it"
        )
    before = header[header.rfind("\n", 0, marker.start()) + 1 : marker.start()]
    first_line, _, rest = header[marker.end() :].partition("\n")
    lines = [first_line.split("·", 1)[0].strip()]
    if not first_line.strip() and not LIST_BULLET_RE.sub("", before.strip()):
        lines = list(takewhile(str.strip, rest.splitlines()))
    if not all(is_placeholder(line) for line in lines):
        return None
    quoted = " ".join(LIST_BULLET_RE.sub("", ln.strip()).strip() for ln in lines)
    return (
        f"Tier B, but the **Confirm later:** entry is empty or a placeholder ('{quoted}'): "
        "record each decision, with the reason and how to undo it"
    )


def checks_statement_failure(review: str) -> str | None:
    """Why this review doesn't state the §7.3 checks, or None if it does."""
    found = CHECKS_LINE_RE.search(review)
    if not found:
        return "the latest Independent review has no 'Checks done:' line"
    line = found.group(0)
    missing = [
        name for name, word in REQUIRED_CHECK_WORDS.items() if not word.search(line)
    ]
    if missing:
        return f"'Checks done:' doesn't mention {', '.join(missing)}"
    if not_done := CHECK_NOT_DONE_RE.search(line):
        pad = (QUOTE_LEN - len(not_done.group(0))) // 2
        start, end = max(0, not_done.start() - pad), not_done.end() + pad
        return f"'Checks done:' says a check was not done ('{line[start:end].strip()}')"
    unquoted = STATUS_SKIPPED_RE.sub("", line)
    found_skips = [
        (found.start(), name, found.group(0))
        for name, pattern in CHECK_SKIPPED_RES.items()
        if (found := pattern.search(unquoted))
    ]
    if found_skips:
        _, name, quote = min(found_skips)
        if len(quote) > QUOTE_LEN:  # keep both ends: the check's name and "skipped"
            tail = (QUOTE_LEN - 5) // 2
            quote = f"{quote[: QUOTE_LEN - 5 - tail]} ... {quote[-tail:]}"
        return (
            f"'Checks done:' says the {name} check was skipped ('{quote}'): do it, or write "
            f"'{name} n/a' with the reason if it doesn't apply"
        )
    return None


def evaluation_failure(owned: list[str], head: str) -> str | None:
    """Why this PR has no acceptable evaluation scores, or None if it has."""
    comments = [
        c
        for c in owned
        if heading(c).lower().startswith("evaluation scores") and head[:7] in c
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
    if float(after.group(1)) < float(before.group(1)) and all(
        map(is_placeholder, reasons)
    ):
        return (
            f"score fell from {before.group(1)} to {after.group(1)} with no 'Reason:'"
        )
    return None


def latest_review_comment(comments: list[dict[str, Any]]) -> dict[str, Any] | None:
    """The owner account's latest "Independent review" comment, the one the gate reads, with
    its body as text, or None."""
    reviews = [
        {**c, "body": c.get("body") or ""}
        for c in comments
        if is_owner(c)
        and heading(c.get("body") or "").lower().startswith("independent review")
    ]
    return reviews[-1] if reviews else None


def latest_review(comments: list[dict[str, Any]]) -> str | None:
    """The body of the owner account's latest "Independent review" comment, or None."""
    review = latest_review_comment(comments)
    return review["body"] if review else None


def review_failure(
    comments: list[dict[str, Any]],
    head: str,
    commits: Sequence[dict[str, Any]],
    section: str | None,
    unchanged: Callable[[str, str], bool] | None = None,
) -> str | None:
    """Why the owner account's latest "Independent review" doesn't let the gate merge at
    `head`, or None: there is none, or it doesn't cover the head as the queue reads it
    (`review_gap`, with the PR's `commits`, oldest first, its "For human review"
    `section` and `unchanged`). With no commits and no `unchanged`, only a review that names
    the head covers it."""
    review = latest_review_comment(comments)
    if review is None:
        return "no 'Independent review' comment from the owner account"
    gap = review_gap(review, head, list(commits), section, unchanged)
    if gap is None:
        return None
    return (
        f"the latest 'Independent review' doesn't cover the head {head[:SHA_LEN]}: "
        "the commits since need a second review" + (f" ({gap})" if gap else "")
    )


def formatting_shas(review: str) -> list[str]:
    """The SHAs, in lower case and in order, on the review's unquoted `Formatting only:` line.
    The field must hold only SHAs, separated by commas or spaces (bold and trailing
    punctuation allowed): anything else on it, such as `n/a (abc1234 differs)`, confirms
    nothing."""
    found = FORMATTING_RE.search(review)
    if not found:
        return []
    words = re.split(r"[\s,]+", found.group(1))
    shas = [w.strip("*_`").rstrip(".;!").strip("*_`").lower() for w in words]
    shas = [s for s in shas if s]
    if not shas or not all(SHORT_SHA_RE.fullmatch(s) for s in shas):
        return []
    return list(dict.fromkeys(shas))


def reviewed_head(review: str) -> str | None:
    """The full head SHA, in lower case, on the review's first unquoted `Checked at <sha>`
    line, or None when no such line holds a 40-character SHA on the same line."""
    found = CHECKED_AT_RE.search(review)
    return found.group(1).lower() if found else None


def first_commit_reformat(
    shas: list[str], commits: list[dict[str, Any]], head: str
) -> tuple[str | None, list[str]]:
    """The full SHA of the PR's first commit when `shas` names it, the commits (as
    `pulls/<n>/commits` lists them, oldest first) form one line of single-parent commits
    ending at `head`, and no commit carries the Test-Author trailer; else None. Also a note
    for every named SHA that still counts."""
    if not commits:
        return None, [
            f"formatting-only commit {s} is not in this PR: counted" for s in shas
        ]
    first = commits[0]["sha"].lower()
    parents = [[p["sha"] for p in c.get("parents") or []] for c in commits]
    one_line = (
        commits[-1]["sha"] == head
        and len(parents[0]) == 1
        and all(p == [before["sha"]] for before, p in zip(commits, parents[1:]))
    )
    test_first = any(has_test_author_trailer(c) for c in commits)
    reformat: str | None = None
    notes: list[str] = []
    for sha in shas:
        if first.startswith(sha) and one_line and test_first:
            notes.append(
                f"formatting-only commit {sha} is not allowed in a test-first PR: counted; "
                "put the reformat in its own PR"
            )
        elif first.startswith(sha) and one_line:
            reformat = reformat or commits[0]["sha"]
        elif any(c["sha"].lower().startswith(sha) for c in commits):
            notes.append(
                f"formatting-only commit {sha} is not the PR's first commit: counted"
            )
        else:
            notes.append(f"formatting-only commit {sha} is not in this PR: counted")
    return reformat, notes


def is_owner(comment: dict[str, Any]) -> bool:
    """True if the configured owner's login wrote this comment or opened this PR or issue.
    Agents post as the owner's account, and anyone can comment on a public repo, so nobody
    else's count."""
    owner = cfg().owner.lower()
    login = ((comment.get("user") or {}).get("login") or "").lower()
    return bool(owner) and login == owner


# The local status (`[checks] where = "local"`) and its run record, `base=<sha> <step>=...`,
# whose `base=` SHA is the default branch's commit the head was tested with (decision
# record 0044).
LOCAL_STATUS = config_mod.CHECK_STATUS_CONTEXT
SHA_RE = re.compile(r"[0-9a-f]{40}")
RUN_RECORD_RE = re.compile(r"^base=([0-9a-f]{40})(?:\s|$)")


def local_checks() -> bool:
    return cfg().get("checks", "where") == "local"


def run_record_base(status: CommitStatus | None) -> str | None:
    """The `base=` SHA of a passing local status's run record, or None."""
    if status is None or status.state != "success":
        return None
    found = RUN_RECORD_RE.match(status.description)
    return found.group(1) if found else None


def run_record_failure(
    status: CommitStatus | None, tip: str | None, number: int
) -> str | None:
    """Why the local status doesn't meet the merge check, or None if it passed against the
    default branch's current commit, `tip` (None: unknown, which never meets it)."""
    branch = cfg().default_branch
    if status is None:
        return f"no {LOCAL_STATUS} status on the head commit: run gc-factory checks {number}"
    if status.state == "pending":
        return f"{LOCAL_STATUS} is still running"
    if status.state != "success":
        detail = f": {status.description}" if status.description else ""
        return f"{LOCAL_STATUS} is {status.state}{detail}"
    base = run_record_base(status)
    if base is None:
        return (
            f"{LOCAL_STATUS} has no run record naming the default branch's commit "
            f"(base=<40-character SHA>): run gc-factory checks {number}"
        )
    if tip is None:
        return (
            f"{LOCAL_STATUS} passed against {branch} at {base[:SHA_LEN]}, but "
            f"{branch}'s current commit wasn't read"
        )
    if base != tip:
        return (
            f"{LOCAL_STATUS} passed against {branch} at {base[:SHA_LEN]}, but {branch} is "
            f"now at {tip[:SHA_LEN]}: run gc-factory checks {number} again"
        )
    return None


def only_a_status(name: str) -> str:
    return (
        f"check '{name}' is reported only as a commit status: the gate takes required "
        "checks from check runs unless [checks] statuses names it"
    )


def check_failures(
    checks: dict[str, str],
    statuses: dict[str, CommitStatus] | None = None,
    tip: str | None = None,
    number: int = 0,
) -> list[str]:
    """Why the CI results don't allow a merge. `checks` are the check runs and `statuses`
    the commit statuses on the head commit; `tip` is the default branch's current commit.

    Each required check must have passed: as a check run, or as a commit status where
    [checks] statuses names it. Every other check run and commit status must have passed
    too. With none required, Actions mode needs at least one check run. Local mode needs
    the `gc-factory/checks` status, passed against `tip` (`run_record_failure`). Unknown
    statuses or tip fail closed in local mode.
    """
    config = cfg()
    required = config.get("checks", "required")
    named = config.get("checks", "statuses")
    local = local_checks()
    known = statuses or {}
    failures: list[str] = []
    if not local and not required and not checks:
        failures.append(
            "no check runs reported on the head commit "
            "(a commit status counts only when [checks] statuses names it)"
        )
    for name in required:
        if name in named:
            status = known.get(name)
            if status is None or status.state != "success":
                failures.append(
                    f"check '{name}' is {status.state if status else 'missing'}"
                )
        elif checks.get(name) != "success":
            if name not in checks and name in known:
                failures.append(only_a_status(name))
            else:
                failures.append(f"check '{name}' is {checks.get(name, 'missing')}")
    met_by_runs = set(required) - set(named)
    for name, state in sorted(checks.items()):
        if name not in met_by_runs and state != "success":
            failures.append(f"check '{name}' is {state}")
    for name, status in sorted(known.items()):
        if name in named or (local and name == LOCAL_STATUS):
            continue
        if status.state != "success":
            failures.append(f"commit status '{name}' is {status.state}")
    if local and (problem := run_record_failure(known.get(LOCAL_STATUS), tip, number)):
        failures.append(problem)
    return failures


def gate_failures(
    pr: dict[str, Any],
    classification: Classification,
    checks: dict[str, str],
    comments: list[dict[str, Any]],
    statuses: dict[str, CommitStatus] | None = None,
    tip: str | None = None,
    *,
    commits: Sequence[dict[str, Any]] = (),
    unchanged: Callable[[str, str], bool] | None = None,
) -> list[str]:
    """Every reason an agent may not merge this PR. Empty means it may.

    `checks` and `statuses` are the head commit's check runs and commit statuses, and `tip`
    the default branch's current commit, read in local mode only (`check_failures`).
    `comments` are REST issue comments. Only the owner's count: agents post as the
    owner, and anyone can comment on a public repo. The latest review must cover the head
    (`review_failure`), read with the PR's `commits` and `unchanged` (`rebase_unchanged`);
    the defaults only make that stricter.
    """
    config = cfg()
    failures: list[str] = []
    head = pr["head"]["sha"]
    labels = {label["name"] for label in pr["labels"]}

    if not config.owner:
        failures.append(
            "no owner login in .factory/config.toml, so no review can be trusted"
        )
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
        failures.append(
            f"mergeable_state is {pr.get('mergeable_state')!r}, not 'clean'"
        )

    failures += check_failures(checks, statuses, tip, pr["number"])

    body = pr.get("body") or ""
    if not CLOSES_ISSUE_RE.search(body):
        failures.append("body has no 'Closes #N'")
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
    if classification.tier == "B" and (problem := confirm_later_failure(body)):
        failures.append(problem)

    owned = [c.get("body") or "" for c in comments if is_owner(c)]
    if problem := review_failure(comments, head, commits, section, unchanged):
        failures.append(problem)
    review = latest_review(comments)
    if review is not None and (problem := checks_statement_failure(review)):
        failures.append(problem)
    delivery = [c for c in owned if heading(c).lower().startswith("delivery review")]
    if not any(head[:7] in c and VERDICT_RE.search(c) for c in delivery):
        failures.append(
            f"no 'Delivery review' with 'Verdict: merge' naming the head SHA {head[:7]}"
        )
    if classification.touches_evaluation and (
        problem := evaluation_failure(owned, head)
    ):
        failures.append(problem)
    return failures


# --- Test change report ----------------------------------------------------------


def hunks(patch: str) -> list[list[str]]:
    """A patch's lines, split at each `@@` hunk header."""
    return [lines for _, lines in numbered_hunks(patch)]


def numbered_hunks(patch: str) -> list[tuple[int | None, list[str]]]:
    """A patch's hunks, each with the head's line number of its first line (the `+<start>`
    in its `@@` header; None before the first header)."""
    result: list[tuple[int | None, list[str]]] = []
    for line in patch.splitlines():
        if line.startswith("@@") or not result:
            found = HUNK_RE.search(line) if line.startswith("@@") else None
            result.append((int(found.group(1)) if found else None, []))
        if not line.startswith("@@"):
            result[-1][1].append(line)
    return result


def _walk_up(lines: list[str], i: int) -> tuple[str | None, bool]:
    """`enclosing_assertion`'s walk over these patch lines: what it found, and whether it
    reached the top without stopping."""

    def indent(line: str) -> int:
        expanded = line[1:].expandtabs()
        return len(expanded) - len(expanded.lstrip())

    # A line inside a triple-quoted string an earlier line opened is walked from that line.
    quote, opener = None, i
    for k, line in enumerate(lines[:i]):
        if line[:1] not in (" ", "+"):
            continue
        if quote is None:
            quote = next((q for q in ('"""', "'''") if line.count(q) % 2), None)
            opener = k
        elif line.count(quote) % 2:
            quote = None
    if quote is not None:
        stripped = lines[opener][1:].strip()
        if ASSERTION_START_RE.search(stripped):
            return (stripped if lines[opener].startswith(" ") else None), False
        i = opener
    first = lines[i][1:].strip()
    block = indent(lines[i]) + (first[:1] in (")", "]", "}"))
    for line in reversed(lines[:i]):
        stripped = line[1:].strip()
        if line.startswith("\\") or not stripped or stripped[0] in ")]}":
            continue
        if indent(line) >= block:
            continue
        stop = indent(line) == 0
        if line.startswith("+"):
            if stop:
                return None, False
            continue
        if ASSERTION_START_RE.search(stripped):
            return (stripped if line.startswith(" ") else None), False
        if stop:
            return None, False
        block = indent(line)
    return None, True


def enclosing_assertion(
    hunk: list[str], i: int, above: Callable[[], list[str]] | None = None
) -> str | None:
    """The existing assertion whose lines hold line `i` of this hunk, stripped, or None.

    The walk goes up from the line: to the nearest earlier line indented less than it,
    then from there to the nearest indented less again, and so on. It skips blank lines,
    `\\ No newline` notes, lines that start with a closing bracket, and added lines, so it
    reads the existing code's shape. It stops at the first such line that starts an
    assertion (`ASSERTION_START_RE`), and at a line at column 0 (an added one too, so a
    new test's lines don't reach back into the test above). A `def` or `class` deeper
    than that doesn't stop it, so a change inside a function defined inside an existing
    `with pytest.raises(...)` block is listed under the block. Only an assertion on an
    unchanged line counts: a removed one is listed by itself. A line that starts with a
    closing bracket (`) == 3`) belongs to the line at its own indent that opened it, so
    it is walked from one column deeper. A line inside a triple-quoted string that an
    earlier unchanged or added line opened (an odd number of `\"\"\"` or `'''` above it)
    is walked from the line that opened it.

    When the walk reaches the hunk's top without stopping, and `above` is given, it walks
    again with `above()` before the hunk: the head file's lines above the hunk, nearest
    last, read as unchanged. With None, or no lines, the walk ends at the hunk's top.
    """
    found, reached_top = _walk_up(hunk, i)
    if not reached_top or above is None:
        return found
    head = [" " + line for line in above()]
    return _walk_up(head + hunk, len(head) + i)[0] if head else found


def assertion_changes(
    path: str, patch: str, head_text: Callable[[], str | None] | None = None
) -> list[str]:
    """Assertions a test file's patch deletes or changes, and any skips or live marks it
    adds. A change to a line inside an existing assertion that spans lines (its arguments,
    or the body of a `with pytest.raises(...)` block) is listed under the assertion's first
    line, once per hunk. `head_text` returns the file's text at the PR's head, for a walk
    that reaches past its hunk's start; it is called at most once, and only then."""
    head: list[list[str]] = []

    def head_lines() -> list[str]:
        if not head:
            text = head_text() if head_text is not None else None
            head.append(text.splitlines() if text is not None else [])
        return head[0]

    findings: list[str] = []
    for start, hunk in numbered_hunks(patch):

        def above(start: int | None = start) -> list[str]:
            return head_lines()[: max(start - 1, 0)] if start is not None else []

        removed = [ln[1:].strip() for ln in hunk if ln.startswith("-")]
        added = [ln[1:].strip() for ln in hunk if ln.startswith("+")]
        replaced = any(ASSERTION_RE.search(ln) for ln in added)
        for line in removed:
            # The same line on both sides is only a change of indent or a move.
            if ASSERTION_RE.search(line) and line not in added:
                findings.append(
                    f"{path}: {'changed' if replaced else 'deleted'}: {line}"
                )
        inside: list[str] = []
        for i, line in enumerate(hunk):
            stripped = line[1:].strip()
            if line[:1] not in ("-", "+") or not stripped:
                continue
            if ASSERTION_RE.search(stripped):
                continue
            found = enclosing_assertion(
                hunk, i, above if head_text is not None else None
            )
            if found and found not in inside:
                inside.append(found)
        findings += [f"{path}: changed: {line}" for line in inside]
        findings += [
            f"{path}: skip or live marker added: {ln}"
            for ln in added
            if SKIP_RE.search(ln) and ln not in removed
        ]
    return findings


def diff_findings(
    files: list[ChangedFile], text_at: Callable[[str], str | None] | None = None
) -> list[str]:
    """The test change report's first part, from the PR's whole diff. `text_at(path)`, if
    given, returns a file's text at the PR's head, for walks past a hunk's start."""
    tests = cfg().get("size", "tests")
    findings: list[str] = []
    for f in files:
        if not matches(f.path, tests):
            continue
        if f.patch is not None:
            head_text = (lambda p=f.path: text_at(p)) if text_at is not None else None
            findings += assertion_changes(f.path, f.patch, head_text)
        elif f.changes:
            findings.append(f"{f.path}: no diff available, so check it by hand")
    return findings


def is_test_commit(commit: dict[str, Any]) -> bool:
    message: str = commit["commit"]["message"]
    return bool(TEST_COMMIT_RE.match(message))


def has_test_author_trailer(commit: dict[str, Any]) -> bool:
    """True if the trailer block at the end of the message has the trailer.

    The block is the run of trailer-only paragraphs at the end; the subject is never in it.
    """
    message: str = commit["commit"]["message"]
    paragraphs = [
        p.strip("\n") for p in re.split(r"\n[^\S\n]*\n(?:[^\S\n]*\n)*", message.strip())
    ]
    block: list[str] = []
    for paragraph in reversed(paragraphs[1:]):
        lines = paragraph.splitlines()
        if not all(TRAILER_LINE_RE.match(line) for line in lines):
            break
        block.extend(lines)
    return any(TEST_AUTHOR_TRAILER_RE.match(line) for line in block)


def test_author_commits(commits: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """The `test:` commits with the trailer at the start of the branch."""
    return list(
        takewhile(lambda c: is_test_commit(c) and has_test_author_trailer(c), commits)
    )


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


def changed_file(f: dict[str, Any]) -> ChangedFile:
    """A file as GitHub lists it in a PR's files or a compare's."""
    return ChangedFile(
        f["filename"],
        f["additions"] + f["deletions"],
        f.get("previous_filename"),
        f.get("patch"),
        removed=f.get("status") == "removed",
        added=f.get("status") == "added",
        deletions=f["deletions"],
    )


def fetch_files(number: int) -> list[ChangedFile]:
    return [
        changed_file(f)
        for f in gh_api(f"pulls/{number}/files?per_page=100", paginate=True)
    ]


COMPARE_MAX_FILES = 300  # GitHub lists at most this many files in a compare (GH-18)


def fetch_compare_files(base: str, head: str) -> list[ChangedFile] | None:
    """The files changed from `base` to `head`, or None when GitHub lists 300 or more, as
    it may then have left some out."""
    # relies on GH-18 (a compare lists the changed files, at most 300)
    listed = gh_api(f"compare/{base}...{head}").get("files") or []
    if len(listed) >= COMPARE_MAX_FILES:
        return None
    return [changed_file(f) for f in listed]


def fetch_text(path: str, sha: str) -> str | None:
    """A file's text at a commit, or None if GitHub doesn't send it inline."""
    data = gh_api(f"contents/{path}?ref={sha}")
    if not isinstance(data, dict) or data.get("encoding") != "base64":
        return None
    return base64.b64decode(data["content"]).decode("utf-8", errors="replace")


# Tree modes: a folder, and a regular file (120000 is a symlink, 160000 a submodule).
FOLDER_MODE = "040000"
REGULAR_MODES = ("100644", "100755")


def regular_from_modes(modes: Iterator[tuple[bool, str | None]]) -> bool | None:
    """Judge a path from the tree modes of its parts, each folder's and then the file's,
    read lazily: False at the first that is the wrong kind, None at one that can't be read."""
    for is_file, mode in modes:
        if mode is None:
            return None
        if mode not in (REGULAR_MODES if is_file else (FOLDER_MODE,)):
            return False
        if is_file:
            return True
    return None


def fetch_regular(path: str, sha: str) -> bool | None:
    """Whether `path` at commit `sha` is a regular file reached through folders only, from
    GitHub's trees one folder at a time (no `recursive`); None when an entry is missing or
    an answer can't be read, which the gate treats as not regular."""
    parts = path.split("/")

    def modes() -> Iterator[tuple[bool, str | None]]:
        tree = sha
        for i, part in enumerate(parts):
            try:
                data = gh_api(f"git/trees/{tree}")
            except SystemExit:  # gh failed
                data = None
            entries = data.get("tree") if isinstance(data, dict) else None
            found = [e for e in entries or [] if e.get("path") == part]
            entry = found[0] if found else {}
            yield i == len(parts) - 1, entry.get("mode")
            tree = entry.get("sha")

    return regular_from_modes(modes())


def local_regular(path: str, ref: str, cwd: Path | None) -> bool | None:
    """`fetch_regular` for a local ref, with `git ls-tree` for each folder and the file."""
    parts = path.split("/")

    def modes() -> Iterator[tuple[bool, str | None]]:
        for i in range(len(parts)):
            prefix = "/".join(parts[: i + 1])
            args = ["ls-tree", "-z", "--full-tree", ref, "--", prefix]
            try:
                out = config_mod.git(*config_mod.IGNORE_REPLACE_REFS, *args, cwd=cwd)
            except (OSError, subprocess.SubprocessError, ValueError):
                out = None
            listed = out.stdout.split("\0") if out and out.returncode == 0 else []
            entry = next((e for e in listed if e.endswith(f"\t{prefix}")), "")
            yield i == len(parts) - 1, entry.split(" ", 1)[0] or None

    return regular_from_modes(modes())


def linked_task_labels(body: str) -> list[set[str]]:
    """The labels of each task the PR body closes."""
    ids = closed_tasks(body)
    return [{label["name"] for label in gh_api(f"issues/{n}")["labels"]} for n in ids]


def local_changed_files(
    base: str, ref: str, cwd: Path | None = None
) -> list[ChangedFile]:
    """The files changed from `base` to `ref` in local git, as GitHub would list them.
    Paths are relative to the repository's top folder, whatever the current folder."""
    top = config_mod.repo_root(cwd) or cwd
    numstat = _local_git(
        ["diff", "--no-color", "--no-ext-diff", "-M", "--numstat", "-z", base, ref], top
    ).split("\0")
    status = _local_git(
        ["diff", "--no-color", "--no-ext-diff", "-M", "--name-status", "-z", base, ref],
        top,
    ).split("\0")
    counts: list[tuple[str, str, str | None]] = []  # (added, deleted, previous path)
    paths: list[str] = []
    i = 0
    while i < len(numstat) and numstat[i]:
        added, deleted, path = numstat[i].split("\t", 2)
        if path:
            counts.append((added, deleted, None))
            paths.append(path)
            i += 1
        else:  # a rename: the old and the new path follow as their own fields
            counts.append((added, deleted, numstat[i + 1]))
            paths.append(numstat[i + 2])
            i += 3
    kinds: dict[str, str] = {}
    i = 0
    while i < len(status) and status[i]:
        code = status[i][0]
        step = 3 if code in "RC" else 2
        kinds[status[i + step - 1]] = code
        i += step
    files = []
    for path, (added, deleted, previous) in zip(paths, counts, strict=True):
        binary = added == "-"
        f = ChangedFile(
            path,
            0 if binary else int(added) + int(deleted),
            previous,
            removed=kinds.get(path) == "D",
            added=kinds.get(path) == "A",
            deletions=0 if binary else int(deleted),
        )
        if path in split_toml_paths() and not f.removed:
            diff = _local_git(
                ["diff", "--no-color", "--no-ext-diff", base, ref, "--", path], top
            )
            # GitHub's patch starts at the first hunk, with no file header lines.
            f.patch = diff[diff.find("@@") :] if "@@" in diff else ""
            f.text = _local_git(["show", f"{ref}:{path}"], top)
        if path == config_mod.OPERATING_NOTES_PATH and not f.removed:
            diff = _local_git(
                ["diff", "--no-color", "--no-ext-diff", "--no-textconv", base, ref]
                + ["--", path],
                top,
            )
            # As GitHub's: from the first hunk, and none for a binary file.
            f.patch = diff[diff.find("@@") :] if "@@" in diff and not binary else None
            f.regular = local_regular(path, ref, top)
        files.append(f)
    return files


def _local_git(args: list[str], cwd: Path | None) -> str:
    result = config_mod.git(*args, cwd=cwd)
    return result.stdout if result.returncode == 0 else ""


def classify_local(ref: str, cwd: Path | None = None) -> tuple[Classification, str]:
    """Classify the changes on `ref` since its merge base with the default branch on
    origin, as `classify_pr` would for the PR, and return the base SHA with the result.
    A reformat is never left out: a local count can't see a review."""
    top = config_mod.repo_root(cwd) or cwd
    branch = cfg().default_branch
    remote = f"refs/remotes/origin/{branch}"
    try:
        fetched = (
            config_mod.git(
                "fetch", "--quiet", "origin", f"+refs/heads/{branch}:{remote}", cwd=top
            ).returncode
            == 0
        )
    except subprocess.TimeoutExpired:
        fetched = False
    if not fetched:
        print(
            f"warning: could not fetch origin/{branch}; using the last fetch",
            file=sys.stderr,
        )
    resolved = config_mod.git(
        "rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}", cwd=top
    )
    if resolved.returncode != 0:
        sys.exit(f"{ref}: not a git ref")
    merged = config_mod.git("merge-base", ref, remote, cwd=top)
    if merged.returncode != 0:
        sys.exit(f"{ref}: no merge base with origin/{branch}")
    base = merged.stdout.strip()
    name = _local_git(["rev-parse", "--abbrev-ref", ref], top).strip()
    task = re.match(r"task-(\d+)-", name)
    needs_human = False
    if task:
        labels = gh_api(f"issues/{task.group(1)}")["labels"]
        needs_human = NEEDS_HUMAN_LABEL in {label["name"] for label in labels}
    return classify(local_changed_files(base, ref, top), needs_human), base


def fetch_comments(number: int) -> list[dict[str, Any]]:
    """The PR's issue comments, oldest first."""
    result: list[dict[str, Any]] = gh_api(
        f"issues/{number}/comments?per_page=100", paginate=True
    )
    return result


def classify_pr(
    pr: dict[str, Any], comments: list[dict[str, Any]] | None = None
) -> Classification:
    """Classify a PR from GitHub. Over a size limit, when the latest owner review confirms
    that the PR's first commit is formatting only, the size is counted from what changed
    after it. `comments` are the PR's issue comments; if not given, they're read only
    then."""
    number = pr["number"]
    labels = {label["name"] for label in pr["labels"]}
    linked = linked_task_labels(pr.get("body") or "")
    needs_human = NEEDS_HUMAN_LABEL in labels or any(
        NEEDS_HUMAN_LABEL in t for t in linked
    )
    files = fetch_files(number)
    for f in files:
        if f.path in split_toml_paths() and not f.removed:
            f.text = fetch_text(f.path, pr["head"]["sha"])
        if f.path == config_mod.OPERATING_NOTES_PATH and not f.removed:
            f.regular = fetch_regular(f.path, pr["head"]["sha"])
    # The commits and the compare are read only when they could change the result.
    if not size_blocks(files):
        return classify(files, needs_human)
    comments = fetch_comments(number) if comments is None else comments
    review = latest_review(comments)
    shas = formatting_shas(review) if review else []
    if not shas:
        return classify(files, needs_human)
    head = pr["head"]["sha"]
    commits = gh_api(f"pulls/{number}/commits?per_page=100", paginate=True)
    reformat, notes = first_commit_reformat(shas, commits, head)
    size_files = fetch_compare_files(reformat, head) if reformat else None
    if reformat and size_files is None:
        notes.append(
            f"formatting-only commit {reformat[:SHA_LEN]}: too many files to compare: "
            "counted"
        )
    result = classify(files, needs_human, size_files)
    if reformat and size_files is not None:
        result.not_counted = reformat[:SHA_LEN]
    result.size_notes = notes
    return result


# CI states that mean a check hasn't finished; any other state but "success" is failing.
CI_PENDING = frozenset(
    {"queued", "in_progress", "pending", "waiting", "requested", "missing"}
)


def fetch_checks(sha: str) -> dict[str, str]:
    """The check runs on the commit, by name: the newest run of each, with its conclusion
    or, until it finishes, its status. Only a GitHub App can post a check run."""
    # relies on GH-07 and GH-09 (only a GitHub App can post a check run)
    pages = gh_api(f"commits/{sha}/check-runs?per_page=100", paginate=True)
    latest: dict[str, dict[str, Any]] = {}
    for run in (run for page in pages for run in page["check_runs"]):
        name = run["name"]  # a re-run leaves the older run in the list; keep the newest
        if name not in latest or run["started_at"] > latest[name]["started_at"]:
            latest[name] = run
    return {name: run["conclusion"] or run["status"] for name, run in latest.items()}


@dataclass(frozen=True)
class CommitStatus:
    """A commit status: its state and its description (empty when none was set)."""

    state: str
    description: str


def fetch_statuses(sha: str) -> dict[str, CommitStatus]:
    """The commit statuses on the commit, by context. Anyone with write access can post
    one, so a status meets a required check only where [checks] statuses names it."""
    # relies on GH-01 (a commit status can be posted with any write-access token) and GH-07
    # GitHub's combined status already keeps only the latest status of each context.
    pages = gh_api(f"commits/{sha}/status?per_page=100", paginate=True)
    return {
        status["context"]: CommitStatus(
            status["state"], status.get("description") or ""
        )
        for page in pages
        for status in page["statuses"]
    }


def default_branch_tip() -> str:
    """The SHA of the default branch's current commit, which a local run must name."""
    # relies on GH-07
    branch = cfg().default_branch
    data = gh_api(f"git/ref/heads/{branch}")
    sha = (data.get("object") or {}).get("sha") if isinstance(data, dict) else None
    if not isinstance(sha, str) or not SHA_RE.fullmatch(sha):
        sys.exit(f"can't read the current commit of {branch} from GitHub")
    return sha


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


MERGE_NOW_LABEL = "merge-now"


MERGE_AFTER_FIELD = re.compile(r"merge[^\w\n]+after[^\w\n]*:[ \t*_]*", re.IGNORECASE)
NAMES_NO_PR = re.compile(
    r"(any[^\w\n]+order|nothing|none|no[^\w\n]+dependenc(?:y|ies)|n/a)(?![\w/])",
    re.IGNORECASE,
)


@dataclass
class MergeAfter:
    """What a "Merge after" field names: its PR numbers, in order, and its text when that
    names no `#N` and no "nothing to wait for" word (None otherwise)."""

    prs: list[int]
    unreadable: str | None = None


def merge_after(body: str) -> MergeAfter:
    """The PR numbers a "Merge after" field names. The field is read from the header (the
    lines before the first blank line), bold or not, in any case. A field that starts "any
    order", "nothing", "none", "no dependency" or "n/a" names none, whatever its explanation
    mentions; so does a missing field. Any other field without a `#N` is `unreadable`."""
    for line in takewhile(str.strip, body.splitlines()):
        found = MERGE_AFTER_FIELD.search(line)
        if found:
            rest = line[found.end() :]
            if NAMES_NO_PR.match(rest):
                return MergeAfter([])
            prs = [int(n) for n in re.findall(r"#(\d+)", rest)]
            return MergeAfter(prs, None if prs else rest.strip(" \t*_"))
    return MergeAfter([])


def merge_after_state(number: int) -> str:
    """`merged`, `open`, `closed` (without merging), `not-a-pr` (GitHub answers 404: an
    issue, or no such number) or `unknown` (any other error). `gh.run`, not `gh_api`, which
    exits on every error, so that a 404 can be told from the rest."""
    try:
        result = gh.run("api", f"repos/{cfg().repo}/pulls/{number}")
        if result.returncode != 0:
            return "not-a-pr" if "(HTTP 404)" in result.stderr else "unknown"
        pr = json.loads(result.stdout)
    except (SystemExit, ValueError):
        return "unknown"
    if not isinstance(pr, dict):
        return "unknown"
    if pr.get("merged"):
        return "merged"
    return "closed" if pr.get("state") == "closed" else "open"


def pr_merged(number: int) -> bool:
    """True only when REST says the PR is merged. A 404 (an issue, or nothing), another
    error or an unmerged PR is False, so the rule fails closed."""
    return merge_after_state(number) == "merged"


def merge_now(stage: str, after: list[int], is_merged: Callable[[int], bool]) -> bool:
    """Whether the owner can merge the PR right now."""
    return stage == "awaiting-owner" and all(is_merged(n) for n in after)


def merge_after_notes(after: MergeAfter, state: Callable[[int], str]) -> list[str]:
    """Why a "Merge after" field keeps `merge-now` off, where the reason is its wording or
    the numbers it names. Waiting for an open PR is normal and needs no note."""
    if after.unreadable is not None:
        return [
            (
                f"Merge after says '{after.unreadable}', which names no PR number, so "
                'merge-now stays off: name the PR as #<n>, or write "any order"'
            )
        ]
    notes: list[str] = []
    for n in after.prs:
        found = state(n)
        if found == "not-a-pr":
            notes.append(
                f"Merge after names #{n}, which is not a PR (an issue, or no such number), "
                "so merge-now stays off: edit the header to name the PR that must merge "
                'first, or write "any order"'
            )
        elif found == "closed":
            notes.append(
                f"Merge after names PR #{n}, which was closed without merging, so merge-now "
                "stays off: edit the header"
            )
        elif found == "unknown":
            notes.append(
                f"couldn't read #{n} from GitHub, so merge-now stays off until the next run"
            )
    return notes


def sync_merge_now(
    prs: list[dict[str, Any]], records: list[dict[str, Any]]
) -> list[str]:
    """Make each PR's `merge-now` label match its record; return the lines for the changes."""
    wanted = {r["pr"]: r["merge_now"] for r in records}
    changes: list[str] = []
    for pr in prs:
        number = pr["number"]
        has = MERGE_NOW_LABEL in {label["name"] for label in pr.get("labels", [])}
        try:
            if wanted[number] and not has:
                gh_api(
                    f"issues/{number}/labels",
                    "-X",
                    "POST",
                    "-f",
                    f"labels[]={MERGE_NOW_LABEL}",
                )
                changes.append(f"{MERGE_NOW_LABEL} added: PR #{number}")
            elif has and not wanted[number]:
                gh_api(f"issues/{number}/labels/{MERGE_NOW_LABEL}", "-X", "DELETE")
                changes.append(f"{MERGE_NOW_LABEL} removed: PR #{number}")
        except SystemExit:
            changes.append(f"{MERGE_NOW_LABEL} change failed: PR #{number}")
    return changes


def fetch_commits(number: int) -> list[dict[str, Any]]:
    """The PR's commits, oldest first, each with its files."""
    listed = gh_api(f"pulls/{number}/commits?per_page=100", paginate=True)
    return [gh_api(f"commits/{c['sha']}") for c in listed]


def print_warnings() -> None:
    for warning in cfg().warnings:
        print(f"warning: {warning}", file=sys.stderr)


def print_classification(result: Classification) -> None:
    if result.size:
        size = cfg().data["size"]
        left_out = (
            f" (not counted: formatting-only commit {result.not_counted}, "
            "confirmed by the review)"
            if result.not_counted
            else ""
        )
        print(
            f"  size: {result.size.source} of {size['max_source_lines']} source lines, "
            f"{result.size.total} of {size['max_total_lines']} lines in total{left_out}"
        )
    for note in result.size_notes:
        print(f"  - {note}")
    for reason in result.reasons:
        print(f"  - {reason}")
    if result.touches_evaluation:
        print(
            "  - touches the evaluation's trigger paths: the lead runs the evaluation"
        )
    if result.settings_change and not result.settings_mix:
        print(
            "  - settings change: a question for the owner. Title the PR as the question "
            '("Turn off early-project tiers?"), give the reason and the effect in its '
            "header, and file its task in the next phase's milestone. Nothing waits on it."
        )
    for block in result.blocks:
        print(f"  ! merge blocked: {block}")


def cmd_classify_local(ref: str) -> None:
    result, base = classify_local(ref)
    name = _local_git(["rev-parse", "--abbrev-ref", ref], None).strip()
    short = _local_git(["rev-parse", "--short", base], None).strip()
    shown = ref if name in ("", "HEAD") else name
    branch = cfg().default_branch
    print(f"{shown} (local, against origin/{branch} at {short}): Tier {result.tier}")
    print_classification(result)
    print(
        "  - local count: the gate counts the PR on GitHub, where a review can leave "
        "out a confirmed reformat"
    )


def cmd_classify(target: str | int, label: bool) -> None:
    target = str(target)  # callers of the old form pass the PR number as an int
    if not target.isdigit():
        if label:
            sys.exit("--label needs a PR number, not a git ref")
        cmd_classify_local(target)
        return
    number = int(target)
    pr = fetch_pr(number)
    result = classify_pr(pr)
    print(f"PR #{number}: Tier {result.tier}")
    print_classification(result)
    if label:
        set_tier_label(number, result.tier, {lb["name"] for lb in pr["labels"]})
        print(f"label tier:{result.tier} set")


def cmd_tests(number: int) -> None:
    head: list[str] = []

    def text_at(path: str) -> str | None:
        """The file at the PR's head, read only when a walk needs it, or None when it
        can't be read: the walk then ends at its hunk's top, and the report still runs."""
        try:
            if not head:
                head.append(fetch_pr(number)["head"]["sha"])
            return fetch_text(path, head[0])
        # `gh.api` exits when a call fails, such as for a file the head no longer has.
        except (SystemExit, OSError, ValueError, KeyError, TypeError):
            return None

    deleted = diff_findings(fetch_files(number), text_at)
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


def refuse(number: int, failures: list[str]) -> NoReturn:
    print(f"PR #{number}: not merging")
    for reason in failures:
        print(f"  - {reason}")
    sys.exit(1)


def cmd_merge(number: int, dry_run: bool) -> None:
    if not dry_run:
        provenance.refuse_from_checkout(f"merging PR #{number}", cfg().repo)
    pr = fetch_pr(number)
    comments = fetch_comments(number)
    result = classify_pr(pr, comments)
    sha = pr["head"]["sha"]
    checks, statuses = fetch_checks(sha), fetch_statuses(sha)
    tip = default_branch_tip() if local_checks() else None
    failures = gate_failures(
        pr,
        result,
        checks,
        comments,
        statuses,
        tip,
        commits=fetch_commits(number),
        unchanged=rebase_unchanged,
    )
    if failures:
        refuse(number, failures + result.size_notes)
    if dry_run:
        print(f"PR #{number}: gate passes at {sha[:7]} (dry run, not merged)")
        return
    # A merge since the gate's read makes the local run stale: read the tip again.
    if tip is not None and (now := default_branch_tip()) != tip:
        problem = run_record_failure(statuses.get(LOCAL_STATUS), now, number)
        refuse(number, [problem or f"{cfg().default_branch} moved during the check"])
    gh_api(
        f"pulls/{number}/merge",
        "-X",
        "PUT",
        "-f",
        "merge_method=merge",
        "-f",
        f"sha={sha}",
    )
    gh_api(f"issues/{number}/labels", "-X", "POST", "-f", f"labels[]={MERGED_LABEL}")
    print(f"PR #{number}: merged at {sha[:7]} and labelled {MERGED_LABEL}")


# --- Queue: where each open PR stands ----------------------------------------------

SHA_LEN = 7


def parse_time(stamp: str) -> datetime:
    return datetime.strptime(stamp, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=UTC)


def ci_state(
    checks: dict[str, str], statuses: dict[str, CommitStatus] | None = None
) -> str:
    """`failing`, `running` or `green`, for the CI results the gate reads (`check_failures`),
    with a missing check counted as running. In local mode the `gc-factory/checks` status
    counts only once it has failed or while it runs: the local run is the last step before
    merging, so a missing or stale one doesn't hold a PR here."""
    required = cfg().get("checks", "required")
    named = cfg().get("checks", "statuses")
    known = statuses or {}
    values: list[str] = []
    for name in required:
        if name in named:
            values.append(known[name].state if name in known else "missing")
        elif name not in checks and name in known:
            values.append("failure")  # reported only as a commit status
        else:
            values.append(checks.get(name, "missing"))
    met_by_runs = set(required) - set(named)
    values += [state for name, state in checks.items() if name not in met_by_runs]
    # The local status among them holds CI only once it failed or while it runs.
    values += [s.state for name, s in known.items() if name not in named]
    if not local_checks() and not required and not checks:
        values.append("missing")  # at least one check run must be reported
    if any(v != "success" and v not in CI_PENDING for v in values):
        return "failing"
    return "running" if any(v in CI_PENDING for v in values) else "green"


def _git_out(*args: str, cwd: Path | None) -> str | None:
    """git's output, reading as if the checkout had no replace refs, or None if it failed."""
    result = config_mod.git(*config_mod.IGNORE_REPLACE_REFS, *args, cwd=cwd)
    return result.stdout if result.returncode == 0 else None


def _pr_range(sha: str, cwd: Path | None) -> tuple[str, int] | None:
    """`<merge base with the default branch>..<sha>` and its number of commits, or None if
    it can't be read, is empty, holds a merge commit, changes a file git shows as binary
    (range-diff reads every such change as "Binary files differ", whatever the content) or
    changes a file range-diff can't compare in full (`_comparable`)."""
    remote = f"refs/remotes/origin/{cfg().default_branch}"
    base = _git_out("merge-base", sha, remote, cwd=cwd)
    if base is None or not SHA_RE.fullmatch(base.strip()):
        return None
    span = f"{base.strip()}..{sha}"
    merges = _git_out("rev-list", "--merges", span, cwd=cwd)
    count = _git_out("rev-list", "--count", span, cwd=cwd)
    if merges is None or merges.strip() or count is None or not count.strip().isdigit():
        return None
    stats = _git_out("log", "--numstat", "--no-textconv", "--format=", span, cwd=cwd)
    if stats is None or any(ln.startswith("-\t") for ln in stats.splitlines()):
        return None
    if not _comparable(span, cwd):
        return None
    return (span, int(count)) if int(count) > 0 else None


def _comparable(span: str, cwd: Path | None) -> bool:
    """False if a commit in `span` adds a file, or changes a file's type, to a mode other
    than 100644 (range-diff doesn't show a new file's mode, so a symlink or executable bit
    put in during a rebase pairs with `=`), or changes a path whose `diff` attribute names
    a driver (range-diff compares its text conversion, not the content), or git can't say.
    `git log --raw` prints paths from the top of the checkout, and `check-attr` reads them
    from its own folder, so `check-attr` runs at the top."""
    raw = _git_out("log", "--raw", "--no-renames", "-z", "--format=", span, cwd=cwd)
    if raw is None:
        return False
    # Each entry is `:<modes> <shas> <status>`, then its path.
    fields = [f for f in raw.split("\0") if f]
    heads = [h.split() for h in fields[0::2]]
    paths = sorted(set(fields[1::2]))
    if len(fields) % 2 or any(len(h) != 5 or not h[0].startswith(":") for h in heads):
        return False
    if any(h[4] in ("A", "T") and h[1] != "100644" for h in heads):
        return False
    if not paths:
        return True
    top = config_mod.repo_root(cwd)
    if top is None:
        return False
    attrs = _git_out("check-attr", "-z", "diff", "--", *paths, cwd=top)
    values = attrs.split("\0")[2::3] if attrs is not None else []
    return len(values) == len(paths) and all(
        v in ("unspecified", "unset", "set") for v in values
    )


def rebase_unchanged(reviewed: str, head: str, cwd: Path | None = None) -> bool:
    """True only if `head` is `reviewed` rebased with each of the PR's own commits unchanged:
    `git range-diff` pairs every commit, in order, with `=`. Any doubt gives False: the same
    SHA, a commit that can't be found, a merge commit, a change to a file git shows as binary
    or to one with a named `diff` driver, a new file whose mode isn't 100644, a different
    number of commits, any changed, added or dropped commit, a git error or timeout, or
    output that isn't UTF-8 (`-z` prints file names raw). Never raises or prints."""
    if reviewed == head or not (SHA_RE.fullmatch(reviewed) and SHA_RE.fullmatch(head)):
        return False
    try:
        return _rebase_unchanged(reviewed, head, cwd)
    except (OSError, subprocess.SubprocessError, ValueError):
        return False


def _rebase_unchanged(reviewed: str, head: str, cwd: Path | None) -> bool:
    def present(sha: str) -> bool:
        return _git_out("cat-file", "-e", f"{sha}^{{commit}}", cwd=cwd) is not None

    missing = [sha for sha in (reviewed, head) if not present(sha)]
    if missing:
        # relies on GH-19 (GitHub serves a commit a force push removed, fetched by its SHA)
        _git_out("fetch", "--quiet", "--no-tags", "origin", *missing, cwd=cwd)
        if not all(present(sha) for sha in missing):
            return False
    old, new = _pr_range(reviewed, cwd), _pr_range(head, cwd)
    if old is None or new is None or old[1] != new[1]:
        return False
    out = _git_out("range-diff", "--no-color", old[0], new[0], cwd=cwd)
    if out is None:
        return False
    lines = [ln for ln in out.splitlines() if ln.strip()]
    pairs = [RANGE_DIFF_SAME_RE.match(ln) for ln in lines]
    return len(pairs) == new[1] and all(
        m is not None and m.group(1) == m.group(2) == str(i)
        for i, m in enumerate(pairs, start=1)
    )


# A rework commit that may follow a review without a second one: a `test` type, with an
# optional scope or `!`, at the very start of the message. Not `tests:`, a merge or a revert.
REWORK_TEST_COMMIT_RE = re.compile(r"^test(\([^)\n]*\))?!?:")
# A `return` or `yield` that starts a statement, in Python or in JavaScript or TypeScript.
# A `yield` makes a test a generator, which pytest doesn't run.
RETURN_RE = re.compile(r"(?:^\s+|[:;{)]\s*|\belse\s+)(return|yield)\b")
# An added line the next line continues: a trailing `\`, or a JavaScript control line with
# no brace, whose body is the next statement.
CONTINUED_RE = re.compile(
    r"\\$|^\s*(?:\}\s*)?(?:else|(?:else\s+)?(?:if|for|while)\s*\(.*\))$"
)
# A JavaScript line the next line runs on from, beside `CONTINUED_RE`: a trailing `?` or
# `:` (a conditional's branch, a label, a `case`), or a control line with no brace as the
# last statement after a `;`, `{` or `}` (`run(); if (false)`).
RUN_ON_RE = re.compile(r"[?:]$|[;{}]\s*(?:else|(?:else\s+)?(?:if|for|while)\s*\(.*\))$")
DEF_RE = re.compile(r"\s*(?:async\s+)?def\s")


def in_new_function(lines: list[str]) -> bool:
    """True if the last of these patch lines sits in a Python function the patch adds: the
    `def` that encloses it in its hunk is an added line. False when the hunk shows no such
    `def`, so a JavaScript function never counts as new.

    The walk up keeps the indent of the block the line is in. A line indented less than
    that block steps out to its own block (an `if` or a `for`), so a nested function the
    code has already left doesn't count; the first `def` indented less than the block
    decides. Blank lines, closing brackets and `\\ No newline` notes are skipped."""

    def indent(line: str) -> int:
        text = line[1:].expandtabs()
        return len(text) - len(text.lstrip())

    last = lines[-1]
    if DEF_RE.match(last[1:]):  # `def f(): return 1`
        return True
    block = indent(last)
    for line in reversed(lines[:-1]):
        if line.startswith("@@"):
            return False
        text = line[1:].strip()
        if line.startswith("\\") or not text or text[0] in ")]}":
            continue
        if indent(line) >= block:
            continue
        if DEF_RE.match(line[1:]):
            return line.startswith("+")
        block = indent(line)
    return False


def changes_lines_below(lines: list[str], python: bool = False) -> str | None:
    """The first added line, stripped and cut to `QUOTE_LEN`, that changes what the
    existing lines below it in its hunk mean, or None. Such a line is one of these:

    - less indented than the next existing line of code below it, skipping added
      lines, so the existing lines become the body of the block it opens (`if False:`,
      `def f():`);
    - continued by the next line of code, when that is an existing line: a trailing
      `\\`, or a JavaScript `if (...)`, `for (...)`, `while (...)` or `else` with no
      brace, and unless `python` such a line as the last statement after a `;`, `{` or
      `}` (`run(); if (false)`) or a trailing `?` or `:` (`true ? 0 :`);
    - ending in an open bracket (`{`, `(` or `[`, or unless `python` `&&`, `||` or
      `=>`), when the next line of code is an existing line;
    - with more opening brackets than closing ones, counted on the whole line, strings
      and comments too, when the next line of code is an existing line (`x = (lambda:`);
    - a decorator (`@` after the indent) whose next line of code no deeper than it, not
      a closing bracket, is an existing line, so the decorator wraps existing code;
    - in Python, a decorator with no added `def`, `class` or decorator line below it
      before the first existing line of code, so a decorator whose lines run on at
      column 0 doesn't hide the existing `def` it wraps;
    - the start of a string or comment that runs over an existing line: an odd number
      of triple quotes of one kind, or (unless `python`) a `/*` with no `*/` after it,
      where an existing line comes before the next added line that ends it. That added
      line is then consumed, so a new docstring passes. An added line that ends an
      existing string early is caught.

    A trailing comment doesn't hide a continuation or an open bracket: those two checks
    read the line as it is and as it is cut at each `#` (if `python`) or each `//` and
    `/*` (if not). Cutting at every one, not only where a comment really starts, keeps a
    `//` inside a string (`"http://x", {`) from hiding a bracket after it.

    A line of code is one that is not blank and not a comment (`#` or `//`), so a
    comment between a JavaScript `if (...)` and the existing line doesn't hide it.
    Indents are counted with tabs expanded. Removed lines and `\\ No newline` notes are
    skipped. Quotes are counted, not parsed, so a quote inside another string or a
    comment counts too (decision record 0061 says what that leaves to a second
    review)."""

    openers = ("{", "(", "[") if python else ("{", "(", "[", "&&", "||", "=>")
    comment = re.compile(r"#") if python else re.compile(r"//|/\*")

    def text(line: str) -> str:
        return line[1:].strip()

    def readings(line: str) -> list[str]:
        """The line, and the line cut at each place a trailing comment may start."""
        whole = text(line)
        return [whole] + [whole[: m.start()].rstrip() for m in comment.finditer(whole)]

    def continued(line: str) -> bool:
        return any(
            CONTINUED_RE.search(t)
            or t.endswith(openers)
            or (not python and RUN_ON_RE.search(t))
            for t in readings(line)
        )

    def unbalanced(line: str) -> bool:
        whole = text(line)
        return sum(map(whole.count, "([{")) > sum(map(whole.count, ")]}"))

    def decorates_existing(below: list[str]) -> bool:
        """True if an existing line of code comes before an added `def`, `class` or
        decorator line below a Python decorator."""
        for b in below:
            if b[0] == " " and code(b):
                return True
            if b[0] == "+" and (
                DEF_OR_CLASS_RE.match(text(b)) or text(b).startswith("@")
            ):
                return False
        return False

    def code(line: str) -> bool:
        return bool(text(line)) and not text(line).startswith(("#", "//"))

    def indent(line: str) -> int:
        expanded = line[1:].expandtabs()
        return len(expanded) - len(expanded.lstrip())

    def opens(line: str) -> str | None:
        for quote in ('"""', "'''"):
            if text(line).count(quote) % 2:
                return quote
        start = -1 if python else text(line).rfind("/*")  # in Python, a glob's `/*`
        return "/*" if start >= 0 and "*/" not in text(line)[start + 2 :] else None

    def ends(quote: str, line: str) -> bool:
        if quote == "/*":
            return "*/" in text(line)
        return text(line).count(quote) % 2 == 1

    hunks: list[list[str]] = [[]]
    for line in lines:
        if line.startswith("@@"):
            hunks.append([])
        elif line[:1] in ("+", " "):
            hunks[-1].append(line)
    for hunk in hunks:
        consumed: set[int] = set()
        for i, line in enumerate(hunk):
            if line[0] != "+":
                continue
            below = hunk[i + 1 :]
            if code(line):
                old = next((b for b in below if b[0] == " " and code(b)), None)
                if old is not None and indent(old) > indent(line):
                    return text(line)[:QUOTE_LEN]
                after = next((b for b in below if code(b)), None)
                if after and after[0] == " " and continued(line):
                    return text(line)[:QUOTE_LEN]
                if after and after[0] == " " and unbalanced(line):
                    return text(line)[:QUOTE_LEN]
                if python and text(line).startswith("@") and decorates_existing(below):
                    return text(line)[:QUOTE_LEN]
                if text(line).startswith("@"):
                    wrapped = next(
                        (
                            b
                            for b in below
                            if code(b)
                            and indent(b) <= indent(line)
                            and text(b)[0] not in ")]}"
                        ),
                        None,
                    )
                    if wrapped is not None and wrapped[0] == " ":
                        return text(line)[:QUOTE_LEN]
            if i in consumed or not (quote := opens(line)):
                continue
            # The first existing line, or the first added line that ends it.
            stop = [
                j for j, b in enumerate(below, i + 1) if b[0] == " " or ends(quote, b)
            ]
            if not stop or hunk[stop[0]][0] == " ":
                return text(line)[:QUOTE_LEN]
            consumed.add(stop[0])
    return None


def more_than_added_tests(f: ChangedFile) -> str | None:
    """What this file's change does beyond adding lines that can only add tests, or None."""
    if not matches(f.path, cfg().get("size", "tests")):
        return "not a test file"
    # Its hooks and settings change how every test in its folder is collected and run.
    if Path(f.path).name == "conftest.py":
        return "conftest.py is test infrastructure"
    # One `addopts` line can deselect any test, so every such file fails, also one the tier
    # rules treat as split or as test infrastructure (`defines_checks` exempts those).
    if matches(f.path, cfg().data["tiers"]["check_config_names"]):
        return "a file that defines the checks"
    if f.previous_path:
        return f"renamed from {f.previous_path}"
    if f.patch is None:
        return "no diff available"
    # Not `splitlines`, which also splits inside a line, such as at a form feed. GitHub's
    # patch has no `---` header, so a line that starts `---` is a removed line too.
    lines = f.patch.split("\n")
    added = 0
    for i, line in enumerate(lines):
        quoted = line[1:].strip()[:QUOTE_LEN]
        if line.startswith("-"):
            return f"line removed or changed: {quoted}"
        if not line.startswith("+"):
            continue
        added += 1
        if found := SKIP_RE.search(line[1:]):
            return f"skip or live marker added: {found.group()}"
        early = RETURN_RE.search(line[1:])
        if early and not in_new_function(lines[: i + 1]):
            return f"{early.group(1)} added outside a new function: {quoted}"
    if below := changes_lines_below(lines, python=f.path.endswith(".py")):
        return f"added line changes the existing lines below it: {below}"
    if f.deletions:
        return "lines removed"
    # A patch cut short would hide the added lines past the cut (GH-18).
    if added != f.changes - f.deletions:
        return f"the diff shows {added} of {f.changes - f.deletions} added lines"
    return None


def rework_failure(reviewed: str, head: str) -> str | None:
    """Why the diff from the reviewed commit to the head needs a second review though every
    commit in it is a `test` commit, or None when it only adds lines to test files. A
    compare that can't be read, or that may leave files out, is a reason too."""
    try:
        files = fetch_compare_files(reviewed, head)
    # `gh.run` exits when a call fails; the others are a reply of another shape.
    except (
        SystemExit,
        OSError,
        ValueError,
        LookupError,
        TypeError,
        AttributeError,
    ) as err:
        why = " ".join(str(err).split())
        return f"the compare with the reviewed commit can't be read: {why}"
    if files is None:
        return f"the compare lists {COMPARE_MAX_FILES} files or more, so some may be missing"
    if not files:
        return "the compare with the reviewed commit lists no files"
    for f in files:
        if problem := more_than_added_tests(f):
            return f"{f.path}: {problem}"
    return None


def review_gap(
    review: dict[str, Any],
    head: str,
    commits: list[dict[str, Any]],
    section: str | None,
    unchanged: Callable[[str, str], bool] | None = None,
) -> str | None:
    """None if this review comment covers the head commit. Otherwise what in the diff of a
    rework made only of `test` commits sent it to a second review, or "" for any other PR.

    It covers the head if it was posted after the head commit (real reviews rarely name a
    SHA, and a rebase sets a new committer date), or it names the head SHA, or it names an
    earlier commit, every commit after that is a `test` commit (`REWORK_TEST_COMMIT_RE`), a
    Resolved line names the head, and the diff from that commit to the head only adds lines
    to test files (`rework_failure`). Any other later commit, even `docs:`, needs a review
    that covers the head. Failing those, its `Checked at` line names an earlier head and
    `unchanged` (`rebase_unchanged`) says the head is that head rebased with each of the
    PR's commits unchanged.
    """
    text = review["body"]
    if commits and parse_time(review["created_at"]) >= parse_time(
        commits[-1]["commit"]["committer"]["date"]
    ):
        return None
    if head[:SHA_LEN] in text:
        return None
    gap = ""
    named = [i for i, c in enumerate(commits) if c["sha"][:SHA_LEN] in text]
    if named:
        later = commits[max(named) + 1 :]
        resolved_at_head = any(
            head[:SHA_LEN] in ln and RESOLVED_RE.search(ln)
            for ln in (section or "").splitlines()
        )
        if resolved_at_head and all(
            REWORK_TEST_COMMIT_RE.match(c["commit"]["message"]) for c in later
        ):
            problem = rework_failure(commits[max(named)]["sha"], head)
            if problem is None:
                return None
            gap = problem
    reviewed = reviewed_head(text)
    if (
        unchanged is not None
        and reviewed is not None
        and reviewed != head.lower()
        and unchanged(reviewed, head)
    ):
        return None
    return gap


def queue_stage(
    pr: dict[str, Any],
    classification: Classification,
    checks: dict[str, str],
    comments: list[dict[str, Any]],
    commits: list[dict[str, Any]],
    merge_view: Callable[[], dict[str, Any]],
    notes: list[str] | None = None,
    statuses: dict[str, CommitStatus] | None = None,
    tip: str | None = None,
    unchanged: Callable[[str, str], bool] | None = None,
) -> tuple[str, datetime]:
    """A PR's stage and when it entered it, using the merge gate's own functions.

    The list endpoint omits `mergeable_state`, so `merge_view` fetches the full PR (once
    per PR, for the conflict check and the gate). `statuses` and `tip` are as for
    `gate_failures`; `unchanged` is as for `review_gap`. Into `notes` go the gate's
    reasons when they hold the PR: the CI reasons at `ci-failing` and `ci-running`, a covering
    review's `Checks done:` problem and what in a test-only rework's diff needs a second
    review at `needs-review`, every gate failure of a Tier A or B PR whose Delivery review names the
    head, the local run's state for a ready Tier C PR in local mode, and the merge block
    that sends a mixed settings PR to `rework`.
    """
    notes = [] if notes is None else notes
    head = pr["head"]["sha"]
    since = [parse_time(commits[-1]["commit"]["committer"]["date"])] if commits else []
    owned = [c for c in comments if is_owner(c)]
    reviews = [
        c
        for c in owned
        if heading(c.get("body") or "").lower().startswith("independent review")
    ]
    deliveries = [
        c
        for c in owned
        if heading(c.get("body") or "").lower().startswith("delivery review")
        and head[:SHA_LEN] in c["body"]
        and VERDICT_RE.search(c["body"])
    ]
    section = human_review_section(pr.get("body") or "")

    def entered(stage: str) -> tuple[str, datetime]:
        return stage, max(since) if since else datetime.now(UTC)

    if HOLD_LABEL in {label["name"] for label in pr["labels"]}:
        return entered("held")
    if classification.settings_mix:
        notes.append(settings_block(classification.settings_mix))
        return entered("rework")
    # A conflicting head gets no CI run, so it would otherwise read as `ci-running` for ever.
    if merge_view().get("mergeable_state") == "dirty":
        return entered("rework")
    ci = ci_state(checks, statuses)
    if ci != "green":
        notes += check_failures(checks, statuses, tip, pr["number"])
        return entered(f"ci-{ci}")
    latest = reviews[-1] if reviews else None
    gap = review_gap(latest, head, commits, section, unchanged) if latest else None
    covered = latest is not None and gap is None
    if gap:
        notes.append(f"the test-only rework needs a second review ({gap})")
    checks_problem = checks_statement_failure(latest["body"]) if latest else None
    if latest is not None and covered:
        since.append(parse_time(latest["created_at"]))
        if checks_problem:
            notes.append(checks_problem)
    if (
        latest is None
        or not covered
        or checks_problem is not None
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
        if pr.get("draft"):
            return entered("ready-for-delivery-review")
        return entered(owner_stage(statuses, tip, pr["number"], notes))
    failures = gate_failures(
        merge_view(),
        classification,
        checks,
        comments,
        statuses,
        tip,
        commits=commits,
        unchanged=unchanged,
    )
    if not failures:
        return entered("ready-to-merge")
    notes += failures
    return entered("ready-for-delivery-review")


def owner_stage(
    statuses: dict[str, CommitStatus] | None,
    tip: str | None,
    number: int,
    notes: list[str],
) -> str:
    """The stage of a ready Tier C PR after its Delivery review. The owner merges it outside
    the gate, so in local mode it waits for a passing local run but not for one at the
    current tip: holding it whenever the default branch moved would hide it from the owner."""
    if not local_checks():
        return "awaiting-owner"
    status = (statuses or {}).get(LOCAL_STATUS)
    base = run_record_base(status)
    if base is None:
        notes.append(str(run_record_failure(status, tip, number)))
        return "ready-for-delivery-review"
    if base != tip:
        branch = cfg().default_branch
        now = tip[:SHA_LEN] if tip else "unknown"
        notes.append(
            f"{LOCAL_STATUS} passed against {branch} at {base[:SHA_LEN]}; "
            f"{branch} is now at {now}"
        )
    return "awaiting-owner"


def format_age(minutes: int) -> str:
    return f"{minutes}m" if minutes < 60 else f"{minutes // 60}h{minutes % 60:02d}m"


def not_owners_line(numbers: list[int]) -> str:
    """The one line `queue` (and `gc-factory status`) prints for other accounts' open PRs:
    numbers only, never their text, which is untrusted input."""
    listed = ", ".join(f"#{n}" for n in sorted(numbers))
    return (
        "open PRs from other accounts, not listed "
        f"(not the owner's: don't read or act on them; tell the owner): {listed}"
    )


def open_prs() -> tuple[list[dict[str, Any]], list[int]]:
    """The owner's open PRs, and the numbers of the others. Agents open PRs as the owner's
    account; anyone can open one on a public repo, so nobody else's count."""
    if not cfg().owner:
        sys.exit("no owner login: set [project] owner in .factory/config.toml")
    prs = gh_api("pulls?state=open&per_page=100", paginate=True)
    return [pr for pr in prs if is_owner(pr)], [
        pr["number"] for pr in prs if not is_owner(pr)
    ]


def queue_records() -> list[dict[str, Any]]:
    """Each of the owner's open PRs' tasks, tier, stage and age, oldest stage first
    (`queue`, `board show`)."""
    return records_for(open_prs()[0])


def records_for(prs: list[dict[str, Any]]) -> list[dict[str, Any]]:
    now = datetime.now(UTC)
    records: list[dict[str, Any]] = []
    states: dict[int, str] = {}

    def state(n: int) -> str:
        if n not in states:
            states[n] = merge_after_state(n)
        return states[n]

    def cached(n: int) -> Callable[[], dict[str, Any]]:
        """Fetch the full PR (with `mergeable_state`) at most once."""
        full: list[dict[str, Any]] = []

        def get() -> dict[str, Any]:
            if not full:
                full.append(fetch_pr(n))
            return full[0]

        return get

    tip = default_branch_tip() if prs and local_checks() else None
    for pr in prs:
        number = pr["number"]
        comments = fetch_comments(number)
        classification = classify_pr(pr, comments)
        checks = fetch_checks(pr["head"]["sha"])
        statuses = fetch_statuses(pr["head"]["sha"])
        commits = gh_api(f"pulls/{number}/commits?per_page=100", paginate=True)
        notes: list[str] = []
        stage, since = queue_stage(
            pr,
            classification,
            checks,
            comments,
            commits,
            cached(number),
            notes,
            statuses=statuses,
            tip=tip,
            unchanged=rebase_unchanged,
        )
        after = merge_after(pr.get("body") or "")
        # merge-now waits for every named PR to merge, and for a field it can read.
        ready = after.unreadable is None and merge_now(
            stage, after.prs, lambda n: state(n) == "merged"
        )
        if stage == "awaiting-owner":
            notes += merge_after_notes(after, state)
        records.append(
            {
                "pr": number,
                "tasks": closed_tasks(pr.get("body") or ""),
                "tier": classification.tier,
                "stage": stage,
                "age_minutes": max(0, int((now - since).total_seconds() // 60)),
                "merge_after": after.prs,
                "merge_now": ready,
                "question": classification.settings_change
                and not classification.settings_mix,
                "notes": notes,
            }
        )
    records.sort(key=lambda r: r["age_minutes"], reverse=True)
    return records


def cmd_queue(as_json: bool, label: bool = False) -> None:
    mine, others = open_prs()
    records = records_for(mine)
    if as_json:
        print(json.dumps(records, indent=2), flush=True)
        for change in sync_merge_now(mine, records) if label else []:
            print(change, file=sys.stderr)
        return
    for r in records:
        closes = ",".join(f"#{n}" for n in r["tasks"]) or "-"
        age = format_age(r["age_minutes"])
        mark = f"  {MERGE_NOW_LABEL}" if r["merge_now"] else ""
        mark = ("  question" if r["question"] else "") + mark
        print(f"#{r['pr']}  closes {closes}  {r['tier']}  {r['stage']}  {age}{mark}")
        for note in r["notes"]:
            print(f"    ! {note}")
    if not records:
        print("no open PRs from the owner" if others else "no open PRs")
    if others:
        print(not_owners_line(others))
    sys.stdout.flush()
    for change in sync_merge_now(mine, records) if label else []:
        print(change)
    ready = [f"PR #{r['pr']}" for r in records if r["merge_now"]]
    if ready:
        url = f"https://github.com/{cfg().repo}/pulls?q=is%3Apr+is%3Aopen+label%3A{MERGE_NOW_LABEL}"
        print(f"merge now: {', '.join(ready)}: {url}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="gc-factory tier",
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    sub = parser.add_subparsers(dest="command", required=True)
    p_classify = sub.add_parser("classify", help="print a PR's or a local ref's tier")
    p_classify.add_argument(
        "target", help="a PR number, or a git ref such as HEAD (counted before a push)"
    )
    p_classify.add_argument("--label", action="store_true", help="set the tier:X label")
    p_tests = sub.add_parser("tests", help="print the test change report")
    p_tests.add_argument("pr", type=int)
    p_merge = sub.add_parser("merge", help="merge a Tier A or B PR if the gate passes")
    p_merge.add_argument("pr", type=int)
    p_merge.add_argument("--dry-run", action="store_true", help="check the gate only")
    p_queue = sub.add_parser("queue", help="list the owner's open PRs' stages and ages")
    p_queue.add_argument("--json", action="store_true", help="print JSON records")
    p_queue.add_argument(
        "--label",
        action="store_true",
        help=f"make the {MERGE_NOW_LABEL} label match (the only write)",
    )
    return parser


def main(argv: list[str] | None = None) -> None:
    args = build_parser().parse_args(argv)
    print_warnings()
    if args.command == "classify":
        cmd_classify(args.target, args.label)
    elif args.command == "tests":
        cmd_tests(args.pr)
    elif args.command == "queue":
        cmd_queue(args.json, args.label)
    else:
        cmd_merge(args.pr, args.dry_run)
