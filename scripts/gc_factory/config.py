"""The project's factory config: `.factory/config.toml` in the target repo.

Every value that varies by project lives here, and the scripts read it. The defaults give a
safe, strict setup for a new project, so a missing key never loosens a rule. The full list,
with reasons, is in `docs/CONFIGURATION.md` of the plugin.

Patterns follow one rule throughout: a pattern without a `/` matches a file's name in any
folder (`CLAUDE.md`, `*.lock`), and a pattern with a `/` matches the whole path from the repo
root. `*` matches across folders, so `src/*` covers everything under `src/`.

The merge gate must not take its rules from the branch it is judging, because a branch could
carry a looser copy. `load_for_gate` therefore asks GitHub which branch is the default (the
working tree's `[project] default_branch` is the branch's to change), fetches that branch
from `origin`, and reads its config, ignoring the checkout's replace refs and its
`core.useReplaceRefs`. It falls back to the working tree only when the branch resolves to a
commit with no config, as for a new repository's first PRs. In every other case it can't
read the branch (GitHub unreachable, the fetch failing or timing out, no such ref) it raises
`DefaultBranchUnreadable`, and the gate stops. `gc-factory protect` uses the same read.

Requirements: Python 3.11+ (standard library only: `tomllib`).
"""

from __future__ import annotations

import copy
import fnmatch
import json
import subprocess
import tomllib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from . import gh

CONFIG_PATH = ".factory/config.toml"
TIMEOUT = 60
# Git's options for reading as if the checkout had no replace refs: the flag, and the
# setting, in case the checkout's own `core.useReplaceRefs` would turn them back on.
IGNORE_REPLACE_REFS = ("--no-replace-objects", "-c", "core.useReplaceRefs=false")

# The factory's own files. These are Tier C in every project, whatever the config adds, so
# agents can't loosen their own limits (principle 6). Paths that come from [docs] are added
# when the config loads. With [tiers] early_project on, `.gitignore` is Tier B instead
# (EARLY_PROJECT_RELEASED). Every other entry stays Tier C, `.github/` included: a workflow
# can read every repository secret and ask for write access, so one an agent merged could
# push or merge around `gc-factory tier merge`.
FIXED_TIER_C = (
    ".factory/*",
    ".claude/*",
    ".github/*",
    "CLAUDE.md",  # any folder: Claude Code loads a nested CLAUDE.md too
    "CLAUDE.local.md",  # any folder: Claude Code loads it into every session too (CC-22)
    # Claude Code reads the project's MCP servers from the root .mcp.json only; a pattern
    # has no root-only form, so a nested one is Tier C too.
    ".mcp.json",
    ".gitignore",
)
# The operating notes: how work runs here, which CLAUDE.md imports, so every agent reads
# them. A fixed path with no [docs] key, because the import is fixed template text; Tier B
# in every project, and Tier C for a change that could bring other text in (decision
# record 0060, `tier.operating_notes_risk`).
# relies on CC-22 (CLAUDE.md's @ import brings the notes into every agent's context)
OPERATING_NOTES_PATH = "docs/OPERATING.md"
# The FIXED_TIER_C entries that [tiers] early_project releases.
EARLY_PROJECT_RELEASED = (".gitignore",)

