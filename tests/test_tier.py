"""Tests for gc_factory.tier: tiers, the merge gate and the test change report (no network).

The rules come from tests/fixtures/project.toml, which the autouse `project_config` fixture
sets before each test.
"""

from __future__ import annotations

import base64
import re
import sys
from pathlib import Path
from typing import Any

import pytest
from gc_factory import gh, tier
from support import (
    ADDED_TEST,
    CHECKS_LINE,
    CHECKS_PATH_RE,
    CLEAN_BODY,
    HEAD,
    LOCAL_STATUS,
    MOVED,
    OLDER,
    OWNER,
    REPO,
    TEST_FILE,
    TIP,
    TIP_PATH,
    check_pages,
    check_run,
    checkout_refusal,
    commit_status,
    compare_reply,
    compared,
    fixture_config,
    owned,
    run_record,
)

F = tier.ChangedFile
EXTRACT_FILE = "backend/src/app/extract/a.py"
MAX_SRC_LINES = 400  # [size] max_source_lines in the fixture
MAX_TOTAL_LINES = 1500  # [size] max_total_lines


def classify(*files: Any, needs_human: bool = False) -> Any:
    return tier.classify(list(files), needs_human)


def test_the_fixture_sets_the_size_limits_these_tests_use() -> None:
    size = tier.cfg().data["size"]
    assert (size["max_source_lines"], size["max_total_lines"]) == (
        MAX_SRC_LINES,
        MAX_TOTAL_LINES,
    )


# --- classify --------------------------------------------------------------------


@pytest.mark.parametrize(
    "path",
    [
        "backend/src/app/extract/sanitize.py",
        "backend/src/app/rank/score.py",
        "backend/src/app/adapters/firestore.py",
        "backend/src/app/cli.py",
        "backend/src/app/wiring.py",
        "backend/tests/rank/test_score.py",
        "client/src/app.ts",
        "config/extraction.yaml",
        "docs/phases/phase-2.md",
        "eval/results/x.json",
        "README.md",
    ],
)
def test_everything_not_listed_is_tier_a(path: str) -> None:
    assert classify(F(path, 1)).tier == "A"


def test_tier_a_spans_packages_and_needs_no_title_type() -> None:
    result = classify(
        F("backend/src/app/extract/a.py", 5),
        F("backend/src/app/rank/b.py", 5),
        F("backend/src/app/cli.py", 5),
    )
    assert result.tier == "A"
    assert result.blocks == []


@pytest.mark.parametrize(
    "path",
    [
        "backend/src/app/models.py",
        "backend/src/app/ports.py",
        "docs/adr/0003-ranking.md",
        "docs/feed.schema.json",
        "docs/feed.example.json",
        "backend/uv.lock",
        "client/package.json",
        "client/package-lock.json",
        "config/interests.yaml",
        "config/sources.yaml",
        "eval/urls.yaml",
        "eval/boilerplate.txt",
        "backend/src/app/eval/scorer.py",
        "backend/tests/conftest.py",
        "backend/tests/extract/conftest.py",
        "backend/tests/contract/conftest.py",
        "backend/tests/fakes.py",
        "backend/tests/rank/fakes.py",
        "backend/tests/test_network_guard.py",
        "backend/tests/contract/test_repository_contract.py",
        "REVIEW.md",
        "PROJECT_PLAN.md",
        "docs/RISKS.md",  # the known-risks document, at its default path
    ],
)
def test_decide_and_record_paths_are_tier_b(path: str) -> None:
    result = classify(F("docs/x.md", 1), F(path, 1))
    assert result.tier == "B"
    assert result.reasons == [f"touches {path}"]


@pytest.mark.parametrize(
    "path",
    [
        ".claude/settings.json",
        ".claude/agents/worker.md",
        ".github/workflows/ci.yml",
        ".factory/config.toml",
        "scripts/tier.py",
        "backend/tests/scripts/test_tier.py",
        "Makefile",
        "GNUmakefile",
        "backend/Makefile",
        ".pre-commit-config.yaml",
        "backend/.pre-commit-config.yaml",
        ".gitignore",
        ".dockerignore",
        "backend/Dockerfile",
        "AUTOMATION.md",
        "CLAUDE.md",
        "backend/src/app/fetching/http.py",
        "docs/milestones/phase-2.md",
        "infra/terraform/iam.tf",
        "infra/terraform/billing.tf",
        "infra/terraform/budget.tf",
    ],
)
def test_reserved_paths_are_tier_c(path: str) -> None:
    result = classify(F(path, 1))
    assert result.tier == "C"
    assert f"touches {path}" in result.reasons


@pytest.mark.parametrize(
    "name",
    [
        "pytest.ini",
        ".pytest.ini",
        "pytest.toml",
        ".pytest.toml",
        "tox.ini",
        "setup.cfg",
        "ruff.toml",
        ".ruff.toml",
        "mypy.ini",
        ".mypy.ini",
        "pyrightconfig.json",
        ".coveragerc",
    ],
)
@pytest.mark.parametrize(
    "folder", ["", "backend/", "backend/tests/", "backend/src/app/rank/"]
)
def test_check_configuration_is_tier_c_anywhere(folder: str, name: str) -> None:
    path = f"{folder}{name}"
    result = classify(F(path, 2))
    assert result.tier == "C"
    assert result.reasons == [f"touches {path}"]


@pytest.mark.parametrize(
    "path",
    [
        "conftest.py",
        "backend/conftest.py",
        "backend/src/conftest.py",
        "backend/src/app/rank/conftest.py",
        "client/conftest.py",
        # A nearer pyproject.toml replaces the lint rules for its directory.
        "pyproject.toml",
        "backend/tests/pyproject.toml",
        "backend/src/app/rank/pyproject.toml",
    ],
)
def test_conftest_and_pyproject_outside_their_places_are_tier_c(path: str) -> None:
    assert classify(F(path, 1)).tier == "C"


@pytest.mark.parametrize(
    "path",
    [
        "client/tsconfig.json",
        "client/tsconfig.app.json",
        "client/.eslintrc.cjs",
        "client/eslint.config.js",
        "client/.prettierrc",
        "client/prettier.config.mjs",
        "client/jest.config.ts",
        "client/vitest.config.ts",
        "client/playwright.config.ts",
    ],
)
def test_the_clients_check_configuration_is_tier_c(path: str) -> None:
    assert classify(F(path, 1)).tier == "C"


@pytest.mark.parametrize(
    "path",
    [
        "backend/tests/rank/test_conftest.py",
        "backend/src/app/rank/not_conftest.py",
        "docs/pytest.ini.md",
        "backend/src/app/ruff.py",
    ],
)
def test_names_that_only_look_like_check_configuration_are_tier_a(path: str) -> None:
    assert classify(F(path, 1)).tier == "A"


def test_tier_c_outranks_tier_b() -> None:
    assert classify(F("PROJECT_PLAN.md", 1), F("scripts/board.py", 1)).tier == "C"


def test_rename_out_of_a_reserved_path_keeps_its_tier() -> None:
    assert classify(F("docs/old.md", 0, previous_path="scripts/x.py")).tier == "C"
    assert classify(F("docs/old.md", 0, previous_path="docs/adr/0001.md")).tier == "B"


def test_needs_human_is_tier_c_whatever_the_diff() -> None:
    result = classify(F("docs/x.md", 1), needs_human=True)
    assert result.tier == "C"
    assert result.reasons[0] == "needs-human PR or task"


def test_empty_diff_is_tier_b() -> None:
    assert tier.classify([], False).reasons == ["no changed files"]


# --- infrastructure ([tiers.infra] paths) ---------------------------------------------
# Every file the infra paths match is Tier C, however harmless its diff looks.

VARIABLE_DEFAULT = (
    '@@ -1,3 +1,3 @@\n variable "region" {\n-  default = "europe-west1"\n'
    '+  default = "europe-west2"\n }'
)


@pytest.mark.parametrize(
    "path",
    [
        "infra/main.tf",
        "infra/bootstrap.sh",
        "infra/deploy.sh",
        "deploy/run.tf",
        "network/main.tf",
        "backend/job.tf.json",
        "ops/dev.tfvars",
        "envs/dev.tfvars.json",
        "modules/web/user_data.tftpl",
    ],
)
def test_every_infra_file_is_tier_c_whatever_it_changes(path: str) -> None:
    result = classify(F(path, 2, patch=VARIABLE_DEFAULT))
    assert result.tier == "C"
    assert any(path in reason for reason in result.reasons)


@pytest.mark.parametrize(
    "path", ["config/settings.yaml", "src/stack.ts", "azure/main.bicep"]
)
def test_the_default_infra_paths_leave_other_tools_files_alone(path: str) -> None:
    # Only Terraform and infra/ are in the default; other tools go in a project's own paths.
    assert classify(F(path, 2, patch=VARIABLE_DEFAULT)).tier == "A"


@pytest.mark.parametrize(
    "path", [".terraform.lock.hcl", "envs/dev/.terraform.lock.hcl"]
)
def test_the_terraform_provider_lock_is_tier_b(path: str) -> None:
    # A provider upgrade is a dependency change: Tier B, not Tier A and not Tier C.
    assert classify(F(path, 2)).tier == "B"


def test_moving_a_file_out_of_infra_is_tier_c() -> None:
    moved = F(
        "tools/start.sh", 2, previous_path="infra/start.sh", patch=VARIABLE_DEFAULT
    )
    assert classify(moved).tier == "C"


def test_the_infra_paths_come_from_the_config() -> None:
    tier.use_config(fixture_config(tiers_infra__paths=["ops/*"]))
    assert classify(F("ops/deploy.sh", 2, patch=VARIABLE_DEFAULT)).tier == "C"
    assert classify(F("infra/main.tf", 2, patch=VARIABLE_DEFAULT)).tier == "A"
    assert classify(F("network/main.tf", 2, patch=VARIABLE_DEFAULT)).tier == "A"


# --- the split TOML file (backend/pyproject.toml) -------------------------------------

PYPROJECT = "backend/pyproject.toml"
PYPROJECT_TEXT = """[project]
name = "app"
dependencies = [
    "feedparser>=6.0.14",
    "typer>=0.27.3",
]

[dependency-groups]
dev = [
    "pytest>=9.1.1",
    "ruff>=0.17.0",
    "pytest-socket>=0.7.0",
]

[tool.ruff]
line-length = 100

[tool.ruff.lint]
select = ["E", "F"]

[[tool.mypy.overrides]]
module = ["feedparser"]
ignore_missing_imports = true

[tool.pytest.ini_options]
testpaths = ["tests"]
markers = [
    "live: touches the real network",
    "emulator: needs an emulator",
]
addopts = '-m "not live" --disable-socket'
"""


def pyproject_tier(patch: str | None, text: str | None = PYPROJECT_TEXT) -> Any:
    return classify(F(PYPROJECT, 2, patch=patch, text=text))


@pytest.mark.parametrize(
    "patch",
    [
        # A new dependency, in both lists, with the next table's header in the context.
        '@@ -3,2 +3,3 @@\n dependencies = [\n+    "httpx>=0.28.1",\n     "feedparser>=6.0.14",',
        (
            '@@ -11,3 +11,4 @@\n     "ruff>=0.17.0",\n     "pytest-socket>=0.7.0",\n+    "mypy>=2.4.0",'
            "\n ]\n\n [tool.ruff]"
        ),
        # A bumped and a removed dependency.
        '@@ -4 +4 @@\n-    "feedparser>=6.0.14",\n+    "feedparser>=6.1",',
        '@@ -4,2 +4 @@\n-    "feedparser>=6.0.14",\n     "typer>=0.27.3",',
        # The project's name.
        '@@ -2 +2 @@\n-name = "app"\n+name = "app2"',
    ],
)
def test_pyproject_dependency_changes_stay_tier_b(patch: str) -> None:
    result = pyproject_tier(patch)
    assert result.tier == "B"
    assert result.reasons == [f"touches {PYPROJECT}"]


@pytest.mark.parametrize(
    "patch",
    [
        # `addopts` is too far below its header for the context to show the table.
        '@@ -30,2 +30,2 @@\n ]\n-addopts = \'-m "not live" --disable-socket\'\n+addopts = ""',
        # Removed with nothing added, and at the end of a table.
        '@@ -29,3 +29,2 @@\n     "emulator: needs an emulator",\n ]\n-addopts = "x"',
        '@@ -16,2 +16 @@\n line-length = 100\n-select = ["E"]',
        # In a list, looking just like a dependency.
        '@@ -22,2 +22,3 @@\n module = ["feedparser"]\n+    "playwright",\n ignore = true',
        "@@ -16 +16 @@\n-line-length = 100\n+line-length = 200",
        '@@ -19 +19 @@\n-select = ["E", "F"]\n+select = ["F"]',
        "@@ -21 +21,2 @@\n [[tool.mypy.overrides]]\n+ignore_errors = true",
        # A table header added, removed, or moving what's below it out of its table.
        "@@ -0,0 +1,2 @@\n+[tool.coverage.run]\n+branch = false",
        "@@ -18,2 +18 @@\n-[tool.ruff.lint]\n select = []",
        "@@ -15,2 +15,3 @@\n+[other]\n [tool.ruff]\n line-length = 100",
        # The same settings without a [tool.*] header.
        '@@ -1,2 +1,3 @@\n+tool.ruff.line-length = 200\n [project]\n name = "app"',
    ],
)
def test_pyproject_tool_changes_are_tier_c(patch: str) -> None:
    result = pyproject_tier(patch)
    assert result.tier == "C"
    assert result.reasons == [
        f"{PYPROJECT} changes a [tool.*] table, which defines the checks"
    ]


def test_a_removed_line_belongs_to_the_table_above_it() -> None:
    patch = "@@ -1,4 +1,3 @@\n [a]\n x = 1\n-z = 2\n [b]"
    assert not tier.tool_settings_changed(patch, "[a]\nx = 1\n[tool.b]\ny = 1\n")
    assert tier.tool_settings_changed(patch, "[tool.a]\nx = 1\n[b]\ny = 1\n")


def test_every_added_line_moves_on_a_line() -> None:
    # Two added lines shift the third change into the [tool.b] table.
    patch = "@@ -1,2 +1,5 @@\n [a]\n+x = 1\n+y = 2\n [tool.b]\n+z = 3"
    assert tier.tool_settings_changed(patch, "[a]\nx = 1\ny = 2\n[tool.b]\nz = 3\n")


def test_pyproject_with_no_diff_or_text_is_tier_c() -> None:
    reason = f"{PYPROJECT}: file not readable, so no way to check its [tool.*] tables"
    assert pyproject_tier(None).reasons == [reason]
    assert pyproject_tier("@@ -1 +1 @@\n-a\n+b", text=None).reasons == [reason]


@pytest.mark.parametrize(
    ("path", "previous"), [("backend/x.toml", PYPROJECT), (PYPROJECT, "backend/x.toml")]
)
def test_pyproject_rename_with_no_change_is_tier_c(path: str, previous: str) -> None:
    assert classify(F(path, 0, previous_path=previous)).tier == "C"


def test_pyproject_mode_change_stays_tier_b() -> None:
    assert classify(F(PYPROJECT, 0)).tier == "B"


def test_moving_pyproject_away_is_tier_c() -> None:
    moved = F(
        "backend/project.toml", 2, previous_path=PYPROJECT, patch="@@ -1 +1 @@\n-a\n+b"
    )
    assert classify(moved).tier == "C"


def test_a_pyproject_has_its_check_settings_in_tool_tables() -> None:
    # Every line from the first [tool.*] header on must count, and a dependency must not.
    lines = PYPROJECT_TEXT.splitlines()
    first = next(i for i, ln in enumerate(lines) if ln.startswith("[tool."))
    addopts = next(i for i, ln in enumerate(lines) if ln.startswith("addopts"))
    assert first < addopts
    patch = f"@@ -{addopts + 1} +{addopts + 1} @@\n-{lines[addopts]}\n+addopts = ''"
    assert tier.tool_settings_changed(patch, PYPROJECT_TEXT)
    dep = next(
        i for i, ln in enumerate(lines) if ln.strip().startswith('"pytest-socket')
    )
    patch = f'@@ -{dep + 1} +{dep + 1} @@\n-{lines[dep]}\n+    "pytest-socket>=1",'
    assert not tier.tool_settings_changed(patch, PYPROJECT_TEXT)


def test_only_the_configured_split_toml_paths_are_split() -> None:
    # Split only the root file (as the defaults do): the backend's is then Tier C whole.
    tier.use_config(fixture_config(tiers__split_toml=["pyproject.toml"]))
    patch = '@@ -2 +2 @@\n-name = "app"\n+name = "app2"'
    assert (
        classify(F("pyproject.toml", 2, patch=patch, text=PYPROJECT_TEXT)).tier == "A"
    )
    nested = classify(F(PYPROJECT, 2, patch=patch, text=PYPROJECT_TEXT))
    assert (nested.tier, nested.reasons) == ("C", [f"touches {PYPROJECT}"])


# --- size limit and other blocks ---------------------------------------------------


def test_one_size_limit_applies_to_every_tier() -> None:
    for path in (EXTRACT_FILE, "backend/src/app/models.py"):
        assert classify(F(path, MAX_SRC_LINES + 1)).blocks == [
            f"{MAX_SRC_LINES + 1} source lines added (limit 400): split it"
        ]
    assert classify(F("backend/tests/a.py", MAX_TOTAL_LINES + 1)).blocks == [
        f"{MAX_TOTAL_LINES + 1} lines changed in total (limit 1500): split it"
    ]


def test_size_at_the_limit_is_fine() -> None:
    result = classify(
        F(EXTRACT_FILE, MAX_SRC_LINES),
        F("backend/tests/a.py", MAX_TOTAL_LINES - MAX_SRC_LINES),
    )
    assert result.blocks == []


def test_client_source_counts_towards_the_source_limit() -> None:
    assert classify(F("client/src/app.ts", MAX_SRC_LINES + 1)).blocks


@pytest.mark.parametrize(
    "path",
    [
        "client/e2e/helpers.ts",  # imported only by the Playwright specs
        "client/e2e/fixtures/feed.json",
        "client/src/feedback/test-env.ts",  # imported only by Vitest tests
    ],
)
def test_client_test_only_helpers_count_as_test_lines_not_source(path: str) -> None:
    result = classify(F(path, MAX_SRC_LINES + 1))
    assert result.blocks == []


def test_client_test_helpers_still_count_towards_the_total_limit() -> None:
    result = classify(F("client/e2e/helpers.ts", MAX_TOTAL_LINES + 1))
    assert result.blocks == [
        f"{MAX_TOTAL_LINES + 1} lines changed in total (limit 1500): split it"
    ]


def test_generated_files_do_not_count_towards_the_limits() -> None:
    result = classify(
        F("eval/results/2026-10-17.json", 4000),
        F("backend/uv.lock", 3000),
        F("client/package-lock.json", 3000),
    )
    assert result.blocks == []


def test_the_size_limits_come_from_the_config() -> None:
    tier.use_config(fixture_config(size__max_source_lines=10, size__max_total_lines=20))
    assert classify(F(EXTRACT_FILE, 11), F("backend/tests/a.py", 10)).blocks == [
        "11 source lines added (limit 10): split it",
        "21 lines changed in total (limit 20): split it",
    ]


RANK_A, RANK_B = "backend/src/app/rank/a.py", "backend/src/app/rank/b.py"
CI_FILE = ".github/workflows/ci.yml"
BASE_SHA = "0ba5e00" + "6" * 33  # the PR's base, the parent of its first commit
FMT_SHA = "abc1234" + "5" * 33  # a commit that only reformats
FEAT_SHA = "9f8e7d6" + "1" * 33  # a commit that adds code
MERGE_SHA = "3e60e0d" + "7" * 33  # a merge commit, with two parents


def gh_file(name: str, additions: int, deletions: int = 0) -> dict[str, Any]:
    """A file as GitHub lists it in a PR's files or a compare's."""
    return {
        "filename": name,
        "status": "modified",
        "additions": additions,
        "deletions": deletions,
        "changes": additions + deletions,
    }


def pr_commit(sha: str, *parents: str) -> dict[str, Any]:
    """A commit as `pulls/<n>/commits` lists it, with its parents."""
    when = {"date": "2026-12-01T10:00:00Z"}
    return {
        "sha": sha,
        "commit": {"message": "x", "committer": when},
        "parents": [{"sha": p} for p in parents],
    }


# The fifth acceptance example: the first commit reformats 900 source lines (450 added,
# 450 removed) and the second adds 200 in another file. The PR's own diff counts 650
# source lines; what changed after the reformat, 200.
REFORMAT_FIRST = [pr_commit(FMT_SHA, BASE_SHA), pr_commit(FEAT_SHA, FMT_SHA)]
PR_FILES = [gh_file(RANK_A, 450, 450), gh_file(RANK_B, 200)]
AFTER_REFORMAT = [gh_file(RANK_B, 200)]
CONFIRMED = "Formatting only: abc1234"
NOT_COUNTED = " (not counted: formatting-only commit abc1234, confirmed by the review)"


