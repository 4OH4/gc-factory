"""Tests for tests/release_review.py: the owner's release review, from synthetic git history."""

from __future__ import annotations

import os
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

    def tag(self, name: str, rev: str = "HEAD") -> None:
        self.git("tag", name, rev)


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


def test_last_release_ignores_version_changes_inside_a_pr_branch(repo: Repo) -> None:
    release = release_sha(repo)
    repo.git("checkout", "-q", "-b", "task-9-x")
    repo.write(".claude-plugin/plugin.json", manifest("0.5.0"))
    repo.commit("try a version")
    repo.write(".claude-plugin/plugin.json", manifest("0.4.0", ', "description": "d"'))
    repo.commit("restore it")
    repo.git("checkout", "-q", "main")
    repo.git(
        "merge", "--no-ff", "-q", "-m", "Merge pull request #9 from s/x", "task-9-x"
    )
    repo.pr(10, "fix(tier): later", {"scripts/gc_factory/tier.py": "A = 1\nA3 = 3\n"})
    assert release_review.last_release("HEAD", repo.path) == release
    gate = section(run_report(repo), "The merge gate and tiers")
    assert "#10 fix(tier): later" in gate


def test_last_release_through_a_release_merge_is_the_bump_inside_it(
    repo: Repo,
) -> None:
    repo.git("checkout", "-q", "-b", "release-0-5-0")
    repo.write("scripts/gc_factory/usage.py", "U = 2\n")
    repo.commit("prepare")
    repo.write(".claude-plugin/plugin.json", manifest("0.5.0"))
    bump = repo.commit("release 0.5.0")
    repo.write("docs/x.md", "x\n")
    repo.commit("notes")
    repo.git("checkout", "-q", "main")
    repo.git(
        "merge",
        "--no-ff",
        "-q",
        "-m",
        "Merge pull request #11 from s/r",
        "release-0-5-0",
    )
    assert release_review.last_release("HEAD", repo.path) == bump


def release_merge(repo: Repo, number: int, version: str) -> tuple[str, str]:
    """Merge a release PR that raises the version: (the bump inside it, the merge)."""
    repo.pr(
        number, f"release {version}", {".claude-plugin/plugin.json": manifest(version)}
    )
    return repo.git("rev-parse", "HEAD^2"), repo.sha()


def later_pr(repo: Repo, number: int) -> None:
    repo.pr(
        number, "fix(tier): later", {"scripts/gc_factory/tier.py": f"A = {number}\n"}
    )


@pytest.mark.parametrize("name", ["v0.5.0", "v0.5.0-rc.1"])
def test_last_release_is_the_merge_the_newest_release_tag_names(
    repo: Repo, name: str
) -> None:
    _, merge = release_merge(repo, 60, "0.5.0")
    repo.tag(name)
    later_pr(repo, 61)
    assert release_review.last_release("HEAD", repo.path) == merge


def test_last_release_is_the_newer_of_two_release_tags(repo: Repo) -> None:
    release_merge(repo, 62, "0.5.0")
    repo.tag("v0.5.0")
    _, newer = release_merge(repo, 63, "0.6.0")
    repo.tag("v0.6.0")
    assert release_review.last_release("HEAD", repo.path) == newer


def test_a_release_merged_after_the_newest_tag_and_not_yet_tagged_wins(
    repo: Repo,
) -> None:
    release_merge(repo, 64, "0.5.0")
    repo.tag("v0.5.0")
    bump, _ = release_merge(repo, 65, "0.6.0")
    assert release_review.last_release("HEAD", repo.path) == bump


def test_a_release_tag_with_no_version_change_in_history_is_the_release(
    tmp_path: Path,
) -> None:
    bare = Repo(tmp_path)
    bare.write("docs/a.md", "x\n")
    bare.commit("initial")
    bare.tag("v0.1.0")
    bare.write("docs/b.md", "y\n")
    bare.commit("later")
    assert release_review.last_release("HEAD", bare.path) == bare.git(
        "rev-parse", "v0.1.0^{commit}"
    )


@pytest.mark.parametrize(
    "name", ["gc-factory--v0.3.0", "nightly", "v0.7.0rc1", "v0.6.0.1"]
)
def test_a_tag_not_named_for_a_release_is_ignored(repo: Repo, name: str) -> None:
    release = release_sha(repo)
    later_pr(repo, 66)
    repo.tag(name)
    assert release_review.last_release("HEAD", repo.path) == release


def test_a_newer_v_tag_not_named_for_a_release_does_not_hide_the_release_tag(
    repo: Repo,
) -> None:
    _, merge = release_merge(repo, 68, "0.5.0")
    repo.tag("v0.5.0")
    later_pr(repo, 69)
    repo.tag("v2-beta")
    assert release_review.last_release("HEAD", repo.path) == merge


