"""Tests for `gc_factory.runs`: finding a workflow run's records on this machine and the
agents in it that have gone quiet. The run folders are synthetic, with the journal's real
record shapes (`started` and `result`, keyed by `agentId`) and invented IDs and labels."""

from __future__ import annotations

import json
import os
from pathlib import Path

import pytest
from gc_factory import runs

NOW = 1_800_000_000.0
RUN = "9a8b7c6d-123"


def make_run(
    config: Path,
    run_id: str = RUN,
    *,
    session: str = "s1",
    agents: dict[str, tuple[str, bool, float]] | None = None,
    raw: list[str] | None = None,
) -> Path:
    """A run folder. `agents` maps an agent ID to (label, has a result, minutes since its
    transcript was written)."""
    folder = config / "projects" / "-proj" / session / "subagents" / "workflows"
    folder = folder / f"wf_{run_id}"
    folder.mkdir(parents=True)
    lines = ['{"type":"launched"}', *(raw or [])]
    for agent, (label, done, ago) in (agents or {}).items():
        lines.append(
            json.dumps(
                {"type": "started", "agentId": agent, "label": label, "key": "k"}
            )
        )
        if done:
            lines.append(
                json.dumps({"type": "result", "agentId": agent, "result": "finished"})
            )
        transcript = folder / f"agent-{agent}.jsonl"
        transcript.write_text("{}\n", encoding="utf-8")
        os.utime(transcript, (NOW - ago * 60, NOW - ago * 60))
    (folder / "journal.jsonl").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return folder


@pytest.mark.parametrize("given", [f"wf_{RUN}", RUN])
def test_a_run_is_found_with_or_without_its_prefix(given: str, tmp_path: Path) -> None:
    folder = make_run(tmp_path)
    assert runs.run_folder(given, tmp_path) == folder
    assert runs.run_folder("wf_other-999", tmp_path) is None


def test_the_config_directory_defaults_to_claude_config_dir(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    folder = make_run(tmp_path)
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(tmp_path))
    assert runs.run_folder(RUN) == folder


def test_the_newest_folder_wins_when_several_sessions_hold_the_run(
    tmp_path: Path,
) -> None:
    older = make_run(tmp_path, session="s1")
    newer = make_run(tmp_path, session="s2")
    os.utime(older, (NOW - 1000, NOW - 1000))
    os.utime(newer, (NOW, NOW))
    assert runs.run_folder(RUN, tmp_path) == newer


def test_only_a_started_agent_without_a_result_and_quiet_long_enough_is_reported(
    tmp_path: Path,
) -> None:
    folder = make_run(
        tmp_path,
        agents={
            "aaa": ("worker-31", False, 31),
            "bbb": ("worker-done", True, 300),  # has a result, however old
            "ccc": ("worker-busy", False, 5),  # written recently
        },
        raw=["this line is not JSON {"],
    )
    [quiet] = runs.quiet_agents(folder, NOW, 30)
    assert (quiet.agent_id, quiet.label, quiet.quiet_minutes) == (
        "aaa",
        "worker-31",
        31,
    )
    assert quiet.transcript == folder / "agent-aaa.jsonl"
    assert runs.quiet_agents(folder, NOW, 40) == []


def test_an_agent_with_no_transcript_is_quiet_since_the_journal_was_written(
    tmp_path: Path,
) -> None:
    folder = make_run(tmp_path, agents={"aaa": ("worker", False, 1)})
    (folder / "agent-aaa.jsonl").unlink()
    os.utime(folder / "journal.jsonl", (NOW - 45 * 60, NOW - 45 * 60))
    [quiet] = runs.quiet_agents(folder, NOW, 30)
    assert (quiet.agent_id, quiet.quiet_minutes) == ("aaa", 45)


def test_a_failed_agent_has_ended_and_is_never_quiet(tmp_path: Path) -> None:
    folder = make_run(tmp_path, agents={"a1": ("reviewer", False, 90)})
    journal = folder / "journal.jsonl"
    journal.write_text(
        journal.read_text(encoding="utf-8")
        + json.dumps({"type": "failed", "key": "k", "agentId": "a1"})
        + "\n",
        encoding="utf-8",
    )
    assert runs.quiet_agents(folder, NOW, 30) == []


