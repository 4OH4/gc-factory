"""The word-count script: what each role reads on every dispatch, and how it changed against
the default branch (decision record 0052)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
import word_counts
from support import git, make_repo

pytestmark = pytest.mark.usefixtures("git_env")

BASE_COUNTS = {
    "templates/CLAUDE.md": 20,
    "agents/architect.md": 11,
    "agents/reviewer.md": 12,
    "agents/test-author.md": 13,
    "agents/worker.md": 14,
    "skills/lead-start/SKILL.md": 30,
}
NAMES = ["template", "architect", "reviewer", "test-author", "worker", "lead"]


def text(n: int) -> str:
    return " ".join(["word"] * n) + "\n"


def write(root: Path, path: str, n: int) -> None:
    (root / path).parent.mkdir(parents=True, exist_ok=True)
    (root / path).write_text(text(n), encoding="utf-8")


@pytest.fixture
def repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A clone whose origin/main holds the counted files, on a branch cut from it."""
    root = make_repo(tmp_path)
    for path, n in BASE_COUNTS.items():
        write(root, path, n)
    git("add", ".", cwd=root)
    git("commit", "--quiet", "-m", "counted files", cwd=root)
    git("push", "--quiet", "origin", "HEAD:main", cwd=root)
    git("fetch", "--quiet", "origin", cwd=root)
    git("checkout", "--quiet", "-b", "work", cwd=root)
    monkeypatch.chdir(root)
    return root


def run(capsys: pytest.CaptureFixture[str], *argv: str) -> tuple[int, list[str]]:
    code = word_counts.main(["--base", "origin/main", *argv])
    return code, capsys.readouterr().out.splitlines()


def commit(root: Path) -> None:
    git("add", ".", cwd=root)
    git("commit", "--quiet", "-m", "change", cwd=root)


def test_lead_rise_shows_and_other_lines_are_zero(repo, capsys):
    write(repo, "skills/lead-start/SKILL.md", 39)
    commit(repo)
    code, out = run(capsys)
    assert code == 0
    assert out[1:] == [
        f"{n} +0 ({BASE_COUNTS[p]} -> {BASE_COUNTS[p]})"
        if n != "lead"
        else "lead +9 (30 -> 39)"
        for n, p in zip(NAMES, BASE_COUNTS, strict=True)
    ]


def test_removed_words_show_as_a_negative_change(repo, capsys):
    write(repo, "agents/worker.md", 11)
    commit(repo)
    _, out = run(capsys)
    assert "worker -3 (14 -> 11)" in out


def test_template_change_leaves_every_role_line_at_zero(repo, capsys):
    write(repo, "templates/CLAUDE.md", 24)
    commit(repo)
    _, out = run(capsys)
    assert out[1] == "template +4 (20 -> 24)"
    assert all(" +0 " in line for line in out[2:])


def test_new_brief_appears_in_path_order(repo, capsys):
    write(repo, "agents/planner.md", 3)
    commit(repo)
    _, out = run(capsys)
    names = [line.split()[0] for line in out[1:]]
    assert names == [
        "template",
        "architect",
        "planner",
        "reviewer",
        "test-author",
        "worker",
        "lead",
    ]
    assert "planner +3 (0 -> 3)" in out


def test_deleted_brief_counts_to_zero(repo, capsys):
    git("rm", "--quiet", "agents/test-author.md", cwd=repo)
    commit(repo)
    _, out = run(capsys)
    assert "test-author -13 (13 -> 0)" in out


def test_base_moving_on_is_not_counted_against_the_branch(repo, capsys, tmp_path):
    other = tmp_path / "other"
    git("clone", "--quiet", str(tmp_path / "origin.git"), str(other), cwd=tmp_path)
    write(other, "agents/architect.md", 16)
    git("add", ".", cwd=other)
    git("commit", "--quiet", "-m", "later", cwd=other)
    git("push", "--quiet", "origin", "HEAD:main", cwd=other)
    git("fetch", "--quiet", "origin", cwd=repo)
    write(repo, "agents/worker.md", 15)
    commit(repo)
    _, out = run(capsys)
    assert "architect +0 (11 -> 11)" in out
    assert "worker +1 (14 -> 15)" in out


def test_uncommitted_edit_counts(repo, capsys):
    write(repo, "agents/reviewer.md", 14)
    _, out = run(capsys)
    assert "reviewer +2 (12 -> 14)" in out


def test_header_names_base_and_merge_base_and_order_is_fixed(repo, capsys):
    sha = git("merge-base", "origin/main", "HEAD", cwd=repo)
    short = git("rev-parse", "--short", sha, cwd=repo)
    _, out = run(capsys)
    assert out[0].startswith("Words each role reads on every dispatch, against ")
    assert f"origin/main at {short}" in out[0]
    assert [line.split()[0] for line in out[1:]] == NAMES


def test_words_are_whitespace_separated_pieces():
    assert word_counts.count_words("- **x**  y\n\tz") == 4


@pytest.mark.parametrize(
    ("path", "name"),
    [
        ("templates/CLAUDE.md", "template"),
        ("skills/lead-start/SKILL.md", "lead"),
        ("agents/worker.md", "worker"),
    ],
)
def test_role_name(path, name):
    assert word_counts.role_name(path) == name


def test_counted_paths_ignores_other_files():
    got = word_counts.counted_paths(
        ["agents/b.md", "agents/a.md", "agents/a.md", "agents/sub/c.md", "agents/x.txt"]
    )
    assert got == [
        "templates/CLAUDE.md",
        "agents/a.md",
        "agents/b.md",
        "skills/lead-start/SKILL.md",
    ]


def test_change_lines_treat_a_missing_file_as_zero():
    lines = word_counts.change_lines({"agents/a.md": "x y z"}, {"agents/b.md": "x y"})
    assert lines == [
        "template +0 (0 -> 0)",
        "a -3 (3 -> 0)",
        "b +2 (0 -> 2)",
        "lead +0 (0 -> 0)",
    ]


def test_unknown_base_exits_2_with_one_stderr_line(repo, capsys):
    code = word_counts.main(["--base", "origin/no-such-branch"])
    captured = capsys.readouterr()
    assert code == 2
    assert captured.out == ""
    assert len(captured.err.strip().splitlines()) == 1
    assert "origin/no-such-branch" in captured.err
    assert "Traceback" not in captured.err


def test_outside_a_git_repository_exits_2(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    assert word_counts.main([]) == 2
    assert capsys.readouterr().out == ""


def test_a_large_rise_still_exits_0(repo, capsys):
    for path in BASE_COUNTS:
        write(repo, path, 5000)
    commit(repo)
    code, out = run(capsys)
    assert code == 0
    assert all(re.search(r"\+\d+ \(", line) for line in out[1:])


def test_run_from_a_subfolder_gives_the_same_lines(repo, capsys, monkeypatch):
    write(repo, "agents/worker.md", 16)
    commit(repo)
    _, from_top = run(capsys)
    (repo / "tests").mkdir()
    monkeypatch.chdir(repo / "tests")
    _, from_sub = run(capsys)
    assert from_sub == from_top
    assert "worker +2 (14 -> 16)" in from_sub