def test_a_release_tag_on_a_branch_not_merged_is_ignored(repo: Repo) -> None:
    release = release_sha(repo)
    repo.git("checkout", "-q", "-b", "side")
    repo.write("docs/side.md", "x\n")
    repo.commit("side work")
    repo.tag("v0.5.0")
    repo.git("checkout", "-q", "main")
    later_pr(repo, 67)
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
    assert (
        run_report(repo)
        == f"No control code changed since {release[:7]} (release 0.4.0)."
    )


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


PARAM_TESTS = """\
import pytest


@pytest.mark.parametrize("tier", ["a", "b", "c"])
def test_tiers(tier):
    assert tier
"""


def tier_gate(repo: Repo) -> str:
    return section(run_report(repo), "The merge gate and tiers")


def test_removed_parametrize_case_names_the_test_as_changed(repo: Repo) -> None:
    repo.pr(20, "t", {"tests/test_tier.py": PARAM_TESTS})
    base = repo.sha()
    repo.pr(
        21,
        "t",
        {"tests/test_tier.py": PARAM_TESTS.replace('["a", "b", "c"]', '["a", "b"]')},
    )
    gate = section(run_report(repo, since=base), "The merge gate and tiers")
    assert "**Changed:** tests/test_tier.py: test_tiers" in gate


def test_added_skip_mark_names_the_test_as_changed(repo: Repo) -> None:
    repo.pr(
        22,
        "t",
        {
            "tests/test_tier.py": TIER_TESTS.replace(
                "def test_refuses", "@pytest.mark.skip\ndef test_refuses"
            )
        },
    )
    assert "test_refuses_tier_c" in tier_gate(repo)
    assert "**Changed:** tests/test_tier.py: test_refuses_tier_c" in tier_gate(repo)


def test_module_level_pytestmark_is_flagged_as_changed(repo: Repo) -> None:
    repo.pr(
        23,
        "t",
        {"tests/test_tier.py": "pytestmark = pytest.mark.skip\n\n" + TIER_TESTS},
    )
    gate = tier_gate(repo)
    assert "**Changed:** tests/test_tier.py: (module-level code" in gate


def test_class_level_skip_is_flagged_as_changed(repo: Repo) -> None:
    repo.pr(
        24,
        "t",
        {
            "tests/test_tier_queue.py": QUEUE_TESTS.replace(
                "class TestQueue", "@pytest.mark.skip\nclass TestQueue"
            )
        },
    )
    assert "(module-level code" in tier_gate(repo)


def test_untouched_test_file_is_not_flagged_for_module_level_code(repo: Repo) -> None:
    repo.pr(
        25, "t", {"tests/test_tier.py": TIER_TESTS + "\n\ndef test_new():\n    pass\n"}
    )
    assert "module-level" not in tier_gate(repo)


def test_changed_shared_helpers_and_other_test_files_are_listed_by_name(
    repo: Repo,
) -> None:
    repo.pr(
        26,
        "t",
        {
            "tests/support.py": "S = 1\n",
            "tests/conftest.py": "C = 1\n",
            "tests/fixtures/project.toml": "x = 1\n",
            "tests/test_narrative.py": "def test_n():\n    pass\n",
        },
    )
    other = section(run_report(repo), "Other test files")
    for name in (
        "tests/support.py",
        "tests/conftest.py",
        "tests/fixtures/project.toml",
        "tests/test_narrative.py",
    ):
        assert f"`{name}`" in other


def test_only_a_shared_helper_changing_is_still_reported(repo: Repo) -> None:
    repo.pr(27, "t", {"tests/support.py": "S = 1\n"})
    assert "tests/support.py" in run_report(repo)


@pytest.mark.parametrize(
    ("path", "heading"),
    [
        ("scripts/gc_factory/board.py", "Whose text agents act on"),
        ("tests/test_board_status.py", "Whose text agents act on"),
        ("scripts/gc_factory/doctor.py", "Permissions, hooks and upgrades"),
        ("tests/test_doctor_claude_size.py", "Permissions, hooks and upgrades"),
        (".claude-plugin/marketplace.json", "Permissions, hooks and upgrades"),
        ("tests/test_version.py", "Permissions, hooks and upgrades"),
        ("scripts/gc_factory/workflow.py", "The merge gate and tiers"),
        ("tests/test_workflow_commands.py", "The merge gate and tiers"),
        ("scripts/workflows/batch.js", "The merge gate and tiers"),
        ("tests/test_batch_workflow.py", "The merge gate and tiers"),
        ("tests/workflow_harness.mjs", "The merge gate and tiers"),
        ("tests/fixtures/workflow/two_tasks.json", "The merge gate and tiers"),
    ],
)
def test_board_and_doctor_belong_to_their_areas(
    repo: Repo, path: str, heading: str
) -> None:
    repo.pr(28, "t", {path: "x = 1\n"})
    out = run_report(repo)
    assert f"`{path}`" in section(out, heading)
    assert "## Other" not in out