def retried(tmp_path: Path, ending: str | None) -> Path:
    """One call (key `k`, label `worker`) started as a1, then again as a2; a1 is long quiet."""
    folder = make_run(
        tmp_path, agents={"a1": ("worker", False, 90), "a2": ("x", False, 90)}
    )
    records = [
        {"type": "started", "key": "k", "agentId": "a1", "label": "worker"},
        {"type": "started", "key": "k", "agentId": "a2", "label": "worker"},
    ]
    if ending:
        records.append({"type": ending, "key": "k", "agentId": "a2"})
    (folder / "journal.jsonl").write_text(
        "".join(json.dumps(r) + "\n" for r in records), encoding="utf-8"
    )
    return folder


def test_a_finished_retry_leaves_no_quiet_agent(tmp_path: Path) -> None:
    assert runs.quiet_agents(retried(tmp_path, "result"), NOW, 30) == []


def test_a_retry_that_hangs_is_reported_once_under_its_new_id(tmp_path: Path) -> None:
    [quiet] = runs.quiet_agents(retried(tmp_path, None), NOW, 30)
    assert quiet.agent_id == "a2"


def test_agents_with_one_key_and_different_labels_are_both_kept(tmp_path: Path) -> None:
    folder = make_run(
        tmp_path, agents={"a1": ("one", False, 90), "a2": ("two", False, 90)}
    )
    assert [q.agent_id for q in runs.quiet_agents(folder, NOW, 30)] == ["a1", "a2"]


def test_launched_and_unattributed_records_are_ignored_and_failed_closes_the_agent_it_names(
    tmp_path: Path,
) -> None:
    """Claude Code writes `launched` (no agent), `failed`/`result` with an empty agentId when an
    agent never started; a `failed` record closes the agent it names (Claude Code writes none
    for an earlier attempt of a retried call)."""
    folder = make_run(tmp_path, agents={"a1": ("w", False, 90), "a2": ("w", False, 90)})
    records = [
        {"type": "launched"},
        {"type": "failed", "key": "k0", "agentId": ""},
        {"type": "result", "key": "k0", "agentId": ""},
        {"type": "mystery", "agentId": "a2"},
        {"type": "started", "key": "k", "agentId": "a1", "label": "w"},
        {"type": "failed", "key": "k", "agentId": "a1"},
        {"type": "started", "key": "k2", "agentId": "a2", "label": "w"},
    ]
    (folder / "journal.jsonl").write_text(
        "".join(json.dumps(r) + "\n" for r in records), encoding="utf-8"
    )
    assert [q.agent_id for q in runs.quiet_agents(folder, NOW, 30)] == ["a2"]


def write_journal(folder: Path, records: list[dict[str, str]]) -> None:
    (folder / "journal.jsonl").write_text(
        "".join(json.dumps(r) + "\n" for r in records), encoding="utf-8"
    )


def test_two_open_agents_with_one_label_and_different_keys_are_both_reported(
    tmp_path: Path,
) -> None:
    folder = make_run(
        tmp_path, agents={"a1": ("reviewer", False, 40), "a2": ("reviewer", False, 40)}
    )
    write_journal(
        folder,
        [
            {"type": "started", "key": "k1", "agentId": "a1", "label": "reviewer"},
            {"type": "started", "key": "k2", "agentId": "a2", "label": "reviewer"},
        ],
    )
    assert [q.agent_id for q in runs.quiet_agents(folder, NOW, 30)] == ["a1", "a2"]


def test_a_record_of_another_type_after_started_does_not_end_the_agent(
    tmp_path: Path,
) -> None:
    folder = make_run(tmp_path, agents={"a1": ("worker", False, 40)})
    write_journal(
        folder,
        [
            {"type": "started", "key": "k1", "agentId": "a1", "label": "worker"},
            {"type": "progress", "key": "k1", "agentId": "a1"},
        ],
    )
    assert [q.agent_id for q in runs.quiet_agents(folder, NOW, 30)] == ["a1"]
