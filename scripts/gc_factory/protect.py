"""`gc-factory protect [--dry-run]`: a ruleset protecting the default branch, and GitHub's
"automatically delete head branches" on (decision record 0039).

It judges against `[branch_protection] admin_bypass` as `config.load_for_gate` reads it, and
refuses to apply while that is unset. It only creates or tightens: it never deletes a
ruleset, removes a rule, lowers a parameter, adds a bypass actor to an existing ruleset,
touches another ruleset, or turns auto-delete off. Every call goes through `gh.run`.
"""

from __future__ import annotations

import argparse
import copy
import json
import re
import sys
from dataclasses import dataclass
from typing import Any

from . import config as config_mod
from . import gh
from .config import Config

RULESET_NAME = "gc-factory"
REQUIRED_RULES: tuple[str, ...] = ("pull_request", "non_fast_forward", "deletion")
ADMIN_BYPASS = {"actor_id": 5, "actor_type": "RepositoryRole", "bypass_mode": "always"}
DEFAULT_REF = "~DEFAULT_BRANCH"
PULL_REQUEST_PARAMETERS: dict[str, Any] = {
    "required_approving_review_count": 0,
    "dismiss_stale_reviews_on_push": False,
    "require_code_owner_review": False,
    "require_last_push_approval": False,
    "required_review_thread_resolution": False,
}
HTTP_RE = re.compile(r"\(HTTP (\d{3})\)")
ADMIN_RUNS = "an admin of the repository runs `gc-factory protect`"
PROTECTION = "branch protection"
CREATED = "pull request required, 0 approvals; no force pushes; no deletion"
AUTO_DELETE = "delete head branches"
RETARGET = "targets {}, not branch: the owner retargets or deletes it on GitHub"


@dataclass
class State:
    repo: str
    default_branch: str  # GitHub's default_branch from repos/<repo>; "" when unread
    private: bool
    admin: bool
    available: bool  # False: a private repository whose plan has no rulesets
    ruleset: dict[str, Any] | None  # the full gc-factory ruleset, or None
    delete_branch_on_merge: bool
    problem: str = ""  # why GitHub couldn't be read; "" when it was
    plan_message: str = ""  # GitHub's message when not available


def recorded_choice(config: Config) -> bool | None:
    """`[branch_protection] admin_bypass`: True, False, or None when unset."""
    value = config.data.get("branch_protection", {}).get("admin_bypass")
    return value if isinstance(value, bool) else None


def wanted_ruleset(allow_bypass: bool) -> dict[str, Any]:
    """The body that creates the ruleset."""
    rules: list[dict[str, Any]] = [
        {"type": "pull_request", "parameters": dict(PULL_REQUEST_PARAMETERS)},
        {"type": "non_fast_forward"},
        {"type": "deletion"},
    ]
    return {
        "name": RULESET_NAME,
        "target": "branch",
        "enforcement": "active",
        "conditions": {"ref_name": {"include": [DEFAULT_REF], "exclude": []}},
        "rules": rules,
        "bypass_actors": [dict(ADMIN_BYPASS)] if allow_bypass else [],
    }


def _is_admin_role(actor: dict[str, Any]) -> bool:
    return (actor.get("actor_type"), actor.get("actor_id")) == ("RepositoryRole", 5)


def _ref_name(ruleset: dict[str, Any]) -> dict[str, Any]:
    return (ruleset.get("conditions") or {}).get("ref_name") or {}


def shortfalls(ruleset: dict[str, Any] | None, allow_bypass: bool) -> list[str]:
    """How the ruleset falls short of the choice: [] when it meets it."""
    if ruleset is None:
        return ["missing"]
    found: list[str] = []
    if ruleset.get("enforcement") != "active":
        found.append(f"enforcement {ruleset.get('enforcement')}")
    if ruleset.get("target") != "branch":
        found.append(RETARGET.format(ruleset.get("target")))
    ref_name = _ref_name(ruleset)
    if DEFAULT_REF not in (ref_name.get("include") or []):
        found.append(f"doesn't include {DEFAULT_REF}")
    if ref_name.get("exclude"):
        found.append("excludes " + ", ".join(map(str, ref_name["exclude"])))
    types = {r.get("type") for r in ruleset.get("rules") or []}
    found += [f"no {t} rule" for t in REQUIRED_RULES if t not in types]
    for actor in ruleset.get("bypass_actors") or []:
        if not (allow_bypass and _is_admin_role(actor)):
            who = f"{actor.get('actor_type')} {actor.get('actor_id')}"
            found.append(f"bypass for {who}, which the config doesn't allow")
    return found