DEFAULTS: dict[str, Any] = {
    "project": {
        "repo": "",  # owner/name; read from the `origin` remote when empty
        "owner": "",  # the only login whose issues and comments agents trust
        "default_branch": "main",
    },
    "docs": {
        "claude": "CLAUDE.md",
        "readme": "README.md",
        "concept": "docs/PROJECT_CONCEPT.md",
        "architecture": "docs/ARCHITECTURE.md",
        "plan": "docs/PROJECT_PLAN.md",
        "automation": "docs/AUTOMATION.md",
        "review": "docs/REVIEW.md",
        "deferred": "docs/DEFERRED_WORK.md",
        "risks": "docs/RISKS.md",
        "narrative": "docs/PROJECT_NARRATIVE.md",
        "decisions": "docs/decisions",
        "phases": "docs/phases",
        "milestones": "docs/milestones",
        "narrative_entries": "docs/narrative",
    },
    "tiers": {
        # Added to the fixed set and to the human-owned documents.
        "tier_c": ["Dockerfile", ".dockerignore"],
        # Added to the decide-and-record documents (plan, architecture, review, risks, decisions).
        "tier_b": [
            "pyproject.toml",
            "requirements*.txt",
            "*.lock",
            "package.json",
            "package-lock.json",
            "Cargo.toml",
            "go.mod",
            "go.sum",
            ".terraform.lock.hcl",
            "Gemfile",
        ],
        # Test infrastructure keeps every other test honest: Tier B, not Tier A.
        "test_infrastructure": [
            "tests/conftest.py",
            "tests/*/conftest.py",
            "*/tests/conftest.py",
            "*/tests/*/conftest.py",
        ],
        # The files that define the checks, by name in any folder, because each tool takes
        # the nearest one it finds. Tier C, except a test_infrastructure match.
        "check_config_names": [
            "Makefile",
            "makefile",
            "GNUmakefile",
            ".pre-commit-config.yaml",
            "conftest.py",
            "pyproject.toml",
            "pytest.ini",
            ".pytest.ini",
            "pytest.toml",
            ".pytest.toml",
            "tox.ini",
            "setup.cfg",
            "ruff.toml",
            ".ruff.toml",
            "mypy.ini",
            ".mypy.ini",
            "pyrightconfig.json",
            ".coveragerc",
            "tsconfig*.json",
            ".eslintrc*",
            "eslint.config.*",
            ".prettierrc*",
            "prettier.config.*",
            "jest.config.*",
            "vitest.config.*",
            "playwright.config.*",
        ],
        # TOML files (exact paths) where a [tool.*] table is Tier C and the rest, such as
        # dependencies, is Tier B. Any other file named in check_config_names is Tier C.
        "split_toml": ["pyproject.toml"],
        # Owner-set: true makes the files that define the checks, .gitignore and the default
        # tier_c entries Tier B, for a new project. CI workflows stay Tier C.
        "early_project": False,
    },
    "tiers_infra": {  # [tiers.infra] in the file
        # Infrastructure files, Tier C whatever they change: a one-line diff can open access,
        # change billing or destroy stored data, and reading that from the diff is
        # provider-specific (decision record 0036). Terraform and infra/ only: a project
        # that uses another tool adds its files to its own list, which replaces this one.
        "paths": [
            "infra/*",
            "*.tf",
            "*.tf.json",
            "*.tfvars",
            "*.tfvars.json",
            "*.tftpl",
        ],
    },
    "checks": {
        # CI check names that must have run and passed. Every other check reported on the head
        # commit must have passed too. Empty means there must also be at least one check run,
        # unless where is "local".
        "required": [],
        # Required checks that a CI service reports as commit statuses rather than check
        # runs, such as "ci/jenkins". Every other required check needs a check run.
        "statuses": [],
        # Where the merge check runs: "actions" (GitHub Actions) or "local" (`gc-factory
        # checks` on the agents' machine). No key means "actions" (decision record 0044).
        "where": "actions",
        # The commands `gc-factory checks` runs, through `sh -c`, read from the default
        # branch: the worktree setup, lint and test commands. Empty: none set.
        "setup": "",
        "lint": "",
        "test": "",
        # Local mode: run in place of `test` on a PR that changes only documents. Empty:
        # such a PR runs no tests (decision record 0086).
        "docs_test": "",
        # A prefix for the lint and test commands, such as a lock on a shared GPU.
        "wrapper": "",
        # The limit for each step, and for the wait in Actions mode.
        "timeout_minutes": 60,
        # How often GitHub runs the full tests: "daily", "weekly" or "none" (decision record
        # 0087). It sets when `gc-factory status` and `lead start` call a run late.
        "scheduled_run": "daily",
        # The CI workflow file under .github/workflows/ whose scheduled run `gc-factory
        # status` and `lead start` report. It only says where to look.
        "nightly_workflow": "ci.yml",
    },
    "size": {
        "max_source_lines": 400,
        "max_total_lines": 1500,
        "source": ["*"],
        "not_source": ["*.md", "*.rst", "*.txt", "docs/*"],
        "tests": [
            "tests/*",
            "*/tests/*",
            "test/*",
            "*/test/*",
            "test_*.py",
            "*_test.py",
            "*_test.go",
            "*.test.*",
            "*.spec.*",
            "*__tests__/*",
            "e2e/*",
            "*/e2e/*",
        ],
        "generated": ["*.lock", "package-lock.json", "go.sum", ".terraform.lock.hcl"],
    },
    "evaluation": {
        "command": "",  # e.g. "make eval"; empty turns the evaluation rules off
        "triggers": [],  # a change here needs an "Evaluation scores" comment
        "expectations": [],  # never in the same PR as a trigger path
        "score_name": "overall",
    },
    "limits": {
        "pause_at": 90.0,
        "weekly_final_pause_at": 99.0,  # weekly, in the last 5 hours before the reset
        "low_usage_at": 50.0,
        "parallel_low": 10,
        "parallel_high": 5,
        "parallel_unreadable": 3,
        "weekly_resume": False,  # resume by itself after a weekly pause (owner-set)
    },
    "milestones": {
        # Owner-set. "owner": the owner signs off each phase by merging its report (Tier C).
        # "none": agents merge the report (Tier B) and start the next phase.
        "sign_off": "owner",
    },
    "pace": {
        # Owner-set. "parallel": more work at once, milestones further apart. "check-ins": one
        # run at a time, smaller batches and phases, a milestone to review more often.
        "priority": "parallel",
    },
    "lead": {
        # Run in the main checkout by `gc-factory lead start` and `finish`, e.g.
        # "uv --directory backend sync". Empty skips the step.
        "setup_command": "",
    },
    "watch": {
        # The status command of `gc-factory watch`, run through the shell with {job} replaced
        # by the job name, read from the default branch only. Empty: watch refuses.
        "status_command": "",
        "interval_minutes": 5,
        "failures_allowed": 3,
        "heartbeat_stale_minutes": 30,
        "first_look_minutes": 60,
        "late_look_minutes": 30,
    },
    "release": {
        # Owner-set. true makes each milestone a release: the report PR raises the version and,
        # once it merges, the lead tags the merge commit and publishes a GitHub release
        # (`gc-factory steps release`).
        "at_milestone": False,
    },
    "branch_protection": {
        # Owner-set: true, false or unset (None). Either value records that the owner chose
        # protection; true lets repository admins bypass it. Unset means no bypass, and
        # `gc-factory protect` refuses to apply until it is set (decision record 0039).
        "admin_bypass": None,
    },
    "permissions": {
        # Owner-set: allow rules beyond the settings snippet that the owner has confirmed,
        # matched exactly. `gc-factory doctor` doesn't warn about them. Empty: none.
        "confirmed_allow": [],
    },
}

