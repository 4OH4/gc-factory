"""Tests for `tier.rebase_unchanged`: whether a PR's head is the head its review checked,
rebased with each of the PR's own commits unchanged. Each test builds a real temporary git
repository with a bare `origin` (no network)."""

from __future__ import annotations

import os
import subprocess
from collections.abc import Callable
from pathlib import Path

import pytest
from gc_factory import tier
from support import git, make_repo

BRANCH = "task-1-x"
LINES = "".join(f"line {n}\n" for n in range(1, 21))
CHANGED = LINES.replace("line 5\n", "branch 5\n")  # the branch's first commit
NOWHERE = "0123456789abcdef0123456789abcdef01234567"  # in no repository


def commit_file(root: Path, path: str, text: str, message: str) -> str:
    (root / path).write_text(text, encoding="utf-8")
    git("add", path, cwd=root)
    git("commit", "--quiet", "-m", message, cwd=root)
    return git("rev-parse", "HEAD", cwd=root)


def advance_main(root: Path, path: str, text: str) -> None:
    """Push one more commit to origin's main, and go back to the branch."""
    git("checkout", "--quiet", "main", cwd=root)
    commit_file(root, path, text, f"chore: {path} on main")
    git("push", "--quiet", "origin", "main", cwd=root)
    git("checkout", "--quiet", BRANCH, cwd=root)


def push_branch(root: Path) -> str:
    git("push", "--quiet", "--force", "origin", BRANCH, cwd=root)
    git("fetch", "--quiet", "origin", cwd=root)
    return git("rev-parse", "HEAD", cwd=root)


@pytest.fixture
def repo(tmp_path: Path, git_env: None) -> tuple[Path, str]:
    """A clone whose branch has two commits on main, pushed, and the head R its review
    checked: the first commit changes line 5 of a.txt, the second adds b.txt."""
    root = make_repo(tmp_path)
    commit_file(root, "a.txt", LINES, "chore: a.txt")
    git("push", "--quiet", "origin", "main", cwd=root)
    git("checkout", "--quiet", "-b", BRANCH, cwd=root)
    commit_file(root, "a.txt", CHANGED, "feat: change line 5")
    commit_file(root, "b.txt", "new\n", "feat: add b.txt")
    return root, push_branch(root)


def test_a_rebase_onto_a_change_to_another_file_is_unchanged(
    repo: tuple[Path, str],
) -> None:
    root, reviewed = repo
    advance_main(root, "c.txt", "other\n")
    git("rebase", "--quiet", "main", cwd=root)
    assert tier.rebase_unchanged(reviewed, push_branch(root), cwd=root) is True


def test_a_conflict_resolved_inside_the_branchs_hunk_is_a_change(
    repo: tuple[Path, str],
) -> None:
    root, reviewed = repo
    advance_main(root, "a.txt", LINES.replace("line 5\n", "main 5\n"))
    with pytest.raises(subprocess.CalledProcessError):
        git("rebase", "--quiet", "main", cwd=root)
    (root / "a.txt").write_text(CHANGED, encoding="utf-8")
    git("add", "a.txt", cwd=root)
    git("-c", "core.editor=true", "rebase", "--continue", cwd=root)
    assert tier.rebase_unchanged(reviewed, push_branch(root), cwd=root) is False


def test_a_clean_rebase_onto_a_change_in_the_hunks_context_is_a_change(
    repo: tuple[Path, str],
) -> None:
    """range-diff compares context lines too: a rebase onto nearby lines goes to review."""
    root, reviewed = repo
    advance_main(root, "a.txt", LINES.replace("line 7\n", "main 7\n"))
    git("rebase", "--quiet", "main", cwd=root)
    assert tier.rebase_unchanged(reviewed, push_branch(root), cwd=root) is False


def add_a_commit(root: Path) -> None:
    git("rebase", "--quiet", "main", cwd=root)
    commit_file(root, "d.txt", "more\n", "feat: add d.txt")


def squash(root: Path) -> None:
    git("rebase", "--quiet", "main", cwd=root)
    git("reset", "--quiet", "--soft", "main", cwd=root)
    git("commit", "--quiet", "-m", "feat: change line 5 and add b.txt", cwd=root)


def merge_main(root: Path) -> None:
    git("merge", "--quiet", "--no-edit", "main", cwd=root)


