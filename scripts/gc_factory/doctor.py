"""Check that a project's factory setup is complete and current. Used by factory-doctor.

  gc-factory doctor            # one line per check: ok, warn or FAIL; exits 1 on any FAIL
  gc-factory doctor --json
  gc-factory doctor --offline  # skip the checks that call GitHub

It checks:
  * the config is valid, and names the owner;
  * the convention's documents are present, with no placeholders left unfilled;
  * the method's version in docs/AUTOMATION.md matches the plugin's (an upgrade is offered
    with `gc-factory upgrade` if it is behind);
  * CLAUDE.md has the factory's sections, and a filled-in cost of failure;
  * the settings snippet is applied: .claude/settings.json allows gc-factory and denies what
    agents must never do;
  * github mode: the labels and the Project board exist, and the gh token has the project scope;
  * backlog mode: docs/BACKLOG.md parses, task IDs are unique, and dependencies point at real
    tasks.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from . import backlog as backlog_mod
from . import config as config_mod
from . import gh
from .config import Config

OK, WARN, FAIL = "ok", "warn", "FAIL"
REQUIRED_ALLOW = ("Bash(gc-factory:*)",)
# Edit rules cover every file-editing tool, so no Write rule is needed (or matched).
REQUIRED_DENY = (
    "Bash(gh pr merge:*)",
    "Edit(./.claude/settings.json)",
)
FACTORY_SECTIONS = ("testing", "workflow", "tracking", "must-not", "decisions")
COST_RE = re.compile(r"^## Cost of failure\s*$(.*?)(?=^## |\Z)", re.MULTILINE | re.DOTALL)
PLACEHOLDER_RE = re.compile(r"\{\{[A-Z0-9_]+\}\}")


@dataclass
class Check:
    name: str
    status: str
    detail: str = ""


def documents(config: Config) -> list[str]:
    keys = ["claude", "readme", "concept", "architecture", "plan", "automation", "review",
            "deferred", "narrative"]
    if config.tracking == "backlog":
        keys.append("backlog")
    return [config.doc(k) for k in keys]


def check_config(root: Path) -> tuple[Config | None, list[Check]]:
    path = root / config_mod.CONFIG_PATH
    if not path.exists():
        return None, [Check("config", FAIL, f"no {config_mod.CONFIG_PATH}: run /gc-factory:factory-init")]
    try:
        config = config_mod.parse(path.read_text(encoding="utf-8"), str(path))
    except config_mod.ConfigError as err:
        return None, [Check("config", FAIL, str(err))]
    if not config.repo:
        config.data["project"]["repo"] = config_mod.detect_repo(root)
    checks = [Check("config", OK, f"{config.tracking} mode, repo {config.repo or '?'}")]
    if not config.owner:
        checks.append(Check("owner", FAIL, "[project] owner is empty: agents trust nobody"))
    else:
        checks.append(Check("owner", OK, config.owner))
    return config, checks


def check_documents(root: Path, config: Config) -> list[Check]:
    checks = []
    missing = [d for d in documents(config) if not (root / d).exists()]
    checks.append(
        Check("documents", FAIL, "missing: " + ", ".join(missing)) if missing
        else Check("documents", OK, f"{len(documents(config))} present")
    )
    for folder in ("decisions", "phases", "milestones"):
        if not (root / config.doc(folder)).is_dir():
            checks.append(Check(f"folder {config.doc(folder)}", WARN, "missing"))
    unfilled = []
    for doc in documents(config):
        path = root / doc
        if path.exists() and PLACEHOLDER_RE.search(path.read_text(encoding="utf-8", errors="replace")):
            unfilled.append(doc)
    if unfilled:
        checks.append(Check("placeholders", WARN, "still to fill in: " + ", ".join(unfilled)))
    return checks


def check_method_version(root: Path, config: Config) -> list[Check]:
    from . import setup

    path = root / config.doc("automation")
    if not path.exists():
        return []
    project = setup.method_version(path.read_text(encoding="utf-8"))
    plugin = setup.plugin_method_version()
    if project is None:
        return [Check("method version", WARN, f"no 'Method version:' line in {config.doc('automation')}")]
    if project != plugin:
        return [Check("method version", WARN, f"project {project}, plugin {plugin}: run `gc-factory upgrade`")]
    return [Check("method version", OK, project)]


def check_claude(root: Path, config: Config) -> list[Check]:
    path = root / config.doc("claude")
    if not path.exists():
        return []
    text = path.read_text(encoding="utf-8")
    missing = [s for s in FACTORY_SECTIONS if f"<!-- gc-factory:begin {s} -->" not in text]
    checks = [
        Check("CLAUDE.md sections", WARN, "missing factory sections: " + ", ".join(missing)) if missing
        else Check("CLAUDE.md sections", OK, "all factory sections present")
    ]
    cost = COST_RE.search(text)
    if cost is None:
        checks.append(Check("cost of failure", FAIL, "CLAUDE.md has no '## Cost of failure' section"))
    elif PLACEHOLDER_RE.search(cost.group(1)):
        checks.append(Check("cost of failure", FAIL, "not filled in yet"))
    else:
        checks.append(Check("cost of failure", OK, "stated"))
    return checks


def load_settings(root: Path) -> dict[str, list[str]]:
    rules: dict[str, list[str]] = {"allow": [], "deny": []}
    for name in ("settings.json", "settings.local.json"):
        path = root / ".claude" / name
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        permissions = data.get("permissions") or {}
        for key in rules:
            rules[key] += [str(r) for r in permissions.get(key) or []]
    return rules


def check_settings(root: Path, config: Config) -> list[Check]:
    rules = load_settings(root)
    branch = config.default_branch
    deny = (*REQUIRED_DENY, f"Bash(git push origin {branch}:*)")
    missing_allow = [r for r in REQUIRED_ALLOW if r not in rules["allow"]]
    missing_deny = [r for r in deny if r not in rules["deny"]]
    if missing_allow or missing_deny:
        detail = "; ".join(
            part for part in (
                "allow lacks " + ", ".join(missing_allow) if missing_allow else "",
                "deny lacks " + ", ".join(missing_deny) if missing_deny else "",
            ) if part
        )
        return [Check("settings snippet", FAIL, f"{detail}: apply `gc-factory settings` to .claude/settings.json")]
    return [Check("settings snippet", OK, "applied")]


def check_backlog(root: Path, config: Config) -> list[Check]:
    path = root / config.doc("backlog")
    if not path.exists():
        return []
    parsed = backlog_mod.parse(path.read_text(encoding="utf-8"))
    if parsed.problems:
        return [Check("backlog", FAIL, "; ".join(parsed.problems))]
    return [Check("backlog", OK, f"{len(parsed.tasks)} tasks, IDs unique, dependencies valid")]


def token_scopes() -> list[str] | None:
    result = gh.run("auth", "status")
    text = result.stdout + result.stderr
    found = re.search(r"Token scopes:\s*(.+)", text)
    if not found:
        return None
    return [s.strip(" '\"") for s in found.group(1).split(",")]


def check_github(config: Config) -> list[Check]:
    from .bootstrap import labels_for

    checks = []
    if not config.repo:
        return [Check("github", FAIL, "no repository")]
    result = gh.run("api", "--paginate", "--slurp", f"repos/{config.repo}/labels?per_page=100")
    if result.returncode != 0:
        checks.append(Check("labels", FAIL, f"can't read labels: {result.stderr.strip()[:120]}"))
    else:
        pages = json.loads(result.stdout or "[]")
        have = {label["name"] for page in pages for label in page}
        missing = [name for name, _, _ in labels_for(config) if name not in have]
        checks.append(
            Check("labels", FAIL, "missing: " + ", ".join(missing) + ": run `gc-factory bootstrap`") if missing
            else Check("labels", OK, f"{len(labels_for(config))} present")
        )
    if config.tracking == "github":
        scopes = token_scopes()
        if scopes is None:
            checks.append(Check("gh scopes", WARN, "can't read the token's scopes from `gh auth status`"))
        elif "project" not in scopes and "read:project" not in scopes:
            checks.append(Check("gh scopes", FAIL, "no project scope: run `gh auth refresh -s project`"))
        else:
            checks.append(Check("gh scopes", OK, "project scope present"))
        number = int(config.data["github"]["project_number"])
        owner = config.data["github"]["project_owner"] or config.owner
        if not number:
            checks.append(Check("board", FAIL, "[github] project_number is 0: run `gc-factory bootstrap --create-board`"))
        else:
            view = gh.run("project", "view", str(number), "--owner", owner, "--format", "json")
            checks.append(
                Check("board", OK, f"project {number}") if view.returncode == 0
                else Check("board", FAIL, f"can't read project {number} of {owner}: {view.stderr.strip()[:120]}")
            )
    return checks


def run_checks(root: Path, offline: bool) -> list[Check]:
    config, checks = check_config(root)
    if config is None:
        return checks
    checks += check_documents(root, config)
    checks += check_method_version(root, config)
    checks += check_claude(root, config)
    checks += check_settings(root, config)
    if config.tracking == "backlog":
        checks += check_backlog(root, config)
    if not offline:
        checks += check_github(config)
    return checks


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="gc-factory doctor", description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--offline", action="store_true", help="skip the checks that call GitHub")
    args = parser.parse_args(argv)
    root = config_mod.repo_root()
    if root is None:
        sys.exit("not in a git repository")
    checks = run_checks(root, args.offline)
    failed = any(c.status == FAIL for c in checks)
    if args.json:
        payload: dict[str, Any] = {"healthy": not failed, "checks": [asdict(c) for c in checks]}
        print(json.dumps(payload, indent=2))
    else:
        width = max(len(c.name) for c in checks)
        for c in checks:
            print(f"{c.status:4}  {c.name:<{width}}  {c.detail}")
        print("\nhealthy" if not failed else "\nnot healthy: fix the FAIL lines above")
    sys.exit(1 if failed else 0)
