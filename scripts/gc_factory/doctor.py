"""Check that a project's factory setup is complete and current. Used by factory-doctor.

  gc-factory doctor            # one line per check: ok, warn or FAIL; exits 1 on any FAIL
  gc-factory doctor --json
  gc-factory doctor --offline  # skip the checks that call GitHub

It checks:
  * the config is valid, and names the owner;
  * the convention's documents are present, with no placeholders left unfilled;
  * the documents the convention gained since the project was set up are present (missing
    ones warn, and `gc-factory upgrade` adds them);
  * the method's version in docs/AUTOMATION.md matches the plugin's (an upgrade is offered
    with `gc-factory upgrade` if it is behind);
  * the four issue forms are installed and have no unfilled placeholder (GitHub rejects such a form);
  * CLAUDE.md has the factory's sections, a filled-in cost of failure, and a whole-file size within 1.5 times the template's;
  * the settings snippet is applied: .claude/settings.json allows gc-factory and denies what
    agents must never do;
  * allow rules beyond the snippet in .claude/settings.json or .claude/settings.local.json
    warn, naming the file, unless [permissions] confirmed_allow lists them;
  * with [release] at_milestone on, the release permissions are in the settings files
    (missing ones warn);
  * a settings file that can't be read as settings warns;
  * the autonomy settings that are on are named;
  * the owner's ~/.claude/settings.json has the auto-mode exception for task-branch pushes
    (read only; it never fails a project, and only the owner changes that file);
  * the owner's own terminal can run `gc-factory` (it never fails a project);
  * the labels the factory uses exist on GitHub, the task labels too;
  * the settings `gc-factory protect` applies, against the default branch's config;
  * the merge check: in local mode, that [checks] lint and test are set;
  * for a private repository in Actions mode, an estimate of the billed Actions minutes.
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from . import automode, gh, launcher, protect, setup
from . import config as config_mod
from .config import Config

OK, WARN, FAIL = "ok", "warn", "FAIL"
PROTECTION, AUTO_DELETE = protect.PROTECTION, protect.AUTO_DELETE
REQUIRED_ALLOW = ("Bash(gc-factory:*)",)
ISSUE_FORMS = ("agent-task.yml", "needs-human.yml", "idea-or-bug.yml", "config.yml")
FACTORY_SECTIONS = ("testing", "workflow", "tracking", "must-not", "decisions")
COST_RE = re.compile(
    r"^## Cost of failure\s*$(.*?)(?=^## |\Z)", re.MULTILINE | re.DOTALL
)
PLACEHOLDER_RE = re.compile(r"\{\{[A-Z0-9_]+\}\}")
VERSION_NUMBER_RE = re.compile(r"[0-9]+(\.[0-9]+)*")


@dataclass
class Check:
    name: str
    status: str
    detail: str = ""


def documents(config: Config) -> list[str]:
    keys = [
        "claude",
        "readme",
        "concept",
        "architecture",
        "plan",
        "automation",
        "review",
        "deferred",
        "narrative",
    ]
    return [config.doc(k) for k in keys]


def check_config(root: Path) -> tuple[Config | None, list[Check]]:
    path = root / config_mod.CONFIG_PATH
    if not path.exists():
        return None, [
            Check(
                "config",
                FAIL,
                f"no {config_mod.CONFIG_PATH}: run /gc-factory:factory-init",
            )
        ]
    try:
        config = config_mod.parse(path.read_text(encoding="utf-8"), str(path))
    except config_mod.ConfigError as err:
        return None, [Check("config", FAIL, str(err))]
    if not config.repo:
        config.data["project"]["repo"] = config_mod.detect_repo(root)
    checks = [Check("config", OK, f"repo {config.repo or '?'}")]
    if not config.owner:
        checks.append(
            Check("owner", FAIL, "[project] owner is empty: agents trust nobody")
        )
    else:
        checks.append(Check("owner", OK, config.owner))
    return config, checks


def check_documents(root: Path, config: Config) -> list[Check]:
    checks = []
    missing = [d for d in documents(config) if not (root / d).exists()]
    checks.append(
        Check("documents", FAIL, "missing: " + ", ".join(missing))
        if missing
        else Check("documents", OK, f"{len(documents(config))} present")
    )
    for folder in ("decisions", "phases", "milestones"):
        if not (root / config.doc(folder)).is_dir():
            checks.append(Check(f"folder {config.doc(folder)}", WARN, "missing"))
    unfilled = []
    for doc in documents(config):
        path = root / doc
        if path.exists() and PLACEHOLDER_RE.search(
            path.read_text(encoding="utf-8", errors="replace")
        ):
            unfilled.append(doc)
    if unfilled:
        checks.append(
            Check("placeholders", WARN, "still to fill in: " + ", ".join(unfilled))
        )
    return checks


def check_added_documents(root: Path, config: Config) -> list[Check]:
    """Warn, never fail, when a document the convention gained later is missing."""
    paths = setup.added_doc_paths(config)
    missing = [p for p in paths if not (root / p).exists()]
    if missing:
        detail = f"missing: {', '.join(missing)}; run `gc-factory upgrade` to add it"
        return [Check("new documents", WARN, detail)]
    return [Check("new documents", OK, f"{len(paths)} present")]


def method_versions(root: Path, config: Config) -> tuple[str | None, str | None] | None:
    """The method versions of the project and the plugin; None with no method document."""
    from . import setup

    path = root / config.doc("automation")
    if not path.exists():
        return None
    project = setup.method_version(path.read_text(encoding="utf-8"))
    return project, setup.plugin_method_version()


def method_behind(root: Path, config: Config) -> tuple[str, str] | None:
    """The two versions when the project's method is older than the plugin's, else None.

    Versions compare by number (0.9.0 is older than 0.10.0). A version that isn't dotted
    numbers can't be ordered, so it is never called older; doctor still warns about it.
    """
    project, plugin = method_versions(root, config) or (None, None)
    if not project or not plugin:
        return None
    if not all(VERSION_NUMBER_RE.fullmatch(v) for v in (project, plugin)):
        return None
    older = [int(n) for n in project.split(".")] < [int(n) for n in plugin.split(".")]
    return (project, plugin) if older else None


def check_method_version(root: Path, config: Config) -> list[Check]:
    versions = method_versions(root, config)
    if versions is None:
        return []
    project, plugin = versions
    if project is None:
        return [
            Check(
                "method version",
                WARN,
                f"no 'Method version:' line in {config.doc('automation')}",
            )
        ]
    if project != plugin:
        return [
            Check(
                "method version",
                WARN,
                f"project {project}, plugin {plugin}: run `gc-factory upgrade`",
            )
        ]
    return [Check("method version", OK, project)]


CLAUDE_SIZE_WARN_FACTOR = 1.5


def claude_size(text: str, template_words: int, operating_words: int = 0) -> Check:
    """Report how long the project's CLAUDE.md is, with the operating notes it imports,
    which every agent reads on every dispatch."""
    own = len(setup.BLOCK_RE.sub("", text).split())
    total = len(text.split()) + operating_words
    template = f"(the plugin's template: {template_words:,})"
    if operating_words:
        detail = (
            f"{total:,} words in all, {operating_words:,} of them in "
            f"{config_mod.OPERATING_NOTES_PATH} and {own:,} in project sections "
            f"{template}; every agent reads them on every dispatch"
        )
    else:
        detail = (
            f"{total:,} words in all, {own:,} of them in project sections {template}; "
            "every agent reads the whole file on every dispatch"
        )
    limit = template_words * CLAUDE_SIZE_WARN_FACTOR
    return Check("CLAUDE.md size", WARN if total > limit else OK, detail)


def check_claude(root: Path, config: Config) -> list[Check]:
    path = root / config.doc("claude")
    if not path.exists():
        return []
    text = path.read_text(encoding="utf-8")
    missing = [
        s for s in FACTORY_SECTIONS if f"<!-- gc-factory:begin {s} -->" not in text
    ]
    checks = [
        Check(
            "CLAUDE.md sections",
            WARN,
            "missing factory sections: " + ", ".join(missing),
        )
        if missing
        else Check("CLAUDE.md sections", OK, "all factory sections present")
    ]
    cost = COST_RE.search(text)
    if cost is None:
        checks.append(
            Check(
                "cost of failure", FAIL, "CLAUDE.md has no '## Cost of failure' section"
            )
        )
    elif PLACEHOLDER_RE.search(cost.group(1)):
        checks.append(Check("cost of failure", FAIL, "not filled in yet"))
    else:
        checks.append(Check("cost of failure", OK, "stated"))
    template = (setup.TEMPLATES / "CLAUDE.md").read_text(encoding="utf-8")
    try:
        notes = (root / config_mod.OPERATING_NOTES_PATH).read_text(encoding="utf-8")
    except (OSError, ValueError):  # missing: `new documents` reports it
        notes = ""
    checks.append(claude_size(text, len(template.split()), len(notes.split())))
    return checks


SETTINGS_FILES = ("settings.json", "settings.local.json")


def read_settings_file(path: Path) -> dict[str, list[str]]:
    """The allow and deny rules of one settings file; ValueError or TypeError if it is malformed."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except OSError as err:
        raise ValueError(str(err)) from err
    if not isinstance(data, dict):
        raise TypeError("top level is not an object")
    permissions = data.get("permissions", {})
    if not isinstance(permissions, dict):
        raise TypeError("permissions is not an object")
    rules: dict[str, list[str]] = {}
    for key in ("allow", "deny"):
        value = permissions.get(key, [])
        if not isinstance(value, list):
            raise TypeError(f"{key} is not a list")
        rules[key] = [str(r) for r in value]
    return rules