@pytest.mark.parametrize(
    "update",
    [add_a_commit, squash, merge_main],
    ids=["rebased-then-one-more-commit", "squashed", "main-merged-in"],
)
def test_any_other_update_of_the_branch_is_a_change(
    repo: tuple[Path, str], update: Callable[[Path], None]
) -> None:
    root, reviewed = repo
    advance_main(root, "c.txt", "other\n")
    update(root)
    assert tier.rebase_unchanged(reviewed, push_branch(root), cwd=root) is False


def test_a_reviewed_head_only_origin_holds_is_fetched(
    repo: tuple[Path, str], tmp_path: Path
) -> None:
    """After the force push, origin holds the reviewed head only by a ref that a clone
    doesn't fetch, as GitHub keeps a commit a force push removed from every branch."""
    root, reviewed = repo
    git("push", "--quiet", "origin", f"{reviewed}:refs/reviews/1", cwd=root)
    advance_main(root, "c.txt", "other\n")
    git("rebase", "--quiet", "main", cwd=root)
    head = push_branch(root)
    fresh = tmp_path / "fresh"
    origin = str(tmp_path / "origin.git")
    git("clone", "--quiet", "--no-local", origin, str(fresh), cwd=tmp_path)
    git("checkout", "--quiet", BRANCH, cwd=fresh)
    missing = subprocess.run(
        ["git", "cat-file", "-e", f"{reviewed}^{{commit}}"],
        cwd=fresh,
        capture_output=True,
        check=False,
    )
    assert missing.returncode != 0  # the clone doesn't have it yet
    assert tier.rebase_unchanged(reviewed, head, cwd=fresh) is True


@pytest.mark.parametrize(
    ("reviewed", "head"),
    [("R", "R"), (NOWHERE, "R"), ("R", NOWHERE)],
    ids=["no-rebase", "reviewed-head-nowhere", "head-nowhere"],
)
def test_no_rebase_or_a_commit_that_exists_nowhere_is_false_and_says_nothing(
    repo: tuple[Path, str],
    capsys: pytest.CaptureFixture[str],
    reviewed: str,
    head: str,
) -> None:
    root, sha = repo
    named = {"R": sha}
    result = tier.rebase_unchanged(
        named.get(reviewed, reviewed), named.get(head, head), cwd=root
    )
    assert result is False
    assert capsys.readouterr() == ("", "")


def reorder(root: Path) -> None:
    """Rebase with the branch's two commits swapped: each patch stays the same."""
    base = git("merge-base", "HEAD", "main", cwd=root)
    first, second = git("rev-list", "--reverse", f"{base}..HEAD", cwd=root).split()
    git("checkout", "--quiet", "-B", BRANCH, "main", cwd=root)
    git("cherry-pick", second, first, cwd=root)


def test_a_rebase_that_reorders_the_commits_is_a_change(
    repo: tuple[Path, str],
) -> None:
    """range-diff pairs each commit with `=`, but out of order: it goes to review."""
    root, reviewed = repo
    advance_main(root, "c.txt", "other\n")
    reorder(root)
    assert tier.rebase_unchanged(reviewed, push_branch(root), cwd=root) is False


@pytest.mark.parametrize(
    ("path", "before", "after"),
    [
        ("img.bin", b"\x00\x01image", b"\x00\x02other image"),
        ("deps.lock", b"pkg==1.0\n", b"pkg==6.6.6 # unreviewed\n"),
    ],
    ids=["binary", "marked-minus-diff"],
)
def test_a_file_amended_during_the_rebase_that_git_shows_as_binary_is_a_change(
    repo: tuple[Path, str], path: str, before: bytes, after: bytes
) -> None:
    """range-diff reads both versions as "Binary files differ" and pairs them with `=`."""
    root, _ = repo
    (root / ".gitattributes").write_text("*.lock -diff\n", encoding="utf-8")
    (root / path).write_bytes(before)
    git("add", ".gitattributes", path, cwd=root)
    git("commit", "--quiet", "-m", f"feat: add {path}", cwd=root)
    reviewed = push_branch(root)
    advance_main(root, "c.txt", "other\n")
    git("rebase", "--quiet", "main", cwd=root)
    (root / path).write_bytes(after)
    git("commit", "--quiet", "--amend", "--all", "--no-edit", cwd=root)
    head = push_branch(root)
    pairs = git(
        "range-diff", "--no-color", f"main~1..{reviewed}", f"main..{head}", cwd=root
    )
    assert "3:" in pairs and " ! " not in pairs  # what the binary check stands in for
    assert tier.rebase_unchanged(reviewed, head, cwd=root) is False