# The [docs] keys whose files the human owns (Tier C) and those that are decide-and-record
# (Tier B). Folders get a trailing /*.
TIER_C_DOCS = ("automation", "concept", "milestones")
TIER_B_DOCS = ("plan", "architecture", "review", "risks", "decisions")
FOLDER_DOCS = ("decisions", "phases", "milestones", "narrative_entries")

# String keys that take one of a fixed set of values, matched exactly.
CHOICES = {
    "milestones.sign_off": ("owner", "none"),
    "checks.where": ("actions", "local"),
    "checks.scheduled_run": ("daily", "weekly", "none"),
    "pace.priority": ("parallel", "check-ins"),
}

# The context of the commit status that `gc-factory checks` posts in local mode (decision
# record 0044 holds the contract for it).
CHECK_STATUS_CONTEXT = "gc-factory/checks"


# Keys the plugin once read and no longer does. A config that still sets one is refused, so a
# project learns its config is out of date, with a message that says how to fix it, because
# the refusal stops `gc-factory upgrade` too.
REMOVED_KEYS = {
    "tiers.infra.enabled": "every infrastructure file is Tier C (decision record 0036)",
    "tiers.infra.store_resources": "every infrastructure file is Tier C (decision record 0036)",
    "checks.conditional": "every reported check must pass (decision record 0037)",
    "project.tracking": "tasks are always GitHub issues (decision record 0038)",
    "project.areas": "tasks carry no area label, and the issue forms have no Area field",
    "docs.backlog": "tasks are always GitHub issues, so there is no backlog file (decision record 0038)",
    "limits.checkpoint_tokens": "the lead rewrites its handoff note at every batch start and close (decision record 0066)",
    # A whole section: every key in it went.
    "github": "task status is worked out from GitHub, with no board (decision record 0035)",
}


