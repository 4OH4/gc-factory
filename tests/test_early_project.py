"""Tests for `[tiers] early_project`: when on, agents merge check configuration, .gitignore
and the default `tier_c` entries; CI workflows stay Tier C (no network).

Each test sets its own small project's config as the gate's rules (`use_small_project`).
"""

from __future__ import annotations

import pytest
from gc_factory import config as config_mod
from gc_factory import doctor, tier
from gc_factory.config import ConfigError
from support import gate_failures_with, use_small_project

F = tier.ChangedFile
ON = "[tiers]\nearly_project = true\n"
RELEASED = "(Tier B: [tiers] early_project)"
CI = ".github/workflows/ci.yml"

PYPROJECT_TEXT = """[project]
name = "app"
dependencies = ["httpx>=0.28"]

[tool.ruff]
line-length = 100

[tool.pytest.ini_options]
addopts = "-q"
"""
RUFF_CHANGE = "@@ -6 +6 @@\n-line-length = 100\n+line-length = 120"
PYTEST_CHANGE = '@@ -9 +9 @@\n-addopts = "-q"\n+addopts = ""'


def pyproject(patch: str) -> tier.ChangedFile:
    return F("pyproject.toml", 2, patch=patch, text=PYPROJECT_TEXT)


def classify(
    *files: tier.ChangedFile | str, needs_human: bool = False
) -> tier.Classification:
    changed = [F(f, 1) if isinstance(f, str) else f for f in files]
    return tier.classify(changed, needs_human)


def test_early_project_is_off_by_default() -> None:
    assert config_mod.DEFAULTS["tiers"]["early_project"] is False
    assert use_small_project().early_project is False
    assert use_small_project(ON).early_project is True


@pytest.mark.parametrize(
    "changed", [".gitignore", CI, "Makefile", pyproject(RUFF_CHANGE)]
)
def test_with_the_setting_off_check_and_ci_files_stay_tier_c(
    changed: tier.ChangedFile | str,
) -> None:
    use_small_project()
    assert classify(changed).tier == "C"


@pytest.mark.parametrize(
    "path",
    [
        ".gitignore",
        "backend/.gitignore",
        "Makefile",
        "pytest.ini",
        "src/conftest.py",
        ".pre-commit-config.yaml",
        "Dockerfile",
        ".dockerignore",
    ],
)
def test_with_the_setting_on_released_files_are_tier_b_naming_it(path: str) -> None:
    use_small_project(ON)
    result = classify(path)
    assert result.tier == "B"
    assert result.reasons == [f"touches {path} {RELEASED}"]


def test_with_the_setting_on_a_tool_table_change_is_tier_b_naming_it() -> None:
    use_small_project(ON)
    result = classify(pyproject(PYTEST_CHANGE))
    assert result.tier == "B"
    reason = (
        f"pyproject.toml changes a [tool.*] table, which defines the checks {RELEASED}"
    )
    assert reason in result.reasons


def test_with_the_setting_on_moving_pyproject_is_tier_b() -> None:
    use_small_project(ON)
    moved = F("tools/pyproject.toml", 0, previous_path="pyproject.toml")
    assert classify(moved).tier == "B"


def test_tier_c_entries_the_project_added_stay_tier_c() -> None:
    entries = '"Dockerfile", ".dockerignore", "src/security/*", "backend/Dockerfile"'
    use_small_project(f"[tiers]\nearly_project = true\ntier_c = [{entries}]\n")
    assert classify("src/security/keys.py").tier == "C"
    assert classify("backend/Dockerfile").tier == "C"
    assert classify("Dockerfile").tier == "B"


@pytest.mark.parametrize(
    "path",
    [
        ".github/pull_request_template.md",
        ".github/ISSUE_TEMPLATE/agent-task.yml",
        ".github/dependabot.yml",
        ".factory/config.toml",
        ".claude/settings.json",
        "CLAUDE.md",
        "backend/CLAUDE.md",
        "docs/AUTOMATION.md",
        "docs/PROJECT_CONCEPT.md",
        "docs/milestones/phase-1.md",
        "infra/main.tf",
    ],
)
def test_with_the_setting_on_the_factorys_own_files_stay_tier_c(path: str) -> None:
    use_small_project(ON)
    assert classify(path).tier == "C"


