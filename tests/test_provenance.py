"""Tests for gc_factory.provenance: whether the running code sits in a git checkout of the
project it acts on (decision record 0059). Each test builds its own repositories and passes
the code folder and current directory explicitly; no network."""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

import pytest
from gc_factory import provenance
from support import checkout_refusal, git, make_repo

PROJECT = "acme/widget"
SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"


def top_of(folder: Path) -> Path:
    return Path(git("rev-parse", "--show-toplevel", cwd=folder))


def code_in(top: Path) -> Path:
    """A code folder inside `top`, where the plugin's scripts would sit."""
    code = top / "scripts" / "gc_factory"
    code.mkdir(parents=True, exist_ok=True)
    return code


def new_repo(path: Path, **remotes: str) -> Path:
    git("init", "-q", str(path), cwd=path.parent)
    for name, url in remotes.items():
        git("remote", "add", name, url, cwd=path)
    return path


def assert_same(found: Path | None, expected: Path) -> None:
    assert found is not None
    assert Path(found).resolve() == expected.resolve()


@pytest.mark.parametrize(
    ("code_at", "cwd_at", "expected"),
    [
        ("main", "main", "main"),
        ("main", "worktree", "main"),
        ("worktree", "main", "worktree"),
    ],
)
def test_a_checkout_sharing_the_current_directorys_git_folder_is_the_project(
    tmp_path: Path, git_env: None, code_at: str, cwd_at: str, expected: str
) -> None:
    main = make_repo(tmp_path)
    git("worktree", "add", "-q", "-b", "x", ".claude/worktrees/x", cwd=main)
    tops = {"main": top_of(main), "worktree": top_of(main / ".claude/worktrees/x")}
    found = provenance.checkout_of_project(
        code_in(tops[code_at]), PROJECT, tops[cwd_at]
    )
    assert_same(found, tops[expected])


@pytest.mark.parametrize(
    ("remotes", "repo", "matched"),
    [
        ({"origin": "git@github.com:Acme/Widget.git"}, PROJECT, True),
        ({"origin": "https://github.com/acme/widget/"}, PROJECT, True),
        ({"origin": "https://github.com/acme/widget.git"}, PROJECT, True),
        ({"origin": "ssh://git@github.com/acme/widget.git/"}, "Acme/WIDGET", True),
        (
            {
                "origin": "https://github.com/other/thing",
                "upstream": "git@github.com:acme/widget",
            },
            PROJECT,
            True,
        ),
        ({"origin": "https://github.com/acme/widget-extra"}, PROJECT, False),
        ({"origin": "https://github.com/other/widget.git"}, PROJECT, False),
        ({"origin": "https://gitlab.example/acme/widget.git"}, PROJECT, False),
        ({}, PROJECT, False),
    ],
)
def test_a_separate_clone_is_the_project_when_a_remote_names_its_repository(
    tmp_path: Path,
    git_env: None,
    remotes: dict[str, str],
    repo: str,
    matched: bool,
) -> None:
    clone = new_repo(tmp_path / "clone", **remotes)
    elsewhere = new_repo(tmp_path / "unrelated")
    found = provenance.checkout_of_project(code_in(clone), repo, elsewhere)
    if matched:
        assert_same(found, top_of(clone))
    else:
        assert found is None


@pytest.mark.parametrize("cwd_in", ["project", "no-work-tree"])
def test_code_outside_any_work_tree_is_never_a_checkout(
    tmp_path: Path, git_env: None, cwd_in: str
) -> None:
    installed = tmp_path / "plugins" / "cache" / "gc-factory" / "gc-factory" / "1.0.0"
    code = installed / "scripts" / "gc_factory"
    code.mkdir(parents=True)
    project = new_repo(tmp_path / "project", origin=f"https://github.com/{PROJECT}.git")
    outside = tmp_path / "outside"
    outside.mkdir()
    cwd = project if cwd_in == "project" else outside
    assert provenance.checkout_of_project(code, PROJECT, cwd) is None


@pytest.mark.parametrize("variables", [("GIT_DIR",), ("GIT_DIR", "GIT_WORK_TREE")])
def test_git_location_variables_do_not_make_installed_code_a_checkout(
    tmp_path: Path,
    git_env: None,
    monkeypatch: pytest.MonkeyPatch,
    variables: tuple[str, ...],
) -> None:
    """A git hook, or a command run from one, sets GIT_DIR to the project's git folder."""
    code = tmp_path / "plugins" / "gc-factory" / "1.0.0" / "scripts" / "gc_factory"
    code.mkdir(parents=True)
    project = new_repo(tmp_path / "project", origin=f"https://github.com/{PROJECT}.git")
    found = {"GIT_DIR": project / ".git", "GIT_WORK_TREE": project}
    for name in variables:
        monkeypatch.setenv(name, str(found[name]))
    assert provenance.checkout_of_project(code, PROJECT, project) is None


def test_the_code_folder_is_the_running_codes_own_and_refuses_from_its_repository(
    tmp_path: Path, git_env: None
) -> None:
    """Runs a copy of the module, as imported, from a repository this test makes (so it
    passes outside a git checkout): the refusal names that repository's top folder."""
    top = top_of(make_repo(tmp_path))
    shutil.copytree(
        SCRIPTS / "gc_factory",
        top / "scripts" / "gc_factory",
        ignore=shutil.ignore_patterns("__pycache__"),
    )
    scripts = top / "scripts"
    script = (
        f"import sys; sys.path.insert(0, {str(scripts)!r}); "
        "from gc_factory import provenance as p; print(p.CODE_DIR); "
        "p.refuse_from_checkout('merging PR #40', 'example/app')"
    )
    result = subprocess.run(
        [sys.executable, "-c", script],
        cwd=top,
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )
    lines = result.stdout.splitlines()
    assert Path(lines[0]).resolve() == (scripts / "gc_factory").resolve()
    assert result.returncode == 2, result.stderr
    assert lines[1:] == [checkout_refusal("merging PR #40", top, "example/app")]
