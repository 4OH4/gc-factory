"""Tests for gc_factory.context: reading the session's context size, offline."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

import pytest
from gc_factory import context


def turn(tokens: int, **extra: Any) -> str:
    usage = {
        "input_tokens": 1,
        "cache_read_input_tokens": tokens,
        "cache_creation_input_tokens": 9,
    }
    return json.dumps({"type": "assistant", "message": {"usage": usage}, **extra})


def transcript(tmp_path: Path, *lines: str) -> Path:
    path = tmp_path / "session.jsonl"
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


def test_the_last_main_session_turn_gives_the_size(tmp_path: Path) -> None:
    path = transcript(tmp_path, turn(100), turn(200), "not json", '{"type": "user"}')
    assert context.context_tokens(path) == 210


def test_a_subagent_turn_does_not_count(tmp_path: Path) -> None:
    path = transcript(tmp_path, turn(100), turn(900, isSidechain=True))
    assert context.context_tokens(path) == 110


def test_a_transcript_with_no_turns_gives_no_size(tmp_path: Path) -> None:
    assert (
        context.context_tokens(transcript(tmp_path, "[1]", '{"message": "x"}')) is None
    )


def test_the_folder_name_replaces_every_non_alphanumeric(tmp_path: Path) -> None:
    found = context.transcript_dir(Path("/home/a/my-app.x"), tmp_path)
    assert found == tmp_path / "-home-a-my-app-x"


def test_the_newest_transcript_is_the_one_read(tmp_path: Path) -> None:
    old = tmp_path / "old.jsonl"
    new = tmp_path / "new.jsonl"
    old.write_text("", encoding="utf-8")
    new.write_text("", encoding="utf-8")
    os.utime(old, (1, 1))
    assert context.latest_transcript(tmp_path) == new
    assert context.latest_transcript(tmp_path / "missing") is None


@pytest.mark.parametrize(
    ("tokens", "expected"),
    [
        (149_999, "ok: below 150k"),
        (150_000, "checkpoint: rewrite the handoff note, then carry on"),
        (None, "context unavailable"),
    ],
)
def test_the_report_says_what_to_do(tokens: int | None, expected: str) -> None:
    assert expected in context.report(tokens)


@pytest.mark.parametrize(
    ("tokens", "expected"),
    [(79_999, "ok: below 80k"), (80_000, "checkpoint: rewrite the handoff note")],
)
def test_the_checkpoint_threshold_can_be_set(tokens: int, expected: str) -> None:
    assert expected in context.report(tokens, restart_at=80_000)


def test_main_reads_the_folders_newest_transcript(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = Path("/work/my-app")
    sessions = tmp_path / "-work-my-app"
    sessions.mkdir()
    (sessions / "s.jsonl").write_text(turn(95_000), encoding="utf-8")
    # transcript_dir's default folder is bound at import, so point it at the test folder.
    real = context.transcript_dir
    monkeypatch.setattr(context, "transcript_dir", lambda f: real(f, tmp_path))
    context.main(folder, restart_at=90_000)
    assert capsys.readouterr().out == (
        "context: 95k tokens\ncheckpoint: rewrite the handoff note, then carry on\n"
    )


def test_main_with_no_transcript_says_unavailable(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(context, "transcript_dir", lambda f: tmp_path / "none")
    context.main(Path("/work/my-app"))
    assert capsys.readouterr().out.startswith("context unavailable")