class ConfigError(ValueError):
    """The config file is invalid; the message says where."""


class DefaultBranchUnreadable(ConfigError):
    """The default branch's name couldn't be read from GitHub, the fetch failed, or the ref
    doesn't resolve to a commit. The message is one line and names the failed step."""


def matches(path: str, patterns: tuple[str, ...] | list[str]) -> bool:
    """True if `path` matches a pattern: by name without a `/`, by whole path with one."""
    name = path.rsplit("/", 1)[-1]
    for pattern in patterns:
        target = path if "/" in pattern else name
        if fnmatch.fnmatchcase(target, pattern):
            return True
    return False


@dataclass
class Config:
    """The merged config: the defaults, overlaid with the project's file."""

    data: dict[str, Any]
    source: str = "defaults"  # where it was read from, for messages
    warnings: list[str] = field(default_factory=list)

    def get(self, section: str, key: str) -> Any:
        return self.data[section][key]

    # --- Convenience accessors used by the scripts -------------------------------------

    @property
    def repo(self) -> str:
        return str(self.data["project"]["repo"])

    @property
    def owner(self) -> str:
        return str(self.data["project"]["owner"])

    @property
    def default_branch(self) -> str:
        return str(self.data["project"]["default_branch"])

    def doc(self, key: str) -> str:
        return str(self.data["docs"][key])

    def doc_pattern(self, key: str) -> str:
        path = self.doc(key).rstrip("/")
        return f"{path}/*" if key in FOLDER_DOCS else path

    @property
    def sign_off(self) -> str:
        return str(self.data["milestones"]["sign_off"])

    @property
    def early_project(self) -> bool:
        return self.data["tiers"]["early_project"] is True

    @property
    def release_at_milestone(self) -> bool:
        return self.data["release"]["at_milestone"] is True

    @property
    def confirmed_allow(self) -> tuple[str, ...]:
        return tuple(self.data["permissions"]["confirmed_allow"])

    def tier_c_docs(self) -> tuple[str, ...]:
        """The [docs] keys of the documents the human owns. The milestone reports leave them
        when [milestones] sign_off is "none"."""
        if self.sign_off == "none":
            return tuple(k for k in TIER_C_DOCS if k != "milestones")
        return TIER_C_DOCS

    def tier_c_paths(self) -> tuple[str, ...]:
        """The Tier C path patterns, before [tiers] early_project is applied."""
        return (
            *FIXED_TIER_C,
            self.doc("claude"),
            *(self.doc_pattern(k) for k in self.tier_c_docs()),
            *self.data["tiers"]["tier_c"],
            *self.infra_paths(),
        )

    def _kept_tier_c(self) -> tuple[str, ...]:
        """The Tier C patterns [tiers] early_project leaves in place: all but
        EARLY_PROJECT_RELEASED and the project's tier_c entries that are in the default list
        (by value, as `factory-init` writes that list into the project's config)."""
        default_tier_c = DEFAULTS["tiers"]["tier_c"]
        return (
            *(p for p in FIXED_TIER_C if p not in EARLY_PROJECT_RELEASED),
            self.doc("claude"),
            *(self.doc_pattern(k) for k in self.tier_c_docs()),
            *(p for p in self.data["tiers"]["tier_c"] if p not in default_tier_c),
            *self.infra_paths(),
        )

    def early_project_tier_b(self, path: str) -> bool:
        """True if [tiers] early_project is on and releases this path from Tier C to Tier B:
        the path lists make it Tier C and no pattern the setting leaves in place matches it."""
        if not self.early_project or not matches(path, self.tier_c_paths()):
            return False
        return not matches(path, self._kept_tier_c())

    def is_tier_c_path(self, path: str) -> bool:
        """True if the path is Tier C by the path lists (the fixed list, the human's
        documents, [tiers] tier_c and [tiers.infra] paths), with [tiers] early_project
        applied. `tier.classify` judges the files that define the checks."""
        return matches(path, self.tier_c_paths()) and not self.early_project_tier_b(
            path
        )

    def tier_b_paths(self) -> tuple[str, ...]:
        docs = [self.doc_pattern(k) for k in TIER_B_DOCS]
        if self.sign_off == "none":
            docs.append(self.doc_pattern("milestones"))
        return (
            *docs,
            OPERATING_NOTES_PATH,  # fixed: a project's tier_b list replaces the default
            *self.data["tiers"]["tier_b"],
            *self.data["tiers"]["test_infrastructure"],
            *self.data["evaluation"]["expectations"],
        )

    def infra_paths(self) -> tuple[str, ...]:
        return tuple(self.data["tiers_infra"]["paths"])