def tightened(ruleset: dict[str, Any], allow_bypass: bool) -> dict[str, Any]:
    """The body that brings the ruleset up to the choice, keeping everything stricter."""
    conditions = copy.deepcopy(ruleset.get("conditions") or {})
    include = list(_ref_name(ruleset).get("include") or [])
    if DEFAULT_REF not in include:
        include.append(DEFAULT_REF)
    conditions["ref_name"] = {"include": include, "exclude": []}
    rules = copy.deepcopy(ruleset.get("rules") or [])
    types = {r.get("type") for r in rules}
    rules += [r for r in wanted_ruleset(False)["rules"] if r["type"] not in types]
    kept = [
        copy.deepcopy(a)
        for a in ruleset.get("bypass_actors") or []
        if allow_bypass and _is_admin_role(a)
    ]
    return {
        "name": RULESET_NAME,
        "target": ruleset.get("target", "branch"),
        "enforcement": "active",
        "conditions": conditions,
        "rules": rules,
        "bypass_actors": kept,
    }


def _error(result: Any) -> str:
    lines = [ln.strip() for ln in (result.stderr or "").splitlines() if ln.strip()]
    return lines[0] if lines else f"gh exited {result.returncode}"


def _get(path: str) -> tuple[Any, str]:
    """(parsed JSON, "") or (None, gh's error)."""
    result = gh.run("api", path)
    if result.returncode != 0:
        return None, _error(result)
    try:
        return json.loads(result.stdout or "null"), ""
    except ValueError:
        return None, f"gh api {path} gave no JSON"


def read_state(repo: str) -> State:
    """The repository's settings and the gc-factory ruleset, by GET calls only."""
    state = State(repo, "", False, False, True, None, False)
    if not repo:
        state.problem = "no GitHub repository: the origin remote isn't on GitHub"
        return state
    data, err = _get(f"repos/{repo}")
    if err or not isinstance(data, dict):
        state.problem = f"can't read {repo}: {err or 'not a repository'}"
        return state
    permissions = data.get("permissions")
    state.default_branch = str(data.get("default_branch") or "")
    state.private = data.get("private") is True
    state.delete_branch_on_merge = data.get("delete_branch_on_merge") is True
    state.admin = isinstance(permissions, dict) and permissions.get("admin") is True
    if not state.admin:
        state.problem = f"the account gh uses isn't an admin of {repo}"
        return state
    listed, err = _get(f"repos/{repo}/rulesets?includes_parents=false&per_page=100")
    if err:
        status = HTTP_RE.search(err)
        if state.private and status and status.group(1) == "403":
            state.available, state.plan_message = False, err
        else:
            state.problem = f"can't read {repo}'s rulesets: {err}"
        return state
    ids = [r.get("id") for r in listed or [] if r.get("name") == RULESET_NAME]
    if ids:
        full, err = _get(f"repos/{repo}/rulesets/{ids[0]}")
        if err or not isinstance(full, dict):
            state.problem = f"can't read ruleset {RULESET_NAME}: {err or 'no JSON'}"
            return state
        state.ruleset = full
    return state


def not_available(state: State) -> str:
    return (
        f"not available: {state.repo} is private and its GitHub plan doesn't offer "
        f"rulesets ({state.plan_message})"
    )


def _plan(state: State, allow_bypass: bool) -> list[tuple[str, str, str]]:
    """(setting, what apply would do, what it did) for each write it would make."""
    plan = []
    gaps = "; ".join(shortfalls(state.ruleset, allow_bypass))
    if state.available and state.ruleset is None:
        bypass = "admin bypass" if allow_bypass else "no bypass"
        what = f"ruleset {RULESET_NAME} ({CREATED}; {bypass})"
        plan.append((PROTECTION, f"create {what}", f"created {what}"))
    elif state.available and gaps and state.ruleset.get("target") == "branch":
        what = f"ruleset {RULESET_NAME} (falls short: {gaps})"
        plan.append((PROTECTION, f"tighten {what}", f"tightened {what}"))
    if not state.delete_branch_on_merge:
        plan.append((AUTO_DELETE, "turn on", "turned on"))
    return plan