def load_settings_by_file(
    root: Path,
) -> tuple[dict[str, dict[str, list[str]]], list[str]]:
    """The rules of each project settings file that exists and reads, and the names of
    those that exist but can't be read as settings."""
    by_file: dict[str, dict[str, list[str]]] = {}
    unreadable: list[str] = []
    for name in SETTINGS_FILES:
        path = root / ".claude" / name
        try:
            if not path.exists():
                continue
            by_file[name] = read_settings_file(path)
        except (
            OSError,
            ValueError,
            TypeError,
        ):  # includes a failed existence check, a UnicodeDecodeError and invalid JSON
            unreadable.append(name)
    return by_file, unreadable


def load_settings(root: Path) -> dict[str, list[str]]:
    rules: dict[str, list[str]] = {"allow": [], "deny": []}
    for file_rules in load_settings_by_file(root)[0].values():
        for key in rules:
            rules[key] += file_rules[key]
    return rules


# relies on CC-09 (a deny rule matches command text, so each form needs its own rule)
def required_deny(config: Config) -> list[str]:
    """The snippet's deny rules that a project must have, in order. The release rule is
    left to `check_release_rules`, which only warns."""
    deny = json.loads(setup.snippet(config))["permissions"]["deny"]
    return [r for r in deny if r not in setup.RELEASE_DENY]