def _merge(
    base: dict[str, Any], override: dict[str, Any], where: str, errors: list[str]
) -> None:
    """Overlay `override` on `base` in place, checking each key exists and has the right type."""
    for key, value in override.items():
        if key not in base:
            name = f"{where.replace('tiers_infra.', 'tiers.infra.')}{key}"
            if name in REMOVED_KEYS and isinstance(value, dict):
                reason = REMOVED_KEYS[name]
                errors.append(
                    f"removed section [{name}]: delete it and its lines, as {reason}"
                )
            elif name in REMOVED_KEYS:
                reason = REMOVED_KEYS[name]
                errors.append(f"removed key {name}: delete the line, as {reason}")
            else:
                errors.append(f"unknown key {name}")
            continue
        default = base[key]
        allowed = CHOICES.get(f"{where}{key}")
        if allowed is not None:
            if not isinstance(value, str) or value not in allowed:
                names = " or ".join(f'"{a}"' for a in allowed)
                errors.append(f"{where}{key} must be {names}")
            else:
                base[key] = value
        elif isinstance(default, dict):
            if not isinstance(value, dict):
                errors.append(f"{where}{key} must be a table")
                continue
            _merge(default, value, f"{where}{key}.", errors)
        elif default is None or isinstance(default, bool):  # None: unset true/false
            if not isinstance(value, bool):
                errors.append(f"{where}{key} must be true or false")
            else:
                base[key] = value
        elif isinstance(default, (int, float)):
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                errors.append(f"{where}{key} must be a number")
            else:
                base[key] = value
        elif isinstance(default, list):
            if not isinstance(value, list) or not all(
                isinstance(v, str) for v in value
            ):
                errors.append(f"{where}{key} must be a list of strings")
            else:
                base[key] = value
        elif not isinstance(value, str):
            errors.append(f"{where}{key} must be a string")
        else:
            base[key] = value


def _checks_errors(checks: dict[str, Any]) -> list[str]:
    """[checks] statuses must name required checks, and neither list may name the local
    status, which counts only with its run record, read in local mode alone."""
    errors = [
        f"checks.statuses names '{name}', which is not in checks.required"
        for name in checks["statuses"]
        if name not in checks["required"]
    ]
    if CHECK_STATUS_CONTEXT in (*checks["required"], *checks["statuses"]):
        errors.append(
            f"checks.required can't name {CHECK_STATUS_CONTEXT}: "
            'set [checks] where = "local" instead'
        )
    return errors


