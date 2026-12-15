"""CLAUDE.md rule 7: the source project's names appear only in the places it allows.

`forbidden_lines` does the matching on given text. The repository test runs it on
every file git tracks, so CI fails when a forbidden name is committed.
"""

import os
import re
import subprocess
from pathlib import PurePosixPath

import pytest

NAMES = re.compile(r"news-bot|4OH4|newsfeed", re.IGNORECASE)

ALLOWED_FILES = {
    "docs/case-studies/news-bot.md",
    "docs/EXTRACTION_MAP.md",
    "docs/CONFIGURATION.md",
    ".factory/config.toml",
    "README.md",
    "CLAUDE.md",
    "tests/test_source_names.py",
}
ALLOWED_DIRS = (".claude-plugin",)

# Allowed in any file: this repo's own GitHub name, and links to the case study.
OWN_REPO = re.compile(r"4OH4/gc-factory", re.IGNORECASE)
CASE_STUDY = re.compile(r"(?:\.\./)*case-studies/news-bot\.md(?:#[\w\-]*)?")
# In decision records, link targets (the "(...)" after a "]") are evidence links.
LINK_TARGET = re.compile(r"(?<=\])\([^)]*\)")


def _is_allowed_file(path: str) -> bool:
    if path in ALLOWED_FILES:
        return True
    return any(PurePosixPath(path).is_relative_to(d) for d in ALLOWED_DIRS)


def forbidden_lines(path: str, text: str) -> list[str]:
    """Each line of `text` that names the source project where `path` may not."""
    if _is_allowed_file(path):
        return []
    is_decision = PurePosixPath(path).is_relative_to("docs/decisions")
    found = []
    for number, line in enumerate(text.splitlines(), start=1):
        scrubbed = OWN_REPO.sub("", line)
        scrubbed = CASE_STUDY.sub("", scrubbed)
        if is_decision:
            scrubbed = LINK_TARGET.sub("", scrubbed)
        if NAMES.search(scrubbed):
            found.append(f"{path}:{number}: {line}")
    return found


def test_own_repo_url_allowed():
    line = "https://github.com/4OH4/gc-factory/pull/81"
    assert forbidden_lines("docs/milestones/phase-4.md", line) == []


def test_case_study_link_allowed():
    line = "[case study](../case-studies/news-bot.md#usage)"
    assert forbidden_lines("docs/PROJECT_PLAN.md", line) == []


def test_other_repo_url_forbidden():
    line = "see https://github.com/4OH4/news-bot/pull/3"
    text = "intro\n" + line
    assert forbidden_lines("docs/PROJECT_PLAN.md", text) == [
        f"docs/PROJECT_PLAN.md:2: {line}"
    ]


def test_any_letter_case_forbidden():
    assert forbidden_lines("templates/CLAUDE.md", "NewsFeed") == [
        "templates/CLAUDE.md:1: NewsFeed"
    ]


def test_decision_record_evidence_link_allowed():
    line = "[evidence](https://github.com/4OH4/news-bot/pull/12)"
    assert forbidden_lines("docs/decisions/0001-x.md", line) == []


def test_decision_record_prose_forbidden():
    line = "It came from news-bot, see [evidence](https://example.com)."
    assert forbidden_lines("docs/decisions/0001-x.md", line) == [
        f"docs/decisions/0001-x.md:1: {line}"
    ]


def test_link_target_outside_decisions_forbidden():
    line = "[evidence](https://github.com/4OH4/news-bot/pull/12)"
    assert forbidden_lines("docs/PROJECT_PLAN.md", line) != []


def test_decision_record_prose_in_brackets_not_after_link_forbidden():
    line = "taken (from news-bot)"
    assert forbidden_lines("docs/decisions/0001-x.md", line) == [
        f"docs/decisions/0001-x.md:1: {line}"
    ]


def test_other_4oh4_repo_forbidden():
    line = "see 4OH4/other-repo"
    assert forbidden_lines("docs/PROJECT_PLAN.md", line) == [
        f"docs/PROJECT_PLAN.md:1: {line}"
    ]


def test_repository_test_fails_in_ci_without_git(monkeypatch):
    def no_git(*args, **kwargs):
        raise FileNotFoundError("git")

    monkeypatch.setattr(subprocess, "run", no_git)
    monkeypatch.setenv("CI", "true")
    with pytest.raises(pytest.fail.Exception):
        test_repository_names_only_where_rule_7_allows()
    monkeypatch.delenv("CI")
    with pytest.raises(pytest.skip.Exception):
        test_repository_names_only_where_rule_7_allows()


@pytest.mark.parametrize("name", ["news-bot", "4OH4", "newsfeed"])
def test_allowed_whole_files(name):
    for path in (
        "docs/CONFIGURATION.md",
        "docs/EXTRACTION_MAP.md",
        "docs/case-studies/news-bot.md",
        ".factory/config.toml",
        "README.md",
        "CLAUDE.md",
        ".claude-plugin/plugin.json",
        "tests/test_source_names.py",
    ):
        assert forbidden_lines(path, name) == []


@pytest.mark.parametrize(
    "folder", ["agents", "skills", "scripts", "hooks", "templates"]
)
def test_name_in_plugin_folders_forbidden(folder):
    path = f"{folder}/x.md"
    assert forbidden_lines(path, "owner 4OH4") == [f"{path}:1: owner 4OH4"]


def test_repository_names_only_where_rule_7_allows():
    try:
        top = subprocess.run(
            ["git", "rev-parse", "--show-toplevel"],
            capture_output=True,
            text=True,
            check=True,
        ).stdout.strip()
        listing = subprocess.run(
            ["git", "ls-files", "-z"], capture_output=True, check=True, cwd=top
        ).stdout
    except (OSError, subprocess.CalledProcessError) as error:
        message = f"git is not available or this is not a git checkout: {error}"
        if os.environ.get("CI"):
            pytest.fail(message)
        pytest.skip(message)
    names = [name for name in listing.decode("utf-8").split("\0") if name]
    assert "CLAUDE.md" in names, "git ls-files listed no CLAUDE.md: nothing was read"
    found = []
    for name in names:
        try:
            with open(f"{top}/{name}", "rb") as handle:
                text = handle.read().decode("utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        found.extend(forbidden_lines(name, text))
    assert not found, (
        "Source project names outside the places rule 7 allows:\n" + "\n".join(found)
    )
