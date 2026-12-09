"""A change to .factory/config.toml is a question for the owner, in a PR of its own (#110).

`classify` blocks a settings PR that carries unrelated files, `queue_stage` sends it to
`rework`, and `tier queue` marks a settings PR with nothing else as a `question`. No network.
"""

from __future__ import annotations

import json
from typing import Any

import pytest
from gc_factory import tier
from support import fixture_config
from test_tier_queue import (
    HEAD_SHA,
    Recorded,
    delivery,
    review,
    run_queue,
    serve,
)

F = tier.ChangedFile
CONFIG = ".factory/config.toml"
ENTRY = "docs/narrative/2026-12-08-early-project-off.md"
RECORD = "docs/adr/0050-early-project-off.md"
MIXED = [F(CONFIG, 2), F("CLAUDE.md", 3), F("docs/AUTOMATION.md", 4)]
CHANGES_CONFIG = "changes .factory/config.toml alongside other work"


def classified(*files: Any) -> Any:
    return tier.classify(list(files), False)


def test_config_alone_is_tier_c_with_no_block_and_is_a_settings_change() -> None:
    result = classified(F(CONFIG, 2))
    assert result.tier == "C"
    assert result.blocks == []
    assert result.settings_change and result.settings_mix == []


def test_narrative_entry_and_decision_record_beside_the_config_are_related() -> None:
    result = classified(F(CONFIG, 2), F(ENTRY, 9), F(RECORD, 30))
    assert result.blocks == [] and result.settings_mix == []


def test_a_narrative_at_a_configured_path_is_related() -> None:
    tier.use_config(fixture_config(docs__narrative="history/NARRATIVE.md"))
    result = classified(F(CONFIG, 2), F("history/NARRATIVE.md", 5))
    assert result.settings_change and result.settings_mix == []


def test_unrelated_files_beside_the_config_are_blocked_and_the_tier_is_unchanged() -> (
    None
):
    mixed, plain = classified(*MIXED), classified(*MIXED[1:])
    assert mixed.tier == "C" and mixed.reasons[-2:] == plain.reasons[-2:]
    assert mixed.settings_mix == ["CLAUDE.md", "docs/AUTOMATION.md"]
    [block] = mixed.blocks
    assert block.startswith(CHANGES_CONFIG)
    assert "CLAUDE.md, docs/AUTOMATION.md" in block


def test_the_pr_that_adds_the_config_is_not_a_settings_pr() -> None:
    config = F(CONFIG, 40)
    config.added = True
    result = classified(
        config, F("CLAUDE.md", 9), F("docs/AUTOMATION.md", 90), F(".github/ci.yml", 20)
    )
    assert not result.settings_change and result.blocks == []


def test_renaming_the_config_counts_and_names_the_new_path() -> None:
    result = classified(
        F(".factory/old.toml", 0, previous_path=CONFIG), F("src/app.py", 5)
    )
    assert result.settings_mix == [".factory/old.toml", "src/app.py"]
    assert any(".factory/old.toml" in b and "src/app.py" in b for b in result.blocks)


def test_a_pr_without_the_config_has_no_settings_fields_set() -> None:
    result = classified(F("docs/x.md", 4))
    assert not result.settings_change and result.settings_mix == []
    assert result.blocks == []


def test_fetch_files_marks_a_file_the_pr_adds(monkeypatch: pytest.MonkeyPatch) -> None:
    listing = [
        {"filename": CONFIG, "additions": 5, "deletions": 0, "status": "added"},
        {"filename": "a.md", "additions": 1, "deletions": 1, "status": "modified"},
    ]
    monkeypatch.setattr(tier, "gh_api", lambda *a, **k: listing)
    assert [f.added for f in tier.fetch_files(7)] == [True, False]


@pytest.mark.parametrize("mixed", [False, True])
def test_classify_prints_the_block_for_a_mix_and_the_note_for_a_lone_change(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], mixed: bool
) -> None:
    serve(monkeypatch, Recorded(301))
    files = MIXED if mixed else [F(CONFIG, 2)]
    monkeypatch.setattr(tier, "fetch_files", lambda n: files)
    tier.main(["classify", "301"])
    out = capsys.readouterr().out
    assert ("! merge blocked: " + CHANGES_CONFIG in out) is mixed
    assert ("  - settings change: a question for the owner." in out) is not mixed


# --- tier queue ------------------------------------------------------------------------


def queue_record(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    files: list[Any],
    **kwargs: Any,
) -> tuple[dict[str, Any], str]:
    rec = Recorded(301, comments=[review(HEAD_SHA), delivery(HEAD_SHA)], **kwargs)
    serve(monkeypatch, rec)
    monkeypatch.setattr(tier, "fetch_files", lambda n: files)
    text = run_queue(capsys)
    [record] = json.loads(run_queue(capsys, "--json"))
    return record, text


def test_a_mixed_settings_pr_is_rework_and_not_merge_now(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    record, _ = queue_record(monkeypatch, capsys, MIXED)
    assert record["stage"] == "rework"
    assert record["merge_now"] is False and record["question"] is False


def test_hold_wins_over_the_settings_mix(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    record, _ = queue_record(monkeypatch, capsys, MIXED, labels=("hold",))
    assert record["stage"] == "held"


def test_a_settings_pr_with_only_its_entry_is_a_question_awaiting_the_owner(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    record, text = queue_record(monkeypatch, capsys, [F(CONFIG, 2), F(ENTRY, 9)])
    assert record["stage"] == "awaiting-owner" and record["question"] is True
    assert "  question" in text.split("awaiting-owner")[1]


def test_another_tier_c_pr_is_not_a_question(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    record, text = queue_record(monkeypatch, capsys, [F("scripts/x.py", 4)])
    assert record["stage"] == "awaiting-owner" and record["question"] is False
    assert "question" not in text


def test_a_mixed_settings_pr_in_rework_carries_the_merge_block_as_a_note(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    record, text = queue_record(monkeypatch, capsys, MIXED)
    [block] = classified(*MIXED).blocks
    assert record["stage"] == "rework"
    assert [n for n in record["notes"] if block in n] != []
    assert any(ln.lstrip().startswith("! ") and block in ln for ln in text.splitlines())
