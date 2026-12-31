"""Install, upgrade and print the factory's project files. Used by the factory-init skill.

  gc-factory init --owner LOGIN [--name NAME]
                  [--source src/*] [--setup-command CMD] [--with-action] [--with-ci] [--checks local|actions]
                  [--scheduled-run daily|weekly|none] [--dry-run] [--admin-bypass | --no-admin-bypass]
  gc-factory settings                 # the settings snippet, filled in, for the owner to approve
  gc-factory upgrade [--dry-run]      # replace the method and CLAUDE.md's factory sections,
                                      # and add documents the convention gained

`init` copies the plugin's templates into the repository: `.factory/config.toml`,
`CLAUDE.md`, the `docs/` convention (at the `[docs]` paths) and the GitHub templates. It
fills in what it can know (the repo, owner, branch, today's date) and leaves
the prose placeholders, such as `{{PURPOSE}}`, for the skill to fill from the owner's
answers. It never overwrites a file: one that exists is kept and listed, so the skill can
map it onto the convention or merge the factory's sections into it.

`upgrade` replaces everything above "## Project-specific" in `docs/AUTOMATION.md`, and each
`gc-factory:begin` ... `gc-factory:end` section of `CLAUDE.md`, with the plugin's current
versions. Project sections are kept. It also adds each document the convention gained since
the project was set up (`added_doc_paths`: `docs/RISKS.md` and the operating notes,
`docs/OPERATING.md`) that is missing, and never changes one that exists. When `CLAUDE.md`
starts importing operating notes the project already had, it names them for the owner to read.

The files these commands write are Tier C: the skill commits them to a branch and opens a
PR for the human to merge. `settings` prints the permission snippet. When the project has no
`.claude/settings.json`, factory-init writes it, on the owner's yes, with
`gc-factory settings > .claude/settings.json` into that PR (decision record 0071); otherwise
the owner applies it. Agents never edit the file after setup.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import sys
from dataclasses import dataclass
from pathlib import Path

from . import config as config_mod
from .config import Config

TEMPLATES = Path(__file__).resolve().parent.parent.parent / "templates"
# The rules the snippet adds when `[release] at_milestone` is on, so the lead can publish.
RELEASE_ALLOW = ("Bash(gh release create:*)",)
RELEASE_DENY = ("Bash(gh release delete:*)",)
# What `upgrade` prints after it adds the operating notes, so the project's lead learns to
# propose the move from the command that applies it (CLAUDE.md rule 4).
PROPOSE_MOVE = (
    "  then propose moving operating know-how out of CLAUDE.md's project sections into it, "
    'in a Tier C PR of its own (the test is in CLAUDE.md, "Operating notes")'
)
# What `upgrade` prints when CLAUDE.md starts importing notes the project already had, which
# the upgrade PR's diff doesn't show.
KEPT_NOTES = (
    f"the existing {config_mod.OPERATING_NOTES_PATH}, which CLAUDE.md now imports into every "
    "agent's context: ask the owner in the upgrade PR to read it (operating notes only, no "
    "@ imports)"
)
PLACEHOLDER_RE = re.compile(r"\{\{[A-Z0-9_]+\}\}")
BLOCK_RE = re.compile(
    r"<!-- gc-factory:begin (?P<name>[\w-]+) -->\n.*?<!-- gc-factory:end (?P=name) -->",
    re.DOTALL,
)
VERSION_RE = re.compile(r"^Method version: (\S+)", re.MULTILINE)
PROJECT_SPECIFIC = "\n## Project-specific"
PYTHON_MARKERS = ("pyproject.toml", "requirements.txt", "setup.py")
OTHER_MARKERS = (
    "package.json",
    "Cargo.toml",
    "go.mod",
    "Gemfile",
    "pom.xml",
    "build.gradle",
    "build.gradle.kts",
    "composer.json",
    "mix.exs",
    "CMakeLists.txt",
)
# The uv defaults: the main checkout's setup command in CLAUDE.md, and the [checks] setup,
# lint and test commands in the config, which `gc-factory checks` runs.
UV_COMMANDS = {
    "{{COMMAND_SETUP}}": "uv sync",
    "{{COMMAND_WORKTREE_SETUP}}": "uv sync",
    "{{COMMAND_LINT}}": "uv run ruff check . && uv run ruff format --check .",
    "{{COMMAND_TEST}}": "uv run pytest -q --timeout=300",
}
UV_CHECKS = ["checks"]
CHECKS_NOTE = {
    "local": "local (gc-factory checks runs the merge check; GitHub runs {run})",
    "actions": "actions (GitHub Actions runs the merge check on each PR)",
}
# For each --scheduled-run: the words in the checks: line, and the workflow's cron line.
SCHEDULES = {
    "daily": ("nightly", "17 3 * * *"),
    "weekly": ("weekly", "17 3 * * 1"),
    "none": ("not at all", None),
}
# A repository holding only these counts as empty, a kept factory config included; anything else
# without a Python marker is not Python.
EMPTY_REPO_NAMES = {".git", ".gitignore", ".gitattributes", ".claude", ".factory"}
EMPTY_REPO_PREFIXES = ("README", "LICENSE", "LICENCE", "COPYING")
CI_TARGET = ".github/workflows/ci.yml"
GITIGNORE_LINES = (".claude/worktrees/", ".claude/settings.local.json", ".env")
# The config template's commented [branch_protection] section, which init can turn on.
PROTECTION_HEADER = "# [branch_protection]\n"
PROTECTION_KEY = "# admin_bypass = true\n"


@dataclass
class Planned:
    source: Path
    target: str  # relative to the repo root
    action: str = "write"  # write, keep


def method_version(text: str) -> str | None:
    found = VERSION_RE.search(text)
    return found.group(1).rstrip(".") if found else None


def plugin_method_version() -> str | None:
    return method_version(
        (TEMPLATES / "docs" / "AUTOMATION.md").read_text(encoding="utf-8")
    )


def is_python_default(root: Path) -> bool:
    """Whether init proposes uv, Ruff and pytest: a Python project, or an empty repository."""
    if any((root / name).exists() for name in PYTHON_MARKERS):
        return True
    if any((root / name).exists() for name in OTHER_MARKERS):
        return False
    return all(
        entry.name in EMPTY_REPO_NAMES
        or entry.name.upper().startswith(EMPTY_REPO_PREFIXES)
        for entry in root.iterdir()
    )


def added_doc_paths(config: Config) -> tuple[str, ...]:
    """The documents the convention gained after projects were set up: `upgrade` writes each
    one that is missing, from its template, and never touches one that exists."""
    return (config.doc("risks"), config_mod.OPERATING_NOTES_PATH)


TOOLING_FOLDERS = {".git", ".venv", ".claude"}


def has_tests(root: Path) -> bool:
    """Whether the repository has a tests folder or a test file, outside tooling folders."""
    if (root / "tests").is_dir() or (root / "test").is_dir():
        return True
    for _, folders, names in os.walk(root):
        folders[:] = [f for f in folders if f not in TOOLING_FOLDERS]
        if any(re.fullmatch(r"test_.*\.py|.*_test\.py", n) for n in names):
            return True
    return False


def file_map(
    config: Config,
    with_action: bool,
    python: bool = False,
    checks_where: str = "actions",
    first_test: bool = False,
) -> list[tuple[Path, str]]:
    """(template, target path) for every file init installs."""
    docs = TEMPLATES / "docs"
    pairs = [
        (TEMPLATES / "factory" / "config.toml", config_mod.CONFIG_PATH),
        (TEMPLATES / "CLAUDE.md", config.doc("claude")),
        (TEMPLATES / "README.md", config.doc("readme")),
        (docs / "PROJECT_CONCEPT.md", config.doc("concept")),
        (docs / "ARCHITECTURE.md", config.doc("architecture")),
        (docs / "PROJECT_PLAN.md", config.doc("plan")),
        (docs / "AUTOMATION.md", config.doc("automation")),
        (docs / "REVIEW.md", config.doc("review")),
        (docs / "DEFERRED_WORK.md", config.doc("deferred")),
        (docs / "RISKS.md", config.doc("risks")),
        (docs / "OPERATING.md", config_mod.OPERATING_NOTES_PATH),
        (docs / "PROJECT_NARRATIVE.md", config.doc("narrative")),
        (
            docs / "decisions" / "0000-template.md",
            f"{config.doc('decisions')}/0000-template.md",
        ),
        (docs / "phases" / "phase-N.md", f"{config.doc('phases')}/phase-N.md"),
        (docs / "milestones" / "phase-N.md", f"{config.doc('milestones')}/phase-N.md"),
        (
            TEMPLATES / "github" / "pull_request_template.md",
            ".github/pull_request_template.md",
        ),
    ]
    for name in ("agent-task.yml", "needs-human.yml", "idea-or-bug.yml", "config.yml"):
        pairs.append(
            (
                TEMPLATES / "github" / "ISSUE_TEMPLATE" / name,
                f".github/ISSUE_TEMPLATE/{name}",
            )
        )
    if with_action:
        pairs.append(
            (
                TEMPLATES / "github" / "workflows" / "claude.yml",
                ".github/workflows/claude.yml",
            )
        )
    if python:
        template = "ci-local.yml" if checks_where == "local" else "ci.yml"
        pairs.append((TEMPLATES / "github" / "workflows" / template, CI_TARGET))
    if first_test:
        pairs.append((TEMPLATES / "tests" / "test_project.py", "tests/test_project.py"))
    return pairs


def toml_escape(text: str) -> str:
    """The text as the content of a TOML basic string, without the quotes."""
    return text.replace("\\", "\\\\").replace('"', '\\"')


def values(config: Config, name: str, source: list[str], setup: str) -> dict[str, str]:
    project = config.data["project"]
    return {
        "{{REPO}}": project["repo"],
        "{{OWNER}}": project["owner"],
        "{{DEFAULT_BRANCH}}": project["default_branch"],
        "{{SOURCE_PATHS}}": "[" + ", ".join(f'"{s}"' for s in source) + "]",
        "{{SETUP_COMMAND}}": toml_escape(setup),
        "{{PROJECT_NAME}}": name,
        "{{TODAY}}": dt.date.today().isoformat(),
    }


def render(text: str, filled: dict[str, str]) -> str:
    """Fill the known placeholders."""
    out = text
    for key, value in filled.items():
        out = out.replace(key, value)
    return out


def remaining(text: str) -> list[str]:
    return sorted(set(PLACEHOLDER_RE.findall(text)))


def build_config(args: argparse.Namespace, root: Path) -> Config:
    """The config init will write, from its arguments and what the repo shows."""
    repo = args.repo or config_mod.detect_repo(root)
    if not repo:
        sys.exit(
            "no GitHub repository: add an origin remote first, or pass --repo owner/name"
        )
    branch = args.default_branch or default_branch(root)
    text = "\n".join(
        [
            "[project]",
            f'repo = "{repo}"',
            f'owner = "{args.owner}"',
            f'default_branch = "{branch}"',
        ]
    )
    return config_mod.parse(text, "init arguments")


def default_branch(root: Path) -> str:
    head = config_mod.git(
        "symbolic-ref", "--quiet", "--short", "refs/remotes/origin/HEAD", cwd=root
    )
    if head.returncode == 0 and "/" in head.stdout:
        return head.stdout.strip().split("/", 1)[1]
    current = config_mod.git("branch", "--show-current", cwd=root)
    return current.stdout.strip() or "main"


ON_KEY_RE = re.compile(r"""^(?:on|"on"|'on')\s*:(.*)$""")
TRIGGER_SPLIT_RE = re.compile(r"[\s\[\]{},:]+")


def yaml_lines(text: str) -> list[str]:
    """The text's lines without comments or blank lines, indentation kept."""
    lines = []
    for line in text.splitlines():
        if line.lstrip().startswith("#"):
            continue
        line = re.sub(r"\s+#.*$", "", line).rstrip()
        if line.strip():
            lines.append(line)
    return lines


