"""The project's factory config: `.factory/config.toml` in the target repo.

Every value that varies by project lives here, and the scripts read it. The defaults give a
safe, strict setup for a new project, so a missing key never loosens a rule. The full list,
with reasons, is in `docs/CONFIGURATION.md` of the plugin.

Patterns follow one rule throughout: a pattern without a `/` matches a file's name in any
folder (`CLAUDE.md`, `*.lock`), and a pattern with a `/` matches the whole path from the repo
root. `*` matches across folders, so `src/*` covers everything under `src/`.

The merge gate must not take its rules from the branch it is judging, because a branch could
carry a looser copy. `load_for_gate` therefore reads the config from the default branch on
the remote, and falls back to the working tree only when that branch doesn't exist yet.

Requirements: Python 3.11+ (standard library only: `tomllib`).
"""

from __future__ import annotations

import copy
import fnmatch
import subprocess
import tomllib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

CONFIG_PATH = ".factory/config.toml"
TIMEOUT = 60

# The factory's own files. These are Tier C in every project, whatever the config adds, so
# agents can't loosen their own limits (principle 6). Paths that come from [docs] are added
# when the config loads.
FIXED_TIER_C = (
    ".factory/*",
    ".claude/*",
    ".github/*",
    "CLAUDE.md",  # any folder: Claude Code loads a nested CLAUDE.md too
    ".gitignore",
)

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
        "narrative": "docs/PROJECT_NARRATIVE.md",
        "decisions": "docs/decisions",
        "phases": "docs/phases",
        "milestones": "docs/milestones",
    },
    "tiers": {
        # Added to the fixed set and to the human-owned documents.
        "tier_c": ["Dockerfile", ".dockerignore"],
        # Added to the decide-and-record documents (plan, architecture, review, decisions).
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
        # commit must have passed too. Empty means there must also be at least one check.
        "required": [],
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
        "low_usage_at": 50.0,
        "parallel_low": 10,
        "parallel_high": 5,
        "parallel_unreadable": 3,
        "checkpoint_tokens": 150_000,
    },
    "lead": {
        # Run in the main checkout by `gc-factory lead start` and `finish`, e.g.
        # "uv --directory backend sync". Empty skips the step.
        "setup_command": "",
    },
}

# The [docs] keys whose files the human owns (Tier C) and those that are decide-and-record
# (Tier B). Folders get a trailing /*.
TIER_C_DOCS = ("automation", "concept", "milestones")
TIER_B_DOCS = ("plan", "architecture", "review", "decisions")
FOLDER_DOCS = ("decisions", "phases", "milestones")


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
    # A whole section: every key in it went.
    "github": "task status is worked out from GitHub, with no board (decision record 0035)",
}


class ConfigError(ValueError):
    """The config file is invalid; the message says where."""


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

    def tier_c_paths(self) -> tuple[str, ...]:
        docs = [self.doc_pattern(k) for k in TIER_C_DOCS]
        return (
            *FIXED_TIER_C,
            self.doc("claude"),
            *docs,
            *self.data["tiers"]["tier_c"],
            *self.infra_paths(),
        )

    def tier_b_paths(self) -> tuple[str, ...]:
        docs = [self.doc_pattern(k) for k in TIER_B_DOCS]
        return (
            *docs,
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
        if isinstance(default, dict):
            if not isinstance(value, dict):
                errors.append(f"{where}{key} must be a table")
                continue
            _merge(default, value, f"{where}{key}.", errors)
        elif isinstance(default, bool):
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


def load_for_gate(cwd: Path | None = None) -> Config:
    """The config as merged on the remote default branch: the rules a PR is judged by.

    Falls back to the working tree only when the remote branch has no config yet, and says
    so in `source`, so a new repo can still classify its first PRs.
    """
    working = load(cwd)
    branch = working.default_branch
    git("fetch", "--quiet", "origin", branch, cwd=cwd)
    shown = git("show", f"origin/{branch}:{CONFIG_PATH}", cwd=cwd)
    if shown.returncode != 0:
        working.warnings.append(
            f"no {CONFIG_PATH} on origin/{branch} yet: using the working tree's ({working.source})"
        )
        return working
    merged = parse(shown.stdout, f"origin/{branch}:{CONFIG_PATH}")
    return _finish(merged, cwd)
