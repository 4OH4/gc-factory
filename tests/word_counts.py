"""Print how many words each role reads on every dispatch, and the change against a base.

Run as `uv run python tests/word_counts.py [--base REF]` from a checkout. It compares each
counted file in the working tree with the same file at the merge base of REF and HEAD.
It measures and never limits: the exit status is 0 whenever it printed the lines, and 2
when the base can't be resolved (decision record 0052).
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from collections.abc import Iterable
from pathlib import Path

TEMPLATE = "templates/CLAUDE.md"
LEAD = "skills/lead-start/SKILL.md"
BRIEF = re.compile(r"agents/[^/]+\.md")


def count_words(text: str) -> int:
    return len(text.split())


def role_name(path: str) -> str:
    if path == TEMPLATE:
        return "template"
    if path == LEAD:
        return "lead"
    return Path(path).stem


def counted_paths(briefs: Iterable[str]) -> list[str]:
    found = sorted({p for p in briefs if BRIEF.fullmatch(p)})
    return [TEMPLATE, *found, LEAD]


def change_lines(before: dict[str, str], after: dict[str, str]) -> list[str]:
    paths = counted_paths(p for p in [*before, *after] if p.startswith("agents/"))
    lines = []
    for path in paths:
        old = count_words(before[path]) if path in before else 0
        new = count_words(after[path]) if path in after else 0
        lines.append(f"{role_name(path)} {new - old:+d} ({old} -> {new})")
    return lines


def _git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], capture_output=True, text=True, check=True, encoding="utf-8"
    ).stdout


def _fail(message: str) -> int:
    print(message, file=sys.stderr)
    return 2


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--base", default="origin/main")
    args = parser.parse_args(argv)
    try:
        root = Path(_git("rev-parse", "--show-toplevel").strip())
        sha = _git("merge-base", args.base, "HEAD").strip()
    except (subprocess.CalledProcessError, FileNotFoundError):
        return _fail(f"cannot read base {args.base!r}; try `git fetch origin main`")

    before: dict[str, str] = {}
    listed = _git(
        "ls-tree", "--full-tree", "-r", "--name-only", sha, "--", "agents"
    ).splitlines()
    for path in counted_paths(listed):
        try:
            before[path] = _git("show", f"{sha}:{path}")
        except subprocess.CalledProcessError:
            pass
    after: dict[str, str] = {}
    for path in counted_paths(
        f"agents/{p.name}" for p in (root / "agents").glob("*.md")
    ):
        file = root / path
        if file.is_file():
            after[path] = file.read_text(encoding="utf-8")

    print(
        f"Words each role reads on every dispatch, against {args.base} at {sha[:7]}. "
        "Every role also reads the template."
    )
    for line in change_lines(before, after):
        print(line)
    return 0


if __name__ == "__main__":
    sys.exit(main())