def runs_on_pull_requests(text: str) -> bool:
    """Whether the workflow's top-level `on:` triggers include pull_request.

    Reads the three forms GitHub accepts (a single event, a list, a mapping) without a
    YAML parser. A mention elsewhere, such as `github.event.pull_request` in a step,
    doesn't count, and nor does pull_request_target.
    """
    lines = yaml_lines(text)
    for index, line in enumerate(lines):
        found = ON_KEY_RE.match(line)
        if not found:
            continue
        inline = found.group(1).strip()
        if inline:
            events = TRIGGER_SPLIT_RE.split(inline)
        else:
            events = []
            block = lines[index + 1 :]
            # A block list may sit at the key's own indent; anything else must be deeper.
            child = None
            for item in block:
                indent = len(item) - len(item.lstrip())
                if indent == 0 and not item.startswith("-"):
                    break
                child = indent if child is None else child
                if indent != child:
                    continue
                entry = item.strip()
                entry = entry[1:].strip() if entry.startswith("-") else entry
                events.append(entry.split(":", 1)[0].strip())
        return "pull_request" in (e.strip("\"'") for e in events)
    return False


def own_workflows(root: Path) -> list[str]:
    """The project's own workflows: workflow files other than the plugin's claude.yml."""
    folder = root / ".github" / "workflows"
    if not folder.is_dir():
        return []
    return sorted(
        f.name
        for f in folder.iterdir()
        if f.suffix in (".yml", ".yaml") and f.name != "claude.yml"
    )