def parse(text: str, source: str = CONFIG_PATH) -> Config:
    """Build a Config from the file's text. Raises ConfigError with every problem found."""
    try:
        raw = tomllib.loads(text)
    except tomllib.TOMLDecodeError as err:
        raise ConfigError(f"{source}: not valid TOML: {err}") from err
    # [tiers.infra] in the file is held as "tiers_infra", so every section is one level deep.
    tiers = raw.get("tiers")
    if isinstance(tiers, dict) and "infra" in tiers:
        tiers = dict(tiers)
        infra = tiers.pop("infra")
        raw = {**raw, "tiers": tiers}
        if "tiers_infra" in raw:
            raise ConfigError(f"{source}: use [tiers.infra], not [tiers_infra]")
        raw["tiers_infra"] = infra
    elif "tiers_infra" in raw:
        raise ConfigError(f"{source}: unknown section [tiers_infra]; use [tiers.infra]")
    data = copy.deepcopy(DEFAULTS)
    errors: list[str] = []
    _merge(data, raw, "", errors)
    project = data["project"]
    if project["repo"] and project["repo"].count("/") != 1:
        errors.append("project.repo must look like owner/name")
    errors += _checks_errors(data["checks"])
    if errors:
        raise ConfigError(f"{source}: " + "; ".join(errors))
    config = Config(data, source)
    if not project["owner"]:
        config.warnings.append(
            "project.owner is empty: agents trust nobody's issues or comments until it is set"
        )
    return config


def defaults() -> Config:
    """The defaults alone, as for a repo with no config file."""
    return parse("", "defaults")


def git(*args: str, cwd: Path | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", *args],
        cwd=cwd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=TIMEOUT,
        check=False,
    )


def repo_root(cwd: Path | None = None) -> Path | None:
    """The top of the current checkout (a worktree's own top, not the main checkout's)."""
    result = git("rev-parse", "--show-toplevel", cwd=cwd)
    return Path(result.stdout.strip()) if result.returncode == 0 else None


def detect_repo(cwd: Path | None = None) -> str:
    """owner/name from the `origin` remote URL, or "" if it can't be read."""
    result = git("remote", "get-url", "origin", cwd=cwd)
    url = result.stdout.strip().removesuffix(".git") if result.returncode == 0 else ""
    for prefix in ("https://github.com/", "git@github.com:", "ssh://git@github.com/"):
        if url.startswith(prefix):
            slug = url[len(prefix) :]
            return slug if slug.count("/") == 1 else ""
    return ""


def _finish(config: Config, cwd: Path | None) -> Config:
    if not config.repo:
        config.data["project"]["repo"] = detect_repo(cwd)
    return config


def load(cwd: Path | None = None) -> Config:
    """The config in the current checkout's working tree, or the defaults if there is none."""
    root = repo_root(cwd)
    path = (root or Path.cwd()) / CONFIG_PATH
    if not path.exists():
        config = defaults()
        config.source = "defaults (no .factory/config.toml)"
        return _finish(config, cwd)
    return _finish(parse(path.read_text(encoding="utf-8"), str(path)), cwd)


def _first_line(result: subprocess.CompletedProcess[str]) -> str:
    """The first line of a failed command's error output, so a message stays one line."""
    lines = [line.strip() for line in result.stderr.splitlines() if line.strip()]
    return lines[0] if lines else f"exit {result.returncode}"


def github_default_branch(repo: str) -> str:
    """GitHub's `default_branch` for `repo`, read with `gh api repos/<repo>`.

    Raises DefaultBranchUnreadable when `gh` fails or the answer has no such field.
    """
    # relies on GH-07 (the REST API's default_branch field)
    call = f"gh api repos/{repo}"
    if not repo:
        raise DefaultBranchUnreadable(
            "can't read the default branch's name: the origin remote is not a GitHub "
            "repository"
        )
    result = gh.run("api", f"repos/{repo}")
    if result.returncode != 0:
        raise DefaultBranchUnreadable(
            f"can't read the default branch's name: {call} failed: {_first_line(result)}"
        )
    try:
        branch = json.loads(result.stdout).get("default_branch")
    except (ValueError, AttributeError):
        branch = None
    if not isinstance(branch, str) or not branch:
        raise DefaultBranchUnreadable(
            f"can't read the default branch's name: {call} gave no default_branch"
        )
    return branch