def check_settings(root: Path, config: Config) -> list[Check]:
    rules = load_settings(root)
    missing_allow = [r for r in REQUIRED_ALLOW if r not in rules["allow"]]
    missing_deny = [r for r in required_deny(config) if r not in rules["deny"]]
    if missing_allow or missing_deny:
        parts = []
        if missing_allow:
            parts.append("allow lacks " + ", ".join(missing_allow))
        if missing_deny:
            shown = ", ".join(missing_deny[:5])
            more = (
                f", and {len(missing_deny) - 5} more" if len(missing_deny) > 5 else ""
            )
            noun = "rule" if len(missing_deny) == 1 else "rules"
            parts.append(f"deny lacks {len(missing_deny)} {noun}: {shown}{more}")
        detail = "; ".join(parts)
        checks = [
            Check(
                "settings snippet",
                FAIL,
                f"{detail}: apply `gc-factory settings` to .claude/settings.json",
            )
        ]
    else:
        checks = [Check("settings snippet", OK, "applied")]
    checks += check_release_rules(root, config)
    return checks + check_extra_allow(root, config)


def check_release_rules(root: Path, config: Config) -> list[Check]:
    """With releases on, warn, never fail, when a release permission is missing: it costs
    one command handed to the owner, and `settings snippet` failing stops the lead."""
    if not config.release_at_milestone:
        return []
    rules = load_settings(root)
    wanted = {"allow": setup.RELEASE_ALLOW, "deny": setup.RELEASE_DENY}
    missing = [
        f"{rule} in {key}"
        for key, release in wanted.items()
        for rule in release
        if rule not in rules[key]
    ]
    if not missing:
        return [Check("release permissions", OK, "applied")]
    detail = (
        f"lacks {', '.join(missing)}: the owner adds each to .claude/settings.json "
        "(`gc-factory settings` prints them)"
    )
    return [Check("release permissions", WARN, detail)]


