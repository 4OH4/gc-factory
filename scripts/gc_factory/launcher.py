"""`gc-factory launcher [--install] [--dir FOLDER]`: let the owner run `gc-factory` in their
own terminal.

Claude Code puts the plugin's `bin/` on the PATH only in its own shell, so in the owner's
terminal `gc-factory` is "command not found". The launcher is a small bash script, kept in a
folder on the owner's PATH, that finds the installed plugin each time it runs (through Claude
Code's record of installed plugins) and runs its `gc-factory`, so it survives plugin updates.

Without `--install` this only reads. With it, the command writes one file, `<folder>/gc-factory`,
and never over a file it didn't write. It never prints anything read from the record.
"""

from __future__ import annotations

import argparse
import os
import sys
import tempfile
from pathlib import Path

MARKER = "# gc-factory owner launcher (written by gc-factory launcher --install)"

# relies on CC-15 (installed_plugins.json records each plugin's installPath by scope)
SCRIPT = (
    "#!/usr/bin/env bash\n"
    f"{MARKER}\n"
    """record="${CLAUDE_CONFIG_DIR:-$HOME/.claude}/plugins/installed_plugins.json"
fail() {
  echo "gc-factory launcher: $1; run: claude plugin install gc-factory" >&2
  exit 1
}
[ -f "$record" ] || fail "no installed plugins record at $record"
root=$(python3 - "$record" <<'PY'
import json, sys
try:
    plugins = json.load(open(sys.argv[1])).get("plugins", {})
except (OSError, ValueError, AttributeError):
    sys.exit(0)
for key, entries in plugins.items():
    if key.startswith("gc-factory@") and isinstance(entries, list) and entries:
        entries = [e for e in entries if isinstance(e, dict)]
        user = [e for e in entries if e.get("scope") == "user"]
        for entry in user or entries:
            print(entry.get("installPath", ""))
            break
        break
PY
)
[ -n "$root" ] || fail "no gc-factory entry in the installed plugins record"
[ -x "$root/bin/gc-factory" ] || fail "no gc-factory at $root/bin"
exec "$root/bin/gc-factory" "$@"
"""
)


def config_dir() -> Path:
    return Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude")


def default_folder() -> Path:
    return Path.home() / ".local" / "bin"


def _plugin_bin() -> Path:
    return Path(__file__).resolve().parents[2] / "bin"


# relies on CC-15 (Claude Code adds a plugin's bin/ to PATH only in its own shell)
def owner_command(
    path: str | None = None, plugin_bin: Path | None = None
) -> Path | None:
    """The first executable `gc-factory` on PATH that isn't the plugin's own copy."""
    path = os.environ.get("PATH", "") if path is None else path
    own = (plugin_bin or _plugin_bin()).resolve()
    cached = (config_dir() / "plugins").resolve()
    for entry in path.split(os.pathsep):
        if not entry:
            continue
        folder = Path(entry).resolve()
        if folder == own or folder == cached or cached in folder.parents:
            continue
        candidate = folder / "gc-factory"
        if candidate.is_file() and os.access(candidate, os.X_OK):
            return Path(entry) / "gc-factory"
    return None


def _has_marker(path: Path) -> bool:
    try:
        return MARKER in path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return False


def status(
    folder: Path, path: str | None = None, plugin_bin: Path | None = None
) -> str:
    """ "found", "not-on-path" (the launcher is in `folder`, which PATH lacks) or "missing"."""
    if owner_command(path, plugin_bin) is not None:
        return "found"
    return "not-on-path" if _has_marker(folder / "gc-factory") else "missing"


def install(folder: Path) -> str:
    """Write the launcher to `<folder>/gc-factory`, never over a file it didn't write."""
    target = folder / "gc-factory"
    if target.exists() and not _has_marker(target):
        return f"refused: {target} exists and wasn't written by gc-factory"
    folder.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=folder, prefix=".gc-factory-")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(SCRIPT)
        os.chmod(tmp, 0o755)
        os.replace(tmp, target)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise
    return f"wrote {target}"


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        prog="gc-factory launcher",
        description="Say whether your own terminal can run gc-factory, and print the "
        "launcher that lets it. Writes only with --install, and only the launcher file.",
    )
    parser.add_argument("--install", action="store_true", help="write the launcher")
    parser.add_argument(
        "--dir",
        type=Path,
        default=None,
        help="folder to write to (default ~/.local/bin)",
    )
    args = parser.parse_args(argv)
    folder = args.dir or default_folder()
    if args.install:
        result = install(folder)
        print(result)
        print(f"owner's terminal: {status(folder)}")
        if result.startswith("refused"):
            sys.exit(1)
        return
    print(f"owner's terminal: {status(folder)}")
    print(SCRIPT)
    print(f"To install it: gc-factory launcher --install --dir {folder}")
