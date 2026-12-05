"""Tests for gc_factory.narrative: folding narrative entry files into the narrative (no
network, no git beyond a temporary `git init`)."""

from __future__ import annotations

from pathlib import Path

import pytest
from gc_factory import narrative
from support import git

OLD = "# Narrative\n\n## 2026-12-01: Older\n\nOlder text."
A = "## 2026-12-07: A\n\nText of a.\n"
B = "## 2026-12-08: B\n\nText of b.\n\n"


@pytest.fixture
def project(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A temporary checkout with a narrative ending in an older entry, and two entries."""
    git("init", "--quiet", cwd=tmp_path)
    (tmp_path / "docs" / "narrative").mkdir(parents=True)
    (tmp_path / "docs" / "PROJECT_NARRATIVE.md").write_text(
        OLD + "\n", encoding="utf-8"
    )
    (tmp_path / "docs" / "narrative" / "2026-12-08-b.md").write_text(
        B, encoding="utf-8"
    )
    (tmp_path / "docs" / "narrative" / "2026-12-07-a.md").write_text(
        A, encoding="utf-8"
    )
    monkeypatch.chdir(tmp_path)
    return tmp_path


def entries(root: Path) -> list[str]:
    folder = root / "docs" / "narrative"
    return sorted(p.name for p in folder.glob("*")) if folder.exists() else []


def test_fold_appends_entries_in_name_order_and_deletes_the_files(
    project: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    narrative.main(["fold"])
    text = (project / "docs" / "PROJECT_NARRATIVE.md").read_text(encoding="utf-8")
    assert text == (
        f"{OLD}\n\n## 2026-12-07: A\n\nText of a.\n\n## 2026-12-08: B\n\nText of b.\n"
    )
    assert entries(project) == []
    out = capsys.readouterr().out
    assert "folded 2 entries into docs/PROJECT_NARRATIVE.md" in out
    assert out.index("2026-12-07-a.md") < out.index("2026-12-08-b.md")


def test_dry_run_names_the_files_in_order_and_changes_nothing(
    project: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    before = (project / "docs" / "PROJECT_NARRATIVE.md").read_text(encoding="utf-8")
    narrative.main(["fold", "--dry-run"])
    out = capsys.readouterr().out
    assert out.index("2026-12-07-a.md") < out.index("2026-12-08-b.md")
    assert (project / "docs" / "PROJECT_NARRATIVE.md").read_text(
        encoding="utf-8"
    ) == before
    assert entries(project) == ["2026-12-07-a.md", "2026-12-08-b.md"]


def test_no_entries_folder_means_nothing_to_fold(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    git("init", "--quiet", cwd=tmp_path)
    monkeypatch.chdir(tmp_path)
    narrative.main(["fold"])
    assert "no narrative entries to fold" in capsys.readouterr().out


@pytest.mark.parametrize(
    ("name", "text", "reason"),
    [
        ("notes.md", "## 2026-12-09: N\n\nx\n", "notes.md"),
        ("2026-12-09-c.md", "\n\nNo heading here.\n", "2026-12-09-c.md"),
    ],
)
def test_a_bad_entry_refuses_the_whole_fold(
    project: Path,
    capsys: pytest.CaptureFixture[str],
    name: str,
    text: str,
    reason: str,
) -> None:
    (project / "docs" / "narrative" / name).write_text(text, encoding="utf-8")
    before = (project / "docs" / "PROJECT_NARRATIVE.md").read_text(encoding="utf-8")
    with pytest.raises(SystemExit) as exc:
        narrative.main(["fold"])
    assert exc.value.code == 1
    assert reason in capsys.readouterr().out
    assert (project / "docs" / "PROJECT_NARRATIVE.md").read_text(
        encoding="utf-8"
    ) == before
    assert len(entries(project)) == 3


def test_a_narrative_without_a_final_newline_gets_a_blank_line_first(
    project: Path,
) -> None:
    path = project / "docs" / "PROJECT_NARRATIVE.md"
    path.write_text(OLD, encoding="utf-8")
    narrative.main(["fold"])
    assert path.read_text(encoding="utf-8").startswith(f"{OLD}\n\n## 2026-12-07: A\n")


def test_fold_reads_and_writes_the_configured_paths(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    git("init", "--quiet", cwd=tmp_path)
    (tmp_path / ".factory").mkdir()
    (tmp_path / ".factory" / "config.toml").write_text(
        '[docs]\nnarrative_entries = "history/entries"\n'
        'narrative = "history/NARRATIVE.md"\n',
        encoding="utf-8",
    )
    (tmp_path / "history" / "entries").mkdir(parents=True)
    (tmp_path / "history" / "NARRATIVE.md").write_text(OLD + "\n", encoding="utf-8")
    (tmp_path / "history" / "entries" / "2026-12-07-a.md").write_text(
        A, encoding="utf-8"
    )
    monkeypatch.chdir(tmp_path)
    narrative.main(["fold"])
    text = (tmp_path / "history" / "NARRATIVE.md").read_text(encoding="utf-8")
    assert text.endswith("## 2026-12-07: A\n\nText of a.\n")
    assert not (tmp_path / "history" / "entries" / "2026-12-07-a.md").exists()