def test_a_file_with_a_lossy_diff_driver_amended_during_the_rebase_is_a_change(
    repo: tuple[Path, str],
) -> None:
    """range-diff compares the driver's text conversion, here only the first 3 bytes."""
    root, _ = repo
    git("config", "diff.lossy.textconv", "head -c 3", cwd=root)
    (root / ".git" / "info" / "attributes").write_text("*.cfg diff=lossy\n")
    commit_file(root, "x.cfg", "abc\nsafe = 1\n", "feat: add x.cfg")
    reviewed = push_branch(root)
    advance_main(root, "c.txt", "other\n")
    git("rebase", "--quiet", "main", cwd=root)
    (root / "x.cfg").write_text("abc\nsafe = 0 # unreviewed\n", encoding="utf-8")
    git("commit", "--quiet", "--amend", "--all", "--no-edit", cwd=root)
    head = push_branch(root)
    pairs = git(
        "range-diff", "--no-color", f"main~1..{reviewed}", f"main..{head}", cwd=root
    )
    assert "3:" in pairs and " ! " not in pairs  # what the driver check stands in for
    assert tier.rebase_unchanged(reviewed, head, cwd=root) is False


def test_a_lossy_diff_driver_on_a_pattern_with_a_folder_is_seen_from_a_subfolder(
    repo: tuple[Path, str],
) -> None:
    """`check-attr` reads paths from its own folder and `conf/*.cfg` is anchored at the
    top, so asked from `docs/` it would miss `conf/x.cfg` and the rebase would read as
    unchanged."""
    root, _ = repo
    git("config", "diff.lossy.textconv", "head -c 3", cwd=root)
    (root / ".git" / "info" / "attributes").write_text("conf/*.cfg diff=lossy\n")
    (root / "conf").mkdir()
    (root / "docs").mkdir()
    commit_file(root, "conf/x.cfg", "abc\nsafe = 1\n", "feat: add conf/x.cfg")
    reviewed = push_branch(root)
    advance_main(root, "c.txt", "other\n")
    git("rebase", "--quiet", "main", cwd=root)
    (root / "conf" / "x.cfg").write_text(
        "abc\nsafe = 0 # unreviewed\n", encoding="utf-8"
    )
    git("commit", "--quiet", "--amend", "--all", "--no-edit", cwd=root)
    head = push_branch(root)
    pairs = git(
        "range-diff", "--no-color", f"main~1..{reviewed}", f"main..{head}", cwd=root
    )
    assert "3:" in pairs and " ! " not in pairs  # what the driver check stands in for
    assert tier.rebase_unchanged(reviewed, head, cwd=root / "docs") is False


def test_a_file_name_that_is_not_utf_8_is_false_and_says_nothing(
    repo: tuple[Path, str], capsys: pytest.CaptureFixture[str]
) -> None:
    """`git log --raw -z` prints the name's raw bytes, which don't decode as UTF-8."""
    root, _ = repo
    name = os.fsdecode(b"caf\xe9.txt")
    commit_file(root, name, "menu\n", "feat: add a Latin-1 named file")
    reviewed = push_branch(root)
    advance_main(root, "c.txt", "other\n")
    git("rebase", "--quiet", "main", cwd=root)
    assert tier.rebase_unchanged(reviewed, push_branch(root), cwd=root) is False
    assert capsys.readouterr() == ("", "")


def make_a_symlink(path: Path) -> None:
    path.unlink()
    path.symlink_to("target")


def set_the_executable_bit(path: Path) -> None:
    path.chmod(0o755)