def cmd_init(args: argparse.Namespace) -> None:
    root = config_mod.repo_root()
    if root is None:
        sys.exit(
            "not in a git repository: run `git init` and add a GitHub remote first"
        )
    if not args.owner:
        sys.exit(
            "--owner is required: the GitHub login whose issues and comments agents trust"
        )
    config = build_config(args, root)
    kept_config = (root / config_mod.CONFIG_PATH).exists()
    if kept_config:
        mode = config_mod.load(root).data["checks"].get("where", "actions")
        if args.checks and args.checks != mode:
            sys.exit(
                f'--checks {args.checks}: the kept .factory/config.toml has [checks] where = "{mode}"; '
                "leave out --checks, or change where in that file"
            )
    else:
        mode = args.checks or "local"
    schedule = args.scheduled_run or "daily"
    if kept_config:
        schedule = config_mod.load(root).data["checks"].get("scheduled_run", "daily")
        if args.scheduled_run and args.scheduled_run != schedule:
            sys.exit(
                f"--scheduled-run {args.scheduled_run}: the kept .factory/config.toml has "
                f'[checks] scheduled_run = "{schedule}"; leave out --scheduled-run, or '
                "change scheduled_run in that file"
            )
    if mode == "actions" and schedule != "daily":
        sys.exit(
            f'scheduled run "{schedule}" needs the local merge check: on GitHub Actions '
            "the workflow keeps its daily run"
        )
    if args.with_ci and schedule == "none":
        sys.exit(
            '--with-ci: with scheduled run "none" no workflow is installed; leave out '
            "--with-ci"
        )
    name = args.name or root.name
    source = [s.strip() for s in args.source.split(",") if s.strip()] or ["*"]
    python = is_python_default(root)
    setup = args.setup_command or ("uv sync" if python else "")
    filled = values(config, name, source, setup)
    if python:
        filled.update(UV_COMMANDS)
        # the owner's own setup command replaces uv sync in CLAUDE.md and the config
        if args.setup_command:
            filled["{{COMMAND_SETUP}}"] = setup
            filled["{{COMMAND_WORKTREE_SETUP}}"] = toml_escape(setup)  # in the config

    if args.with_ci and not python:
        sys.exit(
            "--with-ci needs the uv defaults: a Python project or an empty repository"
        )
    if args.with_ci and (root / CI_TARGET).exists():
        sys.exit(
            f"--with-ci: {CI_TARGET} already exists; rename the project's workflow"
            " or name its jobs in [checks] required"
        )
    # Only a workflow that runs on pull requests reports checks the gate can require.
    own = own_workflows(root)
    folder = root / ".github" / "workflows"
    pr_workflows = [
        n
        for n in own
        if runs_on_pull_requests(
            (folder / n).read_text(encoding="utf-8", errors="replace")
        )
    ]
    # Name the required checks only when init installs the workflow that reports them.
    writes_ci = (
        python
        and schedule != "none"
        and not (root / CI_TARGET).exists()
        and (args.with_ci or not pr_workflows)
    )
    written, kept, todo = [], [], {}
    for template, target in file_map(
        config, args.with_action, writes_ci, mode, python and not has_tests(root)
    ):
        path = root / target
        if path.exists():
            kept.append(target)
            continue
        text = render(template.read_text(encoding="utf-8"), filled)
        if target == config_mod.CONFIG_PATH:
            text = text.replace('# where = "local"', f'where = "{mode}"', 1)
            if schedule != "daily":
                text = text.replace(
                    '# scheduled_run = "daily"', f'scheduled_run = "{schedule}"', 1
                )
        if writes_ci and mode == "local" and target == CI_TARGET:
            cron = SCHEDULES[schedule][1]
            text = text.replace(f'"{SCHEDULES["daily"][1]}"', f'"{cron}"', 1)
        if writes_ci and mode == "actions" and target == config_mod.CONFIG_PATH:
            names = ", ".join(f'"{n}"' for n in UV_CHECKS)
            text = text.replace("required = []", f"required = [{names}]", 1)
        if args.admin_bypass is not None and target == config_mod.CONFIG_PATH:
            text = record_protection(text, args.admin_bypass)
        left = remaining(text)
        if left:
            todo[target] = left
        if not args.dry_run:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
        written.append(target)
    ignore_added = ensure_gitignore(root, args.dry_run)
    if python:
        kept += [
            f"existing CI: {n}"
            if n in pr_workflows
            else f"existing workflow, not run on pull requests: {n}"
            for n in own
        ]

    verb = "would write" if args.dry_run else "wrote"
    print(f"{verb} (owner {config.owner}, repo {config.repo}):")
    print("\n".join(f"  {t}" for t in written) or "  nothing")
    if ignore_added:
        print(f"  .gitignore: {verb.split()[-1]} {', '.join(ignore_added)}")
    origin = " (from the kept .factory/config.toml)" if kept_config else ""
    note = CHECKS_NOTE[mode].format(run=SCHEDULES[schedule][0])
    print(f"checks: {note}{origin}")
    if kept:
        print("kept (already there; map or merge them by hand):")
        print("\n".join(f"  {t}" for t in kept))
    if todo:
        print("placeholders left for the skill to fill:")
        for target, left in todo.items():
            print(f"  {target}: {' '.join(left)}")
    print(
        "next: fill the placeholders, commit to a branch, open a PR (with `.claude/settings.json` on the owner's yes)"
    )


