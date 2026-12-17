"""Tests for `tier classify` on a local branch: local_changed_files, classify_local and
cmd_classify with a git ref (no network). Each test builds a temporary repository with a bare
`origin`; the `needs-human` label read is faked at `tier.gh_api`.

The rules come from tests/fixtures/project.toml (set by the autouse `project_config`).
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
from gc_factory import tier
from support import git, make_repo

F = tier.ChangedFile
SRC = "backend/src/app/a.py"
TESTS = "backend/tests/test_a.py"
PYPROJECT = "backend/pyproject.toml"
BRANCH = "task-12-x"


def lines(n: int, word: str = "x") -> str:
    return "".join(f"{word} {i}\n" for i in range(n))


def commit(root: Path, files: dict[str, str | bytes], message: str = "work") -> None:
    for name, content in files.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(content, bytes):
            path.write_bytes(content)
        else:
            path.write_text(content, encoding="utf-8")
        git("add", name, cwd=root)
    git("commit", "--quiet", "-m", message, cwd=root)


@pytest.fixture
def repo(tmp_path: Path, git_env: None, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A repository on branch `task-12-x`, level with origin/main, with no task labels."""
    root = make_repo(tmp_path)
    git("checkout", "--quiet", "-b", BRANCH, cwd=root)
    monkeypatch.chdir(root)
    monkeypatch.setattr(tier, "gh_api", lambda path, *a, **k: {"labels": []})
    return root


def output(capsys: pytest.CaptureFixture[str]) -> list[str]:
    return capsys.readouterr().out.splitlines()


