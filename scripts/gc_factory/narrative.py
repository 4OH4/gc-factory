"""Fold narrative entry files into the narrative.

  gc-factory narrative fold [--dry-run]

Each design change adds one entry as its own file, `<YYYY-MM-DD>-<slug>.md` in the entries
folder ([docs] narrative_entries), so parallel PRs never edit the same file. At a milestone
the lead folds them: every entry is appended to the narrative ([docs] narrative) in name
order and the files are deleted. This runs no git; the lead stages and commits the result.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

from . import config as config_mod
from .config import Config

# relies on GH-02 (GitHub ignores merge=union, so entries are files, not lines in one file)
ENTRY_NAME_RE = re.compile(r"^\d{4}-\d{2}-\d{2}-[a-z0-9][a-z0-9-]*\.md$")


def entry_files(root: Path, config: Config) -> list[Path]:
    """The *.md files directly in the entries folder, by name; [] when it is missing."""
    folder = root / config.doc("narrative_entries")
    if not folder.is_dir():
        return []
    return sorted(p for p in folder.glob("*.md") if p.is_file())


def entry_problem(name: str, text: str) -> str | None:
    """Why the entry can't be folded, or None when it can."""
    if not ENTRY_NAME_RE.match(name):
        return "the name is not <YYYY-MM-DD>-<slug>.md"
    first = next((line for line in text.splitlines() if line.strip()), "")
    if not first.startswith("## "):
        return "the first non-blank line is not a '## ' heading"
    return None


def fold(narrative: str, entries: list[str]) -> str:
    """The narrative with each entry appended, in order, ending in one newline."""
    out = narrative.rstrip("\n")
    for entry in entries:
        out += "\n\n" + entry.strip()
    return out + "\n"


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="gc-factory narrative")
    sub = parser.add_subparsers(dest="command", required=True)
    p_fold = sub.add_parser("fold", help="fold the entry files into the narrative")
    p_fold.add_argument("--dry-run", action="store_true", help="change nothing")
    args = parser.parse_args(argv)

    config = config_mod.load()
    root = config_mod.repo_root() or Path.cwd()
    files = entry_files(root, config)
    if not files:
        print("no narrative entries to fold")
        return
    texts = [p.read_text(encoding="utf-8") for p in files]
    problems = [
        f"{p.name}: {why}"
        for p, text in zip(files, texts, strict=True)
        if (why := entry_problem(p.name, text))
    ]
    if problems:
        print("\n".join(problems))
        sys.exit(1)
    target = config.doc("narrative")
    if args.dry_run:
        print(f"would fold {len(files)} entries into {target}")
    else:
        path = root / target
        old = path.read_text(encoding="utf-8") if path.exists() else ""
        path.write_text(fold(old, texts), encoding="utf-8")
        for p in files:
            p.unlink()
        noun = "entry" if len(files) == 1 else "entries"
        print(f"folded {len(files)} {noun} into {target}")
    for p in files:
        print(f"  {p.relative_to(root)}")