@pytest.mark.parametrize(
    "swap", [make_a_symlink, set_the_executable_bit], ids=["symlink", "executable"]
)
def test_a_new_file_whose_mode_changes_during_the_rebase_is_a_change(
    repo: tuple[Path, str], swap: Callable[[Path], None]
) -> None:
    """range-diff doesn't show a new file's mode, so both versions pair with `=`."""
    root, _ = repo
    commit_file(root, "run", "target", "feat: add run")
    reviewed = push_branch(root)
    advance_main(root, "c.txt", "other\n")
    git("rebase", "--quiet", "main", cwd=root)
    swap(root / "run")
    git("commit", "--quiet", "--amend", "--all", "--no-edit", cwd=root)
    head = push_branch(root)
    pairs = git(
        "range-diff", "--no-color", f"main~1..{reviewed}", f"main..{head}", cwd=root
    )
    assert "3:" in pairs and " ! " not in pairs  # what the mode check stands in for
    assert tier.rebase_unchanged(reviewed, head, cwd=root) is False


def test_a_rebase_with_no_commits_of_its_own_is_false(repo: tuple[Path, str]) -> None:
    """Two heads already on main give two empty ranges, which range-diff calls equal."""
    root, _ = repo
    before = git("rev-parse", "main", cwd=root)
    advance_main(root, "c.txt", "other\n")
    after = git("rev-parse", "main", cwd=root)
    assert tier.rebase_unchanged(before, after, cwd=root) is False


def test_a_sha_that_is_not_a_full_lower_case_sha_is_false(
    repo: tuple[Path, str],
) -> None:
    """The unchanged rebase is True by its full SHAs, and False by any other name."""
    root, reviewed = repo
    advance_main(root, "c.txt", "other\n")
    git("rebase", "--quiet", "main", cwd=root)
    head = push_branch(root)
    assert tier.rebase_unchanged(reviewed, head, cwd=root) is True
    for old, new in [(reviewed[:12], head), (reviewed, head[:12]), (reviewed, "HEAD")]:
        assert tier.rebase_unchanged(old, new, cwd=root) is False


def test_a_local_branch_named_like_the_remote_default_branch_is_ignored(
    repo: tuple[Path, str],
) -> None:
    """`origin/main` would mean refs/heads/origin/main, here main before it advanced."""
    root, reviewed = repo
    git("branch", "origin/main", "main", cwd=root)
    advance_main(root, "c.txt", "other\n")
    git("rebase", "--quiet", "main", cwd=root)
    assert tier.rebase_unchanged(reviewed, push_branch(root), cwd=root) is True


# --- each guard, with git's answers faked at `subprocess.run` -----------------------------

OLD, NEW = "a" * 40, "b" * 40  # the reviewed head and the head
OLD_BASE, NEW_BASE = "c" * 40, "d" * 40
SAME = "1:  aaaaaaa = 1:  bbbbbbb feat: one\n2:  aaaaaab = 2:  bbbbbbc feat: two\n"
# `git log --raw -z` for one changed file, and `git check-attr -z diff` for two
RAW = ":100644 100644 aaaaaaa bbbbbbb M\0a.txt\0"
TWO_PATHS = "a.txt\0diff\0unspecified\0b.txt\0diff\0unspecified\0"
TOP = "/checkout"  # `git rev-parse --show-toplevel`


class FakeGit:
    """git's answers for an unchanged rebase of two commits, each one replaceable: `count`
    is the number of commits under the reviewed head, `new-count` under the head."""

    def __init__(self, **answers: tuple[int, str] | Exception) -> None:
        self.answers: dict[str, tuple[int, str] | Exception] = {
            "cat-file": (0, ""),
            "merge-base": (0, ""),
            "merges": (0, ""),
            "count": (0, "2\n"),
            "new-count": (0, "2\n"),
            "log": (0, "1\t1\ta.txt\n"),
            "raw": (0, RAW),
            "rev-parse": (0, f"{TOP}\n"),
            "check-attr": (0, "a.txt\0diff\0unspecified\0"),
            "range-diff": (0, SAME),
            **answers,
        }
        self.asked: list[str] = []
        self.folders: dict[str, object] = {}
        self.unflagged: list[str] = []

    def __call__(
        self, args: list[str], cwd: object = None, **_: object
    ) -> subprocess.CompletedProcess[str]:
        ignored = "core.useReplaceRefs=false"
        words = args[args.index(ignored) + 1 :] if ignored in args else args[1:]
        key = words[0]
        if ignored not in args:
            self.unflagged.append(key)
        self.folders[key] = cwd
        if key == "rev-list":
            key = "merges" if "--merges" in words else "count"
            key = f"new-{key}" if key == "count" and words[-1].endswith(NEW) else key
        key = "raw" if key == "log" and "--raw" in words else key
        self.asked.append(key)
        answer = self.answers[key]
        if isinstance(answer, Exception):
            raise answer
        code, out = answer
        if key == "merge-base":
            out = out or f"{OLD_BASE if words[1] == OLD else NEW_BASE}\n"
        return subprocess.CompletedProcess(args, code, out, "")