def check_extra_allow(root: Path, config: Config) -> list[Check]:
    """Warn about allow rules that neither the snippet has nor the owner has confirmed
    in [permissions] confirmed_allow, naming the file that holds each."""
    known = set(json.loads(setup.snippet(config))["permissions"]["allow"])
    known.update(config.confirmed_allow)
    by_file, unreadable = load_settings_by_file(root)
    checks = []
    if unreadable:
        names = ", ".join(f".claude/{n}" for n in unreadable)
        checks.append(
            Check(
                "settings files",
                WARN,
                f"{names} can't be read as settings (unreadable, not JSON, or has "
                "allow or deny of the wrong type): the owner fixes or removes it",
            )
        )
    parts = []
    for name, rules in by_file.items():
        extra = [r for r in dict.fromkeys(rules["allow"]) if r not in known]
        if extra:
            more = f", and {len(extra) - 5} more" if len(extra) > 5 else ""
            parts.append(f".claude/{name}: {', '.join(extra[:5])}{more}")
    if parts:
        checks.append(
            Check(
                "extra allow rules",
                WARN,
                "allow rules beyond the settings snippet in "
                + "; ".join(parts)
                + ": confirm you added them by listing each in [permissions] "
                f"confirmed_allow in {config_mod.CONFIG_PATH}, in a config PR you merge",
            )
        )
    return checks


AUTOMODE_DETAIL = {
    "present": f"{automode.SHOWN_PATH} has it",
    "missing": f"not in {automode.SHOWN_PATH}: run `gc-factory automode` and add its "
    "fragment, or re-run that step of /gc-factory:factory-init; only the owner changes "
    "that file (this reads the user's own settings only, not managed settings)",
    "different": f"{automode.SHOWN_PATH} has a task-branch entry whose wording differs "
    "from the plugin's: compare it with `gc-factory automode`'s (the user's own settings "
    "only, not managed settings)",
    "unreadable": f"{automode.SHOWN_PATH} can't be read or isn't valid JSON: only the "
    "owner changes that file",
}


def check_automode(path: Path | None = None) -> list[Check]:
    """One line on the owner's auto-mode exception. Never a FAIL: it only saves the owner
    pushing task branches by hand. Prints nothing from the file beyond its status."""
    # relies on CC-05 (auto mode reads autoMode.allow from the user's settings.json)
    found = automode.status(path)
    return [
        Check(
            "auto mode exception",
            OK if found == "present" else WARN,
            AUTOMODE_DETAIL[found],
        )
    ]


def check_launcher(
    path: str | None = None,
    plugin_bin: Path | None = None,
    folder: Path | None = None,
) -> list[Check]:
    """One line on whether the owner's own terminal can run `gc-factory`. Never a FAIL."""
    # relies on CC-15 (Claude Code adds a plugin's bin/ to PATH only in its own shell)
    folder = folder or launcher.default_folder()
    found = launcher.status(folder, path, plugin_bin)
    name = "owner's terminal"
    if found == "found":
        where = launcher.owner_command(path, plugin_bin)
        return [Check(name, OK, f"gc-factory found at {where}")]
    if found == "not-on-path":
        return [
            Check(
                name,
                WARN,
                f"{folder} holds the launcher but isn't on PATH: add it in your shell's "
                "startup file",
            )
        ]
    return [
        Check(
            name,
            WARN,
            "your own terminal can't run gc-factory (Claude Code adds it to PATH only in "
            "its own shell): run `gc-factory launcher --install`, or re-run that step of "
            "/gc-factory:factory-init",
        )
    ]


