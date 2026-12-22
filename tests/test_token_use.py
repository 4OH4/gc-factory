"""Tests for tests/token_use.py: counting tokens by role from synthetic transcripts."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest
import token_use

START = datetime(2026, 12, 1, tzinfo=UTC)
END = datetime(2026, 12, 2, tzinfo=UTC)


def line(mid: str, ts: str, i=0, w=0, r=0, o=0, h=0) -> str:
    usage = {
        "input_tokens": i,
        "cache_creation_input_tokens": w,
        "cache_read_input_tokens": r,
        "output_tokens": o,
    }
    if h:
        usage["cache_creation"] = {"ephemeral_1h_input_tokens": h}
    return json.dumps(
        {"type": "assistant", "timestamp": ts, "message": {"id": mid, "usage": usage}}
    )


def write(path: Path, *lines: str, meta: dict[str, Any] | None = None) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n")
    if meta is not None:
        path.with_suffix(".meta.json").write_text(json.dumps(meta))


IN = "2026-12-01T10:00:00.000Z"


@pytest.fixture
def folder(tmp_path: Path) -> Path:
    f = tmp_path / "proj"
    write(f / "s1.jsonl", line("a", IN, 1, 2, 3, 4))
    write(
        f / "s1/subagents/agent-1.jsonl",
        line("b", IN, 10, 20, 30, 40),
        meta={"agentType": "gc-factory:delivery-manager"},
    )
    write(
        f / "s1/subagents/agent-2.jsonl",
        line("c", IN, 100, 200, 300, 400),
        meta={"agentType": "gc-factory:worker"},
    )
    return f


def test_counts_by_role_and_per_pr(folder: Path, tmp_path: Path, capsys) -> None:
    roles, skipped = token_use.read_usage(folder, START, END)
    assert skipped == 0
    assert roles["lead"] == token_use.Counts(1, 2, 3, 4, transcripts=1)
    assert roles["delivery-manager"] == token_use.Counts(10, 20, 30, 40, transcripts=1)
    assert roles["worker"] == token_use.Counts(100, 200, 300, 400, transcripts=1)
    code = token_use.main(
        ["--from", "2026-12-01", "--until", "2026-12-02", "--merged", "2",
         "--projects-dir", str(tmp_path), "--folder", "proj", "--json"]
    )  # fmt: skip
    data = json.loads(capsys.readouterr().out)
    assert code == 0
    lead = token_use.weighted(roles["lead"])
    assert data["roles"]["lead"]["per_merged_pr"] == lead / 2
    expected = (lead + token_use.weighted(roles["delivery-manager"])) / 2
    assert data["orchestration_per_merged_pr"] == expected


def test_weighted() -> None:
    assert (
        token_use.weighted(token_use.Counts(1000, 400, 1000, 10))
        == 1000 + 500 + 100 + 50
    )


def test_same_message_id_counted_once_with_last_line(tmp_path: Path) -> None:
    write(tmp_path / "s.jsonl", line("a", IN, o=5), line("a", IN, o=50))
    roles, _ = token_use.read_usage(tmp_path, START, END)
    assert roles["lead"].output == 50


def test_window_is_half_open(tmp_path: Path) -> None:
    write(
        tmp_path / "s.jsonl",
        line("a", "2026-11-30T23:59:59Z", o=1),
        line("b", "2026-12-01T00:00:00Z", o=2),
        line("c", "2026-12-02T00:00:00Z", o=4),
    )
    roles, _ = token_use.read_usage(tmp_path, START, END)
    assert roles["lead"].output == 2


def test_missing_meta_is_other_and_in_total(tmp_path: Path, capsys) -> None:
    f = tmp_path / "p"
    write(f / "s/subagents/agent-1.jsonl", line("a", IN, i=100))
    roles, _ = token_use.read_usage(f, START, END)
    assert roles == {"other": token_use.Counts(input=100, transcripts=1)}
    args = ["--from", "2026-12-01", "--until", "2026-12-02", "--merged", "1"]
    token_use.main([*args, "--projects-dir", str(tmp_path), "--folder", "p"])
    [total] = [
        x for x in capsys.readouterr().out.splitlines() if x.startswith("orchestration")
    ]
    assert "other" in total and total.endswith("per merged PR: 100")


def test_deeply_nested_workflow_agent(tmp_path: Path) -> None:
    write(
        tmp_path / "s/subagents/workflows/run1/agent-9.jsonl",
        line("a", IN, o=7),
        meta={"agentType": "gc-factory:reviewer"},
    )
    roles, _ = token_use.read_usage(tmp_path, START, END)
    assert roles["reviewer"].output == 7


def test_bad_lines_are_skipped_and_counted(tmp_path: Path, capsys) -> None:
    f = tmp_path / "p"
    write(f / "s.jsonl", "not json", line("a", IN, o=1))
    code = token_use.main(
        ["--from", "2026-12-01", "--until", "2026-12-02", "--merged", "1",
         "--projects-dir", str(tmp_path), "--folder", "p"]
    )  # fmt: skip
    out = capsys.readouterr().out
    assert code == 0
    assert "skipped lines: 1" in out


@pytest.mark.parametrize(
    "extra",
    [["--merged", "0"], ["--from", "2026-12-03"], ["--folder", "nope"]],
)
def test_bad_arguments_exit_2(tmp_path: Path, capsys, extra: list[str]) -> None:
    (tmp_path / "p").mkdir()
    args = {
        "--from": "2026-12-01",
        "--until": "2026-12-02",
        "--merged": "1",
        "--folder": "p",
    }
    args.update(dict(zip(extra[::2], extra[1::2], strict=True)))
    argv = [x for kv in args.items() for x in kv]
    assert token_use.main([*argv, "--projects-dir", str(tmp_path)]) == 2
    assert capsys.readouterr().err.startswith("token_use:")


def test_folder_name() -> None:
    assert token_use.folder_name(Path("/home/user/repo/x")) == "-home-user-repo-x"


def test_one_hour_cache_writes_weigh_two() -> None:
    counts = token_use.Counts(cache_write=400, cache_write_1h=100)
    assert token_use.weighted(counts) == 1.25 * 300 + 2 * 100


def test_one_hour_cache_writes_are_read(tmp_path: Path) -> None:
    write(tmp_path / "s.jsonl", line("a", IN, w=400, h=100))
    roles, _ = token_use.read_usage(tmp_path, START, END)
    assert roles["lead"].cache_write_1h == 100
    assert token_use.weighted(roles["lead"]) == 575


def test_folder_value_starting_with_dash(tmp_path: Path, capsys) -> None:
    write(tmp_path / "-home-me-repo/s.jsonl", line("a", IN, o=1))
    code = token_use.main(
        ["--from", "2026-12-01", "--until", "2026-12-02", "--merged", "1",
         "--projects-dir", str(tmp_path), "--folder", "-home-me-repo"]
    )  # fmt: skip
    assert code == 0
    assert "per merged PR: 5" in capsys.readouterr().out


def test_other_agent_type_goes_under_other(tmp_path: Path) -> None:
    write(
        tmp_path / "s/subagents/agent-1.jsonl",
        line("a", IN, i=3),
        meta={"agentType": "Explore"},
    )
    roles, _ = token_use.read_usage(tmp_path, START, END)
    assert roles == {"other": token_use.Counts(input=3, transcripts=1)}


def test_two_messages_in_one_role_are_summed(tmp_path: Path) -> None:
    write(tmp_path / "s.jsonl", line("a", IN, i=1, o=2), line("b", IN, i=10, o=20))
    roles, _ = token_use.read_usage(tmp_path, START, END)
    assert roles["lead"] == token_use.Counts(input=11, output=22, transcripts=1)


def test_from_equal_to_until_exits_2(tmp_path: Path, capsys) -> None:
    (tmp_path / "p").mkdir()
    code = token_use.main(
        ["--from", "2026-12-01", "--until", "2026-12-01", "--merged", "1",
         "--projects-dir", str(tmp_path), "--folder", "p"]
    )  # fmt: skip
    assert code == 2


def test_step_agents_are_counted_per_transcript_and_as_orchestration(
    tmp_path: Path, capsys
) -> None:
    f = tmp_path / "p"
    write(f / "s.jsonl", line("a", IN, i=1000))
    for n, tokens in enumerate((100, 300)):
        write(
            f / f"s/subagents/workflows/run1/agent-{n}.jsonl",
            line(f"m{n}", IN, i=tokens),
            meta={"agentType": "gc-factory:step"},
        )
    args = ["--from", "2026-12-01", "--until", "2026-12-02", "--merged", "1"]
    args += ["--projects-dir", str(tmp_path), "--folder", "p"]
    token_use.main(args)
    out = capsys.readouterr().out.splitlines()
    [step] = [x for x in out if x.startswith("step ")]
    assert "transcripts 2  per transcript 200" in step
    [total] = [x for x in out if x.startswith("orchestration")]
    assert "step" in total and total.endswith("per merged PR: 1400")
    token_use.main([*args, "--json"])
    assert json.loads(capsys.readouterr().out)["roles"]["step"]["transcripts"] == 2


def test_a_transcript_with_no_usage_in_the_window_is_not_counted(
    tmp_path: Path,
) -> None:
    meta = {"agentType": "gc-factory:step"}
    write(tmp_path / "s/subagents/agent-1.jsonl", line("a", IN, i=5), meta=meta)
    write(
        tmp_path / "s/subagents/agent-2.jsonl",
        line("b", "2026-11-30T10:00:00Z", i=7),
        meta=meta,
    )
    write(
        tmp_path / "s/subagents/agent-3.jsonl",
        json.dumps({"type": "user", "timestamp": IN}),
        meta=meta,
    )
    roles, _ = token_use.read_usage(tmp_path, START, END)
    assert roles["step"].transcripts == 1
