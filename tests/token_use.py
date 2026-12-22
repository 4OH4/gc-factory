"""Development script, not shipped: tokens spent per merged PR, by role, from session transcripts.

Reads only `<projects-dir>/<folder>` (Claude Code's transcript layout, CC-10): top-level
`<session>.jsonl` files are the lead, and every `*.jsonl` below a session's folder takes its
role from the `agentType` in the `.meta.json` beside it. Usage:

    uv run python tests/token_use.py --from 2026-12-12T12:38 --until 2026-12-14T21:50 --merged 14
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path

AGENT_PREFIX = "gc-factory:"
ORCHESTRATION = ("lead", "delivery-manager", "step", "other")


@dataclass
class Counts:
    input: int = 0
    cache_write: int = 0
    cache_read: int = 0
    output: int = 0
    cache_write_1h: int = 0  # the part of cache_write kept for one hour
    transcripts: int = 0  # transcript files with any usage in the window


def folder_name(repo_root: Path) -> str:
    """The folder name Claude Code gives a repository: non-alphanumerics become `-`."""
    return re.sub(r"[^a-zA-Z0-9]", "-", str(repo_root))


def weighted(counts: Counts) -> float:
    """Input-equivalent tokens: each count weighted by its price relative to fresh input.

    Cache writes cost 1.25 times fresh input, or 2 times when kept for one hour.
    """
    return (
        counts.input
        + 1.25 * (counts.cache_write - counts.cache_write_1h)
        + 2 * counts.cache_write_1h
        + 0.1 * counts.cache_read
        + 5 * counts.output
    )


def _role(path: Path, folder: Path) -> str:
    if path.parent == folder:
        return "lead"
    meta = path.with_suffix(".meta.json")
    try:
        agent_type = json.loads(meta.read_text(encoding="utf-8")).get("agentType")
    except (OSError, ValueError, AttributeError):
        return "other"
    if isinstance(agent_type, str) and agent_type.startswith(AGENT_PREFIX):
        return agent_type[len(AGENT_PREFIX) :] or "other"
    return "other"


def _parse_time(text: str) -> datetime:
    parsed = datetime.fromisoformat(text)
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=UTC)


def _read_file(
    path: Path, start: datetime, end: datetime
) -> tuple[dict[str, Counts], int]:
    """The last usage line for each message id in the window, and the skipped-line count."""
    found: dict[str, Counts] = {}
    skipped = 0
    for raw in path.read_text(encoding="utf-8", errors="replace").splitlines():
        if not raw.strip():
            continue
        try:
            line = json.loads(raw)
            if line.get("type") != "assistant":
                continue
            message = line["message"]
            usage = message["usage"]
            when = _parse_time(line["timestamp"])
            detail = usage.get("cache_creation") or {}
            counts = Counts(
                int(usage.get("input_tokens", 0)),
                int(usage.get("cache_creation_input_tokens", 0)),
                int(usage.get("cache_read_input_tokens", 0)),
                int(usage.get("output_tokens", 0)),
                int(detail.get("ephemeral_1h_input_tokens", 0)),
            )
            key = str(message["id"])
        except (ValueError, KeyError, TypeError, AttributeError):
            skipped += 1
            continue
        if start <= when < end:
            found[key] = counts  # a later line for the same id replaces an earlier one
    return found, skipped


def read_usage(
    folder: Path, start: datetime, end: datetime
) -> tuple[dict[str, Counts], int]:
    """Token counts by role over `[start, end)`, and the number of lines skipped."""
    totals: dict[str, Counts] = {}
    skipped = 0
    paths = [p for p in folder.rglob("*.jsonl") if p.is_file() and not p.is_symlink()]
    for path in sorted(paths):
        role = _role(path, folder)
        found, bad = _read_file(path, start, end)
        skipped += bad
        total = totals.setdefault(role, Counts())
        total.transcripts += any(weighted(c) > 0 for c in found.values())
        for counts in found.values():
            total.input += counts.input
            total.cache_write += counts.cache_write
            total.cache_read += counts.cache_read
            total.output += counts.output
            total.cache_write_1h += counts.cache_write_1h
    return {role: c for role, c in totals.items() if weighted(c) > 0}, skipped


def _fail(message: str) -> int:
    print(f"token_use: {message}", file=sys.stderr)
    return 2


def _join_folder(argv: list[str]) -> list[str]:
    """Turn `--folder -home-x` into `--folder=-home-x`: folder names start with `-`."""
    out: list[str] = []
    for i, arg in enumerate(argv):
        if i > 0 and argv[i - 1] == "--folder":
            out[-1] = f"--folder={arg}"
        else:
            out.append(arg)
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Orchestration tokens per merged PR.")
    parser.add_argument(
        "--from", dest="start", required=True, help="UTC ISO time, inclusive"
    )
    parser.add_argument("--until", required=True, help="UTC ISO time, exclusive")
    parser.add_argument(
        "--merged", type=int, required=True, help="PRs merged in the window"
    )
    parser.add_argument(
        "--projects-dir", type=Path, default=Path.home() / ".claude" / "projects"
    )
    parser.add_argument(
        "--folder", default=None, help="transcript folder name, such as -home-me-repo"
    )
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(_join_folder(sys.argv[1:] if argv is None else argv))
    try:
        start, end = _parse_time(args.start), _parse_time(args.until)
    except ValueError:
        return _fail("--from and --until must be ISO times, such as 2026-12-12T12:38")
    if start >= end:
        return _fail("--from must be before --until")
    if args.merged < 1:
        return _fail("--merged must be at least 1")
    name = args.folder or folder_name(Path(__file__).resolve().parents[1])
    folder = args.projects_dir / name
    if not folder.is_dir():
        return _fail(f"no transcript folder at {folder}")
    roles, skipped = read_usage(folder, start, end)
    rows = {
        role: {
            **asdict(c),
            "weighted": weighted(c),
            "per_merged_pr": weighted(c) / args.merged,
        }
        for role, c in sorted(roles.items())
    }
    orchestration = sum(weighted(c) for r, c in roles.items() if r in ORCHESTRATION)
    per_pr = orchestration / args.merged
    if args.json:
        data = {
            "roles": rows,
            "orchestration_per_merged_pr": per_pr,
            "skipped_lines": skipped,
        }
        print(json.dumps(data))
        return 0
    for role, row in rows.items():
        print(
            f"{role:<17} input {row['input']}  cache_write {row['cache_write']}  "
            f"cache_read {row['cache_read']}  output {row['output']}  "
            f"weighted {row['weighted']:.0f}  per merged PR {row['per_merged_pr']:.0f}  "
            f"transcripts {row['transcripts']}  "
            f"per transcript {row['weighted'] / row['transcripts']:.0f}"
        )
    print(f"orchestration ({', '.join(ORCHESTRATION)}) per merged PR: {per_pr:.0f}")
    print(f"skipped lines: {skipped}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