def check_github(config: Config) -> list[Check]:
    from .bootstrap import labels_for

    checks = []
    if not config.repo:
        return [Check("github", FAIL, "no repository")]
    result = gh.run(
        "api", "--paginate", "--slurp", f"repos/{config.repo}/labels?per_page=100"
    )
    if result.returncode != 0:
        checks.append(
            Check("labels", FAIL, f"can't read labels: {result.stderr.strip()[:120]}")
        )
    else:
        pages = json.loads(result.stdout or "[]")
        have = {label["name"] for page in pages for label in page}
        missing = [name for name, _, _ in labels_for(config) if name not in have]
        checks.append(
            Check(
                "labels",
                FAIL,
                "missing: " + ", ".join(missing) + ": run `gc-factory bootstrap`",
            )
            if missing
            else Check("labels", OK, f"{len(labels_for(config))} present")
        )
    return checks + check_protection(config) + check_actions_minutes(config)


ROUGH_MINUTES_PER_PR = "about 5 to 10 billed minutes per merged PR"
ALLOWANCE = (
    "GitHub Free includes 2,000 minutes a month for private repositories; "
    "your own allowance is at https://github.com/settings/billing"
)
ROUGH_BASIS = (
    "with the one-job template and a test suite of a minute or two, counting the runs "
    "rebases and rework cause and about 30 nightly runs a month"
)
MERGE_CHECK, ACTIONS_MINUTES = "merge check", "actions minutes"


def check_merge_check(config: Config) -> list[Check]:
    """`merge check`: where it runs, and in local mode that it has commands to run."""
    where = config.data["checks"].get("where", "actions")
    if where != "local":
        return [Check(MERGE_CHECK, OK, "actions: GitHub runs the merge check")]
    missing = [
        k
        for k in ("lint", "test")
        if not str(config.data["checks"].get(k) or "").strip()
        or PLACEHOLDER_RE.search(str(config.data["checks"].get(k)))
    ]
    if missing:
        names = " and ".join(f"[checks] {k}" for k in missing)
        return [
            Check(
                MERGE_CHECK,
                FAIL,
                f"local mode has no command in {names}: an agent opens a Tier C "
                "config PR that fills it in",
            )
        ]
    return [Check(MERGE_CHECK, OK, "local: gc-factory checks runs the merge check")]


def _job_minutes(job: dict[str, Any]) -> int:
    from datetime import datetime

    try:
        start = datetime.fromisoformat(str(job["started_at"]))
        end = datetime.fromisoformat(str(job["completed_at"]))
    except (KeyError, ValueError):
        return 0
    return max(0, math.ceil((end - start).total_seconds() / 60))


# relies on GH-03 (each job billed rounded up to the minute) and GH-16 (a run's head_branch)
def estimate_minutes(runs: list[dict[str, Any]]) -> tuple[float, float]:
    """(billed minutes per merged PR, billed minutes a month for the nightly run).

    Each job bills its duration rounded up to a whole minute; a job with no start or end
    time bills nothing. Minutes per PR are the mean minutes per run times the mean runs
    per PR. Runs per PR are the mean number of runs per distinct `head_branch`; a run with no
    branch still counts towards the minutes per run, and with no branch at all the figure is
    1.0. A run's `pull_requests` lists open PRs only, so it is not read."""
    if not runs:
        return 0.0, 0.0
    per_run = sum(sum(_job_minutes(j) for j in r.get("jobs", [])) for r in runs) / len(
        runs
    )
    branches: dict[str, int] = {}
    for run in runs:
        if branch := run.get("head_branch"):
            branches[branch] = branches.get(branch, 0) + 1
    runs_per_pr = sum(branches.values()) / len(branches) if branches else 1.0
    return per_run * runs_per_pr, per_run * 30


def _fmt(value: float) -> str:
    return str(round(value))