def review(*lines: str) -> str:
    return "\n".join(["## Independent review", "No defects.", CHECKS_LINE, *lines])


def reviewed(*lines: str, head: str = FEAT_SHA) -> list[dict[str, Any]]:
    """The owner's latest Independent review, with these lines, and a delivery review, both
    checked at `head` and posted after the commits."""
    delivery = f"**Delivery review**\n**Verdict:** merge. Checked at {head[:7]}."
    comments = owned(review(*lines, f"Checked at {head}"), delivery)
    return [{**c, "created_at": "2026-12-01T11:00:00Z"} for c in comments]


def size_github(
    monkeypatch: pytest.MonkeyPatch,
    files: list[dict[str, Any]],
    comments: list[dict[str, Any]],
    commits: list[dict[str, Any]] = REFORMAT_FIRST,
    compare: list[dict[str, Any]] = AFTER_REFORMAT,
) -> list[str]:
    """Answer the REST reads of `tier classify` and `tier merge` for PR #70, whose head is
    the last of `commits` and which is otherwise ready to merge. A compare of any commit
    with the head lists `compare`. Returns the paths read."""
    calls: list[str] = []
    runs = [check_run(n) for n in tier.cfg().get("checks", "required")]
    head = commits[-1]["sha"] if commits else FEAT_SHA
    pr_data = pr(head={"sha": head, "repo": {"full_name": REPO}})

    def gh_api(path: str, *extra: str, paginate: bool = False) -> Any:
        calls.append(path)
        if path == "pulls/70":
            return pr_data
        if path.startswith("pulls/70/files"):
            return files
        if path == "issues/70":
            return {"labels": []}
        if path.startswith("issues/70/comments"):
            return comments
        if path.startswith("pulls/70/commits"):
            return commits
        if found := re.fullmatch(r"commits/(\w+)", path):
            return next(c for c in commits if c["sha"] == found.group(1))
        if path.startswith("compare/"):
            page = {"status": "ahead", "files": compare}
            return [page] if paginate else page
        if found := CHECKS_PATH_RE.match(path):
            items = runs if found.group(2) == "check-runs" else []
            return check_pages(found.group(2), items, paginate)
        raise AssertionError(f"unexpected REST read: {path}")

    monkeypatch.setattr(tier, "gh_api", gh_api)
    return calls


def read(calls: list[str], prefix: str) -> list[str]:
    return [p for p in calls if p.startswith(prefix)]


def classify_output(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    *files: Any,
) -> list[str]:
    size_github(monkeypatch, [], [])  # no comments, should classify read them
    monkeypatch.setattr(tier, "fetch_pr", lambda number: pr(number=number))
    monkeypatch.setattr(tier, "fetch_files", lambda number: list(files))
    monkeypatch.setattr(tier, "linked_task_labels", lambda body: [])
    tier.cmd_classify(70, label=False)
    return capsys.readouterr().out.splitlines()


