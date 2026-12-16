"""Development script, not shipped: what changed in the code that enforces the limits since the last release.

Reads git history only, with no network call. The owner reviews the control code once per release
(decision record 0059), so this prints one place showing every change to it since the last release,
with the rule tests that were added, removed or changed named: a removed or rewritten test is the
quiet way a rule gets loosened. Usage:

    uv run python tests/release_review.py [--since <ref>] [--until origin/main] [--diff <file>]

The last release is the newest commit reachable from `--until` whose change to
`.claude-plugin/plugin.json` alters its `"version"`.
"""

from __future__ import annotations

import argparse
import ast
import json
import subprocess
import sys
from dataclasses import dataclass
from fnmatch import fnmatch
from pathlib import Path

MANIFEST = ".claude-plugin/plugin.json"
PLUGIN_DIRS = ("scripts/", "bin/", "hooks/", "agents/", "skills/", "templates/")


@dataclass(frozen=True)
class Area:
    name: str
    code: tuple[str, ...]
    tests: tuple[str, ...]


AREAS: tuple[Area, ...] = (
    Area(
        "This review's own list",
        ("tests/release_review.py",),
        ("tests/test_release_review.py",),
    ),
    Area(
        "The merge gate and tiers",
        (
            "scripts/gc_factory/tier.py",
            "scripts/gc_factory/config.py",
            "scripts/gc_factory/deliver.py",
            "scripts/gc_factory/checks.py",
            "scripts/gc_factory/protect.py",
            "scripts/gc_factory/provenance.py",
            "scripts/gc_factory/lead.py",
            "scripts/gc_factory/watch.py",
            "scripts/gc_factory/nightly.py",
            "templates/factory/config.toml",
        ),
        (
            "tests/test_tier*.py",
            "tests/test_config.py",
            "tests/test_deliver.py",
            "tests/test_checks*.py",
            "tests/test_early_project.py",
            "tests/test_sign_off.py",
            "tests/test_autonomy.py",
            "tests/test_protect.py",
            "tests/test_provenance.py",
            "tests/test_lead.py",
            "tests/test_watch.py",
            "tests/test_nightly.py",
        ),
    ),
    Area(
        "Permissions, hooks and upgrades",
        (
            "scripts/gc_factory/setup.py",
            "scripts/gc_factory/automode.py",
            "scripts/gc_factory/hook.py",
            "templates/settings/*",
            "hooks/*",
        ),
        (
            "tests/test_setup.py",
            "tests/test_settings_questions.py",
            "tests/test_automode.py",
            "tests/test_hook.py",
            "tests/test_hooks.py",
        ),
    ),
    Area(
        "Whose text agents act on",
        (
            "scripts/gc_factory/tasks.py",
            "scripts/gc_factory/status.py",
            "scripts/gc_factory/gh.py",
            "scripts/gc_factory/phaselog.py",
        ),
        (
            "tests/test_tasks.py",
            "tests/test_status*.py",
            "tests/test_gh.py",
            "tests/test_phaselog.py",
        ),
    ),
    Area(
        "The login token",
        ("scripts/gc_factory/usage.py",),
        ("tests/test_usage.py",),
    ),
)


@dataclass
class TestChanges:
    __test__ = False  # not a pytest class, despite the name

    added: list[str]
    removed: list[str]
    changed: list[str]


def git(cwd: Path, *args: str, check: bool = True) -> str:
    done = subprocess.run(
        ["git", *args], cwd=cwd, capture_output=True, text=True, check=check
    )
    return done.stdout


def _version_at(rev: str, cwd: Path) -> str | None:
    done = subprocess.run(
        ["git", "show", f"{rev}:{MANIFEST}"],
        cwd=cwd,
        capture_output=True,
        text=True,
        check=False,
    )
    if done.returncode != 0:
        return None
    try:
        value = json.loads(done.stdout).get("version")
    except (ValueError, AttributeError):
        return None
    return value if isinstance(value, str) else None


def last_release(until: str, cwd: Path) -> str | None:
    """The full SHA of the newest commit reachable from `until` that changed the version."""
    log = git(cwd, "log", "--format=%H", until, "--", MANIFEST, check=False)
    for sha in log.split():
        if _version_at(sha, cwd) != _version_at(f"{sha}^", cwd):
            return sha
    return None


def changed_files(since: str, until: str, cwd: Path) -> dict[str, tuple[int, int]]:
    out = git(cwd, "diff", "--numstat", "--no-renames", since, until)
    files: dict[str, tuple[int, int]] = {}
    for line in out.splitlines():
        added, removed, path = line.split("\t", 2)
        files[path] = (
            int(added) if added.isdigit() else 0,
            int(removed) if removed.isdigit() else 0,
        )
    return files