def test_a_local_ref_prints_its_tier_and_size_as_a_pr_would(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    commit(repo, {SRC: lines(120), TESTS: lines(360)})
    base = git("rev-parse", "--short", "origin/main", cwd=repo)
    tier.cmd_classify("HEAD", label=False)
    out = output(capsys)
    assert out[0] == f"{BRANCH} (local, against origin/main at {base}): Tier A"
    assert out[1] == "  size: 120 of 400 source lines, 480 of 1500 lines in total"
    assert not [ln for ln in out if "merge blocked" in ln]
    assert out[-1] == (
        "  - local count: the gate counts the PR on GitHub, where a review can "
        "leave out a confirmed reformat"
    )


def test_a_local_ref_over_the_source_limit_is_blocked_as_a_pr_is(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    commit(repo, {SRC: lines(450)})
    tier.cmd_classify("HEAD", label=False)
    assert "  ! merge blocked: 450 source lines added (limit 400): split it" in output(
        capsys
    )


def test_removed_lines_count_only_towards_the_total(repo: Path) -> None:
    git("checkout", "--quiet", "main", cwd=repo)
    commit(repo, {SRC: lines(600)})
    git("push", "--quiet", "origin", "HEAD:main", cwd=repo)
    git("fetch", "--quiet", "origin", cwd=repo)
    git("checkout", "--quiet", "-B", BRANCH, "origin/main", cwd=repo)
    commit(repo, {SRC: lines(50, "y")})
    result, _ = tier.classify_local("HEAD", cwd=repo)
    assert result.size == tier.SizeCount(50, 650)


def test_a_rename_is_one_file_with_its_previous_path(repo: Path) -> None:
    commit(repo, {"scripts/a.py": lines(30)})
    git("push", "--quiet", "origin", "HEAD:main", cwd=repo)
    git("fetch", "--quiet", "origin", cwd=repo)
    git("mv", "scripts/a.py", "scripts/b.py", cwd=repo)
    (repo / "scripts/b.py").write_text(lines(27) + lines(3, "z"), encoding="utf-8")
    git("add", "scripts/b.py", cwd=repo)
    git("commit", "--quiet", "-m", "rename", cwd=repo)
    files = tier.local_changed_files("origin/main", "HEAD", cwd=repo)
    assert [(f.path, f.previous_path) for f in files] == [
        ("scripts/b.py", "scripts/a.py")
    ]


def test_a_binary_file_counts_no_changes(repo: Path) -> None:
    commit(repo, {"assets/logo.bin": b"\x00\x01\x02\x00" * 100})
    files = tier.local_changed_files("origin/main", "HEAD", cwd=repo)
    assert [(f.path, f.changes, f.added) for f in files] == [
        ("assets/logo.bin", 0, True)
    ]


def test_paths_are_relative_to_the_top_folder_from_a_subfolder(repo: Path) -> None:
    commit(repo, {SRC: lines(5)})
    files = tier.local_changed_files("origin/main", "HEAD", cwd=repo / "backend")
    assert [f.path for f in files] == [SRC]


def test_a_removed_file_is_marked_removed(repo: Path) -> None:
    git("rm", "--quiet", "README.md", cwd=repo)
    git("commit", "--quiet", "-m", "rm", cwd=repo)
    (f,) = tier.local_changed_files("origin/main", "HEAD", cwd=repo)
    assert (f.path, f.removed, f.deletions) == ("README.md", True, 1)


def test_a_workflow_change_is_tier_c(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    commit(repo, {".github/workflows/ci.yml": "name: ci\n"})
    tier.cmd_classify("HEAD", label=False)
    out = output(capsys)
    assert ": Tier C" in out[0]
    assert "  - touches .github/workflows/ci.yml" in out


def test_a_tool_table_in_a_split_toml_file_carries_the_same_risk_as_for_a_pr(
    repo: Path,
) -> None:
    commit(repo, {PYPROJECT: "[project]\nname = 'a'\n"})
    git("push", "--quiet", "origin", "HEAD:main", cwd=repo)
    git("fetch", "--quiet", "origin", cwd=repo)
    text = "[project]\nname = 'a'\n[tool.ruff]\nline-length = 99\n"
    commit(repo, {PYPROJECT: text})
    result, _ = tier.classify_local("HEAD", cwd=repo)
    patch = git("diff", "origin/main", "HEAD", "--", PYPROJECT, cwd=repo)
    expected = tier.classify([F(PYPROJECT, 2, patch=patch, text=text)], False)
    assert result.tier == "C"
    assert expected.reasons[0] in result.reasons
    assert "[tool.*] table" in expected.reasons[0]


@pytest.mark.parametrize("change", ["symlink", "edit"])
def test_the_operating_notes_are_judged_by_their_mode_on_the_branch(
    repo: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
    change: str,
) -> None:
    notes = repo / "docs/OPERATING.md"
    commit(repo, {"docs/OPERATING.md": "# Operating notes\n", "docs/notes.md": "x\n"})
    git("push", "--quiet", "origin", "HEAD:main", cwd=repo)
    git("fetch", "--quiet", "origin", cwd=repo)
    if change == "symlink":
        notes.unlink()
        notes.symlink_to("notes.md")
        git("add", "docs/OPERATING.md", cwd=repo)
        git("commit", "--quiet", "-m", "link", cwd=repo)
    else:
        commit(repo, {"docs/OPERATING.md": "# Operating notes\n\nResume with make.\n"})
    monkeypatch.chdir(repo / "docs")  # git reads paths from the current folder
    tier.cmd_classify(BRANCH, label=False)
    out = output(capsys)
    if change == "symlink":
        assert out[0].endswith(": Tier C")
        assert (
            "  - docs/OPERATING.md: not a regular file at the head (a symlink, or a path "
            "through one), so the notes could come from a file the gate doesn't hold"
        ) in out
    else:
        assert out[0].endswith(": Tier B")
        assert (
            "  - touches docs/OPERATING.md (Tier B: operating notes, in every agent's "
            "context: check each change against CLAUDE.md)"
        ) in out


def test_a_binary_operating_notes_file_is_tier_c_as_on_github(repo: Path) -> None:
    commit(repo, {"docs/OPERATING.md": b"# Operating notes\n\x00\x01\n"})
    result, _ = tier.classify_local("HEAD", cwd=repo)
    assert result.tier == "C"
    assert (
        "docs/OPERATING.md: not readable, so no way to check it for imports"
        in result.reasons
    )


def test_a_branch_whose_task_needs_a_human_is_tier_c(
    repo: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    asked: list[str] = []

    def gh_api(path: str, *extra: str, **kw: Any) -> Any:
        asked.append(path)
        return {"labels": [{"name": "needs-human"}]}

    monkeypatch.setattr(tier, "gh_api", gh_api)
    commit(repo, {"docs/x.md": "x\n"})
    result, _ = tier.classify_local("HEAD", cwd=repo)
    assert result.tier == "C"
    assert result.reasons[0] == "needs-human PR or task"
    assert asked == ["issues/12"]


def test_a_branch_with_no_task_id_reads_no_task(
    repo: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    asked: list[str] = []
    monkeypatch.setattr(
        tier, "gh_api", lambda path, *a, **k: asked.append(path) or {"labels": []}
    )
    git("checkout", "--quiet", "-b", "scratch", cwd=repo)
    commit(repo, {"docs/x.md": "x\n"})
    result, _ = tier.classify_local("HEAD", cwd=repo)
    assert asked == []
    assert "needs-human PR or task" not in result.reasons


def test_only_the_branchs_own_changes_count_when_origin_has_moved_on(
    repo: Path,
) -> None:
    git("checkout", "--quiet", "main", cwd=repo)
    commit(repo, {"backend/src/app/b.py": lines(500)})
    git("push", "--quiet", "origin", "HEAD:main", cwd=repo)
    git("fetch", "--quiet", "origin", cwd=repo)
    base = git("rev-parse", "origin/main", cwd=repo)
    git("checkout", "--quiet", "-B", BRANCH, "origin/main", cwd=repo)
    git("branch", "--quiet", "-f", "main", "HEAD~1", cwd=repo)  # local main left behind
    commit(repo, {SRC: lines(10)})
    git("checkout", "--quiet", "-b", "other", base, cwd=repo)
    commit(repo, {"backend/src/app/c.py": lines(300)})
    git("push", "--quiet", "origin", "HEAD:main", cwd=repo)
    git("checkout", "--quiet", BRANCH, cwd=repo)
    result, sha = tier.classify_local("HEAD", cwd=repo)
    assert result.size == tier.SizeCount(10, 10)
    assert sha == base
    assert sha != git("rev-parse", "origin/main", cwd=repo)


def test_the_base_follows_origin_after_a_fetch_not_the_last_one_fetched(
    repo: Path,
) -> None:
    commit(repo, {SRC: lines(10)})
    head = git("rev-parse", "HEAD", cwd=repo)
    stale = git("rev-parse", "origin/main", cwd=repo)
    git("push", "--quiet", "origin", "HEAD:main", cwd=repo)
    # some gits update the tracking ref on a push, some don't: make it stale either way
    git("update-ref", "refs/remotes/origin/main", stale, cwd=repo)
    assert git("rev-parse", "origin/main", cwd=repo) != head
    result, sha = tier.classify_local("HEAD", cwd=repo)
    assert sha == head
    assert result.size == tier.SizeCount(0, 0)


def test_a_fetch_that_times_out_warns_and_uses_the_last_fetch(
    repo: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    real = tier.config_mod.git

    def git_with_hung_fetch(*args: str, **kw: Any) -> Any:
        if args[0] == "fetch":
            raise tier.subprocess.TimeoutExpired(["git", *args], 1)
        return real(*args, **kw)

    monkeypatch.setattr(tier.config_mod, "git", git_with_hung_fetch)
    commit(repo, {SRC: lines(10)})
    result, _ = tier.classify_local("HEAD", cwd=repo)
    assert result.size == tier.SizeCount(10, 10)
    assert "could not fetch origin/main" in capsys.readouterr().err


def test_a_change_outside_the_tool_tables_of_a_split_toml_file_is_not_tier_c(
    repo: Path,
) -> None:
    before = "[tool.ruff]\nline-length = 99\n\n[project]\nversion = '1'\n"
    commit(repo, {PYPROJECT: before})
    git("push", "--quiet", "origin", "HEAD:main", cwd=repo)
    git("fetch", "--quiet", "origin", cwd=repo)
    commit(repo, {PYPROJECT: before.replace("'1'", "'2'")})
    result, _ = tier.classify_local("HEAD", cwd=repo)
    assert not any("[tool.*]" in reason for reason in result.reasons)
    assert result.tier != "C"


def test_the_local_result_equals_classify_on_the_files_github_would_give(
    repo: Path,
) -> None:
    commit(
        repo,
        {
            SRC: lines(40),
            TESTS: lines(70),
            "docs/y.md": "y\n",
            "backend/uv.lock": "l\n",
        },
    )
    result, _ = tier.classify_local("HEAD", cwd=repo)
    gh_files = [
        F(SRC, 40, deletions=0, added=True),
        F(TESTS, 70, deletions=0, added=True),
        F("docs/y.md", 1, deletions=0, added=True),
        F("backend/uv.lock", 1, deletions=0, added=True),
    ]
    expected = tier.classify(gh_files, False)
    assert (result.tier, result.reasons, result.size, result.blocks) == (
        expected.tier,
        expected.reasons,
        expected.size,
        expected.blocks,
    )


def test_a_number_is_read_as_a_pr(monkeypatch: pytest.MonkeyPatch) -> None:
    class Read(Exception):
        pass

    def fetch_pr(number: int) -> Any:
        raise Read(number)

    monkeypatch.setattr(tier, "fetch_pr", fetch_pr)
    with pytest.raises(Read) as caught:
        tier.cmd_classify("213", label=False)
    assert caught.value.args == (213,)


def test_label_with_a_ref_is_refused_and_sets_no_label(
    repo: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setattr(
        tier, "set_tier_label", lambda *a: pytest.fail("a label was set")
    )
    with pytest.raises(SystemExit) as caught:
        tier.main(["classify", "HEAD", "--label"])
    assert caught.value.code not in (0, None)
    assert (
        "--label needs a PR number" in f"{caught.value.code}{capsys.readouterr().err}"
    )


def test_a_ref_git_cannot_resolve_is_one_error_line(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    with pytest.raises(SystemExit) as caught:
        tier.main(["classify", "no-such-ref"])
    assert caught.value.code not in (0, None)
    message = f"{caught.value.code}{capsys.readouterr().err}".strip()
    assert "no-such-ref" in message
    assert len(message.splitlines()) == 1


def test_tier_module_defines_each_function_once():
    """A second top-level def of the same name silently shadows the first."""
    import ast
    from pathlib import Path

    from gc_factory import tier

    tree = ast.parse(Path(tier.__file__).read_text())
    names = [n.name for n in tree.body if isinstance(n, ast.FunctionDef)]
    assert sorted({n for n in names if names.count(n) > 1}) == []
