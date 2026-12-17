"""The `CLAUDE.md size` line of `gc-factory doctor`."""

from __future__ import annotations

from pathlib import Path

import pytest
from gc_factory import doctor, setup
from support import fixture_config

TEMPLATE_WORDS = len(
    (setup.TEMPLATES / "CLAUDE.md").read_text(encoding="utf-8").split()
)


def text_of(words: int) -> str:
    return " ".join(["word"] * words) + "\n"


def size_line(root: Path) -> list[doctor.Check]:
    checks = doctor.check_claude(root, fixture_config())
    return [c for c in checks if c.name == "CLAUDE.md size"]


@pytest.mark.parametrize(
    ("words", "status"),
    [(2500, doctor.OK), (3234, doctor.OK), (3300, doctor.WARN)],
)
def test_claude_size_is_ok_up_to_one_and_a_half_times_the_template(
    words: int, status: str
) -> None:
    check = doctor.claude_size(text_of(words), 2156)
    assert check.name == "CLAUDE.md size"
    assert check.status == status


def marked(words: int) -> str:
    return (
        "<!-- gc-factory:begin testing -->\n"
        + text_of(words)
        + "<!-- gc-factory:end testing -->\n"
    )


def test_the_detail_gives_total_words_project_words_and_the_template() -> None:
    # 1,000 marked words plus 8 for the four-word marker lines, and 1,500 of the project's own.
    detail = doctor.claude_size(marked(1000) + text_of(1500), 2156).detail
    assert detail.startswith(
        "2,508 words in all, 1,500 of them in project sections (the plugin's template: 2,156)"
    )


def test_factory_sections_do_not_count_as_project_words() -> None:
    detail = doctor.claude_size(marked(5000) + text_of(10), 2156).detail
    assert "10 of them in project sections" in detail


def test_check_claude_adds_the_line_for_a_project_claude_md(tmp_path: Path) -> None:
    config = fixture_config()
    (tmp_path / config.doc("claude")).write_text(
        text_of(int(TEMPLATE_WORDS * 1.5) + 50), encoding="utf-8"
    )
    line = size_line(tmp_path)
    assert [c.status for c in line] == [doctor.WARN]


def test_check_claude_reports_ok_for_a_modest_claude_md(tmp_path: Path) -> None:
    config = fixture_config()
    (tmp_path / config.doc("claude")).write_text(
        text_of(TEMPLATE_WORDS + 300), encoding="utf-8"
    )
    assert [c.status for c in size_line(tmp_path)] == [doctor.OK]


def test_no_claude_md_means_no_size_line(tmp_path: Path) -> None:
    assert size_line(tmp_path) == []


def test_the_status_compares_the_whole_file_not_only_project_sections() -> None:
    # Whole file 5,008+ words (over 3,234), project sections only 10: warn.
    assert doctor.claude_size(marked(5000) + text_of(10), 2156).status == doctor.WARN
    # Whole file 2,500, with 2,000 of it in project sections: ok.
    assert doctor.claude_size(marked(500) + text_of(2000), 2156).status == doctor.OK


def test_the_operating_notes_count_towards_the_size_and_are_named(
    tmp_path: Path,
) -> None:
    # Under one and a half times the template by itself, over it with the notes added.
    own = int(TEMPLATE_WORDS * 1.5) - 50
    config = fixture_config()
    (tmp_path / config.doc("claude")).write_text(text_of(own), encoding="utf-8")
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs/OPERATING.md").write_text(text_of(100), encoding="utf-8")
    (line,) = size_line(tmp_path)
    assert line.status == doctor.WARN
    assert line.detail == (
        f"{own + 100:,} words in all, 100 of them in docs/OPERATING.md and {own:,} in "
        f"project sections (the plugin's template: {TEMPLATE_WORDS:,}); every agent "
        "reads them on every dispatch"
    )