def check_actions_minutes(config: Config) -> list[Check]:
    """`actions minutes`, for a private repository in Actions mode; otherwise no line."""
    if config.data["checks"].get("where", "actions") != "actions" or not config.repo:
        return []

    def read(path: str) -> tuple[Any, str]:
        url = f"repos/{config.repo}/{path}" if path else f"repos/{config.repo}"
        try:
            result = gh.run("api", url)
        except SystemExit as err:  # gh missing or timed out: this line only warns
            return None, str(err.code)[:120]
        if result.returncode != 0:
            return None, result.stderr.strip()[:120] or "gh failed"
        try:
            return json.loads(result.stdout or "{}"), ""
        except ValueError:
            return None, "unreadable reply"

    def unreadable(why: str) -> list[Check]:
        return [Check(ACTIONS_MINUTES, WARN, f"can't estimate: {why}")]

    repo, why = read("")  # no trailing slash: GitHub answers 404 to `repos/<repo>/`
    if not isinstance(repo, dict):
        return unreadable(why or "unexpected reply")
    if repo.get("private") is not True:
        return []
    listed, why = read("actions/runs?event=pull_request&status=completed&per_page=30")
    if not isinstance(listed, dict):
        return unreadable(why or "unexpected reply")
    runs = []
    for run in (listed.get("workflow_runs") or [])[:30]:
        jobs, why = read(f"actions/runs/{run['id']}/jobs?per_page=100")
        if not isinstance(jobs, dict):
            return unreadable(why or "unexpected reply")
        runs.append({**run, "jobs": jobs.get("jobs", [])})
    hint = (
        f'{ALLOWANCE}; [checks] where = "local" avoids most of it '
        "(agents open two Tier C PRs, which the owner merges in order: one sets it and "
        "required = [], the next swaps the workflow's triggers for ci-local.yml's)"
    )
    if not runs:
        detail = (
            f"no completed PR runs to measure; the rule of thumb is "
            f"{ROUGH_MINUTES_PER_PR}, {ROUGH_BASIS}; {hint}"
        )
    else:
        per_pr, nightly = estimate_minutes(runs)
        detail = (
            f"about {_fmt(per_pr)} billed minutes per merged PR, from the last "
            f"{len(runs)} runs; about {_fmt(nightly)} a month for the nightly run; {hint}"
        )
    return [Check(ACTIONS_MINUTES, WARN, detail)]


OWNER_RUNS = "the owner runs `gc-factory protect`"
RECORD_CHOICE = (
    "the owner chooses; an agent opens a Tier C PR adding [branch_protection] "
    "admin_bypass = true (admins may bypass) or false (nobody may), with the choice under "
    f'"Decisions you approve by merging"; once the owner merges it, {OWNER_RUNS}'
)


def _protection_line(gate: Config, state: protect.State) -> Check:
    """The `branch protection` line, judged against the default branch's choice."""
    if state.problem or not state.available:
        why = state.problem and f"can't read GitHub: {state.problem}"
        return Check(PROTECTION, WARN, why or protect.not_available(state))
    choice, ruleset = protect.recorded_choice(gate), state.ruleset
    gaps = "; ".join(protect.shortfalls(ruleset, choice is True))
    status, fix = FAIL, RECORD_CHOICE if choice is None else OWNER_RUNS
    if choice is None and ruleset is None:
        status, detail = WARN, "not chosen yet"
    elif choice is None and gaps:
        detail = f"falls short of no bypass, as admin_bypass is unset: {gaps}; fix"
    elif ruleset is None:
        detail = "no ruleset gc-factory, though the config records protection"
    elif gaps:
        detail = f"ruleset gc-factory falls short: {gaps}"
    else:
        bypass = "with" if ruleset.get("bypass_actors") else "without"
        status, detail, fix = OK, f"in place, {bypass} the admin bypass", ""
    fix = f": {fix}" if fix else ""
    return Check(PROTECTION, status, f"{detail}{fix}; {protect.judged_against(gate)}")