def _pin_branch(config: Config, branch: str, named: object) -> Config:
    """Set `project.default_branch` to GitHub's name, warning if the config named another."""
    if isinstance(named, str) and named != branch:
        config.warnings.append(
            f"[project] default_branch is {named!r}, but GitHub's default branch is "
            f"{branch!r}: the gate uses {branch!r}"
        )
    config.data["project"]["default_branch"] = branch
    return config


def load_default_branch(branch: str, cwd: Path | None = None) -> Config:
    """`origin/<branch>`'s config after a forced fetch of that branch: the gate's rules.

    The fetch must succeed, in time, and the ref must resolve to a commit, or this raises
    DefaultBranchUnreadable. Only a commit with no config, as for a new repository's first
    PRs, falls back to the working tree's config, with a warning. An invalid file raises
    ConfigError. Either way `project.default_branch` is `branch`. Every read ignores the
    checkout's replace refs (`git replace`), which would otherwise change what the branch's
    commit and its config read as in this checkout only, whatever the checkout's
    `core.useReplaceRefs` says.
    """
    ref = f"refs/remotes/origin/{branch}"  # in full, so a local `origin/<branch>` can't win
    unreadable = f"can't read the default branch {branch!r} from origin"

    def read(*args: str) -> subprocess.CompletedProcess[str]:
        try:
            return git(*IGNORE_REPLACE_REFS, *args, cwd=cwd)
        except subprocess.TimeoutExpired:
            raise DefaultBranchUnreadable(
                f"{unreadable}: git {args[0]} timed out after {TIMEOUT}s"
            ) from None

    fetched = read("fetch", "--quiet", "origin", f"+refs/heads/{branch}:{ref}")
    if fetched.returncode != 0:
        raise DefaultBranchUnreadable(
            f"{unreadable}: git fetch failed: {_first_line(fetched)}"
        )
    resolved = read("rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}")
    commit = resolved.stdout.strip()
    if resolved.returncode != 0 or not commit:
        raise DefaultBranchUnreadable(
            f"{unreadable}: origin/{branch} doesn't resolve to a commit"
        )
    # "No config" is established positively: the commit resolves and lists no such file.
    listed = read("ls-tree", "--name-only", commit, "--", CONFIG_PATH)
    if listed.returncode != 0:
        raise DefaultBranchUnreadable(
            f"{unreadable}: git ls-tree failed: {_first_line(listed)}"
        )
    if not listed.stdout.strip():
        working = load(cwd)
        working.warnings.append(
            f"no {CONFIG_PATH} on origin/{branch} yet: using the working tree's "
            f"({working.source})"
        )
        return _pin_branch(working, branch, None)
    source = f"origin/{branch}:{CONFIG_PATH}"
    shown = read("show", f"{commit}:{CONFIG_PATH}")
    if shown.returncode != 0:
        raise DefaultBranchUnreadable(
            f"{unreadable}: git show {source} failed: {_first_line(shown)}"
        )
    merged = _finish(parse(shown.stdout, source), cwd)
    named = tomllib.loads(shown.stdout).get("project", {}).get("default_branch")
    return _pin_branch(merged, branch, named)


def gate_error(err: ConfigError) -> str:
    """The one-line message a command prints when it can't read the gate's rules."""
    return "the merge gate's rules can't be read: " + " ".join(str(err).split())


def load_for_gate(cwd: Path | None = None) -> Config:
    """The config as merged on GitHub's default branch: the rules a PR is judged by.

    The branch's name comes from GitHub, for the `origin` remote's repository, never from
    the working tree. A working tree whose `[project] repo` names another repository stops
    the read, as does anything `load_default_branch` can't read.
    """
    origin = detect_repo(cwd)
    working = load(cwd)
    if origin and working.repo.lower() != origin.lower():
        raise ConfigError(
            f"the working tree's [project] repo is {working.repo}, but the origin remote "
            f"is {origin}: the gate reads the origin's rules, so make them match"
        )
    return load_default_branch(github_default_branch(origin), cwd)
