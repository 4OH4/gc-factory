"""Development script, not shipped: what changed in the code that enforces the limits since the last release.

Reads git history only, with no network call. The owner reviews the control code once per release
(decision record 0059), so this prints one place showing every change to it since the last release,
with the rule tests that were added, removed or changed named: a removed or rewritten test is the
quiet way a rule gets loosened. Usage:

    git fetch origin --tags
    uv run python tests/release_review.py [--since <ref>] [--until origin/main] [--diff <file>]

Fetch the tags first: the last release is found from the newest release tag (`v<version>`)
reachable from `--until`, unless a release merged after that tag and is not tagged yet (see
`last_release`).
"""

from __future__ import annotations

import argparse
import ast
import json
import re
import subprocess
import sys
from dataclasses import dataclass
from fnmatch import fnmatch
from pathlib import Path

MANIFEST = ".claude-plugin/plugin.json"
# A release tag: `v` and three numbers, optionally a pre-release suffix such as `-rc.1`.
RELEASE_TAG = re.compile(r"v[0-9]+\.[0-9]+\.[0-9]+(-[0-9A-Za-z.-]+)?")
PLUGIN_DIRS = (
    ".claude-plugin/",
    "scripts/",
    "bin/",
    "hooks/",
    "agents/",
    "skills/",
    "templates/",
)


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
            "scripts/gc_factory/workflow.py",
            "scripts/gc_factory/checks.py",
            "scripts/gc_factory/protect.py",
            "scripts/gc_factory/provenance.py",
            "scripts/gc_factory/lead.py",
            "scripts/gc_factory/watch.py",
            "scripts/gc_factory/nightly.py",
            "scripts/workflows/*.js",
            "templates/factory/config.toml",
        ),
        (
            "tests/test_tier*.py",
            "tests/test_config.py",
            "tests/test_deliver.py",
            "tests/test_workflow_commands.py",
            "tests/test_checks*.py",
            "tests/test_early_project.py",
            "tests/test_sign_off.py",
            "tests/test_autonomy.py",
            "tests/test_protect.py",
            "tests/test_provenance.py",
            "tests/test_lead.py",
            "tests/test_watch.py",
            "tests/test_nightly.py",
            "tests/test_batch_workflow.py",
            "tests/workflow_harness.mjs",
            "tests/fixtures/workflow/*",
        ),
    ),
    Area(
        "Permissions, hooks and upgrades",
        (
            "scripts/gc_factory/setup.py",
            "scripts/gc_factory/automode.py",
            "scripts/gc_factory/hook.py",
            "scripts/gc_factory/doctor.py",
            "templates/settings/*",
            "hooks/*",
            ".claude-plugin/marketplace.json",
        ),
        (
            "tests/test_setup.py",
            "tests/test_settings_questions.py",
            "tests/test_automode.py",
            "tests/test_hook.py",
            "tests/test_hooks.py",
            "tests/test_doctor_*.py",
            "tests/test_version.py",
        ),
    ),
    Area(
        "Whose text agents act on",
        (
            "scripts/gc_factory/tasks.py",
            "scripts/gc_factory/status.py",
            "scripts/gc_factory/runs.py",
            "scripts/gc_factory/gh.py",
            "scripts/gc_factory/phaselog.py",
            "scripts/gc_factory/board.py",
        ),
        (
            "tests/test_tasks.py",
            "tests/test_status*.py",
            "tests/test_runs.py",
            "tests/test_gh.py",
            "tests/test_phaselog.py",
            "tests/test_board_status.py",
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
    module_changed: bool = False


def git(cwd: Path, *args: str, check: bool = True) -> str:
    done = subprocess.run(["git", *args], cwd=cwd, capture_output=True, check=check)
    return done.stdout.decode("utf-8", errors="replace")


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
    """The commit the last release starts from, as seen from `until`.

    1. The release tag: the commit of the newest tag reachable from `until` whose name is
       `v<digits>.<digits>.<digits>`, optionally with a pre-release suffix such as `-rc.1`.
       Other tags (`gc-factory--v0.3.0`, `nightly`) and tags not reachable from `until` are
       ignored.
    2. The version bump: what `_last_bump` finds.
    3. With no release tag, the bump; with no bump, the tag. Otherwise the bump only when it is
       not an ancestor of the tag's commit, that is, a release merged after the newest tag and
       not tagged yet; else the tag's commit.
    """
    tag_commit = _release_tag_commit(until, cwd)
    bump = _last_bump(until, cwd)
    if tag_commit is None or bump is None:
        return tag_commit or bump
    if _is_ancestor(bump, tag_commit, cwd):
        return tag_commit
    return bump


def _release_tag_commit(until: str, cwd: Path) -> str | None:
    """The commit of the newest release tag reachable from `until`, or None."""
    excluded: list[str] = []
    while True:
        done = subprocess.run(
            ["git", "describe", "--tags", "--abbrev=0", "--match", "v[0-9]*"]
            + [f"--exclude={name}" for name in excluded]
            + [until],
            cwd=cwd,
            capture_output=True,
            text=True,
            check=False,
        )
        name = done.stdout.strip()
        if done.returncode != 0 or not name:
            return None  # no tag matches
        if RELEASE_TAG.fullmatch(name):
            sha = git(cwd, "rev-list", "-n", "1", f"refs/tags/{name}", check=False)
            return sha.strip() or None
        excluded.append(name)  # `v2-beta`, say: look past it to an older release tag


def _is_ancestor(older: str, newer: str, cwd: Path) -> bool:
    done = subprocess.run(
        ["git", "merge-base", "--is-ancestor", older, newer],
        cwd=cwd,
        capture_output=True,
        check=False,
    )
    return done.returncode == 0


def _last_bump(until: str, cwd: Path) -> str | None:
    """The commit that bumped the version, found on the main line of `until`.

    Commits inside a merged PR branch are not releases, even if one of them changes the version
    and a later one restores it. So find the newest first-parent commit whose version differs from
    its first parent's. If that is a merge, the release starts at the newest commit inside it that
    bumped the version, so the review also covers what the release branch itself changed.
    """
    log = git(
        cwd, "log", "--first-parent", "--format=%H", until, "--", MANIFEST, check=False
    )
    for sha in log.split():
        if _version_at(sha, cwd) == _version_at(f"{sha}^", cwd):
            continue
        inside = git(
            cwd, "log", "--format=%H", f"{sha}^1..{sha}", "--", MANIFEST, check=False
        )
        for member in inside.split():
            if member != sha and _version_at(member, cwd) != _version_at(
                f"{member}^", cwd
            ):
                return member
        return sha
    return None


def changed_files(since: str, until: str, cwd: Path) -> dict[str, tuple[int, int]]:
    out = git(cwd, "diff", "--numstat", "--no-renames", "-z", since, until)
    files: dict[str, tuple[int, int]] = {}
    for line in out.split("\0"):
        if not line:
            continue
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
    wanted = set(paths)
    # No pathspec: git's path simplification drops a main-line merge whose first parent is an
    # ancestor of `since` but not `since` itself (a release branch's own commit). So list every
    # first-parent commit with its files against the first parent, and filter here.
    out = git(
        cwd,
        "log",
        "--first-parent",
        "--diff-merges=first-parent",
        "--name-only",
        "-z",
        "--no-renames",
        "--reverse",
        "--format=%x1e%h%x1f%s%x1f%b%x1f",
        f"{since}..{until}",
    )
    lines = []
    for record in out.split("\x1e"):
        if not record.strip("\0\n"):
            continue
        short, subject, body, names = record.split("\x1f", 3)
        if wanted.isdisjoint(n.strip("\n") for n in names.split("\0") if n.strip("\n")):
            continue
        if subject.startswith("Merge pull request #"):
            number = subject.split("#", 1)[1].split(" ", 1)[0]
            title = body.strip().splitlines()[0] if body.strip() else subject
            lines.append(f"#{number} {title}")
        else:
            lines.append(f"{short} {subject}")
    return lines


def _segment(source: str, node: ast.AST) -> str:
    """The node's source with its decorators, which `ast.get_source_segment` leaves out."""
    lines = source.splitlines()
    first = min([node.lineno] + [d.lineno for d in getattr(node, "decorator_list", [])])
    return "\n".join(lines[first - 1 : node.end_lineno])


def parse_tests(source: str) -> tuple[dict[str, str], str]:
    """Test name (`Class.test_x` for methods) to its text with decorators, and the rest.

    The rest is the file's module-level code: imports, helpers, fixtures, `pytestmark`, class
    decorators and anything else that is not a test function, so a skip mark added there shows.
    """
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return {}, ""
    found: dict[str, str] = {}
    rest: list[str] = []
    funcs = (ast.FunctionDef, ast.AsyncFunctionDef)

    def is_test(node: ast.AST) -> bool:
        return isinstance(node, funcs) and node.name.startswith("test_")

    for node in tree.body:
        if is_test(node):
            found[node.name] = _segment(source, node)
        elif isinstance(node, ast.ClassDef):
            members = [m for m in node.body if is_test(m)]
            for member in members:
                found[f"{node.name}.{member.name}"] = _segment(source, member)
            if members:
                heads = node.decorator_list + node.bases
                rest.append(
                    f"class {node.name}: " + "|".join(ast.unparse(h) for h in heads)
                )
                rest += [_segment(source, m) for m in node.body if m not in members]
            else:
                rest.append(_segment(source, node))
        else:
            rest.append(_segment(source, node))
    return found, "\n".join(rest)


def test_functions(source: str) -> dict[str, str]:
    return parse_tests(source)[0]


def test_changes(before: str, after: str) -> TestChanges:
    (old, old_rest), (new, new_rest) = parse_tests(before), parse_tests(after)
    return TestChanges(
        added=sorted(set(new) - set(old)),
        removed=sorted(set(old) - set(new)),
        changed=sorted(n for n in set(old) & set(new) if old[n] != new[n]),
        module_changed=bool(before.strip()) and old_rest != new_rest,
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


def _release_note(since: str, cwd: Path, date: bool = False) -> str:
    """` (release 0.4.0)`, or with `date` ` (release 0.4.0, 2026-12-16)`; empty if unknown."""
    version = _version_at(since, cwd)
    parts = [f"release {version}"] if version else []
    if date:
        parts.append(git(cwd, "log", "-1", "--format=%cs", since).strip())
    return f" ({', '.join(parts)})" if parts else ""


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
    other_tests = [p for p in files if p.startswith("tests/") and _area_of(p) is None]
    if not sections and not other and not other_tests:
        return f"No control code changed since {short}{_release_note(since, cwd)}."

    release = _release_note(since, cwd, date=True).strip(" ()")
    end = git(cwd, "rev-parse", "--short", until).strip()
    prs = {line for _, _, lines in sections for line in lines}
    count = sum(len(paths) for _, paths, _ in sections)
    out = [
        f"# Control code changed since {short} ({release}), to {end}",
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
                names = list(getattr(result, attr))
                if attr == "changed" and result.module_changed:
                    names.append("(module-level code: imports, helpers, marks)")
                if names:
                    out.append(f"- {label} {p}: {', '.join(names)}")
    if other:
        out += ["", "## Other plugin code", ""]
        out += [f"- `{p}`" for p in other]
    if other_tests:
        out += ["", "## Other test files (shared helpers and fixtures included)", ""]
        out += [f"- `{p}` (+{files[p][0]} −{files[p][1]})" for p in other_tests]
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
    # Git reads paths relative to the folder it runs in, so run it from the top.
    top = git(cwd, "rev-parse", "--show-toplevel", check=False).strip()
    cwd = Path(top) if top else cwd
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