def record_protection(text: str, admin_bypass: bool) -> str:
    """The config template with [branch_protection] admin_bypass set."""
    if PROTECTION_HEADER not in text or PROTECTION_KEY not in text:
        sys.exit("the config template has no [branch_protection] section to fill in")
    value = "true" if admin_bypass else "false"
    text = text.replace(PROTECTION_HEADER, PROTECTION_HEADER[2:], 1)
    return text.replace(PROTECTION_KEY, f"admin_bypass = {value}\n", 1)


def ensure_gitignore(root: Path, dry_run: bool) -> list[str]:
    path = root / ".gitignore"
    existing = path.read_text(encoding="utf-8").splitlines() if path.exists() else []
    missing = [line for line in GITIGNORE_LINES if line not in existing]
    if missing and not dry_run:
        text = path.read_text(encoding="utf-8") if path.exists() else ""
        if text and not text.endswith("\n"):
            text += "\n"
        path.write_text(text + "\n".join(missing) + "\n", encoding="utf-8")
    return missing


def snippet(config: Config) -> str:
    text = (TEMPLATES / "settings" / "settings.json").read_text(encoding="utf-8")
    text = text.replace("{{REPO}}", config.repo).replace(
        "{{DEFAULT_BRANCH}}", config.default_branch
    )
    if not config.release_at_milestone:
        return text
    data = json.loads(text)
    data["permissions"]["allow"] += RELEASE_ALLOW
    data["permissions"]["deny"] += RELEASE_DENY
    return json.dumps(data, indent=2) + "\n"