def test_area_file_stays_out_of_other_plugin_code(repo: Repo) -> None:
    repo.pr(29, "t", {"scripts/gc_factory/tier.py": "A = 9\n"})
    assert "## Other plugin code" not in run_report(repo)


def test_manifest_change_is_other_plugin_code(repo: Repo) -> None:
    repo.pr(30, "t", {".claude-plugin/plugin.json": manifest("0.4.0", ', "hooks": 1')})
    assert ".claude-plugin/plugin.json" in section(
        run_report(repo), "Other plugin code"
    )


def test_non_ascii_module_name_is_listed(repo: Repo) -> None:
    repo.pr(31, "t", {"scripts/gc_factory/tïer.py": "A = 1\n"})
    assert "scripts/gc_factory/tïer.py" in section(
        run_report(repo), "Other plugin code"
    )


def test_header_names_the_release_version(repo: Repo) -> None:
    repo.pr(32, "t", {"scripts/gc_factory/tier.py": "A = 3\n"})
    first = run_report(repo).splitlines()[0]
    assert "release 0.4.0" in first


def test_run_from_a_subfolder_still_finds_prs_and_writes_the_diff(
    repo: Repo, monkeypatch, tmp_path: Path, capsys
) -> None:
    repo.pr(33, "fix(tier): sub", {"scripts/gc_factory/tier.py": "A = 7\n"})
    monkeypatch.chdir(repo.path / "scripts")
    out_file = tmp_path / "sub.patch"
    assert release_review.main(["--until", "HEAD", "--diff", str(out_file)]) == 0
    assert "#33 fix(tier): sub" in capsys.readouterr().out
    assert "scripts/gc_factory/tier.py" in out_file.read_text()


def test_a_pr_merged_first_after_a_release_branch_was_cut_is_still_listed(
    repo: Repo,
) -> None:
    """The release starts inside its branch, so the first main-line merge after the cut has a
    first parent that is not that start; a path-limited log would drop it."""
    base = repo.sha()
    repo.git("checkout", "-q", "-b", "release-0-5-0")
    repo.write(".claude-plugin/plugin.json", manifest("0.5.0"))
    bump = repo.commit("release 0.5.0")
    repo.git("checkout", "-q", "main")
    repo.git("checkout", "-q", "-b", "task-40-x", base)
    repo.write("scripts/gc_factory/tier.py", "A = 1\nA4 = 4\n")
    repo.commit("work on 40")
    repo.git("checkout", "-q", "main")
    repo.git(
        "merge",
        "--no-ff",
        "-q",
        "-m",
        "Merge pull request #40 from s/task-40-x",
        "-m",
        "fix(tier): first after the cut",
        "task-40-x",
    )
    repo.git(
        "merge",
        "--no-ff",
        "-q",
        "-m",
        "Merge pull request #41 from s/release-0-5-0",
        "release-0-5-0",
    )
    assert release_review.last_release("HEAD", repo.path) == bump
    out = run_report(repo, since=bump)
    assert "#40 fix(tier): first after the cut" in section(
        out, "The merge gate and tiers"
    )
    assert "1 PRs or commits" in out


def test_a_latin_1_file_name_does_not_crash_the_report(repo: Repo) -> None:
    repo.pr(42, "t", {"scripts/gc_factory/ok.py": "A = 1\n"})
    name = b"scripts/gc_factory/t\xe9er.py"
    target = os.path.join(os.fsencode(repo.path), name)
    with open(target, "wb") as handle:
        handle.write(b"A = 1\n")
    repo.git("add", "-A")
    repo.git("commit", "-q", "-m", "latin-1 name")
    out = run_report(repo)
    assert "scripts/gc_factory/t�er.py" in section(out, "Other plugin code")


def test_a_pr_that_moves_an_area_file_out_of_its_area_is_still_listed(
    repo: Repo,
) -> None:
    """Rename detection would show only the new path, which is in no area."""
    repo.git("checkout", "-q", "-b", "task-50-x")
    repo.git("mv", "scripts/gc_factory/usage.py", "scripts/gc_factory/token_usage.py")
    repo.commit("move usage")
    repo.git("checkout", "-q", "main")
    repo.git(
        "merge",
        "--no-ff",
        "-q",
        "-m",
        "Merge pull request #50 from s/task-50-x",
        "-m",
        "refactor: move usage",
        "task-50-x",
    )
    out = run_report(repo)
    assert "#50 refactor: move usage" in section(out, "The login token")


def test_a_pr_changing_an_area_file_and_another_file_is_listed(repo: Repo) -> None:
    repo.pr(
        51,
        "fix: two files",
        {
            "scripts/gc_factory/narrative.py": "B = 2\n",
            "scripts/gc_factory/tier.py": "A = 1\nA5 = 5\n",
        },
    )
    out = run_report(repo)
    assert "#51 fix: two files" in section(out, "The merge gate and tiers")
