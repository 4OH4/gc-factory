"""Tests for tests/release_review.py: the owner's release review, from synthetic git history."""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest
import release_review

TIER_TESTS = """\
def test_refuses_tier_c():
    assert refuse("c")


def test_merges_tier_a():
    assert merge("a") == 1
"""

QUEUE_TESTS = """\
class TestQueue:
    def test_stage(self):
        assert stage() == "x"

    def test_other(self):
        assert True
"""


class Repo:
    def __init__(self, path: Path) -> None:
        self.path = path
        self.git("init", "-q", "-b", "main")
        self.git("config", "user.email", "t@example.invalid")
        self.git("config", "user.name", "Tester")
        self.git("config", "commit.gpgsign", "false")

    def git(self, *args: str) -> str:
        done = subprocess.run(
            ["git", *args], cwd=self.path, capture_output=True, text=True, check=True
        )
        return done.stdout.strip()

    def write(self, rel: str, text: str) -> None:
        target = self.path / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text)

    def commit(self, message: str) -> str:
        self.git("add", "-A")
        self.git("commit", "-q", "-m", message)
        return self.git("rev-parse", "HEAD")

    def pr(self, number: int, title: str, files: dict[str, str]) -> None:
        """Merge a branch that writes `files`, shaped like a GitHub merge commit."""
        self.git("checkout", "-q", "-b", f"task-{number}-x")
        for rel, text in files.items():
            self.write(rel, text)
        self.commit(f"work on {number}")
        self.git("checkout", "-q", "main")
        self.git(
            "merge",
            "--no-ff",
            "-q",
            "-m",
            f"Merge pull request #{number} from someone/task-{number}-x",
            "-m",
            title,
            f"task-{number}-x",
        )

    def sha(self) -> str:
        return self.git("rev-parse", "HEAD")


def manifest(version: str, extra: str = "") -> str:
    return f'{{"name": "x", "version": "{version}"{extra}}}\n'


@pytest.fixture
def repo(tmp_path: Path) -> Repo:
    r = Repo(tmp_path)
    r.write(".claude-plugin/plugin.json", manifest("0.3.0"))
    r.write("scripts/gc_factory/tier.py", "A = 1\n")
    r.write("scripts/gc_factory/narrative.py", "B = 1\n")
    r.write("scripts/gc_factory/usage.py", "U = 1\n")
    r.write("tests/test_tier.py", TIER_TESTS)
    r.write("tests/test_tier_queue.py", QUEUE_TESTS)
    r.commit("initial")
    r.write(".claude-plugin/plugin.json", manifest("0.4.0"))
    r.commit("release 0.4.0")
    return r


def release_sha(repo: Repo) -> str:
    return repo.git("rev-parse", "HEAD")


def run_report(repo: Repo, since: str | None = None) -> str:
    return release_review.report(
        since or release_review.last_release("HEAD", repo.path), "HEAD", repo.path
    )


def section(text: str, heading: str) -> str:
    parts = text.split("\n## ")
    return next(p for p in parts if p.startswith(heading))


def test_pr_changing_tier_lists_file_counts_and_pr_under_the_merge_gate(
    repo: Repo,
) -> None:
    release = release_sha(repo)
    repo.pr(
        12, "fix(tier): refuse X", {"scripts/gc_factory/tier.py": "A = 1\nA2 = 2\n"}
    )
    out = run_report(repo)
    assert out.startswith(f"# Control code changed since {release[:7]}")
    gate = section(out, "The merge gate and tiers")
    assert "`scripts/gc_factory/tier.py` (+1 −0)" in gate
    assert "#12 fix(tier): refuse X" in gate


def test_last_release_is_the_version_change_not_a_later_manifest_edit(
    repo: Repo,
) -> None:
    release = release_sha(repo)
    repo.write(".claude-plugin/plugin.json", manifest("0.4.0", ', "description": "d"'))
    repo.commit("describe")
    assert release_review.last_release("HEAD", repo.path) == release


def test_removed_and_changed_tests_are_named_before_added(repo: Repo) -> None:
    changed = TIER_TESTS.replace("== 1", "== 2").replace(
        'def test_refuses_tier_c():\n    assert refuse("c")\n\n\n', ""
    )
    repo.pr(
        12, "t", {"tests/test_tier.py": changed + "\n\ndef test_new():\n    pass\n"}
    )
    gate = section(run_report(repo), "The merge gate and tiers")
    assert "**Removed:** tests/test_tier.py: test_refuses_tier_c" in gate
    assert "**Changed:** tests/test_tier.py: test_merges_tier_a" in gate
    assert "Added: tests/test_tier.py: test_new" in gate
    assert gate.index("Removed") < gate.index("Changed") < gate.index("Added")


def test_removed_method_is_named_with_its_class(repo: Repo) -> None:
    repo.pr(
        13,
        "t",
        {
            "tests/test_tier_queue.py": QUEUE_TESTS.replace(
                '    def test_stage(self):\n        assert stage() == "x"\n\n', ""
            )
        },
    )
    gate = section(run_report(repo), "The merge gate and tiers")
    assert "**Removed:** tests/test_tier_queue.py: TestQueue.test_stage" in gate


def test_non_area_plugin_code_is_listed_by_path_in_other_plugin_code_only(
    repo: Repo,
) -> None:
    repo.pr(14, "t", {"scripts/gc_factory/narrative.py": "B = 2\n"})
    out = run_report(repo)
    other = section(out, "Other plugin code")
    assert "scripts/gc_factory/narrative.py" in other
    assert "(+" not in other
    assert out.count("narrative.py") == 1


def test_this_reviews_own_list_comes_first(repo: Repo) -> None:
    repo.pr(
        15,
        "t",
        {"scripts/gc_factory/tier.py": "A = 3\n", "tests/release_review.py": "x = 1\n"},
    )
    out = run_report(repo)
    assert out.index("## This review's own list") < out.index(
        "## The merge gate and tiers"
    )


def test_direct_commit_shows_short_sha_and_subject(repo: Repo) -> None:
    repo.write("scripts/gc_factory/usage.py", "U = 2\n")
    sha = repo.commit("tweak usage directly")
    token = section(run_report(repo), "The login token")
    assert f"{sha[:7]} tweak usage directly" in token


def test_nothing_changed_says_so(repo: Repo) -> None:
    release = release_sha(repo)
    assert run_report(repo) == f"No control code changed since {release[:7]}."


def test_no_release_exits_2_with_hint(tmp_path: Path, monkeypatch, capsys) -> None:
    r = Repo(tmp_path)
    r.write("a.txt", "x")
    r.commit("no manifest at all")
    monkeypatch.chdir(tmp_path)
    assert release_review.last_release("HEAD", tmp_path) is None
    assert release_review.main(["--until", "HEAD"]) == 2
    assert "no release found: pass --since <ref>" in capsys.readouterr().err


def test_diff_option_writes_code_diff_only(
    repo: Repo, monkeypatch, tmp_path: Path, capsys
) -> None:
    repo.pr(
        16,
        "t",
        {
            "scripts/gc_factory/tier.py": "A = 5\n",
            "tests/test_tier.py": "def test_z():\n    pass\n",
            "scripts/gc_factory/narrative.py": "B = 9\n",
        },
    )
    out_file = tmp_path / "out.patch"
    monkeypatch.chdir(repo.path)
    assert release_review.main(["--until", "HEAD", "--diff", str(out_file)]) == 0
    patch = out_file.read_text()
    assert "scripts/gc_factory/tier.py" in patch
    assert "tests/test_tier.py" not in patch
    assert "narrative.py" not in patch
    assert str(out_file) in capsys.readouterr().out