def cmd_settings(args: argparse.Namespace) -> None:
    config = config_mod.load()
    print(snippet(config))


def upgrade_automation(current: str, template: str) -> str:
    """The template's method, with the project's own "Project-specific" section kept."""
    t_index = template.find(PROJECT_SPECIFIC)
    method = template[:t_index] if t_index >= 0 else template
    c_index = current.find(PROJECT_SPECIFIC)
    kept = (
        current[c_index:]
        if c_index >= 0
        else (template[t_index:] if t_index >= 0 else "")
    )
    return method.rstrip("\n") + "\n" + kept


def upgrade_claude(
    current: str, template: str, filled: dict[str, str]
) -> tuple[str, list[str]]:
    """Each factory section replaced by the template's; returns the text and the sections changed."""
    fresh = {
        m.group("name"): render(m.group(0), filled) for m in BLOCK_RE.finditer(template)
    }
    changed: list[str] = []

    def swap(match: re.Match[str]) -> str:
        name = match.group("name")
        new = fresh.get(name, match.group(0))
        if new != match.group(0):
            changed.append(name)
        return new

    return BLOCK_RE.sub(swap, current), changed


def cmd_upgrade(args: argparse.Namespace) -> None:
    root = config_mod.repo_root()
    if root is None:
        sys.exit("not in a git repository")
    config = config_mod.load(root)
    filled = values(config, root.name, [], config.get("lead", "setup_command"))
    automation = root / config.doc("automation")
    claude = root / config.doc("claude")
    template_method = (TEMPLATES / "docs" / "AUTOMATION.md").read_text(encoding="utf-8")
    template_claude = (TEMPLATES / "CLAUDE.md").read_text(encoding="utf-8")
    report = []
    notes_kept = False
    if automation.exists():
        current = automation.read_text(encoding="utf-8")
        new = upgrade_automation(current, template_method)
        if new != current:
            report.append(
                f"{config.doc('automation')}: method {method_version(current)} -> {method_version(new)}"
            )
            if not args.dry_run:
                automation.write_text(new, encoding="utf-8")
    if claude.exists():
        current = claude.read_text(encoding="utf-8")
        new, changed = upgrade_claude(current, template_claude, filled)
        notes = root / config_mod.OPERATING_NOTES_PATH
        imports = f"@{config_mod.OPERATING_NOTES_PATH}"
        notes_kept = (
            (notes.exists() or notes.is_symlink())
            and imports not in current.splitlines()
            and imports in new.splitlines()
        )
        if changed:
            report.append(
                f"{config.doc('claude')}: factory sections {', '.join(changed)}"
            )
            if not args.dry_run:
                claude.write_text(new, encoding="utf-8")
    verb = "would update" if args.dry_run else "updated"
    lines = [f"{verb} {line}" for line in report]
    if notes_kept:
        lines.append(f"{'would keep' if args.dry_run else 'kept'} {KEPT_NOTES}")
    lines += add_documents(root, config, filled, args.dry_run)
    print("\n".join(lines) or "already up to date")