def changes(state: State, allow_bypass: bool) -> list[str]:
    """What apply would do, one line per setting it would change; [] when nothing."""
    return [f"{name}: {present}" for name, present, _ in _plan(state, allow_bypass)]


def _report(state: State, done: dict[str, str]) -> list[str]:
    """One line per setting, branch protection first."""
    if not state.available:
        done.setdefault(PROTECTION, not_available(state))
    target = (state.ruleset or {"target": "branch"}).get("target")
    if target != "branch":  # a PUT keeps the target, so only the owner can fix it
        done.setdefault(PROTECTION, f"ruleset {RULESET_NAME} {RETARGET.format(target)}")
    bypass = " (admin bypass)" if (state.ruleset or {}).get("bypass_actors") else ""
    done.setdefault(PROTECTION, f"in place{bypass}")
    done.setdefault(AUTO_DELETE, "on")
    return [f"{name}: {done[name]}" for name in (PROTECTION, AUTO_DELETE)]


def apply(state: State, allow_bypass: bool) -> list[str]:
    """Make the writes `changes` lists and return the output lines; exit 1 with them if
    a write fails or the target is one only the owner can fix."""
    done, failed = {}, (state.ruleset or {"target": "branch"}).get("target") != "branch"
    for name, present, past in _plan(state, allow_bypass):
        repo, ruleset = f"repos/{state.repo}", state.ruleset
        if name == AUTO_DELETE:
            args = [repo, "-X", "PATCH", "-F", "delete_branch_on_merge=true"]
            body = None
        elif ruleset is None:
            args = [f"{repo}/rulesets", "-X", "POST", "--input", "-"]
            body = json.dumps(wanted_ruleset(allow_bypass))
        else:
            args = [f"{repo}/rulesets/{ruleset.get('id')}", "-X", "PUT", "--input", "-"]
            body = json.dumps(tightened(ruleset, allow_bypass))
        result = gh.run("api", *args, input_text=body)
        failed = failed or result.returncode != 0
        done[name] = (
            past if result.returncode == 0 else f"failed to {present}: {_error(result)}"
        )
    lines = _report(state, done)
    if failed:
        sys.exit("\n".join([*lines, f"nothing else changed; {ADMIN_RUNS}"]))
    return lines


def judged_against(config: Config) -> str:
    branch = config.default_branch
    if config.source == f"origin/{branch}:{config_mod.CONFIG_PATH}":
        return f"judged against the default branch's config ({config.source})"
    return (
        f"judged against the working tree's config ({config.source}), because "
        f"origin/{branch} has no {config_mod.CONFIG_PATH}"
    )


UNRECORDED = (
    "this project hasn't recorded its choice: [branch_protection] admin_bypass is unset "
    "in the default branch's config. To record it, an agent opens a Tier C PR adding "
    "[branch_protection] admin_bypass = true (admins may bypass) or false (nobody may); "
    "once the owner merges it, the owner runs `gc-factory protect`. Nothing changed"
)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="gc-factory protect", description=__doc__)
    parser.add_argument("--dry-run", action="store_true", help="change nothing")
    args = parser.parse_args(argv)
    try:
        config = config_mod.load_for_gate()
    except config_mod.ConfigError as err:
        sys.exit(f"{PROTECTION}: {' '.join(str(err).split())}. Nothing changed")
    for warning in config.warnings:
        print(f"warning: {warning}")
    print(judged_against(config))
    choice = recorded_choice(config)
    if choice is None and not args.dry_run:
        sys.exit(f"{PROTECTION}: {UNRECORDED}")
    if choice is None:
        print("[branch_protection] admin_bypass is unset: judged as no bypass")
    allow = choice is True
    state = read_state(config.repo)
    if state.problem:
        sys.exit(f"{state.problem}: {ADMIN_RUNS}. Nothing changed")
    if args.dry_run:
        done = {name: f"would {present}" for name, present, _ in _plan(state, allow)}
        print("\n".join([*_report(state, done), "(dry run: nothing changed)"]))
        return
    print("\n".join(apply(state, allow)))