def test_classify_prints_the_size_under_the_tier_for_every_pr(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    lines = classify_output(
        monkeypatch, capsys, F(EXTRACT_FILE, 120), F("backend/tests/a.py", 360)
    )
    assert lines[0].startswith("PR #70: Tier")
    assert lines[1] == "  size: 120 of 400 source lines, 480 of 1500 lines in total"
    assert not [ln for ln in lines if "merge blocked" in ln]


def test_classify_prints_the_size_and_still_blocks_an_oversize_pr(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    lines = classify_output(monkeypatch, capsys, F(EXTRACT_FILE, 450))
    assert lines[1] == "  size: 450 of 400 source lines, 450 of 1500 lines in total"
    assert "  ! merge blocked: 450 source lines added (limit 400): split it" in lines


def test_classify_size_line_ignores_generated_files(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    lines = classify_output(monkeypatch, capsys, F("backend/uv.lock", 900))
    assert lines[1] == "  size: 0 of 400 source lines, 0 of 1500 lines in total"


def test_classify_size_line_names_the_configured_limits(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    tier.use_config(
        fixture_config(size__max_source_lines=200, size__max_total_lines=300)
    )
    lines = classify_output(monkeypatch, capsys, F(EXTRACT_FILE, 5))
    assert lines[1] == "  size: 5 of 200 source lines, 5 of 300 lines in total"


SIZE_CASES = [
    [],
    [F(EXTRACT_FILE, MAX_SRC_LINES)],
    [F(EXTRACT_FILE, MAX_SRC_LINES + 1)],
    [F("backend/tests/a.py", MAX_TOTAL_LINES + 1)],
    [F(EXTRACT_FILE, MAX_SRC_LINES + 1), F("backend/tests/a.py", MAX_TOTAL_LINES)],
    [F("backend/uv.lock", 5000), F("client/e2e/helpers.ts", 10)],
]


@pytest.mark.parametrize("files", SIZE_CASES)
def test_size_blocks_agree_with_size_counts(files: list[Any]) -> None:
    counts = tier.size_counts(files)
    blocks = tier.size_blocks(files)
    assert any("source lines" in b for b in blocks) == (counts.source > MAX_SRC_LINES)
    assert any("in total" in b for b in blocks) == (counts.total > MAX_TOTAL_LINES)


def test_size_counts_is_a_frozen_pair_of_counts() -> None:
    counts = tier.size_counts([F(EXTRACT_FILE, 7), F("backend/tests/a.py", 3)])
    assert counts == tier.SizeCount(source=7, total=10)
    assert classify(F(EXTRACT_FILE, 7)).size == tier.SizeCount(source=7, total=7)


# --- what the size count leaves out: removed lines and a confirmed first-commit reformat --


def classify_lines(capsys: pytest.CaptureFixture[str]) -> list[str]:
    """Run `tier classify 70` and return what it prints."""
    tier.cmd_classify(70, label=False)
    return capsys.readouterr().out.splitlines()


def blocked(lines: list[str]) -> list[str]:
    return [ln.split("merge blocked: ", 1)[1] for ln in lines if "merge blocked" in ln]


@pytest.mark.parametrize(
    ("additions", "deletions", "size_line", "blocks"),
    [
        (50, 600, "50 of 400 source lines, 650 of 1500 lines in total", []),
        (300, 300, "300 of 400 source lines, 600 of 1500 lines in total", []),
        (
            450,
            0,
            "450 of 400 source lines, 450 of 1500 lines in total",
            ["450 source lines added (limit 400): split it"],
        ),
        (
            0,
            1600,
            "0 of 400 source lines, 1600 of 1500 lines in total",
            ["1600 lines changed in total (limit 1500): split it"],
        ),
    ],
)
def test_removed_source_lines_count_towards_the_total_limit_only(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    additions: int,
    deletions: int,
    size_line: str,
    blocks: list[str],
) -> None:
    size_github(monkeypatch, [gh_file(RANK_A, additions, deletions)], reviewed())
    lines = classify_lines(capsys)
    assert (lines[1], blocked(lines)) == (f"  size: {size_line}", blocks)


def test_a_changed_file_built_without_deletions_counts_every_line_as_added() -> None:
    assert tier.size_counts([F(RANK_A, 450)]) == tier.SizeCount(source=450, total=450)


@pytest.mark.parametrize("line", [CONFIRMED, "**Formatting only:** ABC1234"])
def test_a_confirmed_first_commit_reformat_is_left_out_of_the_size(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], line: str
) -> None:
    calls = size_github(monkeypatch, PR_FILES, reviewed(line))
    lines = classify_lines(capsys)
    assert lines[1] == (
        f"  size: 200 of 400 source lines, 200 of 1500 lines in total{NOT_COUNTED}"
    )
    assert blocked(lines) == []
    assert read(calls, "compare/")[0].startswith(f"compare/{FMT_SHA}...{FEAT_SHA}")
    tier.cmd_merge(70, dry_run=True)  # exits 1, printing the failures, if it refuses
    assert f"PR #70: gate passes at {FEAT_SHA[:7]}" in capsys.readouterr().out


def test_later_edits_to_reformatted_lines_still_count(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    # Reformat 450 lines, then rewrite 300 of them: the PR's own diff for the file is the
    # size of the reformat, and the compare from the reformat shows the rewrite.
    size_github(
        monkeypatch,
        [gh_file(RANK_A, 450, 450)],
        reviewed(CONFIRMED),
        compare=[gh_file(RANK_A, 300, 300)],
    )
    lines = classify_lines(capsys)
    assert lines[1] == (
        f"  size: 300 of 400 source lines, 600 of 1500 lines in total{NOT_COUNTED}"
    )
    assert blocked(lines) == []


@pytest.mark.parametrize(
    "commits",
    [
        # The reformat is the second commit, after one that adds 200 lines.
        [pr_commit(FEAT_SHA, BASE_SHA), pr_commit(FMT_SHA, FEAT_SHA)],
        # The reformat is first, but a merge commit follows it.
        [
            pr_commit(FMT_SHA, BASE_SHA),
            pr_commit(MERGE_SHA, FMT_SHA, BASE_SHA),
            pr_commit(FEAT_SHA, MERGE_SHA),
        ],
    ],
    ids=["second-commit", "merge-commit-after"],
)
def test_a_reformat_that_is_not_the_first_of_one_line_of_commits_counts(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    commits: list[dict[str, Any]],
) -> None:
    head = commits[-1]["sha"]
    calls = size_github(monkeypatch, PR_FILES, reviewed(CONFIRMED, head=head), commits)
    with pytest.raises(SystemExit) as exit_info:
        tier.cmd_merge(70, dry_run=True)
    assert exit_info.value.code == 1
    out = capsys.readouterr().out
    assert "650 source lines added (limit 400): split it" in out
    assert "formatting-only commit abc1234 is not the PR's first commit: counted" in out
    assert read(calls, "compare/") == []


def test_a_first_commit_reformat_in_a_test_first_pr_counts(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    # The reformat is first, and the test author's commit follows it: in a test-first PR the
    # reformat goes in a PR of its own, so the test change report still sees the tests.
    tests_sha = "7e57c0d" + "2" * 33
    by_test_author = pr_commit(tests_sha, FMT_SHA)
    by_test_author["commit"]["message"] = "test: add tests\n\nTest-Author: yes"
    commits = [
        pr_commit(FMT_SHA, BASE_SHA),
        by_test_author,
        pr_commit(FEAT_SHA, tests_sha),
    ]
    calls = size_github(monkeypatch, PR_FILES, reviewed(CONFIRMED), commits)
    with pytest.raises(SystemExit) as exit_info:
        tier.cmd_merge(70, dry_run=True)
    assert exit_info.value.code == 1
    out = capsys.readouterr().out
    assert "650 source lines added (limit 400): split it" in out
    assert (
        "formatting-only commit abc1234 is not allowed in a test-first PR: counted; "
        "put the reformat in its own PR"
    ) in out
    assert read(calls, "compare/") == []


@pytest.mark.parametrize(
    ("comments", "note"),
    [
        # Only an earlier review names it.
        (owned(review(CONFIRMED)) + reviewed(), None),
        # The named commit is not one of the PR's.
        (
            reviewed("Formatting only: def5678"),
            "formatting-only commit def5678 is not in this PR: counted",
        ),
        # Another account's comment names it, after the owner's review.
        (reviewed() + owned(review(CONFIRMED), login="someone-else"), None),
        # The reviewer says it isn't formatting only.
        (
            reviewed(
                "Formatting only: n/a (abc1234 differs from the formatter output)"
            ),
            None,
        ),
    ],
    ids=["earlier-review", "not-in-pr", "other-account", "placeholder"],
)
def test_a_reformat_the_latest_owner_review_does_not_confirm_counts(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    comments: list[dict[str, Any]],
    note: str | None,
) -> None:
    calls = size_github(monkeypatch, PR_FILES, comments)
    lines = classify_lines(capsys)
    assert lines[1] == "  size: 650 of 400 source lines, 1100 of 1500 lines in total"
    assert blocked(lines) == ["650 source lines added (limit 400): split it"]
    assert read(calls, "compare/") == []
    if note:
        assert [ln for ln in lines[2:] if note in ln]
    else:
        assert read(calls, "pulls/70/commits") == []


def test_a_compare_of_300_files_leaves_nothing_out(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    many = [gh_file(f"docs/page-{n}.md", 1) for n in range(300)]
    size_github(monkeypatch, PR_FILES, reviewed(CONFIRMED), compare=many)
    lines = classify_lines(capsys)
    assert lines[1] == "  size: 650 of 400 source lines, 1100 of 1500 lines in total"
    assert blocked(lines) == ["650 source lines added (limit 400): split it"]
    note = "formatting-only commit abc1234: too many files to compare: counted"
    assert [ln for ln in lines[2:] if note in ln]


def test_a_tier_c_pr_takes_its_size_line_and_blocks_from_one_count(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    ci = gh_file(CI_FILE, 5)
    size_github(
        monkeypatch,
        [*PR_FILES, ci],
        reviewed(CONFIRMED),
        compare=[*AFTER_REFORMAT, ci],
    )
    lines = classify_lines(capsys)
    assert lines[0] == "PR #70: Tier C"
    assert lines[1] == (
        f"  size: 200 of 400 source lines, 205 of 1500 lines in total{NOT_COUNTED}"
    )
    assert blocked(lines) == []


def test_a_pr_within_the_limits_reads_no_commits_or_compare(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    calls = size_github(monkeypatch, AFTER_REFORMAT, reviewed(CONFIRMED))
    lines = classify_lines(capsys)
    assert lines[1] == "  size: 200 of 400 source lines, 200 of 1500 lines in total"
    assert read(calls, "pulls/70/commits") == read(calls, "compare/") == []


@pytest.mark.parametrize(
    ("line", "shas"),
    [
        (CONFIRMED, ["abc1234"]),
        ("**Formatting only:** ABC1234", ["abc1234"]),
        ("**Formatting only**: abc1234", ["abc1234"]),
        ("- formatting only:   abc1234", ["abc1234"]),
        ("Formatting only: **abc1234**.", ["abc1234"]),
        (f"Formatting only: {FMT_SHA}", [FMT_SHA]),
        ("Formatting only: abc1234, 9f8e7d6", ["abc1234", "9f8e7d6"]),
        ("Formatting only: abc1234 9f8e7d6", ["abc1234", "9f8e7d6"]),
        ("Formatting only: n/a (abc1234 differs from the formatter output)", []),
        ("Formatting only: none (abc1234 is not the formatter's output)", []),
        ("Formatting only: abc1234 matches the formatter's output", []),
        ("> Formatting only: abc1234", []),
        ("  > Formatting only: abc1234", []),
        ("Formatting only: abc12", []),  # shorter than 7 characters
        ("Formatting only:\nabc1234", []),  # an empty field doesn't take the next line
    ],
)
def test_the_formatting_only_line_is_read_in_the_forms_reviewers_write(
    line: str, shas: list[str]
) -> None:
    assert tier.formatting_shas(review(line)) == shas


EVAL_BLOCK = (
    "changes the evaluation expectations or scorer alongside the code they score"
)


@pytest.mark.parametrize(
    "path",
    ["eval/urls.yaml", "eval/boilerplate.txt", "backend/src/app/eval/scorer.py"],
)
def test_evaluation_rules_cannot_change_with_extraction_code(path: str) -> None:
    result = classify(F(EXTRACT_FILE, 1), F(path, 1))
    assert result.blocks == [EVAL_BLOCK]
    assert classify(F(path, 1)).blocks == []


def test_touching_the_evaluation_triggers_is_noted_for_the_gate() -> None:
    assert classify(F(EXTRACT_FILE, 1)).touches_evaluation
    assert classify(F("docs/x.py", 1, previous_path=EXTRACT_FILE)).touches_evaluation
    assert not classify(F("backend/src/app/rank/a.py", 1)).touches_evaluation


def test_no_evaluation_triggers_means_no_evaluation_rules() -> None:
    tier.use_config(fixture_config(evaluation__triggers=[]))
    result = classify(F(EXTRACT_FILE, 1), F("eval/urls.yaml", 1))
    assert not result.touches_evaluation
    assert result.blocks == []


# --- gate_failures ---------------------------------------------------------------


def pr(**overrides: Any) -> dict[str, Any]:
    data: dict[str, Any] = {
        "number": 70,
        "title": "fix: x",
        "state": "open",
        "merged": False,
        "draft": False,
        "base": {"ref": "main"},
        "head": {"sha": HEAD, "repo": {"full_name": REPO}},
        "labels": [],
        "mergeable_state": "clean",
        "body": CLEAN_BODY,
    }
    data.update(overrides)
    return data


GREEN = {"lint": "success", "test": "success", "docker": "success"}
REVIEWED = owned(
    f"## Independent review\nChecked at {HEAD}\nNo defects.\n{CHECKS_LINE}",
    f"**Delivery review**\n**Verdict:** merge. Checked at {HEAD[:7]}.",
)
TIER_A = tier.Classification("A")
TIER_B = tier.Classification("B")
TIER_B_BODY = CLEAN_BODY.replace(
    "Closes #70 · Tier A\n",
    "Closes #70 · Tier B\n**Confirm later:** Weight 0.25. Reason: x. To undo: change y.\n",
)


def test_gate_passes_when_everything_holds() -> None:
    assert tier.gate_failures(pr(), TIER_A, GREEN, REVIEWED) == []


def test_gate_passes_tier_b_with_a_confirm_later_entry() -> None:
    assert tier.gate_failures(pr(body=TIER_B_BODY), TIER_B, GREEN, REVIEWED) == []


@pytest.mark.parametrize(
    ("overrides", "expected"),
    [
        ({"draft": True}, "PR is a draft"),
        ({"state": "closed"}, "PR is not open"),
        ({"base": {"ref": "issue-1-x"}}, "base is issue-1-x, not main"),
        ({"labels": [{"name": "hold"}]}, "'hold' label set"),
        ({"mergeable_state": "blocked"}, "mergeable_state is 'blocked', not 'clean'"),
        ({"body": "## For human review\nNone\n"}, "body has no 'Closes #N'"),
        ({"body": "Closes #70\n"}, "body has no '## For human review' section"),
        (
            {"body": "Closes #70\n## For human review\nPending independent review\n"},
            "'For human review' is still pending",
        ),
    ],
)
def test_gate_refuses(overrides: dict[str, Any], expected: str) -> None:
    assert expected in tier.gate_failures(pr(**overrides), TIER_A, GREEN, REVIEWED)


def test_gate_refuses_tier_c() -> None:
    failures = tier.gate_failures(pr(), tier.Classification("C"), GREEN, REVIEWED)
    assert failures == ["Tier C: the human merges it"]


def test_gate_refuses_anything_classify_blocked() -> None:
    blocked = tier.Classification(
        "A", blocks=["1600 lines changed in total (limit 1500): split it"]
    )
    assert tier.gate_failures(pr(), blocked, GREEN, REVIEWED) == blocked.blocks


def test_gate_needs_every_required_check_green() -> None:
    failures = tier.gate_failures(
        pr(), TIER_A, {"lint": "success", "test": "failure"}, REVIEWED
    )
    assert failures == ["check 'test' is failure", "check 'docker' is missing"]


def test_the_base_branch_comes_from_the_config() -> None:
    tier.use_config(fixture_config(project__default_branch="trunk"))
    assert tier.gate_failures(pr(), TIER_A, GREEN, REVIEWED) == [
        "base is main, not trunk"
    ]
    assert tier.gate_failures(pr(base={"ref": "trunk"}), TIER_A, GREEN, REVIEWED) == []


def test_unresolved_defect_blocks_but_resolved_one_does_not() -> None:
    body = CLEAN_BODY.replace(
        "- Judgement call",
        "- **Defect:** crashes on empty input.\n"
        "- **Resolved** in 1a2b3c4: **Defect:** wrong log field.\n- Judgement call",
    )
    assert tier.gate_failures(pr(body=body), TIER_A, GREEN, REVIEWED) == [
        "1 unresolved **Defect:** item(s)"
    ]


def test_a_feature_with_only_resolved_defects_can_merge() -> None:
    body = CLEAN_BODY.replace(
        "- Judgement call", "- **Resolved** in 1a2b3c4: **Defect:** x\n- J"
    )
    comments = [
        *REVIEWED,
        *owned(
            f"## Independent review (second)\nChecked at {HEAD}\nClean.\n{CHECKS_LINE}"
        ),
    ]
    data = pr(title="feat(rank): x", body=body)
    assert tier.gate_failures(data, TIER_A, GREEN, comments) == []


def test_defect_outside_the_section_is_ignored() -> None:
    body = CLEAN_BODY + "\n## Design notes\n- **Defect:** an example in prose\n"
    assert tier.gate_failures(pr(body=body), TIER_A, GREEN, REVIEWED) == []


def test_reviewer_can_stop_a_pr_with_needs_human() -> None:
    body = CLEAN_BODY.replace(
        "- Judgement call", "- **Needs human:** changes ranking.\n- J"
    )
    assert tier.gate_failures(pr(body=body), TIER_A, GREEN, REVIEWED) == [
        "reviewer marked an item **Needs human:**"
    ]


def test_needs_human_mentioned_mid_sentence_still_blocks_the_merge() -> None:
    body = CLEAN_BODY.replace(
        "- Judgement call", "- Note: **Needs human:** changes ranking.\n- J"
    )
    assert tier.gate_failures(pr(body=body), TIER_A, GREEN, REVIEWED) == [
        "reviewer marked an item **Needs human:**"
    ]


def test_needs_human_the_lead_decided_and_resolved_does_not_block() -> None:
    body = CLEAN_BODY.replace(
        "- Judgement call",
        "- **Resolved** in 1a2b3c4: **Needs human:** decided, see Confirm later.\n- J",
    )
    assert tier.gate_failures(pr(body=body), TIER_A, GREEN, REVIEWED) == []


DELIVERY_MISSING = (
    f"no 'Delivery review' with 'Verdict: merge' naming the head SHA {HEAD[:7]}"
)


@pytest.mark.parametrize(
    "delivery",
    [
        "Delivery review: Verdict: merge. Checked at 9999999",  # an older head
        f"Delivery review: Verdict: not ready. Checked at {HEAD[:7]}",
        f"Delivery review: checked {HEAD[:7]}",  # no verdict
        f"Lead review\nVerdict: merge. Checked at {HEAD[:7]}",  # the old heading
        f"Delivery review\nVerdict:\nmerge the other one first. Checked at {HEAD[:7]}",
    ],
)
def test_delivery_review_must_say_merge_at_the_current_head(delivery: str) -> None:
    comments = owned(REVIEWED[0]["body"], delivery)
    assert tier.gate_failures(pr(), TIER_A, GREEN, comments) == [DELIVERY_MISSING]


def test_independent_review_comment_is_required() -> None:
    assert tier.gate_failures(pr(), TIER_A, GREEN, REVIEWED[1:]) == [
        "no 'Independent review' comment from the owner account"
    ]


def test_review_comments_from_other_accounts_do_not_count() -> None:
    comments = [{**c, "user": {"login": "someone-else"}} for c in REVIEWED]
    assert tier.gate_failures(pr(), TIER_A, GREEN, comments) == [
        "no 'Independent review' comment from the owner account",
        DELIVERY_MISSING,
    ]


def test_the_owner_is_trusted_by_login_not_by_association() -> None:
    # GitHub marks a collaborator or a stranger with their own association, but the owner's
    # agents post as the owner: only the configured login counts.
    posing = [
        {**c, "user": {"login": "someone-else"}, "author_association": "OWNER"}
        for c in REVIEWED
    ]
    assert (
        "no 'Independent review' comment from the owner account"
        in tier.gate_failures(pr(), TIER_A, GREEN, posing)
    )
    no_user = [{"body": c["body"], "author_association": "OWNER"} for c in REVIEWED]
    assert (
        "no 'Independent review' comment from the owner account"
        in tier.gate_failures(pr(), TIER_A, GREEN, no_user)
    )


def test_the_owner_login_matches_in_any_case() -> None:
    # GitHub logins are case-insensitive.
    comments = owned(*(c["body"] for c in REVIEWED), login=OWNER.upper())
    assert tier.gate_failures(pr(), TIER_A, GREEN, comments) == []


def test_with_no_owner_configured_no_review_is_trusted() -> None:
    tier.use_config(fixture_config(project__owner=""))
    failures = tier.gate_failures(
        pr(), TIER_A, GREEN, owned(*(c["body"] for c in REVIEWED), login="")
    )
    assert (
        failures[0]
        == "no owner login in .factory/config.toml, so no review can be trusted"
    )
    assert "no 'Independent review' comment from the owner account" in failures


def test_fork_prs_are_refused() -> None:
    head = {"sha": HEAD, "repo": {"full_name": "someone/app"}}
    assert tier.gate_failures(pr(head=head), TIER_A, GREEN, REVIEWED) == [
        "head branch is not in this repository"
    ]


@pytest.mark.parametrize(
    "item",
    [
        "- **Defect**: colon outside the bold",
        "- **defect:** lower case",
        "- **Defect:** the cap is not **Resolved** by this change",  # no "in <sha>"
    ],
)
def test_defect_marker_variants_block(item: str) -> None:
    body = CLEAN_BODY.replace("- Judgement call", f"{item}\n- Judgement call")
    assert tier.gate_failures(pr(body=body), TIER_A, GREEN, REVIEWED) == [
        "1 unresolved **Defect:** item(s)"
    ]


@pytest.mark.parametrize(
    "item", ["- **Needs human**: wording", "- **needs  human:** x"]
)
def test_needs_human_marker_variants_block(item: str) -> None:
    body = CLEAN_BODY.replace("- Judgement call", f"{item}\n- Judgement call")
    assert tier.gate_failures(pr(body=body), TIER_A, GREEN, REVIEWED) == [
        "reviewer marked an item **Needs human:**"
    ]


NEW_ORDER_BODY = """Closes #70 · Tier A

## Context
Why this is wanted.

## Task
**Summary:** what is built.

## Summary
Fixes the thing.

## For human review
- **Defect:** the gate must see this item.

## Evidence

<details><summary>Contracts, design notes and follow-ups</summary>

**Design notes:** an earlier draft had a **Defect:** here.
**Needs human:** quoted from the evidence.

</details>

<details><summary>Acceptance criteria</summary>

- [x] done

</details>
"""


def test_gate_reads_human_review_below_context_task_and_summary() -> None:
    section = tier.human_review_section(NEW_ORDER_BODY)
    assert section is not None
    assert "the gate must see this item" in section
    assert "Fixes the thing" not in section
    assert "Why this is wanted" not in section
    assert "earlier draft" not in section
    assert "quoted from the evidence" not in section
    assert tier.gate_failures(pr(body=NEW_ORDER_BODY), TIER_A, GREEN, REVIEWED) == [
        "1 unresolved **Defect:** item(s)"
    ]


def test_gate_passes_a_section_with_why_tier_c_and_lower_priority() -> None:
    body = CLEAN_BODY.replace(
        "- Judgement call",
        "- **Why Tier C:** touches the gate; a bad edit could let a PR merge unreviewed.\n"
        "- Judgement call",
    ).replace(
        "\n## Summary",
        "- **Lower priority:**\n  - A minor test gap.\n\n## Summary",
    )
    assert "**Why Tier C:**" in body
    assert "**Lower priority:**" in body
    assert tier.gate_failures(pr(body=body), TIER_A, GREEN, REVIEWED) == []


def test_gate_still_passes_the_old_order() -> None:
    assert tier.gate_failures(pr(body=CLEAN_BODY), TIER_A, GREEN, REVIEWED) == []


def test_a_second_human_review_section_is_refused() -> None:
    body = CLEAN_BODY + "\n## For human review\n- **Defect:** hidden down here\n"
    assert "body has more than one 'For human review' section" in tier.gate_failures(
        pr(body=body), TIER_A, GREEN, REVIEWED
    )


# --- gate_failures: the latest review must cover the head ------------------------------

EARLIER = (
    "e4e4e4e" + "8" * 33
)  # the commit a review checked; HEAD comes one commit after it
OLD_HEAD = "01dbead" + "9" * 33  # the head a review checked, before a rebase
UNCOVERED = (
    f"the latest 'Independent review' doesn't cover the head {HEAD[:7]}: "
    "the commits since need a second review"
)
NO_REVIEW = "no 'Independent review' comment from the owner account"
TEST_ONLY = (
    f"**Defect:** no test for empty input. **Resolved** in {HEAD[:7]}: test added."
)
WORDING = f"**Defect:** the help is unclear. **Resolved** in {HEAD[:7]}: reworded."
ACCEPTED = (
    f"**Defect:** a rare case is slow. **Resolved** in {HEAD[:7]}: accepted, cheap"
)


class Unchanged:
    """A fake `rebase_unchanged`: it answers `result` and records what it was asked."""

    def __init__(self, result: bool = False) -> None:
        self.result = result
        self.calls: list[tuple[str, str]] = []

    def __call__(self, reviewed: str, head: str, cwd: Path | None = None) -> bool:
        self.calls.append((reviewed, head))
        return self.result


@pytest.fixture(autouse=True)
def rebase_check(monkeypatch: pytest.MonkeyPatch) -> Unchanged:
    """`rebase_unchanged` runs git and may fetch, so no test here reaches the real one."""
    fake = Unchanged()
    monkeypatch.setattr(tier, "rebase_unchanged", fake)
    return fake


def timed(sha: str, message: str, at: str, parent: str = BASE_SHA) -> dict[str, Any]:
    """A commit as `commits/<sha>` gives it, committed at `at` (hh:mm) on 2026-12-01."""
    return {
        "sha": sha,
        "commit": {"message": message, "committer": {"date": f"2026-12-01T{at}:00Z"}},
        "parents": [{"sha": parent}],
    }


def reworked(*messages: str) -> list[dict[str, Any]]:
    """EARLIER at 09:00, then a commit for each message after 10:00, the last being HEAD
    at 11:00."""
    commits = [timed(EARLIER, "feat: x", "09:00")]
    for i, message in enumerate(messages, 1):
        last = i == len(messages)
        sha = HEAD if last else f"{i:07d}" + "6" * 33
        at = "11:00" if last else f"10:{10 * i:02d}"
        commits.append(timed(sha, message, at, commits[-1]["sha"]))
    return commits


def reviewed_at(line: str, posted: str = "10:00") -> list[dict[str, Any]]:
    """The owner's Independent review with this line, posted at `posted` (hh:mm) on
    2026-12-01, and a Delivery review naming HEAD."""
    review = f"## Independent review\n{line}\nNo defects.\n{CHECKS_LINE}"
    comments = owned(review, REVIEWED[1]["body"])
    return [{**c, "created_at": f"2026-12-01T{posted}:00Z"} for c in comments]


def with_resolved(item: str) -> str:
    return CLEAN_BODY.replace("- Judgement call", f"- {item}\n- Judgement call")


@pytest.mark.parametrize(
    ("messages", "item"),
    [
        (["fix: address review"], None),  # PR #251 before its 2nd review
        (["test: cover the empty case", "test(tier): another"], TEST_ONLY),
        (["test!: drop a stale case"], TEST_ONLY),
        (["test(tier)!: drop a stale case"], TEST_ONLY),
        (["fix: handle the empty case"], TEST_ONLY),
        (["docs: reword the note"], WORDING),  # no wording-only route
        (["fix: address review"], ACCEPTED),
        (["test: cover the guard", "refactor: tidy"], TEST_ONLY),
        (["refactor: tidy", "test: cover the guard"], TEST_ONLY),
        (["tests: add cases"], TEST_ONLY),
        (["testing: x"], TEST_ONLY),
        (["Merge branch 'main' into task-9-x"], TEST_ONLY),
        (['Revert "test: cover the guard"'], TEST_ONLY),
        (["wip test: cover the guard"], TEST_ONLY),
        (["fix: x\n\ntest: cover the guard"], TEST_ONLY),
        (["test(tier: unclosed scope"], TEST_ONLY),
        (["feat: more"], TEST_ONLY),  # new behaviour needs a 2nd review
        (["test: cover the guard"], None),  # no Resolved line at the head
        (["Test: cover the guard"], TEST_ONLY),
        (["test(a\nb): cover the guard"], TEST_ONLY),
    ],
    ids=[
        "fix-not-resolved",
        "test-commits",
        "test-bang",
        "test-scope-bang",
        "fix-resolved",
        "docs-resolved",
        "fix-accepted",
        "test-then-refactor",
        "refactor-then-test",
        "tests-prefix",
        "testing-prefix",
        "merge-commit",
        "revert-of-a-test-commit",
        "leading-text",
        "test-on-a-later-line",
        "unclosed-scope",
        "feat-after",
        "test-not-resolved",
        "capitalised-type",
        "newline-in-scope",
    ],
)
def test_a_review_of_an_earlier_commit_does_not_cover_the_head_whatever_the_rework(
    monkeypatch: pytest.MonkeyPatch, messages: list[str], item: str | None
) -> None:
    """No rework after a review merges on it, `test:` commits that only add a test and a
    Resolved line naming the head included (decision record 0065, retiring 0061)."""
    monkeypatch.setattr(tier, "gh_api", lambda *a, **k: compare_reply([ADDED_TEST]))
    data = pr(body=with_resolved(item) if item else CLEAN_BODY)
    comments = reviewed_at(f"Checked at {EARLIER}")
    failures = tier.gate_failures(
        data, TIER_A, GREEN, comments, commits=reworked(*messages)
    )
    assert failures == [UNCOVERED]


@pytest.mark.parametrize(
    ("line", "posted"),
    [(f"Checked at {HEAD}", "10:00"), ("", "12:00")],
    ids=["names-the-head", "posted-after-the-head"],
)
@pytest.mark.parametrize(
    "message",
    ["fix: x", "docs: reword", "feat: more", "Merge branch 'main'", "test: cover it"],
)
def test_a_review_of_the_head_covers_it_whatever_the_commit_types(
    line: str, posted: str, message: str
) -> None:
    comments = reviewed_at(line, posted)
    commits = reworked(message)
    assert tier.gate_failures(pr(), TIER_A, GREEN, comments, commits=commits) == []


def test_the_lead_accepting_what_a_second_review_left_adds_no_commit_and_covers() -> (
    None
):
    """The second review names the head and no commit follows it, so the lead's
    "**Resolved** in <head>: accepted" after it passes the gate."""
    data = pr(body=with_resolved(ACCEPTED))
    comments = reviewed_at(f"Checked at {HEAD}")
    commits = reworked("fix: address the first review")
    assert tier.gate_failures(data, TIER_A, GREEN, comments, commits=commits) == []


def test_no_brief_skill_or_template_offers_the_wording_only_exemption() -> None:
    """The gate now refuses a `docs:` rework, so no text may still offer that route."""
    root = Path(__file__).resolve().parents[1]
    texts = [
        p
        for d in ("agents", "skills", "templates")
        for p in root.joinpath(d).rglob("*")
    ]
    hits = [
        str(p.relative_to(root))
        for p in texts
        if p.is_file()
        and "wording-only" in p.read_text(encoding="utf-8", errors="ignore")
    ]
    assert hits == []


@pytest.mark.parametrize(("result", "expected"), [(True, []), (False, [UNCOVERED])])
def test_a_review_of_the_head_before_a_rebase_covers_it_only_if_the_commits_are_unchanged(
    result: bool, expected: list[str]
) -> None:
    rebased = [timed(HEAD, "feat: x", "11:00")]  # a rebase sets a new committer date
    failures = tier.gate_failures(
        pr(),
        TIER_A,
        GREEN,
        reviewed_at(f"Checked at {OLD_HEAD}"),
        commits=rebased,
        unchanged=Unchanged(result),
    )
    assert failures == expected


@pytest.mark.parametrize(
    ("posted", "expected"), [("12:00", []), ("10:00", [UNCOVERED])]
)
def test_a_review_naming_no_commit_covers_the_head_only_if_posted_after_it(
    posted: str, expected: list[str]
) -> None:
    comments = reviewed_at("", posted)
    commits = reworked("fix: address review")
    assert (
        tier.gate_failures(pr(), TIER_A, GREEN, comments, commits=commits) == expected
    )


def test_the_gate_given_no_commits_takes_only_a_review_naming_the_head() -> None:
    """The defaults never loosen the gate, even with the rework marked Resolved."""
    comments = reviewed_at(f"Checked at {EARLIER}")
    data = pr(body=with_resolved(TEST_ONLY))
    assert tier.gate_failures(data, TIER_A, GREEN, comments) == [UNCOVERED]


def test_review_covers_with_no_commits_takes_only_a_review_naming_the_head() -> None:
    at_earlier = reviewed_at(f"Checked at {EARLIER}", "12:00")[0]
    at_head = reviewed_at(f"Checked at {HEAD}")[0]
    assert tier.review_covers(at_earlier, HEAD, []) is False
    assert tier.review_covers(at_head, HEAD, []) is True


def test_review_failure_reads_only_the_owners_latest_review() -> None:
    """It takes no "For human review" section: the head's review alone decides."""
    commits = reworked("test: cover the empty case")
    at_head = reviewed_at(f"Checked at {HEAD}")[:1]
    at_earlier = reviewed_at(f"Checked at {EARLIER}")[:1]
    assert tier.review_failure(REVIEWED[1:], HEAD, commits) == NO_REVIEW
    assert tier.review_failure(at_head, HEAD, commits) is None
    assert tier.review_failure(at_head + at_earlier, HEAD, commits) == UNCOVERED
    others = [{**c, "user": {"login": "someone-else"}} for c in at_head]
    assert tier.review_failure(at_earlier + others, HEAD, commits) == UNCOVERED


# --- gate_failures: statement of the review checks ---------------------------------


@pytest.mark.parametrize(
    ("line", "expected"),
    [
        ("", "the latest Independent review has no 'Checks done:' line"),
        (
            "Checks done: yes",
            "'Checks done:' doesn't mention red, mutation, test change report, REVIEW.md",
        ),
        (
            "Checks done: red, test change report, REVIEW.md",
            "'Checks done:' doesn't mention mutation",
        ),
        (
            "Checks done: red, mutation, test change report",
            "'Checks done:' doesn't mention REVIEW.md",
        ),
    ],
)
def test_review_must_state_the_checks(line: str, expected: str) -> None:
    comments = owned(
        f"## Independent review\nChecked at {HEAD}\nFine.\n{line}", REVIEWED[1]["body"]
    )
    assert tier.gate_failures(pr(), TIER_A, GREEN, comments) == [expected]


def test_checks_that_do_not_apply_can_say_so() -> None:
    line = "**Checks done:** red n/a (docs only), mutation n/a, test change report, REVIEW.md"
    comments = owned(
        f"## Independent review\nChecked at {HEAD}\n{line}", REVIEWED[1]["body"]
    )
    assert tier.gate_failures(pr(), TIER_A, GREEN, comments) == []


def test_checks_must_be_on_the_latest_review() -> None:
    comments = [
        *REVIEWED,
        *owned(f"## Independent review (second)\nChecked at {HEAD}\nFine."),
    ]
    assert tier.gate_failures(pr(), TIER_A, GREEN, comments) == [
        "the latest Independent review has no 'Checks done:' line"
    ]


def checks_failures(line: str) -> list[str]:
    """The gate's failures for a PR that is otherwise ready, whose latest review ends `line`."""
    comments = owned(
        f"## Independent review\nChecked at {HEAD}\nFine.\n{line}", REVIEWED[1]["body"]
    )
    return tier.gate_failures(pr(), TIER_A, GREEN, comments)


def skipped_check(name: str, quote: str) -> str:
    return (
        f"'Checks done:' says the {name} check was skipped ('{quote}'): do it, or write "
        f"'{name} n/a' with the reason if it doesn't apply"
    )


NOT_DONE = "'Checks done:' says a check was not done ('"
MUTATION_SKIPPED = "'Checks done:' says the mutation check was skipped ('"


@pytest.mark.parametrize(
    "line",
    [
        (
            "Checks done: red, mutation (flipped the status from `skipped` to failed), "
            "test change report, REVIEW.md"
        ),
        (
            "Checks done: red, mutation (also-replace ok, partial, paywalled, `skipped`, pending "
            "all caught), test change report, REVIEW.md"
        ),
        (
            "Checks done: red, mutation (made `skipped` articles count as failed), "
            "test change report, REVIEW.md"
        ),
        # "skipped" describing the tests' own output, not a check left undone.
        (
            "Checks done: red 8 GPU tests skipped without the extra, 20 fail on base; "
            "mutation 3 of 3 caught, test change report none, REVIEW.md"
        ),
        (
            "Checks done: red, mutation, test change report (no skips added; 2 tests skipped "
            "as before), REVIEW.md"
        ),
        # Refused until #96, now accepted: "skipped" sits next to no check's name. The next two
        # name a status inside the mutation check's parenthesis, and the third explains an
        # n/a, whose reason the gate can't judge either way.
        (
            "Checks done: red, mutation (also-replace ok, partial, paywalled, skipped, pending "
            "all caught), test change report, REVIEW.md"
        ),
        (
            "Checks done: red, mutation (flipped the status from skipped to failed), "
            "test change report, REVIEW.md"
        ),
        "Checks done: red n/a due to skipped run, mutation, test change report, REVIEW.md",
    ],
)
def test_skipped_that_is_not_next_to_a_check_name_is_not_a_skipped_check(
    line: str,
) -> None:
    assert checks_failures(line) == []


@pytest.mark.parametrize(
    ("line", "name", "quote"),
    [
        (
            "Checks done: red, mutation skipped to save time, test change report, REVIEW.md",
            "mutation",
            "mutation skipped",
        ),
        (
            "Checks done: red, skipped the mutation, test change report, REVIEW.md",
            "mutation",
            "skipped the mutation",
        ),
        (
            "Checks done: red, mutation, test change report skipped, REVIEW.md",
            "test change report",
            "test change report skipped",
        ),
        (
            "Checks done: red, mutation: skipped, test change report, REVIEW.md",
            "mutation",
            "mutation: skipped",
        ),
        (
            "Checks done: red, mutation check skipped, test change report, REVIEW.md",
            "mutation",
            "mutation check skipped",
        ),
        (
            "Checks done: red skipped, mutation, test change report, REVIEW.md",
            "red",
            "red skipped",
        ),
        (
            "Checks done: red, mutation, test change report, REVIEW.md skipped",
            "REVIEW.md",
            "REVIEW.md skipped",
        ),
        # Two checks skipped: the message names the first on the line.
        (
            "Checks done: red, mutation skipped, test change report skipped, REVIEW.md",
            "mutation",
            "mutation skipped",
        ),
    ],
)
def test_skipped_next_to_a_check_name_is_refused_naming_the_check(
    line: str, name: str, quote: str
) -> None:
    assert checks_failures(line) == [skipped_check(name, quote)]


@pytest.mark.parametrize(
    ("line", "message"),
    [
        (
            "Checks done: red, mutation skipped, test change report, REVIEW.md",
            MUTATION_SKIPPED,
        ),
        (
            "Checks done: red, skipped mutation, test change report, REVIEW.md",
            MUTATION_SKIPPED,
        ),
        (
            "Checks done: red, mutation was skipped, test change report, REVIEW.md",
            MUTATION_SKIPPED,
        ),
        (
            "Checks done: red, test change report, REVIEW.md, mutation not done",
            NOT_DONE,
        ),
        (
            "Checks done: red, mutation skipped to save time, test change report, REVIEW.md",
            MUTATION_SKIPPED,
        ),
        (
            (
                "Checks done: red, mutation Skipped to stay in budget, test change report, "
                "REVIEW.md"
            ),
            MUTATION_SKIPPED,
        ),
        (
            "Checks done: red, mutation skipped items, test change report, REVIEW.md",
            MUTATION_SKIPPED,
        ),
        (
            "Checks done: red, mutation `skipped, test change report, REVIEW.md",
            MUTATION_SKIPPED,
        ),
        (
            "Checks done: red, mutation skipped`, test change report, REVIEW.md",
            MUTATION_SKIPPED,
        ),
        (
            "Checks done: red, `mutation skipped`, test change report, REVIEW.md",
            MUTATION_SKIPPED,
        ),
        (
            (
                "Checks done: red, mutation skipped status mutation, test change report, "
                "REVIEW.md"
            ),
            MUTATION_SKIPPED,
        ),
    ],
)
def test_a_check_that_was_skipped_or_not_done_is_still_refused(
    line: str, message: str
) -> None:
    failures = checks_failures(line)
    assert len(failures) == 1 and failures[0].startswith(message), failures


def test_not_done_anywhere_is_refused_quoting_the_text_around_it() -> None:
    line = (
        "Checks done: red, mutation 3 of 4 caught, one part not done, "
        "test change report, REVIEW.md"
    )
    failures = checks_failures(line)
    assert len(failures) == 1 and failures[0].startswith(NOT_DONE), failures
    assert failures[0].endswith("')")
    quote = failures[0][len(NOT_DONE) : -2]
    assert "not done" in quote and quote in line and len(quote) < len(line)


@pytest.mark.parametrize(
    ("mutation", "refused"),
    [
        # Each joiner the rule allows between a check's name and "skipped".
        ("mutation were skipped", True),
        ("mutation - skipped", True),
        ("mutation checks: skipped", True),
        ("Mutation Is Skipped", True),
        ("skipped `mutation`", True),
        # Refused before #96 and still refused: the words and marks a reviewer may put
        # between the check's name and "skipped".
        ("mutation spot-check skipped", True),
        ("mutation spot check skipped", True),
        ("mutation testing skipped", True),
        ("mutation tests skipped", True),
        ("mutation step skipped", True),
        ("mutation run skipped", True),
        ("mutation pass skipped", True),
        ("mutation has been skipped", True),
        ("mutation had been skipped", True),
        ("mutation — skipped", True),
        ("mutation – skipped", True),
        ("mutation **skipped**", True),
        ("mutation *skipped*", True),
        ("mutation = skipped", True),
        ("mutation/skipped", True),
        ("skipped: mutation", True),
        ("skipped — the mutation", True),
        ("mutation: 2 mutations skipped", True),
        # Refused before #96 and still refused: any other words or marks in the same clause
        # as the check's name, before or after "skipped".
        ("mutation also skipped", True),
        ("mutation deliberately skipped", True),
        ("mutation was deliberately skipped", True),
        ("mutation got skipped", True),
        ("mutation are skipped", True),
        ("mutation analysis skipped", True),
        ("mutation phase skipped", True),
        ("mutation -> skipped", True),
        ("mutation [skipped]", True),
        ('mutation "skipped"', True),
        ("mutation. skipped", True),
        ("skipped all mutation", True),
        ("skipped a mutation spot-check", True),
        ("mutation I skipped", True),
        ("mutation 'skipped'", True),
        ("mutation | skipped", True),
        ("mutation ~~skipped~~", True),
        ("skipped any mutation", True),
        # A clause ends at a comma, a semicolon, a parenthesis, a digit or "n/a".
        ("mutation, skipped twice before", False),
        ("mutation; skipped twice before", False),
        ("mutation (skipped twice before)", False),
        ("mutation `skipped`", False),
        ("mutation (skipped)", False),
        ("mutation, skipped", False),
        ("mutation 0 (skipped)", False),
        ("(tests skipped) mutation", False),
        ("mutation 3 tests skipped", False),
        ("mutation n/a so skipped", False),
        ("mutation N/A, skipped", False),
    ],
)
def test_skipped_counts_only_when_joined_to_a_check_name(
    mutation: str, refused: bool
) -> None:
    line = f"Checks done: red, {mutation}, test change report, REVIEW.md"
    failures = checks_failures(line)
    assert bool(failures) is refused, failures
    assert all(f.startswith(MUTATION_SKIPPED) for f in failures), failures


@pytest.mark.parametrize(
    ("line", "name"),
    [
        # The task's three accepted lines, each without what ends its clause: the
        # parenthesis, the commas, or the "n/a".
        (
            (
                "Checks done: red, mutation flipped the status from skipped to failed, "
                "test change report, REVIEW.md"
            ),
            "mutation",
        ),
        (
            (
                "Checks done: red, mutation also-replace ok partial paywalled skipped "
                "pending all caught, test change report, REVIEW.md"
            ),
            "mutation",
        ),
        (
            "Checks done: red due to skipped run, mutation, test change report, REVIEW.md",
            "red",
        ),
        # The task's test-output lines, without the number or the parenthesis.
        (
            (
                "Checks done: red GPU tests skipped without the extra; mutation 3 of 3 "
                "caught, test change report none, REVIEW.md"
            ),
            "red",
        ),
        (
            (
                "Checks done: red, mutation, test change report no skips added but tests "
                "skipped as before, REVIEW.md"
            ),
            "test change report",
        ),
    ],
)
def test_the_tasks_accepted_lines_refuse_without_their_separator(
    line: str, name: str
) -> None:
    failures = checks_failures(line)
    assert len(failures) == 1, failures
    assert failures[0].startswith(f"'Checks done:' says the {name} check was skipped")


def test_a_long_skipped_quote_is_cut_to_quote_len_keeping_both_ends() -> None:
    line = (
        "Checks done: red, mutation was deliberately and with some regret skipped, "
        "test change report, REVIEW.md"
    )
    failures = checks_failures(line)
    assert len(failures) == 1 and failures[0].startswith(MUTATION_SKIPPED), failures
    quote = failures[0][len(MUTATION_SKIPPED) :].split("')")[0]
    assert len(quote) == tier.QUOTE_LEN, quote
    assert quote.startswith("mutation was") and quote.endswith("regret skipped"), quote
    assert " ... " in quote


# --- gate_failures: named checks, and every other check that ran ----------------------

NAMED = {"lint": "success", "test": "success"}


@pytest.mark.parametrize("state", ["failure", "cancelled", "in_progress", "skipped"])
def test_an_unlisted_check_blocks_when_checks_are_named(state: str) -> None:
    tier.use_config(fixture_config(checks__required=["lint", "test"]))
    checks = {**NAMED, "security-scan": state}
    assert tier.gate_failures(pr(), TIER_A, checks, REVIEWED) == [
        f"check 'security-scan' is {state}"
    ]


def test_a_named_check_that_was_skipped_blocks() -> None:
    tier.use_config(fixture_config(checks__required=["lint", "test"]))
    checks = {"lint": "success", "test": "skipped"}
    assert tier.gate_failures(pr(), TIER_A, checks, REVIEWED) == [
        "check 'test' is skipped"
    ]


def test_named_checks_passing_with_no_other_check_reported_do_not_block() -> None:
    tier.use_config(fixture_config(checks__required=["lint", "test"]))
    assert tier.gate_failures(pr(), TIER_A, NAMED, REVIEWED) == []


# --- gate_failures: with no required checks named --------------------------------------


def test_with_no_checks_named_every_reported_check_must_pass() -> None:
    tier.use_config(fixture_config(checks__required=[]))
    checks = {"build": "success", "e2e": "failure", "lint": "in_progress"}
    assert tier.gate_failures(pr(), TIER_A, checks, REVIEWED) == [
        "check 'e2e' is failure",
        "check 'lint' is in_progress",
    ]
    assert tier.gate_failures(pr(), TIER_A, {"build": "success"}, REVIEWED) == []


NO_CHECK_RUNS = (
    "no check runs reported on the head commit "
    "(a commit status counts only when [checks] statuses names it)"
)


def test_with_no_checks_named_at_least_one_must_be_reported() -> None:
    tier.use_config(fixture_config(checks__required=[]))
    assert tier.gate_failures(pr(), TIER_A, {}, REVIEWED) == [NO_CHECK_RUNS]


# --- gate_failures: Confirm later ---------------------------------------------------

NO_CONFIRM = (
    "Tier B, but the header has no **Confirm later:** entry: add one directly below the "
    "header line, with what was decided, the reason and how to undo it"
)
PLACEHOLDER_CONFIRM = (
    "Tier B, but the **Confirm later:** entry is empty or a placeholder ("
)


def tier_b_failures(header: str) -> list[str]:
    body = CLEAN_BODY.replace("Closes #70 · Tier A", header)
    return tier.gate_failures(pr(body=body), TIER_B, GREEN, REVIEWED)


@pytest.mark.parametrize(
    "header",
    [
        (
            "Closes #70 · Tier B\n**Confirm later:**\n- Retry uploads three times. Reason: "
            "brief network drops. To undo: change upload_retries."
        ),
        (
            "Closes #70 · Tier B\n**Confirm later (2):** Kept the old parser. Reason: fewer "
            "changes. To undo: switch to the new one."
        ),
        # Refused until #96: an empty marker's entry is now the lines below it.
        "Closes #70 · Tier B\n**Confirm later:**   \nThe next line is not an entry",
        "Closes #70 · Tier B\n- **Confirm later:**\n  - Chose A. Reason: b. To undo: c.",
        # The parenthesis holds up to 30 characters.
        "Closes #70 · Tier B\n**Confirm later (1 decision, see the list below):**\n- Chose A.",
    ],
)
def test_a_confirm_later_entry_may_start_on_the_next_line_or_carry_a_count(
    header: str,
) -> None:
    body = CLEAN_BODY.replace("Closes #70 · Tier A", header)
    assert tier_b_failures(header) == []
    assert tier.has_confirm_later(body)
    assert tier.confirm_later_failure(body) is None


@pytest.mark.parametrize(
    ("header", "expected"),
    [
        ("Closes #70 · Tier B", NO_CONFIRM),
        ("Closes #70 · Tier B\n**Confirm later:** none", PLACEHOLDER_CONFIRM),
        ("Closes #70 · Tier B\n**Confirm later:** None.", PLACEHOLDER_CONFIRM),
        ("Closes #70 · Tier B\n**Confirm later:** n/a", PLACEHOLDER_CONFIRM),
        ("Closes #70 · Tier B\n**Confirm later:** N/A.", PLACEHOLDER_CONFIRM),
        ("Closes #70 · Tier B\n**Confirm later:** _(none)_", PLACEHOLDER_CONFIRM),
        ("Closes #70 · Tier B\n**Confirm later:** TBD", PLACEHOLDER_CONFIRM),
        ("Closes #70 · Tier B\n**Confirm later:** -", PLACEHOLDER_CONFIRM),
        # Alone on its line, then a blank line and the first section.
        ("Closes #70 · Tier B\n**Confirm later:**", PLACEHOLDER_CONFIRM),
        ("**Confirm later:** n/a · Closes #70 · Tier B", PLACEHOLDER_CONFIRM),
        (
            "Closes #70 · Tier B\n**Confirm later:** <!-- each decision: what, reason, how to undo -->",
            PLACEHOLDER_CONFIRM,
        ),
        # Every line below the marker is a placeholder.
        ("Closes #70 · Tier B\n**Confirm later:**\n- none\n- n/a", PLACEHOLDER_CONFIRM),
        # The entry ends at the first blank line, even inside the header.
        (
            "Closes #70 · Tier B\n**Confirm later:**\n\nA paragraph after the blank line",
            PLACEHOLDER_CONFIRM,
        ),
        (
            "Closes #70 · Tier B\n**Confirm later (1 decision, see the lists below):**\n- A.",
            NO_CONFIRM,
        ),
        # Text on the marker's line keeps the next header line from being read as the entry.
        (
            "**Confirm later:** · Closes #70 · Tier B\n**Merge after:** any order",
            PLACEHOLDER_CONFIRM,
        ),
        (
            "Closes #70 · Tier B · **Confirm later:**\n**Merge after:** any order",
            PLACEHOLDER_CONFIRM,
        ),
    ],
)
def test_tier_b_needs_a_real_confirm_later_entry(header: str, expected: str) -> None:
    failures = tier_b_failures(header)
    assert len(failures) == 1 and failures[0].startswith(expected), failures


def test_a_placeholder_entry_on_the_next_line_is_quoted() -> None:
    header = "Closes #70 · Tier B\n**Confirm later:**\n- none"
    expected = (
        "Tier B, but the **Confirm later:** entry is empty or a placeholder ('none'): "
        "record each decision, with the reason and how to undo it"
    )
    assert tier_b_failures(header) == [expected]
    body = CLEAN_BODY.replace("Closes #70 · Tier A", header)
    assert tier.confirm_later_failure(body) == expected
    assert not tier.has_confirm_later(body)


def test_confirm_later_below_the_header_must_move_into_it() -> None:
    body = CLEAN_BODY + "\n## Notes\n**Confirm later:** a decision\n"
    assert tier.gate_failures(pr(body=body), TIER_B, GREEN, REVIEWED) == [
        (
            "Tier B, but the **Confirm later:** entry is below the '## Notes' heading: move it "
            "into the header, above the first section"
        )
    ]


def test_a_numbered_entry_below_the_other_marker_form_counts() -> None:
    header = (
        "Closes #70 · Tier B\n**Confirm later**:\n1. Chose A. Reason: b. To undo: c."
    )
    assert tier_b_failures(header) == []


def test_a_marker_in_an_html_comment_below_the_header_is_not_an_entry() -> None:
    body = CLEAN_BODY + "\n## Notes\n<!-- **Confirm later:** an example -->\n"
    assert tier.confirm_later_failure(body) == NO_CONFIRM


def test_tier_a_needs_no_confirm_later_entry() -> None:
    assert tier.gate_failures(pr(), TIER_A, GREEN, REVIEWED) == []


# --- gate_failures: evaluation scores ------------------------------------------------

EVALUATED = tier.Classification("A", touches_evaluation=True)
SCORES_MISSING = (
    "touches the evaluation's trigger paths, but no 'Evaluation scores' comment names "
    f"the head SHA {HEAD[:7]}"
)


def scores(before: str = "98.9", after: str = "99.0", extra: str = "") -> str:
    return f"## Evaluation scores\nBefore: {before}%\nAfter: {after}%\n{extra}\nAt {HEAD[:7]}"


def test_evaluated_pr_with_a_steady_or_better_score_passes() -> None:
    for comment in (scores(), scores(after="98.9")):
        comments = [*REVIEWED, *owned(comment)]
        assert tier.gate_failures(pr(), EVALUATED, GREEN, comments) == []


def test_evaluated_pr_needs_scores() -> None:
    assert tier.gate_failures(pr(), EVALUATED, GREEN, REVIEWED) == [SCORES_MISSING]


def test_scores_must_name_the_head() -> None:
    comments = [*REVIEWED, *owned(scores().replace(HEAD[:7], "9999999"))]
    assert tier.gate_failures(pr(), EVALUATED, GREEN, comments) == [SCORES_MISSING]


def test_scores_from_other_accounts_do_not_count() -> None:
    comments = [*REVIEWED, *owned(scores(), login="someone-else")]
    assert tier.gate_failures(pr(), EVALUATED, GREEN, comments) == [SCORES_MISSING]


def test_score_drop_blocks_unless_a_reason_is_given() -> None:
    dropped = [*REVIEWED, *owned(scores(after="97.8"))]
    assert tier.gate_failures(pr(), EVALUATED, GREEN, dropped) == [
        "score fell from 98.9 to 97.8 with no 'Reason:'"
    ]
    explained = [
        *REVIEWED,
        *owned(scores(after="97.8", extra="Reason: a site changed layout")),
    ]
    assert tier.gate_failures(pr(), EVALUATED, GREEN, explained) == []


@pytest.mark.parametrize(
    "reason",
    ["Reason:", "Reason: ", "**Reason:** ", "Reason: n/a", "**Reason:** none."],
)
def test_score_drop_with_an_empty_reason_blocks(reason: str) -> None:
    # The next line must not stand in for the empty field: `scores` puts text after it.
    comments = [*REVIEWED, *owned(scores(after="97", extra=reason))]
    assert tier.gate_failures(pr(), EVALUATED, GREEN, comments) == [
        "score fell from 98.9 to 97 with no 'Reason:'"
    ]


def test_a_bold_reason_counts() -> None:
    comments = [
        *REVIEWED,
        *owned(scores(after="97", extra="**Reason:** a site changed layout")),
    ]
    assert tier.gate_failures(pr(), EVALUATED, GREEN, comments) == []


def test_a_score_must_be_on_its_own_line() -> None:
    body = f"## Evaluation scores\nBefore:\n98.9\nAfter: 99\nAt {HEAD[:7]}"
    assert tier.gate_failures(pr(), EVALUATED, GREEN, [*REVIEWED, *owned(body)]) == [
        "'Evaluation scores' has no 'Before:' and 'After:' lines"
    ]


def test_latest_scores_at_the_head_win() -> None:
    comments = [*REVIEWED, *owned(scores(), scores(after="90"))]
    assert tier.gate_failures(pr(), EVALUATED, GREEN, comments) == [
        "score fell from 98.9 to 90 with no 'Reason:'"
    ]


def test_scores_need_both_numbers() -> None:
    comments = [*REVIEWED, *owned(f"## Evaluation scores\nFine at {HEAD[:7]}")]
    assert tier.gate_failures(pr(), EVALUATED, GREEN, comments) == [
        "'Evaluation scores' has no 'Before:' and 'After:' lines"
    ]


# --- what a PR closes -------------------------------------------


@pytest.mark.parametrize(
    ("body", "expected"),
    [
        ("Closes #70", ["70"]),
        ("Fixes #3 and resolves #12\ncloses #3", ["3", "12"]),
        ("Closes T12", []),
        ("Closes\n#70", []),  # the word and the number must be on one line
        ("see #70", []),
    ],
)
def test_a_pr_closes_issue_numbers(body: str, expected: list[str]) -> None:
    assert tier.closed_tasks(body) == expected


def test_the_gate_refuses_a_task_id() -> None:
    body = CLEAN_BODY.replace("Closes #70", "Closes T12")
    assert tier.gate_failures(pr(body=body), TIER_A, GREEN, REVIEWED) == [
        "body has no 'Closes #N'"
    ]


def test_linked_task_labels_come_from_the_issues(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        tier, "gh_api", lambda path, *a, **k: {"labels": [{"name": "x"}]}
    )
    assert tier.linked_task_labels("Closes #71") == [{"x"}]


# --- test change report --------------------------------------------------------------


def test_deleted_assertion_is_reported() -> None:
    patch = "@@ -1,3 +1,2 @@\n def test_x():\n-    assert total == 3\n     run()"
    assert tier.assertion_changes("t.py", patch) == ["t.py: deleted: assert total == 3"]


def test_changed_assertion_is_reported() -> None:
    patch = "@@ -1 +1 @@\n-    assert total == 3\n+    assert total >= 1"
    assert tier.assertion_changes("t.py", patch) == ["t.py: changed: assert total == 3"]


def test_new_tests_report_nothing() -> None:
    patch = "@@ -0,0 +1,2 @@\n+def test_x():\n+    assert total == 3"
    assert tier.assertion_changes("t.py", patch) == []


def test_reindented_assertion_reports_nothing() -> None:
    patch = "@@ -1,2 +1,2 @@\n-assert a\n+    assert a"
    assert tier.assertion_changes("t.py", patch) == []


@pytest.mark.parametrize(
    "line",
    [
        "with pytest.raises(ValueError):",
        "fake.assert_called_once_with(1)",
        "def test_old_behaviour() -> None:",
        "async def test_old() -> None:",
    ],
)
def test_other_kinds_of_check_count_as_assertions(line: str) -> None:
    assert tier.assertion_changes("t.py", f"@@ -1 +0,0 @@\n-    {line}")


@pytest.mark.parametrize(
    "line",
    [
        "@pytest.mark.skip",
        '@pytest.mark.xfail(reason="x")',
        "@pytest.mark.live",
        "pytestmark = pytest.mark.live",
        "@mark.live",
        '@unittest.skip("x")',
        'pytest.importorskip("x")',
        'self.skipTest("slow")',
        'raise unittest.SkipTest("slow")',
        "raise SkipTest",
        'pytest.exit("done")',
    ],
)
def test_added_skip_or_live_marker_is_reported(line: str) -> None:
    patch = f"@@ -1 +1,2 @@\n+{line}\n def test_x(): ..."
    assert tier.assertion_changes("t.py", patch) == [
        f"t.py: skip or live marker added: {line}"
    ]


def test_moved_live_marker_reports_nothing() -> None:
    patch = (
        "@@ -1,2 +1,2 @@\n-@pytest.mark.live\n+  @pytest.mark.live\n def test_x(): ..."
    )
    assert tier.assertion_changes("t.py", patch) == []


@pytest.mark.parametrize(
    "path",
    [
        "client/src/feed.test.ts",
        "client/src/feed.spec.tsx",
        "client/src/__tests__/feed.ts",
        "client/tests/feed.ts",
        "client/test/feed.js",
    ],
)
def test_client_tests_are_scanned(path: str) -> None:
    patch = "@@ -1 +0,0 @@\n-  expect(items).toHaveLength(2);"
    assert tier.diff_findings([F(path, 1, patch=patch)]) == [
        f"{path}: deleted: expect(items).toHaveLength(2);"
    ]


def test_client_source_is_not_scanned_as_tests() -> None:
    patch = "@@ -1 +0,0 @@\n-  expect(items).toHaveLength(2);"
    assert tier.diff_findings([F("client/src/app.ts", 1, patch=patch)]) == []


@pytest.mark.parametrize(
    "line",
    [
        'it.skip("shows", () => {',
        'test.only("shows", () => {',
        'describe.skip("x", () => {',
    ],
)
def test_client_skips_are_reported(line: str) -> None:
    patch = f"@@ -1 +1 @@\n+{line}"
    assert tier.assertion_changes("client/a.test.ts", patch) == [
        f"client/a.test.ts: skip or live marker added: {line}"
    ]


def test_deleted_client_test_is_reported() -> None:
    patch = '@@ -1 +0,0 @@\n-it("shows the feed", () => {'
    assert tier.assertion_changes("client/a.test.ts", patch) == [
        'client/a.test.ts: deleted: it("shows the feed", () => {'
    ]


# An existing assertion over four lines, down to its pattern line.
FULLMATCH_HEAD = (
    "@@ -10,6 +10,7 @@\n def test_ids() -> None:\n"
    "     value = make_id()\n     assert re.fullmatch(\n"
)
RAISES_BODY_CHANGED = (
    "@@ -20,3 +20,3 @@\n def test_bad() -> None:\n"
    '     with pytest.raises(ValueError):\n-        parse("x")\n+        parse("y")'
)


@pytest.mark.parametrize(
    ("patch", "assertion"),
    [
        (
            FULLMATCH_HEAD
            + '-        r"\\d+",\n+        r"\\w+",\n         value,\n     )',
            "assert re.fullmatch(",
        ),
        (
            FULLMATCH_HEAD
            + '         r"\\d+",\n         value,\n+        flags=re.I,\n     )',
            "assert re.fullmatch(",
        ),
        (RAISES_BODY_CHANGED, "with pytest.raises(ValueError):"),
    ],
    ids=["changed-continuation-line", "added-continuation-line", "raises-block-body"],
)
def test_a_change_inside_a_multi_line_assertion_is_listed_once(
    patch: str, assertion: str
) -> None:
    assert tier.assertion_changes("tests/test_x.py", patch) == [
        f"tests/test_x.py: changed: {assertion}"
    ]


def test_a_new_test_with_a_multi_line_assertion_lists_nothing() -> None:
    """Its continuation lines sit deeper than the existing assertion above the new test,
    which they don't belong to."""
    patch = (
        "@@ -1,3 +1,10 @@\n def test_one_item() -> None:\n"
        "     assert score([1]) == 1\n \n+\n+def test_ids() -> None:\n"
        "+    value = make_id()\n+    assert re.fullmatch(\n"
        '+        r"\\d+",\n+        value,\n+    )'
    )
    assert tier.assertion_changes("tests/test_x.py", patch) == []


def test_a_changed_closing_line_of_an_existing_assertion_is_listed() -> None:
    """`) == 3` sits at the assertion's own indent, so the walk starts one column deeper."""
    patch = (
        "@@ -10,4 +10,4 @@\n def test_total() -> None:\n     assert total(\n"
        "         [1, 2],\n-    ) == 3\n+    ) == 4"
    )
    assert tier.assertion_changes("tests/test_x.py", patch) == [
        "tests/test_x.py: changed: assert total("
    ]


def test_a_new_test_whose_call_closes_at_its_indent_lists_nothing() -> None:
    """The walk from its `)` stops at the new test's `def`, an added line, and doesn't
    reach the existing assertion above it."""
    patch = (
        "@@ -1,3 +1,8 @@\n def test_one_item() -> None:\n"
        "     assert score([1]) == 1\n \n+def test_ids() -> None:\n"
        "+    value = make_id(\n+        1,\n+    )"
    )
    assert tier.assertion_changes("tests/test_x.py", patch) == []


# An existing `assert` over a list of seven elements; a PR changes the sixth, so the hunk
# starts below the `assert` and only the head's file shows it.
LONG_LIST_HEAD = (
    "def test_items() -> None:\n    result = items()\n    assert result == [\n"
    + "".join(f'        "{c}",\n' for c in "abcdeFg")
    + "    ]\n"
)
LONG_LIST_PATCH = (
    '@@ -6,6 +6,6 @@\n         "c",\n         "d",\n         "e",\n'
    '-        "f",\n+        "F",\n         "g",\n     ]'
)


@pytest.mark.parametrize(
    ("head", "expected"),
    [
        (LONG_LIST_HEAD, ["tests/test_x.py: changed: assert result == ["]),
        (None, []),
    ],
    ids=["head-file-read", "head-file-unavailable"],
)
def test_a_change_below_a_hunks_start_is_listed_under_the_assertion_above_the_hunk(
    head: str | None, expected: list[str]
) -> None:
    assert (
        tier.assertion_changes(
            "tests/test_x.py", LONG_LIST_PATCH, head_text=lambda: head
        )
        == expected
    )


EXPECTED_TEXT_CHANGED = (
    '@@ -1,5 +1,5 @@\n def test_render() -> None:\n     assert render() == """\n'
    ' Title\n-body one\n+body two\n """'
)
RAISES_FUNCTION_CHANGED = (
    "@@ -20,5 +20,5 @@\n def test_bad() -> None:\n"
    "     with pytest.raises(ValueError):\n         def bad():\n"
    '-            return parse("x")\n+            return parse("y")\n         bad()'
)


@pytest.mark.parametrize(
    ("patch", "assertion"),
    [
        (EXPECTED_TEXT_CHANGED, 'assert render() == """'),
        (RAISES_FUNCTION_CHANGED, "with pytest.raises(ValueError):"),
    ],
    ids=["column-0-line-of-a-triple-quoted-value", "function-inside-a-raises-block"],
)
def test_a_change_in_a_string_or_function_an_assertion_holds_is_listed_under_it(
    patch: str, assertion: str
) -> None:
    assert tier.assertion_changes("tests/test_x.py", patch) == [
        f"tests/test_x.py: changed: {assertion}"
    ]


def test_a_removed_assertion_line_is_not_also_listed_as_the_enclosing_one() -> None:
    patch = (
        "@@ -10,4 +10,3 @@\n def test_total() -> None:\n-    assert total(\n"
        "-        1,\n+        2,\n     ) == 3"
    )
    findings = tier.assertion_changes("tests/test_x.py", patch)
    assert sum("assert total(" in f for f in findings) == 1, findings


def test_diff_findings_only_read_test_files_and_flag_missing_diffs() -> None:
    assert tier.diff_findings(
        [
            F("backend/src/app/rank/a.py", 1, patch="@@ -1 +0,0 @@\n-assert x"),
            F("backend/tests/a.py", 1, patch="@@ -1 +0,0 @@\n-assert x"),
            F("backend/tests/big.py", 9000),
            F("backend/tests/renamed.py", 0, previous_path="backend/tests/old.py"),
        ]
    ) == [
        "backend/tests/a.py: deleted: assert x",
        "backend/tests/big.py: no diff available, so check it by hand",
    ]


def commit(sha: str, subject: str, *files: dict[str, Any]) -> dict[str, Any]:
    return {
        "sha": sha,
        "commit": {"message": f"{subject}\n\nBody."},
        "files": list(files),
    }


def authored(sha: str, subject: str, *files: dict[str, Any]) -> dict[str, Any]:
    """A commit as the test author makes it, with the trailer among the others."""
    message = f"{subject}\n\nBody.\n\nTest-Author: yes\nCo-Authored-By: An Agent <a@example.com>\n"
    return {"sha": sha, "commit": {"message": message}, "files": list(files)}


def touched(name: str, deletions: int = 0, patch: str | None = None) -> dict[str, Any]:
    data: dict[str, Any] = {"filename": name, "deletions": deletions}
    if patch is not None:
        data["patch"] = patch
    return data


def test_worker_edit_of_a_test_authors_test_is_reported() -> None:
    commits = [
        authored("a" * 40, "test(rank): add failing tests", touched("t.py")),
        commit(
            "b" * 40,
            "feat(rank): boost",
            touched("t.py", 1, "@@ -1 +1 @@\n-x = 1\n+x = 2"),
        ),
    ]
    assert tier.test_author_edits(commits) == ["bbbbbbb t.py: x = 1"]


def test_additions_and_other_files_are_not_edits() -> None:
    commits = [
        authored("a" * 40, "test: add failing tests", touched("t.py")),
        commit("b" * 40, "feat: x", touched("t.py", 0, "@@ -1 +1,2 @@\n+x = 1")),
        commit("c" * 40, "fix: y", touched("other.py", 1, "@@ -1 +0,0 @@\n-x = 1")),
    ]
    assert tier.test_author_edits(commits) == []


def test_only_leading_test_commits_are_the_test_authors() -> None:
    commits = [
        commit("a" * 40, "feat: x", touched("t.py")),
        commit("b" * 40, "test: more", touched("t.py", 1, "@@ -1 +0,0 @@\n-x = 1")),
    ]
    assert tier.test_author_edits(commits) == []


def test_later_test_commit_editing_their_file_is_reported() -> None:
    commits = [
        authored("a" * 40, "test: add failing tests", touched("t.py")),
        commit("b" * 40, "feat: x"),
        commit("c" * 40, "test: relax it", touched("t.py", 1, "@@ -1 +0,0 @@\n-x = 1")),
    ]
    assert tier.test_author_edits(commits) == ["ccccccc t.py: x = 1"]


def test_a_workers_own_first_test_commit_is_not_the_test_authors() -> None:
    commits = [
        commit("a" * 40, "test: first tests", touched("t.py")),
        commit("b" * 40, "feat: x", touched("t.py", 1, "@@ -1 +0,0 @@\n-x = 1")),
    ]
    assert tier.test_author_edits(commits) == []  # nothing of the test author's to edit
    assert tier.authorship_notes(commits) == [
        (
            "aaaaaaa: a leading test: commit with no Test-Author trailer. Counted as the worker's, "
            "so the report can't tell whether it holds a test author's tests"
        )
    ]


def test_a_workers_test_commit_after_the_test_authors_is_flagged_and_its_edits_count() -> (
    None
):
    commits = [
        authored("a" * 40, "test: add", touched("t.py")),
        commit("b" * 40, "test: relax it", touched("t.py", 1, "@@ -1 +0,0 @@\n-x = 1")),
    ]
    assert tier.test_author_edits(commits) == ["bbbbbbb t.py: x = 1"]
    assert [note[:8] for note in tier.authorship_notes(commits)] == ["bbbbbbb:"]


def test_the_trailer_only_counts_on_a_leading_test_commit() -> None:
    commits = [
        authored("a" * 40, "test: add", touched("t.py")),
        commit("b" * 40, "feat: x"),
        authored(
            "c" * 40, "test: relax it", touched("t.py", 1, "@@ -1 +0,0 @@\n-x = 1")
        ),
        authored("d" * 40, "feat: not a test commit"),
    ]
    assert tier.test_author_edits(commits) == ["ccccccc t.py: x = 1"]
    assert [note[:7] for note in tier.authorship_notes(commits)] == [
        "ccccccc",
        "ddddddd",
    ]


@pytest.mark.parametrize(
    "message",
    [
        "test: add\n\nTest-Author: yes\nreads like a trailer, but the body goes on\n\nBody.",
        "test: add\n\nBody.\n\nTest-Author:\nCo-Authored-By: An Agent <a@example.com>",
    ],
)
def test_a_trailer_must_be_in_the_last_paragraph_and_have_a_value(message: str) -> None:
    commits = [{"sha": "a" * 40, "commit": {"message": message}, "files": []}]
    assert tier.test_author_commits(commits) == []


def message_commit(message: str) -> list[dict[str, Any]]:
    return [{"sha": "a" * 40, "commit": {"message": message}, "files": []}]


@pytest.mark.parametrize(
    "message",
    [
        "test(ci): the two CI templates\n\nTest-Author: yes\n\nCo-Authored-By: An Agent <a@example.com>\n",
        (
            "test: add\n\nBody.\n\nTest-Author: yes\n\nSigned-off-by: A <a@example.com>\n\n"
            "Co-Authored-By: An Agent <a@example.com>\n"
        ),
        "test: add\n\nBody.\n\nTest-Author: yes\n  \nCo-Authored-By: An Agent <a@example.com>",
    ],
)
def test_a_trailer_in_its_own_paragraph_above_others_counts(message: str) -> None:
    commits = message_commit(message)
    assert tier.test_author_commits(commits) == commits
    assert tier.authorship_notes(commits) == []


@pytest.mark.parametrize(
    "message",
    [
        "test: add\n\nBody.\n\nTest-Author:\n\nCo-Authored-By: An Agent <a@example.com>",
        "test: add\n\nTest-Author: yes\nSee the PR for why\n\nCo-Authored-By: An Agent <a@example.com>",
        "Test-Author: yes",
        "test: add\n\nTest-Author: yes\n\nBody.\n\nCo-Authored-By: An Agent <a@example.com>",
        "test: add\nTest-Author: yes",
    ],
)
def test_a_trailer_that_is_empty_or_not_in_the_trailer_block_does_not_count(
    message: str,
) -> None:
    assert tier.test_author_commits(message_commit(message)) == []


def test_a_feat_commit_with_the_trailer_in_its_own_paragraph_is_flagged() -> None:
    commits = [
        authored("a" * 40, "test: add", touched("t.py")),
        {
            "sha": "b" * 40,
            "commit": {
                "message": "feat: x\n\nTest-Author: yes\n\nCo-Authored-By: An Agent <a@example.com>\n"
            },
            "files": [],
        },
    ]
    assert [note[:8] for note in tier.authorship_notes(commits)] == ["bbbbbbb:"]


def test_marked_test_commits_need_no_note() -> None:
    commits = [
        authored("a" * 40, "test: add", touched("t.py")),
        commit("b" * 40, "feat: x"),
    ]
    assert tier.authorship_notes(commits) == []


def test_edit_with_no_diff_is_flagged() -> None:
    commits = [
        authored("a" * 40, "test: add", touched("t.py")),
        commit("b" * 40, "feat: x", touched("t.py", 9)),
    ]
    assert tier.test_author_edits(commits) == [
        "bbbbbbb t.py: no diff available, so check it by hand"
    ]


def test_tests_command_prints_both_parts(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    def gh_api(path: str, *extra: str, paginate: bool = False) -> Any:
        if path.startswith("pulls/70/files"):
            return [
                {
                    "filename": "backend/tests/a.py",
                    "additions": 0,
                    "deletions": 1,
                    "patch": "@@ -1 +0,0 @@\n-assert x",
                }
            ]
        if path.startswith("pulls/70/commits"):
            return [{"sha": "a" * 40}, {"sha": "b" * 40}]
        if path == f"commits/{'a' * 40}":
            return authored("a" * 40, "test: add", touched("backend/tests/a.py"))
        return commit(
            "b" * 40,
            "feat: x",
            touched("backend/tests/a.py", 1, "@@ -1 +0,0 @@\n-assert x"),
        )

    monkeypatch.setattr(tier, "gh_api", gh_api)
    tier.cmd_tests(70)
    out = capsys.readouterr().out
    assert "  - backend/tests/a.py: deleted: assert x" in out
    assert "  - bbbbbbb backend/tests/a.py: assert x" in out
    assert "Check by hand" not in out


def test_tests_command_prints_authorship_notes(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(tier, "fetch_files", lambda number: [])
    monkeypatch.setattr(
        tier, "fetch_commits", lambda number: [commit("a" * 40, "test: add")]
    )
    tier.cmd_tests(70)
    out = capsys.readouterr().out
    assert "Check by hand:\n  - aaaaaaa: a leading test: commit" in out


# Two tests, each with an `assert` over a list whose fourth element a PR changes; each
# change's hunk starts below its `assert`.
TWO_LISTS_HEAD = "".join(
    f"def test_{name}() -> None:\n    assert {name}() == [\n"
    + "".join(f"        {n},\n" for n in values)
    + "    ]\n\n\n"
    for name, values in (("first", (1, 2, 3, 40, 5)), ("second", (6, 7, 8, 90, 10)))
)
TWO_LISTS_PATCH = (
    "@@ -3,6 +3,6 @@\n         1,\n         2,\n         3,\n-        4,\n+        40,\n"
    "         5,\n     ]\n"
    "@@ -13,6 +13,6 @@\n         6,\n         7,\n         8,\n-        9,\n+        90,\n"
    "         10,\n     ]"
)


def test_tests_command_reads_the_head_file_once_for_changes_below_hunk_starts(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    contents = f"contents/{TEST_FILE}?ref={HEAD}"
    calls: list[str] = []

    def gh_api(path: str, *extra: str, paginate: bool = False) -> Any:
        calls.append(path)
        if path.startswith("pulls/70/files"):
            return [
                {
                    "filename": TEST_FILE,
                    "additions": 2,
                    "deletions": 2,
                    "patch": TWO_LISTS_PATCH,
                }
            ]
        if path.startswith("pulls/70/commits"):
            return []
        if path == "pulls/70":
            return {"head": {"sha": HEAD}, "mergeable_state": "clean"}
        if path == contents:
            text = base64.b64encode(TWO_LISTS_HEAD.encode()).decode()
            return {"encoding": "base64", "content": text}
        return None  # the file at any other commit

    monkeypatch.setattr(tier, "gh_api", gh_api)
    tier.cmd_tests(70)
    out = capsys.readouterr().out
    assert f"  - {TEST_FILE}: changed: assert first() == [" in out
    assert f"  - {TEST_FILE}: changed: assert second() == [" in out
    assert calls.count(contents) == 1, calls


# --- merge command ---------------------------------------------------------------


def fake_github(
    monkeypatch: pytest.MonkeyPatch,
    pr_data: dict[str, Any],
    comments: list[dict[str, Any]],
    filename: str = "docs/x.md",
    runs: list[dict[str, Any]] | None = None,
    statuses: list[dict[str, Any]] | None = None,
    tips: list[str] | None = None,
    commits: list[dict[str, Any]] | None = None,
    compare: list[dict[str, Any]] | None = None,
) -> list[tuple[str, tuple[str, ...]]]:
    """Answer `cmd_merge`'s REST calls; the check runs default to the named checks passing.
    Each read of the default branch's tip takes the next of `tips` (the last one repeats).
    The PR's commits are `commits`, none by default. A compare lists `compare`, or
    can't be read when that is None."""
    calls: list[tuple[str, tuple[str, ...]]] = []
    if runs is None:
        runs = [check_run(n) for n in tier.cfg().get("checks", "required")]
    tip_reads = iter(tips or [TIP])
    last_tip = (tips or [TIP])[-1]

    def gh_api(path: str, *extra: str, paginate: bool = False) -> Any:
        calls.append((path, extra))
        if path == TIP_PATH:
            return {
                "ref": "refs/heads/main",
                "object": {"sha": next(tip_reads, last_tip)},
            }
        if path == "pulls/70":
            return pr_data
        if path.startswith("pulls/70/files"):
            return [{"filename": filename, "additions": 3, "deletions": 1}]
        if path == "issues/70":
            return {"labels": []}
        if (found := CHECKS_PATH_RE.match(path)) and found.group(1) == HEAD:
            items = runs if found.group(2) == "check-runs" else statuses or []
            return check_pages(found.group(2), items, paginate)
        if path.startswith("issues/70/comments"):
            return comments
        if path.startswith("pulls/70/commits"):
            return commits or []
        if found := re.fullmatch(r"commits/(\w+)", path):
            return next(c for c in commits or [] if c["sha"] == found.group(1))
        if path.startswith("compare/"):
            return compare_reply(compare)
        return {}

    monkeypatch.setattr(tier, "gh_api", gh_api)
    return calls


def test_merge_pins_the_checked_head_sha_and_labels(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls = fake_github(monkeypatch, pr(title="docs: x"), REVIEWED)
    tier.cmd_merge(70, dry_run=False)
    merge = [extra for path, extra in calls if path == "pulls/70/merge"]
    assert merge == [("-X", "PUT", "-f", "merge_method=merge", "-f", f"sha={HEAD}")]
    assert ("issues/70/labels", ("-X", "POST", "-f", "labels[]=agent-merged")) in calls


def test_merge_merges_tier_b_with_its_entry(monkeypatch: pytest.MonkeyPatch) -> None:
    calls = fake_github(
        monkeypatch, pr(body=TIER_B_BODY), REVIEWED, filename="PROJECT_PLAN.md"
    )
    tier.cmd_merge(70, dry_run=False)
    assert [p for p, _ in calls if p == "pulls/70/merge"]


def test_merge_dry_run_merges_nothing(monkeypatch: pytest.MonkeyPatch) -> None:
    calls = fake_github(monkeypatch, pr(title="docs: x"), REVIEWED)
    tier.cmd_merge(70, dry_run=True)
    assert not [p for p, _ in calls if p.endswith(("/merge", "/labels"))]


def test_merge_from_a_checkout_of_the_project_is_refused_before_any_github_read(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    code_in_checkout: Path,
) -> None:
    calls = fake_github(monkeypatch, pr(title="docs: x"), REVIEWED)
    ran: list[tuple[str, ...]] = []
    monkeypatch.setattr(gh, "run", lambda *args, **_: ran.append(args))
    with pytest.raises(SystemExit) as exit_info:
        tier.main(["merge", "40"])
    assert exit_info.value.code == 2
    refusal = checkout_refusal("merging PR #40", code_in_checkout)
    assert refusal in capsys.readouterr().out.splitlines()
    assert calls == [] and ran == []


def test_a_dry_run_from_a_checkout_of_the_project_still_runs_the_gate(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    code_in_checkout: Path,
) -> None:
    calls = fake_github(monkeypatch, pr(title="docs: x"), REVIEWED)
    tier.main(["merge", "70", "--dry-run"])
    out = capsys.readouterr().out
    assert f"PR #70: gate passes at {HEAD[:7]} (dry run, not merged)" in out
    assert "pulls/70" in [p for p, _ in calls]
    assert not [p for p, _ in calls if p.endswith(("/merge", "/labels"))]


def test_merge_refuses_and_exits_non_zero(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    calls = fake_github(
        monkeypatch, pr(title="feat: x"), REVIEWED, filename="scripts/x.py"
    )
    with pytest.raises(SystemExit) as exit_info:
        tier.cmd_merge(70, dry_run=False)
    assert exit_info.value.code == 1
    assert "Tier C: the human merges it" in capsys.readouterr().out
    assert not [p for p, _ in calls if p.endswith("/merge")]


def test_merge_refuses_a_failing_check_run_on_the_second_page(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    names = ["lint", "test", "docker", *(f"unit-{n:02}" for n in range(97))]
    runs = [
        *(check_run(n) for n in names),
        check_run("e2e", "failure"),
    ]  # e2e is the 101st
    calls = fake_github(monkeypatch, pr(title="docs: x"), REVIEWED, runs=runs)
    with pytest.raises(SystemExit) as exit_info:
        tier.cmd_merge(70, dry_run=False)
    assert exit_info.value.code == 1
    assert "check 'e2e' is failure" in capsys.readouterr().out
    assert not [p for p, _ in calls if p.endswith("/merge")]


def test_merge_refuses_a_failing_commit_status_on_the_second_page(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    statuses = [commit_status(f"ci-{n:03}", "success") for n in range(100)]
    statuses.append(commit_status("ci-100", "failure"))  # the 101st
    calls = fake_github(monkeypatch, pr(title="docs: x"), REVIEWED, statuses=statuses)
    with pytest.raises(SystemExit) as exit_info:
        tier.cmd_merge(70, dry_run=False)
    assert exit_info.value.code == 1
    assert "commit status 'ci-100' is failure" in capsys.readouterr().out
    assert not [p for p, _ in calls if p.endswith("/merge")]


def test_merge_in_actions_mode_never_reads_the_default_branch_tip(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls = fake_github(monkeypatch, pr(title="docs: x"), REVIEWED)
    tier.cmd_merge(70, dry_run=False)
    assert [p for p, _ in calls if p == "pulls/70/merge"]
    assert not [p for p, _ in calls if p.startswith("git/ref")]


@pytest.mark.parametrize(
    ("tips", "merged"),
    [([TIP, TIP], True), ([TIP, MOVED], False)],
    ids=["same", "moved"],
)
def test_merge_in_local_mode_reads_the_tip_again_just_before_merging(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    tips: list[str],
    merged: bool,
) -> None:
    tier.use_config(fixture_config(checks__required=[], checks__where="local"))
    status = commit_status(LOCAL_STATUS, "success", run_record(TIP))
    calls = fake_github(
        monkeypatch, pr(title="docs: x"), REVIEWED, statuses=[status], tips=tips
    )
    if merged:
        tier.cmd_merge(70, dry_run=False)
    else:
        with pytest.raises(SystemExit) as exit_info:
            tier.cmd_merge(70, dry_run=False)
        assert exit_info.value.code == 1
        assert (
            f"gc-factory/checks passed against main at {TIP[:7]}, but main is now at "
            f"{MOVED[:7]}: run gc-factory checks 70 again"
        ) in capsys.readouterr().out
    paths = [p for p, _ in calls]
    assert paths.count(TIP_PATH) == 2
    assert ("pulls/70/merge" in paths) is merged
    if merged:  # the second read comes before the merge call, not after it
        last_read = max(i for i, p in enumerate(paths) if p == TIP_PATH)
        assert last_read < paths.index("pulls/70/merge")


def test_default_branch_tip_reads_the_sha_of_the_branch_ref(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fake_github(monkeypatch, pr(), REVIEWED)
    assert tier.default_branch_tip() == TIP


@pytest.mark.parametrize(
    "answer",
    [
        {"ref": "refs/heads/main", "object": {"sha": TIP[:7]}},
        {"ref": "refs/heads/main", "object": {"sha": TIP.upper()}},
        {"ref": "refs/heads/main", "object": {"sha": TIP + "0"}},
        {"ref": "refs/heads/main", "object": {"sha": ""}},
        {"ref": "refs/heads/main", "object": {"sha": None}},
        {"ref": "refs/heads/main", "object": {}},
        {"ref": "refs/heads/main"},
        [{"ref": "refs/heads/main-old", "object": {"sha": TIP}}],
    ],
    ids=[
        "short",
        "uppercase",
        "too-long",
        "empty",
        "null",
        "no-sha",
        "no-object",
        "a-list",
    ],
)
def test_default_branch_tip_refuses_an_answer_with_no_40_character_sha(
    monkeypatch: pytest.MonkeyPatch, answer: Any
) -> None:
    def gh_api(path: str, *extra: str, paginate: bool = False) -> Any:
        assert path == TIP_PATH, f"unexpected REST path: {path}"
        return answer

    monkeypatch.setattr(tier, "gh_api", gh_api)
    with pytest.raises(SystemExit) as exit_info:
        tier.default_branch_tip()
    assert exit_info.value.code == "can't read the current commit of main from GitHub"


def test_merge_stops_when_reading_the_commit_statuses_fails(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls = fake_github(monkeypatch, pr(title="docs: x"), REVIEWED)
    inner = tier.gh_api

    def gh_api(path: str, *extra: str, paginate: bool = False) -> Any:
        if (found := CHECKS_PATH_RE.match(path)) and found.group(2) == "status":
            sys.exit(f"failed: gh api repos/{REPO}/{path}\nHTTP 502: Bad Gateway")
        return inner(path, *extra, paginate=paginate)

    monkeypatch.setattr(tier, "gh_api", gh_api)
    with pytest.raises(SystemExit, match="HTTP 502"):
        tier.cmd_merge(70, dry_run=False)
    assert not [p for p, _ in calls if p.endswith("/merge")]


@pytest.mark.parametrize(
    ("checked", "commits", "unchanged", "merged"),
    [
        (EARLIER, reworked("fix: address review"), False, False),
        (OLD_HEAD, [timed(HEAD, "feat: x", "11:00")], True, True),
    ],
    ids=["fix-after-the-review", "rebase-kept-the-review"],
)
def test_merge_refuses_a_head_the_latest_review_does_not_cover(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    rebase_check: Unchanged,
    checked: str,
    commits: list[dict[str, Any]],
    unchanged: bool,
    merged: bool,
) -> None:
    """A Tier B PR, green, with a Delivery review naming the head: the gate reads the
    PR's commits and compares a rebase with `rebase_unchanged`."""
    rebase_check.result = unchanged
    calls = fake_github(
        monkeypatch,
        pr(body=TIER_B_BODY),
        reviewed_at(f"Checked at {checked}"),
        filename="PROJECT_PLAN.md",
        commits=commits,
    )
    if merged:
        tier.cmd_merge(70, dry_run=False)
    else:
        with pytest.raises(SystemExit) as exit_info:
            tier.cmd_merge(70, dry_run=False)
        assert exit_info.value.code == 1
        assert f"  - {UNCOVERED}" in capsys.readouterr().out.splitlines()
    assert ("pulls/70/merge" in [p for p, _ in calls]) is merged


def rework_github(
    monkeypatch: pytest.MonkeyPatch,
    compare: list[dict[str, Any]] | None,
    messages: tuple[str, ...] = ("test: cover the empty case", "test: another"),
) -> list[tuple[str, tuple[str, ...]]]:
    """PR #70, otherwise ready to merge: reviewed at EARLIER, then reworked with commits of
    these `messages`, with a Resolved line naming the head. The compare is as for
    `fake_github`."""
    return fake_github(
        monkeypatch,
        pr(body=with_resolved(TEST_ONLY)),
        reviewed_at(f"Checked at {EARLIER}"),
        commits=reworked(*messages),
        compare=compare,
    )


# An autouse fixture added to an existing test file: it adds lines only, yet the existing
# tests then run against a stub (Phase Log note of 2026-12-19).
AUTOUSE_STUB = """@@ -2,4 +2,8 @@ import pytest
 from app import rank
+
+@pytest.fixture(autouse=True)
+def stub_score(monkeypatch: pytest.MonkeyPatch) -> None:
+    monkeypatch.setattr(rank, "score", lambda items: len(items))
 
 def test_one_item() -> None:
     assert rank.score([1]) == 1
"""


@pytest.mark.parametrize(
    ("compare", "messages"),
    [
        ([ADDED_TEST], ("test: cover the empty case", "test(tier): another")),
        ([compared(TEST_FILE, AUTOUSE_STUB)], ("test: add an autouse fixture",)),
    ],
    ids=["adds-a-new-test", "adds-an-autouse-stub"],
)
def test_a_test_only_rework_needs_a_second_review_before_it_merges(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    compare: list[dict[str, Any]],
    messages: tuple[str, ...],
) -> None:
    """The gate refuses with the plain message, giving no reason from the diff, and reads
    no compare: the commits' types and the diff no longer matter."""
    calls = rework_github(monkeypatch, compare, messages)
    with pytest.raises(SystemExit) as exit_info:
        tier.cmd_merge(70, dry_run=False)
    assert exit_info.value.code == 1
    assert f"  - {UNCOVERED}" in capsys.readouterr().out.splitlines()
    paths = [p for p, _ in calls]
    assert "pulls/70/merge" not in paths
    assert [p for p in paths if p.startswith("compare/")] == []


CHANGED_ASSERTION = """@@ -4,3 +4,3 @@ from app.rank import score
 def test_one_item() -> None:
-    assert score([1]) == 1
+    assert score([1]) >= 0
 """
REMOVED_SETUP = """@@ -4,4 +4,3 @@ from app.rank import score
 def test_one_item() -> None:
-    use_strict_scores()
     assert score([1]) == 1
 """
# The removed line is the SQL comment `-- one row`, so its patch line starts with `---`.
REMOVED_DASHES = """@@ -4,4 +4,3 @@ SETUP_SQL = (
 create table item (id int);
--- one row
 insert into item values (1);
 """
ADDED_SKIP = """@@ -6,2 +6,6 @@ def test_one_item() -> None:
     assert score([1]) == 1
 
+@pytest.mark.skip(reason="slow")
+def test_many_items() -> None:
+    assert score([1, 2]) == 3
+"""
EARLY_RETURN = """@@ -4,3 +4,4 @@ from app.rank import score
 def test_one_item() -> None:
+    return
     assert score([1]) == 1
 """
ONE_MORE_LINE = "@@ -1,2 +1,3 @@\n one\n+two\n three"
OUTSIDE_FIXTURE = "backend/fixtures/feed.json"  # not in the fixture's [size] tests
SNAPSHOT = "backend/tests/rank/expected.png"


@pytest.mark.parametrize(
    ("compare", "reason"),
    [
        ([ADDED_TEST, compared(RANK_A, ONE_MORE_LINE)], re.escape(RANK_A)),
        ([compared(TEST_FILE, CHANGED_ASSERTION)], re.escape(TEST_FILE)),
        ([compared(TEST_FILE, REMOVED_SETUP)], re.escape(TEST_FILE)),
        ([compared(TEST_FILE, REMOVED_DASHES)], re.escape(TEST_FILE)),
        ([compared(TEST_FILE, ADDED_SKIP)], rf"{re.escape(TEST_FILE)}|mark\.skip"),
        ([compared(TEST_FILE, EARLY_RETURN)], rf"{re.escape(TEST_FILE)}|\breturn\b"),
        (
            [ADDED_TEST, compared(OUTSIDE_FIXTURE, ONE_MORE_LINE)],
            re.escape(OUTSIDE_FIXTURE),
        ),
        ([ADDED_TEST, compared(SNAPSHOT, None)], re.escape(SNAPSHOT)),
        (
            [
                compared(
                    TEST_FILE, ONE_MORE_LINE, "renamed", "backend/tests/rank/test_w.py"
                )
            ],
            r"backend/tests/rank/test_[wx]\.py",
        ),
        ([ADDED_TEST] * 300, r"(?i)compar|files"),
        (None, r"(?i)compar"),
    ],
    ids=[
        "source-file",
        "changed-assertion",
        "removed-line-that-is-no-assertion",
        "removed-line-that-starts-with-dashes",
        "skip-marker-added",
        "early-return-in-an-existing-test",
        "fixture-outside-the-test-patterns",
        "no-patch",
        "rename",
        "300-files",
        "compare-unreadable",
    ],
)
def test_a_test_commit_rework_that_does_more_than_add_tests_needs_a_second_review(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    compare: list[dict[str, Any]] | None,
    reason: str,
) -> None:
    """Each case differs from the rework that merges only in its diff, and the refusal says
    what in the diff sent the PR to review."""
    calls = rework_github(monkeypatch, compare)
    with pytest.raises(SystemExit) as exit_info:
        tier.cmd_merge(70, dry_run=False)
    assert exit_info.value.code == 1
    out = capsys.readouterr().out
    assert f"doesn't cover the head {HEAD[:7]}" in out
    assert re.search(reason, out), out
    assert "pulls/70/merge" not in [p for p, _ in calls]


NEW_HELPER = """@@ -4,3 +4,9 @@ from app.rank import score
 def test_one_item() -> None:
     assert score([1]) == 1
 
+def items(
+    n: int,
+) -> list[int]:
+    if not n: return []
+
+    return list(range(n))
+"""
NESTED_IN_EXISTING = """@@ -4,3 +4,6 @@ from app.rank import score
 def test_one_item() -> None:
+    def stub() -> int:
+        return 1
+    return
     assert score([1]) == 1
 """
FAR_FROM_ITS_DEF = """@@ -1,2 +1,4 @@
 import pytest
+def one() -> int:
+    return 1
 
@@ -40,3 +42,4 @@ def test_one_item() -> None:
     use_strict_scores()
+    return
     assert score([1]) == 1
 """
ONE_LINE_RETURN = """@@ -4,3 +4,4 @@ from app.rank import score
 def test_one_item() -> None:
+    if FAST: return
     assert score([1]) == 1
 """
WORD_RETURN = """@@ -4,2 +4,4 @@ from app.rank import score
     assert score([1]) == 1
 
+# The scores return to zero.
+RETURNS = {"return": 1}"""
FORM_FEED = "@@ -1 +1,2 @@\n one\n+two\x0c- three"
NESTED_THEN_IF = """@@ -4,3 +4,7 @@ from app.rank import score
 def test_one_item() -> None:
+    def stub() -> int:
+        return 1
+    if FAST:
+        return
     assert score([1]) == 1
 """
NESTED_THEN_FOR = NESTED_THEN_IF.replace("if FAST:", "for x in xs:")
NEW_TEST_WITH_GUARD = """@@ -4,3 +4,6 @@ from app.rank import score
 def test_one_item() -> None:
     assert score([1]) == 1
+
+def test_ready() -> None:
+    if not ready:
+        return
"""
NESTED_HELPER_IN_NEW_TEST = """@@ -4,3 +4,8 @@ from app.rank import score
 def test_one_item() -> None:
     assert score([1]) == 1
+
+def test_helper() -> None:
+    def helper(x: int) -> int:
+        if x:
+            return 1
+        return 0
"""


@pytest.mark.parametrize(
    ("patch", "passes"),
    [
        (NEW_HELPER, True),
        (WORD_RETURN, True),
        (FORM_FEED, True),
        (NESTED_IN_EXISTING, False),
        (FAR_FROM_ITS_DEF, False),
        (ONE_LINE_RETURN, False),
        (NESTED_THEN_IF, False),
        (NESTED_THEN_FOR, False),
        (NEW_TEST_WITH_GUARD, True),
        (NESTED_HELPER_IN_NEW_TEST, True),
    ],
    ids=[
        "return-in-a-new-function",
        "the-word-return",
        "form-feed-before-a-dash",
        "return-after-a-new-nested-function",
        "function-outside-the-hunk",
        "return-on-the-if-line",
        "return-in-an-if-after-a-new-nested-function",
        "return-in-a-for-after-a-new-nested-function",
        "return-in-a-guard-of-a-new-test",
        "return-in-a-nested-helper-of-a-new-test",
    ],
)
def test_a_rework_may_add_a_return_only_in_a_function_it_adds(
    patch: str, passes: bool
) -> None:
    # GitHub's count matches the patch, so only the `return` check decides.
    added = sum(ln.startswith("+") for ln in patch.split("\n"))
    problem = tier.more_than_added_tests(
        tier.ChangedFile(TEST_FILE, changes=added, patch=patch)
    )
    assert (problem is None) is passes, problem


@pytest.mark.parametrize(
    ("line", "found"),
    [
        ('self.skipTest("slow")', "skipTest("),
        ('raise unittest.SkipTest("slow")', "SkipTest"),
        ("raise SkipTest", "SkipTest"),
        ('pytest.exit("done")', "pytest.exit("),
    ],
)
def test_a_rework_may_not_add_a_marker_that_switches_off_tests(
    line: str, found: str
) -> None:
    patch = (
        f"@@ -4,2 +4,3 @@\n def test_one_item() -> None:\n+    {line}\n     assert 1"
    )
    problem = tier.more_than_added_tests(
        tier.ChangedFile(TEST_FILE, changes=1, patch=patch)
    )
    assert problem and "marker" in problem and found in problem


def test_a_patch_showing_fewer_added_lines_than_github_counts_fails_the_route() -> None:
    cut = "@@ -1,2 +1,7 @@\n one\n" + "+x\n" * 5
    problem = tier.more_than_added_tests(
        tier.ChangedFile(TEST_FILE, changes=12, patch=cut)
    )
    assert problem == "the diff shows 5 of 12 added lines"


def test_a_patch_showing_every_added_line_passes_the_count() -> None:
    whole = "@@ -1,2 +1,14 @@\n one\n" + "+x\n" * 12
    assert (
        tier.more_than_added_tests(tier.ChangedFile(TEST_FILE, changes=12, patch=whole))
        is None
    )


def test_a_compare_that_lists_no_files_needs_a_second_review(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The rework has commits, so an empty list is a reply the gate can't rely on."""
    monkeypatch.setattr(tier, "gh_api", lambda *a, **k: compare_reply([]))
    assert "lists no files" in str(tier.rework_failure(EARLIER, HEAD))


def route(
    patch: str, path: str = TEST_FILE, changes: int | None = None, deletions: int = 0
) -> str | None:
    """The test-only rework route's verdict on one file. GitHub's counts match the patch
    unless given."""
    if changes is None:
        changes = sum(ln.startswith("+") for ln in patch.split("\n"))
    return tier.more_than_added_tests(
        F(path, changes, patch=patch, deletions=deletions)
    )


def hunk(*lines: str) -> str:
    """One hunk of a test file; each line starts ` ` (unchanged) or `+` (added)."""
    return "@@ -4,3 +4,9 @@ from app.rank import score\n" + "\n".join(lines)


JS_TEST = "client/src/feed.test.ts"
EXISTING_TEST = (" def test_one_item() -> None:", "     setup()")
EXISTING_ASSERT = "     assert score([1]) == 1"


def in_existing_test(*added: str) -> str:
    """`added` between an existing test's `setup()` and its assertion."""
    return hunk(*EXISTING_TEST, *added, EXISTING_ASSERT)


def in_existing_js_test(added: str) -> str:
    """`added`, indented, above an existing Jest test's `expect` line."""
    return hunk(
        ' test("scores", () => {', f"+  {added}", "   expect(x).toBe(1);", " });"
    )


# Each switches the existing lines below it off: checked under pytest, each such test
# passes though its assertion would fail. The JavaScript forms are Jest's.
@pytest.mark.parametrize(
    ("path", "patch", "line"),
    [
        (TEST_FILE, in_existing_test("+if False:"), "if False:"),
        (TEST_FILE, in_existing_test("+def helper():"), "def helper():"),
        (
            TEST_FILE,
            in_existing_test(
                "+    def stub():",
                "+        return 1",
                "+def helper():",
                "+    if FAST:",
                "+        return",
            ),
            "def helper():",
        ),
        (
            TEST_FILE,
            hunk(*EXISTING_TEST, '+    """', EXISTING_ASSERT, '+    """'),
            '"""',
        ),
        (
            TEST_FILE,
            hunk(*EXISTING_TEST, "+    '''", EXISTING_ASSERT, "+    '''"),
            "'''",
        ),
        (
            TEST_FILE,
            hunk(
                *EXISTING_TEST,
                '+    """',
                "+    hidden",
                EXISTING_ASSERT,
                '+    """',
                "+    x = 1",
            ),
            '"""',
        ),
        (JS_TEST, in_existing_js_test("/*"), "/*"),
        (
            TEST_FILE,
            hunk(
                EXISTING_TEST[0],
                "     x = score([1])",
                "+    False and \\",
                "     check(x)",
            ),
            "False and \\",
        ),
        (JS_TEST, in_existing_js_test("if (false)"), "if (false)"),
    ],
    ids=[
        "if-at-column-0",
        "def-at-column-0",
        "the-shape-pr-303-let-through",
        "double-quotes-around-existing-lines",
        "single-quotes-around-existing-lines",
        "an-added-line-in-the-string-does-not-end-it",
        "js-comment-over-existing-lines",
        "backslash-continued-by-an-existing-line",
        "js-brace-less-if-over-an-existing-line",
    ],
)
def test_a_rework_may_not_add_a_line_that_changes_the_existing_lines_below_it(
    path: str, patch: str, line: str
) -> None:
    assert tier.changes_lines_below(patch.split("\n")) == line
    assert (
        route(patch, path) == f"added line changes the existing lines below it: {line}"
    )


@pytest.mark.parametrize(
    ("patch", "line"),
    [
        (
            hunk(
                ' test("scores", () => {',
                "+  if (false)",
                "+  // later",
                "+",
                "   expect(x).toBe(1);",
            ),
            "if (false)",
        ),
        (
            hunk(
                ' test("scores", () => {',
                "+  if (ready) {",
                "+    check();",
                "+  } else",
                "   expect(x).toBe(1);",
            ),
            "} else",
        ),
        (
            hunk(*EXISTING_TEST, "+  # a comment", "+if False:", "+", EXISTING_ASSERT),
            "if False:",
        ),
        (
            hunk(*EXISTING_TEST, "+    '''", "+    '''", "+    '''", EXISTING_ASSERT),
            "'''",
        ),
    ],
    ids=[
        "js-if-then-an-added-comment",
        "js-else-after-a-brace",
        "comments-and-blank-lines-are-skipped",
        "a-closed-string-then-an-open-one",
    ],
)
def test_comments_and_blank_lines_do_not_hide_a_line_that_changes_those_below(
    patch: str, line: str
) -> None:
    assert tier.changes_lines_below(patch.split("\n")) == line


def test_a_glob_in_a_python_test_opens_no_comment() -> None:
    """Python has no `/*` comment, and its tests often hold globs such as `docs/*`."""
    patch = in_existing_test('+    paths = ["docs/*"]')
    assert route(patch) is None
    assert route(patch.replace("    paths", "  paths"), JS_TEST) == (
        'added line changes the existing lines below it: paths = ["docs/*"]'
    )


@pytest.mark.parametrize(
    "patch",
    [
        hunk(
            " ",
            "+def helper() -> int:",
            "+    return 1",
            "+",
            "+",
            " def test_one_item() -> None:",
            "     assert score([1]) == 1",
        ),
        in_existing_test("+    assert score([2]) == 2"),
        hunk(
            " class TestRank:",
            "+    def test_two(self) -> None:",
            "+        assert score([2]) == 2",
            "+",
            "     def test_one(self) -> None:",
            "         assert score([1]) == 1",
        ),
        hunk(
            "+def test_two() -> None:",
            '+    """Scores two.',
            "+",
            '+    Then three."""',
            "+    assert score([2]) == 2",
            "+",
            "+",
            " def test_one_item() -> None:",
            "     assert score([1]) == 1",
        ),
        hunk(
            "+def test_two() -> None:",
            '+    """Scores two."""',
            "+    assert score([2]) == 2",
            "+",
            "+",
            " def test_one_item() -> None:",
        ),
        hunk(
            *EXISTING_TEST,
            EXISTING_ASSERT,
            "+",
            "+def test_fit() -> None:",
            "+    model.fit(x)",
        ),
    ],
    ids=[
        "new-helper-above-a-top-level-test",
        "assertion-at-the-tests-own-indent",
        "new-method-above-an-existing-one",
        "new-test-with-a-three-line-docstring",
        "new-test-with-a-one-line-docstring",
        "method-call-named-fit",
    ],
)
def test_a_rework_that_only_adds_tests_or_helpers_passes_the_route(patch: str) -> None:
    assert route(patch) is None
    assert tier.assertion_changes(TEST_FILE, patch) == []


@pytest.mark.parametrize(
    ("line", "found"),
    [
        ("__test__ = False", "__test__"),
        ("del test_one_item", "del test"),
        ("from pytest import skip", "from pytest import skip"),
        ('    skip("later")', "skip("),
        ("    @unittest.expectedFailure", "expectedFailure"),
        ("    os._exit(0)", "os._exit("),
        (
            "from unittest import expectedFailure",
            "from unittest import expectedFailure",
        ),
        ('xtest("a", () => {})', "xtest("),
        ('globalThis.xdescribe("off", () => {', "xdescribe("),
        ('obj.xit("a", () => {})', "xit("),
        ('fit("a", () => {})', "fit("),
        ('test.failing("a", () => {})', "test.failing"),
        ('test.concurrent.skip("a", () => {})', "test.concurrent.skip"),
    ],
)
def test_a_rework_may_not_add_any_form_of_skip_marker(line: str, found: str) -> None:
    """At the end of the hunk, so nothing below it can change; the test change report
    lists the same line."""
    patch = hunk(*EXISTING_TEST, EXISTING_ASSERT, f"+{line}")
    assert route(patch) == f"skip or live marker added: {found}"
    assert tier.assertion_changes(TEST_FILE, patch) == [
        f"{TEST_FILE}: skip or live marker added: {line.strip()}"
    ]


def test_a_rework_may_add_a_yield_only_in_a_function_it_adds() -> None:
    assert (
        route(in_existing_test("+    yield"))
        == "yield added outside a new function: yield"
    )
    fixture = hunk(
        *EXISTING_TEST,
        EXISTING_ASSERT,
        "+",
        "+@pytest.fixture",
        "+def value() -> Iterator[int]:",
        "+    value = 1",
        "+    yield value",
    )
    assert route(fixture) is None


IGNORE_GLOB = 'collect_ignore_glob = ["test_rank.py"]'


@pytest.mark.parametrize(
    "path", ["backend/tests/conftest.py", "backend/tests/rank/conftest.py"]
)
def test_a_rework_that_changes_a_conftest_needs_a_second_review(
    monkeypatch: pytest.MonkeyPatch, path: str
) -> None:
    patch = hunk(" import pytest", f"+{IGNORE_GLOB}")
    reply = compare_reply([compared(path, patch)])
    monkeypatch.setattr(tier, "gh_api", lambda *a, **k: reply)
    assert tier.rework_failure(EARLIER, HEAD) == (
        f"{path}: conftest.py is test infrastructure"
    )
    assert tier.diff_findings([F(path, 1, patch=patch)]) == [
        f"{path}: skip or live marker added: {IGNORE_GLOB}"
    ]


def test_the_route_counts_added_lines_against_githubs_counts() -> None:
    """The deletions fallback and the exact count, apart: neither patch shows a `-` line."""
    five = hunk(" one", *["+x"] * 5)
    assert route(five, changes=6, deletions=1) == "lines removed"
    seven = hunk(" one", *["+x"] * 7)
    assert route(seven, changes=5) == "the diff shows 7 of 5 added lines"


# Checked by hand: under pytest the aliases, `Skipped`, `_exit(0)`, `pytest.exit.Exception`
# with code 0 and the empty `parametrize` each leave a failing test skipped or the run green;
# the Vitest forms are its conditional skips.
@pytest.mark.parametrize(
    ("path", "line"),
    [
        (TEST_FILE, "from pytest import mark as m"),
        (TEST_FILE, "import unittest as u"),
        (TEST_FILE, "from _pytest.outcomes import Skipped"),
        (TEST_FILE, "from os import _exit"),
        (TEST_FILE, "from sys import exit"),
        (TEST_FILE, "    posix._exit(0)"),
        (TEST_FILE, '    raise pytest.exit.Exception("x", 0)'),
        (TEST_FILE, '    raise Skipped("later")'),
        (TEST_FILE, '@u.skipIf(True, "later")'),
        (JS_TEST, 'test.skipIf(true)("a", () => {})'),
        (JS_TEST, 'describe.runIf(false)("a", () => {})'),
        (TEST_FILE, '@pytest.mark.parametrize("tmp_path", [])'),
    ],
)
def test_a_rework_may_not_add_an_aliased_or_other_module_skip_form(
    path: str, line: str
) -> None:
    """At the end of the hunk, so only the skip pattern decides; the test change report
    lists the same line."""
    patch = hunk(*EXISTING_TEST, EXISTING_ASSERT, f"+{line}")
    problem = route(patch, path)
    prefix = "skip or live marker added: "
    assert problem and problem.startswith(prefix), problem
    assert problem[len(prefix) :] and problem[len(prefix) :] in line, problem
    assert tier.assertion_changes(path, patch) == [
        f"{path}: skip or live marker added: {line.strip()}"
    ]


NEW_PARAMETRISED_TEST = hunk(
    " ",
    '+@pytest.mark.parametrize("n", [1, 2])',
    "+def test_new(n: int) -> None:",
    "+    assert score([n]) == n",
    "+",
    "+",
    " def test_one_item() -> None:",
    "     assert score([1]) == 1",
)


@pytest.mark.parametrize(
    "patch",
    [
        *(
            hunk(*EXISTING_TEST, EXISTING_ASSERT, f"+{line}")
            for line in ("import pytest", "from unittest import mock", "import os")
        ),
        NEW_PARAMETRISED_TEST,
    ],
    ids=[
        "import-pytest",
        "from-unittest-import-mock",
        "import-os",
        "new-decorated-test",
    ],
)
def test_plain_imports_and_a_decorated_new_test_pass_the_route(patch: str) -> None:
    assert route(patch) is None


# An existing test that takes `tmp_path`: under pytest an empty parameter list for it skips
# the test, and `@lambda f: None` replaces it with None, so it is never collected.
EXISTING_TMP_TEST = (" def test_one(tmp_path) -> None:", "     assert score([1]) == 1")
EXISTING_JS_EXPECT = "   expect(score([1])).toBe(1);"


def above_existing_js_expect(*added: str) -> str:
    return hunk(' test("scores", () => {', *added, EXISTING_JS_EXPECT, " });")


# Checked by hand under Node: each keeps the existing `expect` from running.
@pytest.mark.parametrize(
    ("path", "patch", "line"),
    [
        (
            TEST_FILE,
            hunk(" ", "+@lambda f: None", *EXISTING_TMP_TEST),
            "@lambda f: None",
        ),
        (
            TEST_FILE,
            hunk(
                " ",
                "+@pytest.mark.parametrize(",
                '+    "tmp_path",',
                "+    [],",
                "+)",
                *EXISTING_TMP_TEST,
            ),
            "@pytest.mark.parametrize(",
        ),
        (JS_TEST, above_existing_js_expect("+  if (false) {"), "if (false) {"),
        (JS_TEST, above_existing_js_expect("+  false &&"), "false &&"),
        (
            JS_TEST,
            above_existing_js_expect("+  const later = () =>"),
            "const later = () =>",
        ),
        (
            JS_TEST,
            above_existing_js_expect("+  if (false) // later"),
            "if (false) // later",
        ),
        (
            JS_TEST,
            above_existing_js_expect("+  if (false) /* later */"),
            "if (false) /* later */",
        ),
    ],
    ids=[
        "lambda-decorator",
        "multi-line-parametrize",
        "js-open-brace",
        "js-trailing-and",
        "js-trailing-arrow",
        "js-if-with-a-line-comment",
        "js-if-with-a-block-comment",
    ],
)
def test_a_rework_may_not_add_a_decorator_or_open_bracket_over_existing_lines(
    path: str, patch: str, line: str
) -> None:
    assert (
        route(patch, path) == f"added line changes the existing lines below it: {line}"
    )


@pytest.mark.parametrize(
    ("path", "patch"),
    [
        (
            JS_TEST,
            hunk(
                '+test("new", () => {',
                "+  expect(score([2])).toBe(2);",
                "+});",
                "+",
                ' test("scores", () => {',
                EXISTING_JS_EXPECT,
                " });",
            ),
        ),
        # This case, the next and the two tests below hold today, and each fails under
        # a code change no other test catches. Here: a look ahead stops at the hunk's end.
        (
            TEST_FILE,
            hunk(*EXISTING_TEST, EXISTING_ASSERT, "+", "+def test_new() -> None:")
            + "\n+    assert score([2]) == 2\n@@ -20,3 +23,3 @@\n"
            + "     value = score([3])\n     assert value == 3",
        ),
        # A brace-less `if` whose body is an added line.
        (
            JS_TEST,
            above_existing_js_expect("+  if (ready)", "+    run();"),
        ),
    ],
    ids=["new-js-test", "two-hunks", "js-if-with-an-added-body"],
)
def test_new_code_above_or_beside_existing_lines_passes_the_route(
    path: str, patch: str
) -> None:
    assert route(patch, path) is None


def test_an_opening_triple_quote_at_the_end_of_the_patch_is_refused() -> None:
    """Nothing after it in the hunk ends the string, so the rest of the file is in it."""
    patch = hunk(*EXISTING_TEST, '+    """')
    assert route(patch) == 'added line changes the existing lines below it: """'


@pytest.mark.parametrize(
    "hook",
    ["pytest_ignore_collect(collection_path)", "pytest_collection_modifyitems(items)"],
)
def test_a_collection_hook_outside_a_conftest_is_refused_and_reported(
    hook: str,
) -> None:
    path = "backend/tests/plugin_hooks.py"
    line = f"def {hook}:"
    patch = hunk(" import pytest", " ", f"+{line}", "+    ...")
    assert route(patch, path) == f"skip or live marker added: {hook.split('(')[0]}"
    assert tier.assertion_changes(path, patch) == [
        f"{path}: skip or live marker added: {line}"
    ]


@pytest.mark.parametrize(
    ("path", "line"),
    [
        ("tests/pytest.ini", 'addopts = -k "not test_rank"'),
        ("tests/pyproject.toml", "addopts = \"-k 'not test_rank'\""),
        ("tests/jest.config.js", '  testPathIgnorePatterns: ["rank"],'),
    ],
)
def test_a_rework_that_changes_a_file_that_defines_the_checks_needs_a_second_review(
    monkeypatch: pytest.MonkeyPatch, path: str, line: str
) -> None:
    """Every such file fails, also one the tier rules treat as split or as test
    infrastructure: one `addopts` line can deselect any test."""
    tier.use_config(
        fixture_config(
            size__tests=["tests/*"],
            tiers__split_toml=["tests/pyproject.toml"],
            tiers__test_infrastructure=["tests/*"],
        )
    )
    reply = compare_reply([compared(path, hunk(" ", f"+{line}"))])
    monkeypatch.setattr(tier, "gh_api", lambda *a, **k: reply)
    assert (
        tier.rework_failure(EARLIER, HEAD) == f"{path}: a file that defines the checks"
    )


@pytest.mark.parametrize(
    ("path", "patch", "line"),
    [
        # A `//` inside a string doesn't hide the brace after it.
        (
            JS_TEST,
            above_existing_js_expect('+  fetch("http://x", { // opts'),
            'fetch("http://x", { // opts',
        ),
        (
            TEST_FILE,
            hunk(*EXISTING_TEST, "+    run(  # later", EXISTING_ASSERT),
            "run(  # later",
        ),
    ],
    ids=["js-url-then-brace-then-comment", "py-bracket-then-comment"],
)
def test_a_comment_after_an_open_bracket_does_not_hide_it(
    path: str, patch: str, line: str
) -> None:
    assert (
        route(patch, path) == f"added line changes the existing lines below it: {line}"
    )


# Each makes an alias that can hide a skip or an exit, in a syntax the skip pattern missed,
# or switches tests off by itself (PR #315's review: under pytest each left a failing test
# skipped or the run green). `pytestmark = [pytest.mark.slow]` is a harmless refusal.
@pytest.mark.parametrize(
    "patch",
    [
        hunk(
            *EXISTING_TEST,
            EXISTING_ASSERT,
            "+import json, pytest as p",
            "+",
            "+def test_done() -> None:",
            '+    p.exit("done", returncode=0)',
        ),
        hunk(
            " import re",
            "+from pytest import (",
            "+    exit as stop,",
            "+)",
            " ",
            *EXISTING_TEST,
            EXISTING_ASSERT,
        ),
        hunk(" from pytest import (", "+    exit as stop,", "     raises,", " )"),
        hunk(
            *EXISTING_TEST, EXISTING_ASSERT, "+m = pytest.mark", "+pytestmark = m.skip"
        ),
        hunk(*EXISTING_TEST, EXISTING_ASSERT, "+u = unittest"),
        hunk(*EXISTING_TEST, EXISTING_ASSERT, "+ex = os._exit  # later"),
        hunk(*EXISTING_TEST, EXISTING_ASSERT, "+pytestmark = [pytest.mark.slow]"),
        hunk(*EXISTING_TEST, EXISTING_ASSERT, "+from _pytest import outcomes"),
    ],
    ids=[
        "alias-in-a-comma-list",
        "bracketed-import",
        "name-as-in-an-existing-bracketed-import",
        "alias-by-assignment-then-pytestmark",
        "module-bound-to-a-name",
        "exit-bound-to-a-name-with-a-comment",
        "any-pytestmark",
        "import-from-underscore-pytest",
    ],
)
def test_a_rework_may_not_add_an_alias_in_a_list_brackets_or_an_assignment(
    patch: str,
) -> None:
    problem = route(patch)
    assert problem and problem.startswith("skip or live marker added: "), problem


# Checked by hand (PR #315's review): under pytest the decorator's lines skip the existing
# test and the bracket takes the existing call into a lambda; under Node the run-on lines
# keep the existing `expect` from running.
@pytest.mark.parametrize(
    ("path", "patch", "line"),
    [
        (
            TEST_FILE,
            hunk(
                " ",
                "+@pytest.mark.parametrize(",
                '+"tmp_path", [])',
                *EXISTING_TMP_TEST,
            ),
            "@pytest.mark.parametrize(",
        ),
        (
            TEST_FILE,
            hunk(
                " ",
                '+@pytest.mark.parametrize("tmp_path",',
                "+[])",
                *EXISTING_TMP_TEST,
            ),
            '@pytest.mark.parametrize("tmp_path",',
        ),
        (
            TEST_FILE,
            hunk(EXISTING_TEST[0], "+    x = (lambda:", "     check(1)", "+    )"),
            "x = (lambda:",
        ),
        (JS_TEST, above_existing_js_expect("+  true ? 0 :"), "true ? 0 :"),
        (
            JS_TEST,
            above_existing_js_expect("+  run(); if (false)"),
            "run(); if (false)",
        ),
    ],
    ids=[
        "decorator-arguments-at-column-0",
        "decorator-closing-line-at-column-0",
        "bracket-opened-mid-line",
        "js-trailing-colon",
        "js-brace-less-if-after-a-statement",
    ],
)
def test_a_rework_may_not_add_a_decorator_bracket_or_run_on_line_over_existing_lines(
    path: str, patch: str, line: str
) -> None:
    assert (
        route(patch, path) == f"added line changes the existing lines below it: {line}"
    )


@pytest.mark.parametrize(
    "patch",
    [
        hunk(
            " ",
            "+@pytest.mark.parametrize(",
            '+    "value",',
            "+    [1, 2],",
            "+)",
            "+def test_new(value: int) -> None:",
            "+    assert score([value]) == value",
            "+",
            "+",
            *EXISTING_TEST,
            EXISTING_ASSERT,
        ),
        hunk(
            *EXISTING_TEST,
            EXISTING_ASSERT,
            "+",
            "+",
            '+@pytest.mark.parametrize("n", [1, 2])',
            "+def test_new(n: int) -> None:",
            '+    """Scores n."""',
            "+    total = score(",
            "+        [n],",
            "+    )",
            "+    assert total == n",
        ),
    ],
    ids=["multi-line-decorator-on-a-new-test", "new-test-with-a-call-and-docstring"],
)
def test_a_new_test_with_a_multi_line_decorator_or_call_passes_the_route(
    patch: str,
) -> None:
    assert route(patch) is None


@pytest.mark.parametrize(
    "line",
    [
        "if (m := pytest.mark):",
        "import numpy as np, os",
        "from os.path import (",
        "m: Any = pytest.mark  # later",
        "argv = sys.argv",
    ],
    ids=[
        "walrus",
        "alias-before-the-module",
        "any-bracketed-import",
        "annotated",
        "argv",
    ],
)
def test_a_rework_may_not_add_an_alias_by_walrus_or_these_harmless_forms(
    line: str,
) -> None:
    problem = route(hunk(*EXISTING_TEST, EXISTING_ASSERT, f"+{line}"))
    assert problem and problem.startswith("skip or live marker added: "), problem


@pytest.mark.parametrize(
    "line",
    [
        "    assert platform() == sys.platform",
        "    assert flags != os.sep",
        "    run(argv=sys.argv)",
        "    import json",
        "    expected = {'skip': 1}",
    ],
)
def test_a_comparison_or_keyword_naming_a_module_passes_the_route(line: str) -> None:
    patch = hunk(
        *EXISTING_TEST,
        EXISTING_ASSERT,
        "+",
        "+",
        "+def test_new() -> None:",
        f"+{line}",
    )
    assert route(patch) is None


def test_a_js_line_with_balanced_brackets_and_a_brace_passes_the_route() -> None:
    patch = above_existing_js_expect(
        "+  const total = sum([1, 2]); if (total) { log(); }"
    )
    assert route(patch, JS_TEST) is None


def test_tests_command_still_reports_when_the_head_file_cannot_be_read(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    files = [tier.ChangedFile(TEST_FILE, 2, patch=LONG_LIST_PATCH, deletions=1)]
    monkeypatch.setattr(tier, "fetch_files", lambda number: files)
    monkeypatch.setattr(tier, "fetch_commits", lambda number: [])

    def fail(number: int) -> Any:
        sys.exit("failed: gh api")

    monkeypatch.setattr(tier, "fetch_pr", fail)
    tier.cmd_tests(70)
    out = capsys.readouterr().out
    assert "Assertions deleted or changed, and skips or live markers added:" in out


def serve_checks(
    monkeypatch: pytest.MonkeyPatch,
    runs: list[dict[str, Any]],
    statuses: list[dict[str, Any]] | None = None,
) -> None:
    """Answer only the head commit's check-runs and combined-status endpoints."""

    def gh_api(path: str, *extra: str, paginate: bool = False) -> Any:
        found = CHECKS_PATH_RE.match(path)
        assert found and found.group(1) == HEAD, f"unexpected REST path: {path}"
        items = runs if found.group(2) == "check-runs" else statuses or []
        return check_pages(found.group(2), items, paginate)

    monkeypatch.setattr(tier, "gh_api", gh_api)


def test_check_runs_and_commit_statuses_are_fetched_apart(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    serve_checks(
        monkeypatch,
        [check_run("test", "failure")],
        [
            commit_status("test", "pending", "Waiting"),
            commit_status("ci/jenkins", "success", None),
        ],
    )
    checks = tier.fetch_checks(HEAD)
    statuses = tier.fetch_statuses(HEAD)
    assert checks == {"test": "failure"}
    assert statuses == {
        "test": tier.CommitStatus("pending", "Waiting"),
        "ci/jenkins": tier.CommitStatus("success", ""),
    }
    assert tier.ci_state(checks, statuses) == "failing"


def test_latest_check_run_wins(monkeypatch: pytest.MonkeyPatch) -> None:
    runs = [
        check_run("test", "failure", started_at="2026-1"),
        check_run("test", "success", started_at="2026-2"),
        check_run("lint", None, "in_progress", started_at="2026-2"),
    ]
    serve_checks(monkeypatch, runs)
    assert tier.fetch_checks(HEAD) == {"test": "success", "lint": "in_progress"}


PASSING_RUNS = ("lint", "test")
ONLY_A_STATUS = (
    "check 'test' is reported only as a commit status: the gate takes required checks "
    "from check runs unless [checks] statuses names it"
)
JENKINS = ("lint", "ci/jenkins")


# Actions mode: a required check is met by a check run unless [checks] statuses names it;
# every other check run and commit status must pass, whatever its name.
@pytest.mark.parametrize(
    ("required", "named", "runs", "statuses", "expected"),
    [
        (PASSING_RUNS, (), PASSING_RUNS, [("test", "success")], []),
        (PASSING_RUNS, (), ("lint",), [("test", "success")], [ONLY_A_STATUS]),
        (JENKINS, ("ci/jenkins",), ("lint",), [("ci/jenkins", "success")], []),
        (
            JENKINS,
            ("ci/jenkins",),
            ("lint",),
            [("ci/jenkins", "failure")],
            ["check 'ci/jenkins' is failure"],
        ),
        (
            JENKINS,
            ("ci/jenkins",),
            JENKINS,  # a check run doesn't meet a check named as a commit status
            [],
            ["check 'ci/jenkins' is missing"],
        ),
        (
            PASSING_RUNS,
            (),
            PASSING_RUNS,
            [("coverage", "failure")],
            ["commit status 'coverage' is failure"],
        ),
        (
            PASSING_RUNS,
            (),
            PASSING_RUNS,
            [("ci/jenkins", "error")],
            ["commit status 'ci/jenkins' is error"],
        ),
        (
            (),
            (),
            PASSING_RUNS,
            [("deploy/preview", "pending")],
            ["commit status 'deploy/preview' is pending"],
        ),
        # a status that hasn't passed blocks even when a check run of its name passed
        (
            PASSING_RUNS,
            (),
            PASSING_RUNS,
            [("test", "failure")],
            ["commit status 'test' is failure"],
        ),
        (
            PASSING_RUNS,
            (),
            PASSING_RUNS,
            [("test", "pending")],
            ["commit status 'test' is pending"],
        ),
        (
            PASSING_RUNS,
            (),
            ("lint", ("test", "failure")),
            [("test", "error")],
            ["check 'test' is failure", "commit status 'test' is error"],
        ),
        ((), (), (), [("ci/jenkins", "success")], [NO_CHECK_RUNS]),
        ((), (), (), [(LOCAL_STATUS, "success")], [NO_CHECK_RUNS]),
        ((), (), ("build",), [], []),
        # in Actions mode the local status is just another status: it must pass too
        (
            PASSING_RUNS,
            (),
            PASSING_RUNS,
            [(LOCAL_STATUS, "failure")],
            [f"commit status '{LOCAL_STATUS}' is failure"],
        ),
        (
            PASSING_RUNS,
            (),
            PASSING_RUNS,
            [(LOCAL_STATUS, "pending")],
            [f"commit status '{LOCAL_STATUS}' is pending"],
        ),
    ],
    ids=[
        "required-run-and-a-passing-status-of-its-name",
        "required-check-only-a-status",
        "named-status-passing",
        "named-status-failing",
        "named-status-reported-only-as-a-run",
        "failing-status",
        "error-status",
        "pending-status",
        "failing-status-beside-a-passing-run",
        "pending-status-beside-a-passing-run",
        "both-failing",
        "no-runs-only-a-passing-status",
        "no-runs-only-a-passing-local-status",
        "one-passing-run",
        "failing-local-status",
        "pending-local-status",
    ],
)
def test_the_gate_meets_required_checks_from_check_runs_and_every_status_must_pass(
    monkeypatch: pytest.MonkeyPatch,
    required: tuple[str, ...],
    named: tuple[str, ...],
    runs: tuple[str | tuple[str, str], ...],
    statuses: list[tuple[str, str]],
    expected: list[str],
) -> None:
    tier.use_config(
        fixture_config(checks__required=list(required), checks__statuses=list(named))
    )
    run_list = [check_run(r) if isinstance(r, str) else check_run(*r) for r in runs]
    record = run_record(TIP)  # a valid run record, which counts only in local mode
    serve_checks(
        monkeypatch, run_list, [commit_status(c, s, record) for c, s in statuses]
    )
    failures = tier.gate_failures(
        pr(),
        TIER_A,
        tier.fetch_checks(HEAD),
        REVIEWED,
        statuses=tier.fetch_statuses(HEAD),
    )
    assert sorted(failures) == sorted(expected)


Status = tuple[str, str, str]  # context, state, description


def local_status(state: str, description: str) -> Status:
    return (LOCAL_STATUS, state, description)


def statuses_of(*items: Status) -> dict[str, Any]:
    """`fetch_statuses`' result for these commit statuses."""
    return {c: tier.CommitStatus(s, d) for c, s, d in items}


NO_LOCAL_STATUS = (
    "no gc-factory/checks status on the head commit: run gc-factory checks 70"
)
NO_RUN_RECORD = (
    "gc-factory/checks has no run record naming the default branch's commit "
    "(base=<40-character SHA>): run gc-factory checks 70"
)
STALE = (
    f"gc-factory/checks passed against main at {OLDER[:7]}, but main is now at "
    f"{TIP[:7]}: run gc-factory checks 70 again"
)
FAILED_RECORD = run_record(TIP, "lint=pass test=fail")


# Local mode, required = [], main at TIP: the local status is the check, and it counts only
# with a run record naming TIP.
@pytest.mark.parametrize(
    ("statuses", "expected"),
    [
        ([local_status("success", run_record(TIP))], []),
        ([local_status("success", run_record(OLDER))], [STALE]),
        ([], [NO_LOCAL_STATUS]),
        ([("ci/jenkins", "success", "")], [NO_LOCAL_STATUS]),
        (
            [local_status("failure", FAILED_RECORD)],
            [f"gc-factory/checks is failure: {FAILED_RECORD}"],
        ),
        (
            [local_status("error", "lint=error")],  # judged before the run record
            ["gc-factory/checks is error: lint=error"],
        ),
        ([local_status("pending", "")], ["gc-factory/checks is still running"]),
        ([local_status("success", "lint=pass test=pass")], [NO_RUN_RECORD]),
        ([local_status("success", run_record(TIP[:7]))], [NO_RUN_RECORD]),
        ([local_status("success", run_record(TIP.upper()))], [NO_RUN_RECORD]),
        ([local_status("success", run_record(TIP + "0"))], [NO_RUN_RECORD]),
        ([local_status("success", f"lint=pass base={TIP}")], [NO_RUN_RECORD]),
        ([local_status("success", f"base={TIP}")], []),
        (
            [
                local_status("success", run_record(TIP)),
                ("coverage", "failure", ""),
            ],
            ["commit status 'coverage' is failure"],
        ),
    ],
    ids=[
        "record-at-the-tip",
        "record-at-an-older-commit",
        "no-status",
        "only-another-status",
        "failure",
        "error-without-a-record",
        "pending",
        "no-base",
        "short-base",
        "uppercase-base",
        "base-too-long",
        "base-not-first",
        "base-alone",
        "another-status-failing",
    ],
)
def test_in_local_mode_the_gate_needs_the_local_status_tested_at_the_tip(
    statuses: list[Status], expected: list[str]
) -> None:
    tier.use_config(fixture_config(checks__required=[], checks__where="local"))
    failures = tier.gate_failures(
        pr(), TIER_A, {}, REVIEWED, statuses=statuses_of(*statuses), tip=TIP
    )
    assert failures == expected


@pytest.mark.parametrize(
    ("lint", "expected"),
    [("success", []), ("failure", ["check 'lint' is failure"])],
)
def test_in_local_mode_required_checks_still_need_their_check_runs(
    lint: str, expected: list[str]
) -> None:
    tier.use_config(fixture_config(checks__required=["lint"], checks__where="local"))
    statuses = statuses_of(local_status("success", run_record(TIP)))
    failures = tier.check_failures({"lint": lint}, statuses, TIP, 70)
    assert failures == expected


def test_in_local_mode_unknown_statuses_or_tip_fail_closed() -> None:
    tier.use_config(fixture_config(checks__required=[], checks__where="local"))
    statuses = statuses_of(local_status("success", run_record(TIP)))
    assert tier.check_failures({}, statuses, None, 70) != []
    assert tier.check_failures({}, None, TIP, 70) != []


def test_a_failing_check_run_named_like_a_required_commit_status_still_blocks() -> None:
    tier.use_config(
        fixture_config(
            checks__required=["lint", "ci/jenkins"], checks__statuses=["ci/jenkins"]
        )
    )
    statuses = statuses_of(("ci/jenkins", "success", ""))
    checks = {"lint": "success", "ci/jenkins": "failure"}
    assert tier.check_failures(checks, statuses) == ["check 'ci/jenkins' is failure"]
    assert tier.ci_state(checks, statuses) == "failing"


def test_a_closed_needs_human_issue_makes_the_pr_tier_c(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def gh_api(path: str, *extra: str, paginate: bool = False) -> Any:
        if path.startswith("pulls/80/files"):
            return [{"filename": "docs/x.md", "additions": 9, "deletions": 0}]
        return {"labels": [{"name": "needs-human"}]}

    monkeypatch.setattr(tier, "gh_api", gh_api)
    assert tier.classify_pr(pr(number=80, body="Closes #71")).tier == "C"


def github_with_pyproject(
    monkeypatch: pytest.MonkeyPatch, status: str, contents: Any
) -> list[str]:
    calls: list[str] = []

    def gh_api(path: str, *extra: str, paginate: bool = False) -> Any:
        calls.append(path)
        if path.startswith("pulls/80/files"):
            return [
                {
                    "filename": PYPROJECT,
                    "status": status,
                    "additions": 1,
                    "deletions": 1,
                    "patch": '@@ -2 +2 @@\n-name = "a"\n+name = "b"',
                }
            ]
        if path.startswith("contents/"):
            return contents
        return {"labels": []}

    monkeypatch.setattr(tier, "gh_api", gh_api)
    return calls


def test_pyproject_text_is_read_at_the_head(monkeypatch: pytest.MonkeyPatch) -> None:
    text = base64.b64encode(b"[project]\nname = 'b'\n").decode()
    calls = github_with_pyproject(
        monkeypatch, "modified", {"encoding": "base64", "content": text}
    )
    assert tier.classify_pr(pr(number=80, body="Closes #71")).tier == "B"
    assert f"contents/{PYPROJECT}?ref={HEAD}" in calls


@pytest.mark.parametrize("contents", [{}, {"encoding": "none", "content": ""}, None])
def test_pyproject_github_will_not_send_is_tier_c(
    monkeypatch: pytest.MonkeyPatch, contents: Any
) -> None:
    github_with_pyproject(monkeypatch, "modified", contents)
    assert tier.classify_pr(pr(number=80, body="Closes #71")).tier == "C"


def test_deleted_pyproject_is_not_fetched_and_is_tier_c(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls = github_with_pyproject(monkeypatch, "removed", None)
    assert tier.classify_pr(pr(number=80, body="Closes #71")).tier == "C"
    assert not any(c.startswith("contents/") for c in calls)


def test_a_pr_that_only_changes_an_infra_variable_default_is_tier_c(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def gh_api(path: str, *extra: str, paginate: bool = False) -> Any:
        if path.startswith("pulls/80/files"):
            return [
                {
                    "filename": "infra/main.tf",
                    "additions": 1,
                    "deletions": 1,
                    "patch": VARIABLE_DEFAULT,
                }
            ]
        return {"labels": []}

    monkeypatch.setattr(tier, "gh_api", gh_api)
    result = tier.classify_pr(pr(number=80, body="Closes #71"))
    assert result.tier == "C"
    assert any("infra/main.tf" in reason for reason in result.reasons)


def test_pr_template_has_evidence_after_for_human_review() -> None:
    """The shipped template keeps `## Evidence` below `## For human review`, so the gate's
    section ends before the evidence, which quotes markers it must not read."""
    root = Path(__file__).resolve().parents[1]
    text = (root / "templates" / "github" / "pull_request_template.md").read_text(
        encoding="utf-8"
    )
    headings = [line.strip() for line in text.splitlines() if line.startswith("## ")]
    assert "## Evidence" in headings
    assert "## For human review" in headings
    assert headings.index("## Evidence") > headings.index("## For human review")


# --- client check and test lines in the size limit -----------------------------------


@pytest.mark.parametrize("state", ["failure", "cancelled", "in_progress"])
def test_a_client_check_that_is_not_green_blocks_the_merge(state: str) -> None:
    failures = tier.gate_failures(pr(), TIER_A, {**GREEN, "client": state}, REVIEWED)
    assert failures == [f"check 'client' is {state}"]


def test_a_green_or_absent_client_check_does_not_block() -> None:
    assert (
        tier.gate_failures(pr(), TIER_A, {**GREEN, "client": "success"}, REVIEWED) == []
    )
    assert tier.gate_failures(pr(), TIER_A, GREEN, REVIEWED) == []


def test_client_test_lines_do_not_count_as_source_lines() -> None:
    result = classify(F("client/src/feed.ts", 200), F("client/src/feed.test.tsx", 320))
    assert result.blocks == []


def test_client_source_over_the_limit_reports_its_lines() -> None:
    result = classify(F("client/src/feed.ts", 401))
    assert result.blocks == ["401 source lines added (limit 400): split it"]


def test_client_test_lines_still_count_towards_the_total() -> None:
    result = classify(F("client/e2e/feed.spec.ts", 1600))
    assert result.blocks == ["1600 lines changed in total (limit 1500): split it"]