def add_documents(
    root: Path, config: Config, filled: dict[str, str], dry_run: bool
) -> list[str]:
    """Write each `added_doc_paths` document that is missing, from its template; one line
    each. A path that exists, whatever it holds, is never written."""
    templates = {target: template for template, target in file_map(config, False)}
    lines = []
    for target in added_doc_paths(config):
        path = root / target
        if path.exists() or path.is_symlink():
            continue
        if not dry_run:
            text = render(templates[target].read_text(encoding="utf-8"), filled)
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("x", encoding="utf-8") as out:
                out.write(text)
        lines.append(f"{'would add' if dry_run else 'added'} {target}")
        if target == config_mod.OPERATING_NOTES_PATH and not dry_run:
            lines.append(PROPOSE_MOVE)
    return lines


def main(command: str, argv: list[str]) -> None:
    parser = argparse.ArgumentParser(
        prog=f"gc-factory {command}",
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    if command == "init":
        parser.add_argument("--owner", required=True)
        parser.add_argument("--name", default="")
        parser.add_argument("--repo", default="")
        parser.add_argument("--default-branch", default="")
        parser.add_argument("--source", default="*")
        parser.add_argument("--setup-command", default="")
        parser.add_argument(
            "--with-action",
            action="store_true",
            help="also install the @claude workflow",
        )
        parser.add_argument(
            "--with-ci",
            action="store_true",
            help="also install the uv CI workflow beside the project's own",
        )
        parser.add_argument(
            "--checks",
            choices=sorted(CHECKS_NOTE),
            default=None,
            help="where the merge check runs (default: local, or a kept config's own)",
        )
        parser.add_argument(
            "--scheduled-run",
            choices=list(SCHEDULES),
            default=None,
            help="how often GitHub also runs the full tests (default: daily, or a kept config's own)",
        )
        parser.add_argument("--dry-run", action="store_true")
        parser.add_argument(
            "--admin-bypass",
            action=argparse.BooleanOptionalAction,
            help="record branch protection that admins may (or, with --no-, nobody may) bypass",
        )
        cmd_init(parser.parse_args(argv))
    elif command == "settings":
        cmd_settings(parser.parse_args(argv))
    else:
        parser.add_argument("--dry-run", action="store_true")
        cmd_upgrade(parser.parse_args(argv))