@pytest.mark.parametrize(
    "path",
    [
        CI,
        ".github/workflows/deploy.yml",
        ".github/workflows/sub/ci.yml",
        ".github/workflows/claude.yml",
        ".github/workflows/claude-code-review.yml",
        ".github/workflows/Claude.yml",
    ],
)
def test_with_the_setting_on_every_workflow_stays_tier_c(path: str) -> None:
    # A workflow can read every secret and ask for write access, so it could merge or
    # push around the merge gate: the setting releases none of them.
    use_small_project(ON)
    result = classify(path)
    assert result.tier == "C"
    assert result.reasons == [f"touches {path}"]


@pytest.mark.parametrize(
    "path",
    [
        ".github/workflows/eslint.config.yml",
        ".github/workflows/jest.config.yaml",
        ".claude/Makefile",
    ],
)
def test_with_the_setting_on_a_check_file_name_in_a_kept_folder_stays_tier_c(
    path: str,
) -> None:
    # The name matches check_config_names, which the setting releases, but the folder
    # stays Tier C, and the folder wins: GitHub runs both workflows whatever their name.
    use_small_project(ON)
    assert tier.defines_checks(path)
    result = classify(path)
    assert result.tier == "C"
    assert result.reasons == [f"touches {path}"]


def test_renaming_a_workflow_stays_tier_c() -> None:
    use_small_project(ON)
    renamed = F(".github/workflows/build.yml", 0, previous_path=CI)
    assert classify(renamed).tier == "C"


@pytest.mark.parametrize(("also", "needs_human"), [("CLAUDE.md", False), (None, True)])
def test_a_released_file_with_a_tier_c_reason_is_tier_c(
    also: str | None, needs_human: bool
) -> None:
    use_small_project(ON)
    paths = ["Makefile", also] if also else ["Makefile"]
    assert classify(*paths, needs_human=needs_human).tier == "C"


def test_a_released_file_with_code_is_tier_b_and_needs_confirm_later() -> None:
    use_small_project(ON)
    result = classify("Makefile", "src/app.py")
    assert result.tier == "B"
    assert gate_failures_with(result, "Closes #70 · Tier B") == [
        (
            "Tier B, but the header has no **Confirm later:** entry: add one directly below "
            "the header line, with what was decided, the reason and how to undo it"
        )
    ]


def test_with_an_empty_tier_c_list_dockerfile_is_tier_a() -> None:
    use_small_project("[tiers]\nearly_project = true\ntier_c = []\n")
    assert classify("Dockerfile").tier == "A"


def test_early_project_must_be_a_boolean() -> None:
    with pytest.raises(ConfigError, match="tiers.early_project must be true or false"):
        config_mod.parse('[tiers]\nearly_project = "yes"\n', "x.toml")


@pytest.mark.parametrize(("toml", "warned"), [(ON, True), ("", False)])
def test_doctor_warns_only_when_early_project_is_on(toml: str, warned: bool) -> None:
    config = use_small_project(toml)
    lines = [c for c in doctor.check_autonomy(config) if c.name == "early project"]
    assert [c.status for c in lines] == ([doctor.WARN] if warned else [])
    if warned:
        assert "turn it off as the project matures" in lines[0].detail


@pytest.mark.parametrize(
    "path",
    [
        ".github/actions/setup/action.yml",
        ".github/.gitignore",
        ".factory/.gitignore",
        "infra/.gitignore",
        "infra/Dockerfile",
        "docs/milestones/.gitignore",
    ],
)
def test_with_the_setting_on_a_released_name_in_a_kept_folder_stays_tier_c(
    path: str,
) -> None:
    use_small_project(ON)
    assert classify(path).tier == "C"


def test_a_project_tier_c_entry_for_gitignore_keeps_it_tier_c() -> None:
    use_small_project('[tiers]\nearly_project = true\ntier_c = [".gitignore"]\n')
    assert classify(".gitignore").tier == "C"


def test_with_the_setting_on_tier_c_paths_is_unchanged() -> None:
    assert use_small_project(ON).tier_c_paths() == use_small_project().tier_c_paths()


def test_is_tier_c_path_and_early_project_tier_b_agree() -> None:
    config = use_small_project(ON)
    released = ".gitignore"
    assert config.early_project_tier_b(released)
    assert not config.is_tier_c_path(released)
    for kept in (CI, ".github/workflows/claude.yml"):
        assert config.is_tier_c_path(kept) and not config.early_project_tier_b(kept)
    assert not config.early_project_tier_b("src/app.py")
    off = use_small_project()
    assert off.is_tier_c_path(released) and not off.early_project_tier_b(released)