def check_protection(config: Config) -> list[Check]:
    """`branch protection` and `delete head branches`, judged against the config on the
    default branch (`config.load_for_gate`, as `gc-factory protect` reads it)."""
    gate: Config | None = None
    unread: Check | None = None
    try:
        gate = config_mod.load_for_gate()
    except config_mod.ConfigError as err:  # no fallback to the working tree
        unread = Check(PROTECTION, FAIL, " ".join(str(err).split()))
    except SystemExit as err:  # gh missing or timed out
        unread = Check(PROTECTION, WARN, f"can't read GitHub: {err.code}")
    repo = gate.repo if gate is not None else config.repo
    try:
        state = protect.read_state(repo)
    except SystemExit as err:
        state = protect.State(repo, "", False, False, True, None, False, str(err.code))
    checks = [unread or _protection_line(gate or config, state)]
    if not state.default_branch:
        checks.append(Check(AUTO_DELETE, WARN, f"can't read GitHub: {state.problem}"))
    elif state.delete_branch_on_merge:
        checks.append(Check(AUTO_DELETE, OK, "on"))
    else:
        checks.append(Check(AUTO_DELETE, WARN, f"off: {OWNER_RUNS}"))
    return checks


def check_issue_forms(root: Path) -> list[Check]:
    """One line per issue form: missing warns, an unfilled placeholder fails."""
    checks = []
    for name in ISSUE_FORMS:
        path = root / ".github/ISSUE_TEMPLATE" / name
        label = f"issue form {name}"
        if not path.exists():
            checks.append(
                Check(
                    label,
                    WARN,
                    f"missing: .github/ISSUE_TEMPLATE/{name} (gc-factory init installs it)",
                )
            )
            continue
        left = sorted(
            set(
                PLACEHOLDER_RE.findall(
                    path.read_text(encoding="utf-8", errors="replace")
                )
            )
        )
        if left:
            checks.append(
                Check(
                    label,
                    FAIL,
                    f"{name} still holds {', '.join(left)}: GitHub rejects the form",
                )
            )
        else:
            checks.append(Check(label, OK, "filled in"))
    return checks


def check_autonomy(config: Config) -> list[Check]:
    """One line for each autonomy setting that is on; nothing for one at its default."""
    checks: list[Check] = []
    if config.data["limits"]["weekly_resume"] is True:
        checks.append(
            Check(
                "weekly resume",
                OK,
                "on: after a weekly pause the lead resumes at the reset "
                "without waiting for you",
            )
        )
    if config.sign_off == "none":
        checks.append(
            Check(
                "milestone sign-off",
                WARN,
                "none: agents merge milestone reports and start the next phase "
                "without you",
            )
        )
    if config.early_project:
        checks.append(
            Check(
                "early project",
                WARN,
                "on: agents merge test and build settings ([tiers] early_project): "
                "check configuration, .gitignore and Dockerfile are Tier B; "
                "turn it off as the project matures",
            )
        )
    return checks


def run_checks(root: Path, offline: bool) -> list[Check]:
    config, checks = check_config(root)
    if config is None:
        return checks
    checks += check_documents(root, config)
    checks += check_added_documents(root, config)
    checks += check_method_version(root, config)
    checks += check_issue_forms(root)
    checks += check_claude(root, config)
    checks += check_settings(root, config)
    checks += check_autonomy(config)
    checks += check_merge_check(config)
    checks += check_automode()
    checks += check_launcher()
    if not offline:
        checks += check_github(config)
    return checks


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        prog="gc-factory doctor",
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--json", action="store_true")
    parser.add_argument(
        "--offline", action="store_true", help="skip the checks that call GitHub"
    )
    args = parser.parse_args(argv)
    root = config_mod.repo_root()
    if root is None:
        sys.exit("not in a git repository")
    checks = run_checks(root, args.offline)
    failed = any(c.status == FAIL for c in checks)
    if args.json:
        payload: dict[str, Any] = {
            "healthy": not failed,
            "checks": [asdict(c) for c in checks],
        }
        print(json.dumps(payload, indent=2))
    else:
        width = max(len(c.name) for c in checks)
        for c in checks:
            print(f"{c.status:4}  {c.name:<{width}}  {c.detail}")
        print("\nhealthy" if not failed else "\nnot healthy: fix the FAIL lines above")
    sys.exit(1 if failed else 0)