def first_parent_changes(
    since: str, until: str, paths: list[str], cwd: Path
) -> list[str]:
    """PR and commit lines on the first-parent line that change `paths`, oldest first."""
    if not paths:
        return []
    out = git(
        cwd,
        "log",
        "--first-parent",
        "--reverse",
        "--format=%h%x1f%s%x1f%b%x1e",
        f"{since}..{until}",
        "--",
        *paths,
    )
    lines = []
    for record in out.split("\x1e"):
        if not record.strip():
            continue
        short, subject, body = record.strip("\n").split("\x1f", 2)
        if subject.startswith("Merge pull request #"):
            number = subject.split("#", 1)[1].split(" ", 1)[0]
            title = body.strip().splitlines()[0] if body.strip() else subject
            lines.append(f"#{number} {title}")
        else:
            lines.append(f"{short} {subject}")
    return lines


def test_functions(source: str) -> dict[str, str]:
    """Test name (`Class.test_x` for methods) to its source text."""
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return {}
    found: dict[str, str] = {}
    funcs = (ast.FunctionDef, ast.AsyncFunctionDef)

    def add(prefix: str, node: ast.AST) -> None:
        if isinstance(node, funcs) and node.name.startswith("test_"):
            found[prefix + node.name] = ast.get_source_segment(source, node) or ""

    for node in tree.body:
        add("", node)
        if isinstance(node, ast.ClassDef):
            for member in node.body:
                add(f"{node.name}.", member)
    return found


def test_changes(before: str, after: str) -> TestChanges:
    old, new = test_functions(before), test_functions(after)
    return TestChanges(
        added=sorted(set(new) - set(old)),
        removed=sorted(set(old) - set(new)),
        changed=sorted(n for n in set(old) & set(new) if old[n] != new[n]),
    )


def _matches(path: str, patterns: tuple[str, ...]) -> bool:
    return any(fnmatch(path, p) for p in patterns)


def _area_of(path: str) -> Area | None:
    return next(
        (a for a in AREAS if _matches(path, a.code) or _matches(path, a.tests)), None
    )


def _area_code_files(files: dict[str, tuple[int, int]]) -> list[str]:
    return [p for p in files if (a := _area_of(p)) and _matches(p, a.code)]


def _file_at(rev: str, path: str, cwd: Path) -> str:
    return git(cwd, "show", f"{rev}:{path}", check=False)


def report(since: str, until: str, cwd: Path) -> str:
    files = changed_files(since, until, cwd)
    short = git(cwd, "rev-parse", "--short", since).strip()
    sections: list[tuple[Area, list[str], list[str]]] = []
    for area in AREAS:
        paths = [p for p in files if _area_of(p) is area]
        if paths:
            sections.append(
                (area, paths, first_parent_changes(since, until, paths, cwd))
            )
    other = [p for p in files if p.startswith(PLUGIN_DIRS) and _area_of(p) is None]
    if not sections and not other:
        return f"No control code changed since {short}."

    date = git(cwd, "log", "-1", "--format=%cs", since).strip()
    end = git(cwd, "rev-parse", "--short", until).strip()
    prs = {line for _, _, lines in sections for line in lines}
    count = sum(len(paths) for _, paths, _ in sections)
    out = [
        f"# Control code changed since {short} ({date}), to {end}",
        "",
        f"{count} files in {len(sections)} areas, {len(prs)} PRs or commits.",
    ]
    for area, paths, lines in sections:
        out += ["", f"## {area.name}", ""]
        out += [f"- `{p}` (+{files[p][0]} −{files[p][1]})" for p in paths]
        out += [f"- Change: {line}" for line in lines]
        results = {
            p: test_changes(_file_at(since, p, cwd), _file_at(until, p, cwd))
            for p in paths
            if _matches(p, area.tests)
        }
        for label, attr in (
            ("**Removed:**", "removed"),
            ("**Changed:**", "changed"),
            ("Added:", "added"),
        ):
            for p, result in results.items():
                names = getattr(result, attr)
                if names:
                    out.append(f"- {label} {p}: {', '.join(names)}")
    if other:
        out += ["", "## Other plugin code", ""]
        out += [f"- `{p}`" for p in other]
    return "\n".join(out)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--since", help="the release to compare from (default: the last)"
    )
    parser.add_argument("--until", default="origin/main")
    parser.add_argument("--diff", metavar="FILE", help="write the code diff to FILE")
    args = parser.parse_args(argv)
    cwd = Path.cwd()
    since = args.since or last_release(args.until, cwd)
    if since is None:
        print("no release found: pass --since <ref>", file=sys.stderr)
        return 2
    print(report(since, args.until, cwd))
    if args.diff:
        paths = _area_code_files(changed_files(since, args.until, cwd))
        patch = git(cwd, "diff", since, args.until, "--", *paths) if paths else ""
        Path(args.diff).write_text(patch)
        print(f"\nCode diff: {args.diff} ({len(patch.splitlines())} lines)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
