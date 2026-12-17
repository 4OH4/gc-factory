"""A workflow run's records on this machine, and the agents in it that have gone quiet.

A run writes `<config>/projects/<folder>/<session id>/subagents/workflows/wf_<run id>/`:
`journal.jsonl` records each agent as `started` and, when it ends, `result` or `failed` (each
with its `agentId`), and `agent-<id>.jsonl` is written as the agent works. Only modification times are
read here, never a transcript's contents. Relies on CC-25.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from . import launcher

# The records that end an agent. Claude Code writes `failed` when an agent returns nothing or
# its result can't be saved (read in 2.1.334); no local journal holds one, but the tool does.
ENDING = frozenset({"result", "failed"})


@dataclass
class Quiet:
    agent_id: str
    label: str
    quiet_minutes: int
    transcript: Path


def run_folder(run_id: str, config: Path | None = None) -> Path | None:
    """The newest `wf_<id>` folder for a run ID given with or without its prefix."""
    name = run_id if run_id.startswith("wf_") else f"wf_{run_id}"
    root = (config if config is not None else launcher.config_dir()) / "projects"
    found = [p for p in root.glob(f"*/*/subagents/workflows/{name}") if p.is_dir()]
    if not found:
        return None
    return max(found, key=lambda p: p.stat().st_mtime)


def modified(path: Path) -> float | None:
    try:
        return path.stat().st_mtime
    except OSError:
        return None


def quiet_agents(folder: Path, now: float, minutes: int) -> list[Quiet]:
    """Agents started with no ending record, whose transcript (else the journal) was last
    written at least `minutes` ago."""
    journal = folder / "journal.jsonl"
    try:
        text = journal.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return []
    open_agents: dict[str, str] = {}
    calls: dict[str, tuple[object, str]] = {}
    for line in text.splitlines():
        try:
            record = json.loads(line)
        except ValueError:
            continue
        if not isinstance(record, dict):
            continue
        agent = record.get("agentId")
        if not isinstance(agent, str):
            continue
        if record.get("type") == "started":
            label = str(record.get("label") or agent)
            key = record.get("key")
            if isinstance(key, str):
                # One agent() call can start again under a new ID (a retry): keep the last.
                for old, call in list(calls.items()):
                    if call == (key, label) and old != agent:
                        open_agents.pop(old, None)
                        del calls[old]
                calls[agent] = (key, label)
            open_agents[agent] = label
        elif record.get("type") in ENDING:
            open_agents.pop(agent, None)
    quiet = []
    for agent, label in open_agents.items():
        transcript = folder / f"agent-{agent}.jsonl"
        written = modified(transcript)
        if written is None:
            written = modified(journal)
        if written is None:
            continue
        idle = int((now - written) // 60)
        if idle >= minutes:
            quiet.append(Quiet(agent, label, idle, transcript))
    return quiet
