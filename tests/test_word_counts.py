"""The word-count file: what each role reads on every dispatch, kept in step with the files."""

from __future__ import annotations

import shutil
import tomllib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
COUNTS = Path(__file__).resolve().parent / "word_counts.toml"
TEMPLATE = "templates/CLAUDE.md"
LEAD = "skills/lead-start/SKILL.md"
HEADER = """# Words each role reads on every dispatch: its brief, plus the CLAUDE.md template, which every
# agent also reads. tests/test_word_counts.py fails when a count here and its file disagree.
# A PR that raises a count says why in its PR (decision record 0043).
"""


def words(root: Path, file: str) -> int:
    return len((root / file).read_text(encoding="utf-8").split())


def counted_files(root: Path) -> list[str]:
    briefs = sorted(
        p.relative_to(root).as_posix() for p in (root / "agents").glob("*.md")
    )
    return [*briefs, LEAD]


def role_name(file: str) -> str:
    return "lead" if file == LEAD else Path(file).stem


def expected_file(root: Path) -> str:
    template = words(root, TEMPLATE)
    out = [HEADER, f'template = {{ file = "{TEMPLATE}", words = {template} }}\n']
    for file in counted_files(root):
        n = words(root, file)
        out.append(
            f'\n[roles.{role_name(file)}]\nfile = "{file}"\nwords = {n}\ntotal = {n + template}\n'
        )
    return "".join(out)


def mismatches(root: Path, recorded: dict) -> list[str]:
    found = []
    template = words(root, TEMPLATE)
    if recorded.get("template", {}).get("words") != template:
        found.append(
            f"{TEMPLATE}: recorded {recorded.get('template')}, actual {template}"
        )
    roles = recorded.get("roles", {})
    for file in counted_files(root):
        entry = roles.get(role_name(file))
        if entry is None:
            found.append(f"{file}: no entry in the word-count file")
            continue
        n = words(root, file)
        if entry.get("file") != file:
            found.append(f"{file}: file recorded {entry.get('file')}")
        if entry.get("words") != n:
            found.append(f"{file}: words recorded {entry.get('words')}, actual {n}")
        if entry.get("total") != n + template:
            found.append(
                f"{file}: total recorded {entry.get('total')}, actual {n + template}"
            )
    listed = {role_name(f) for f in counted_files(root)}
    found += [f"roles.{name}: no such brief" for name in roles if name not in listed]
    return found


@pytest.fixture
def copy(tmp_path: Path) -> Path:
    """A copy of the counted files, so a test can edit one."""
    for file in [*counted_files(ROOT), TEMPLATE]:
        (tmp_path / file).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(ROOT / file, tmp_path / file)
    return tmp_path


def recorded_for(root: Path) -> dict:
    return tomllib.loads(expected_file(root))


def append_word(root: Path, file: str) -> None:
    with (root / file).open("a", encoding="utf-8") as f:
        f.write(" extra")


def test_the_recorded_counts_match_the_files() -> None:
    assert COUNTS.exists(), (
        "tests/word_counts.toml is missing; it should read:\n" + expected_file(ROOT)
    )
    found = mismatches(ROOT, tomllib.loads(COUNTS.read_text(encoding="utf-8")))
    assert not found, (
        "\n".join(found) + "\n\nThe file should read:\n" + expected_file(ROOT)
    )


def test_one_word_added_to_a_brief_raises_its_words_and_total_by_one(
    copy: Path,
) -> None:
    before = recorded_for(copy)
    append_word(copy, "agents/worker.md")
    found = mismatches(copy, before)
    assert len(found) == 2 and all("agents/worker.md" in line for line in found)
    after = tomllib.loads(expected_file(copy))["roles"]["worker"]
    old = before["roles"]["worker"]
    assert (after["words"], after["total"]) == (old["words"] + 1, old["total"] + 1)
    assert f"words = {old['words'] + 1}" in expected_file(copy)


def test_one_word_added_to_the_template_raises_every_total_by_one(copy: Path) -> None:
    before = recorded_for(copy)
    append_word(copy, TEMPLATE)
    after = recorded_for(copy)
    assert after["template"]["words"] == before["template"]["words"] + 1
    for name, entry in before["roles"].items():
        assert after["roles"][name]["words"] == entry["words"]
        assert after["roles"][name]["total"] == entry["total"] + 1
    assert mismatches(copy, before)


def test_a_new_brief_with_no_entry_is_named(copy: Path) -> None:
    before = recorded_for(copy)
    (copy / "agents" / "planner.md").write_text("A new brief.\n", encoding="utf-8")
    assert any("agents/planner.md" in line for line in mismatches(copy, before))


def test_counted_files_are_the_briefs_then_the_lead_start_skill() -> None:
    files = counted_files(ROOT)
    assert files[-1] == LEAD
    assert files[:-1] == sorted(
        f"agents/{p.name}" for p in (ROOT / "agents").glob("*.md")
    )
    assert "agents/worker.md" in files


def test_an_unchanged_copy_has_no_mismatches(copy: Path) -> None:
    assert mismatches(copy, recorded_for(copy)) == []


def test_an_entry_naming_the_wrong_file_is_reported(copy: Path) -> None:
    recorded = recorded_for(copy)
    recorded["roles"]["worker"]["file"] = "agents/other.md"
    found = mismatches(copy, recorded)
    assert len(found) == 1 and "agents/worker.md" in found[0]