@pytest.mark.parametrize(
    "answers",
    [
        {"merges": (0, "e" * 40 + "\n")},
        {"count": (0, "0\n")},
        {"count": (0, "0\n"), "new-count": (0, "0\n"), "range-diff": (0, "")},
        {"merge-base": (1, "")},
        {"log": (0, "1\t1\ta.txt\n-\t-\timg.bin\n")},
        {"log": (128, "")},
        {"raw": (0, RAW + ":000000 120000 0000000 ccccccc A\0link\0")},
        {"raw": (0, RAW + ":000000 100755 0000000 ccccccc A\0run.sh\0")},
        {"raw": (0, RAW + ":100644 120000 ccccccc ddddddd T\0a.txt\0")},
        {"raw": (0, RAW + ":000000 100644 0000000 ccccccc A\0")},
        {"raw": (0, RAW + ":000000 A\0b.txt\0"), "check-attr": (0, TWO_PATHS)},
        {
            "raw": (0, RAW + "000000 100644 0000000 ccccccc M\0b.txt\0"),
            "check-attr": (0, TWO_PATHS),
        },
        {"raw": (128, "")},
        {"rev-parse": (128, "")},
        {"check-attr": (0, "a.txt\0diff\0python\0")},
        {"check-attr": (0, "")},
        {"check-attr": (128, "")},
        {"range-diff": (128, "")},
        {"range-diff": (0, SAME.replace(" = 2:", " ! 2:"))},
        {"range-diff": (0, SAME.splitlines()[0] + "\n")},
        {
            "range-diff": (
                0,
                "2:  aaaaaab = 1:  bbbbbbb x\n1:  aaaaaaa = 2:  bbbbbbc y\n",
            )
        },
        {"range-diff": (0, SAME + "3:  aaaaaac = 3:  bbbbbbd feat: three\n")},
        {"range-diff": subprocess.TimeoutExpired(["git"], 60)},
    ],
    ids=[
        "a-merge-commit",
        "no-commits",
        "no-commits-in-either-range",
        "no-merge-base",
        "a-binary-file",
        "numstat-fails",
        "a-new-symlink",
        "a-new-executable-file",
        "a-file-made-a-symlink",
        "a-raw-entry-without-a-path",
        "a-short-raw-entry",
        "a-raw-entry-without-its-colon",
        "raw-fails",
        "no-top-of-the-checkout",
        "a-named-diff-driver",
        "no-attribute-for-a-path",
        "check-attr-fails",
        "range-diff-fails",
        "a-changed-commit",
        "a-commit-unpaired",
        "out-of-order",
        "more-pairs-than-commits",
        "a-timeout",
    ],
)
def test_each_doubt_about_the_commits_is_false(
    monkeypatch: pytest.MonkeyPatch, answers: dict[str, tuple[int, str] | Exception]
) -> None:
    monkeypatch.setattr(subprocess, "run", FakeGit(**answers))
    assert tier.rebase_unchanged(OLD, NEW) is False


def test_different_numbers_of_commits_is_false(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fake = FakeGit(**{"new-count": (0, "3\n")})
    monkeypatch.setattr(subprocess, "run", fake)
    assert tier.rebase_unchanged(OLD, NEW) is False
    assert "range-diff" not in fake.asked


def test_the_faked_unchanged_rebase_is_true(monkeypatch: pytest.MonkeyPatch) -> None:
    """The fake reaches every guard: with no answer replaced, the rebase is unchanged."""
    fake = FakeGit()
    monkeypatch.setattr(subprocess, "run", fake)
    assert tier.rebase_unchanged(OLD, NEW) is True
    assert fake.asked[-1] == "range-diff"
    assert fake.folders["check-attr"] == Path(TOP)
    assert set(fake.unflagged) == {"rev-parse"}
