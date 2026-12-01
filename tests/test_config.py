"""Tests for gc_factory.config: loading and validating .factory/config.toml, the default tier
tables, the document paths and pattern matching (no network)."""

from __future__ import annotations

import copy
from pathlib import Path

import pytest
from gc_factory import config as config_mod
from gc_factory import tier
from gc_factory.config import ConfigError, defaults, matches, parse
from support import fixture_config, git, make_repo


def tier_of(path: str) -> str:
    """The tier of a one-line change to `path` that names nothing risky."""
    changed = tier.ChangedFile(path, 2, patch="@@ -1 +1 @@\n-a = 1\n+a = 2")
    result: str = tier.classify([changed], False).tier
    return result


# --- validation -------------------------------------------------------------------------


def test_the_fixture_is_a_valid_config() -> None:
    config = fixture_config()
    assert config.repo == "example/app"
    assert config.owner == "owner-login"
    assert config.warnings == []


@pytest.mark.parametrize(
    ("text", "message"),
    [
        ("[project]\nfoo = 1\n", "unknown key project.foo"),
        ("[nope]\nx = 1\n", "unknown key nope"),
        (
            "[size]\nmax_source_lines = '400'\n",
            "size.max_source_lines must be a number",
        ),
        ("[size]\nmax_source_lines = true\n", "size.max_source_lines must be a number"),
        ("[checks]\nrequired = 'lint'\n", "checks.required must be a list of strings"),
        (
            "[checks]\nrequired = ['lint', 3]\n",
            "checks.required must be a list of strings",
        ),
        ("[project]\nowner = 5\n", "project.owner must be a string"),
        ("project = 'x'\n", "project must be a table"),
        # Removed keys: an old config that sets them is refused, not silently ignored, and the
        # message says to delete the line, because the refusal stops `gc-factory upgrade` too.
        (
            "[tiers.infra]\nenabled = false\n",
            "removed key tiers.infra.enabled: delete the line",
        ),
        (
            "[tiers.infra]\nstore_resources = []\n",
            "removed key tiers.infra.store_resources: delete the line",
        ),
        (
            "[checks]\nconditional = ['e2e']\n",
            "removed key checks.conditional: delete the line",
        ),
        ("[project]\nareas = ['core']\n", "removed key project.areas: delete the line"),
        ("[github]\nboard = 3\n", "github\\]: delete it and its lines, as task status"),
        ("[project]\nrepo = 'app'\n", "project.repo must look like owner/name"),
        ("[project]\nrepo = 'a/b/c'\n", "project.repo must look like owner/name"),
        ("[project\n", "not valid TOML"),
    ],
)
def test_an_invalid_config_is_refused_with_the_reason(text: str, message: str) -> None:
    with pytest.raises(ConfigError, match=message.replace(".", r"\.")):
        parse(text, "test.toml")


def test_every_problem_is_reported_at_once() -> None:
    with pytest.raises(ConfigError) as err:
        parse(
            "[project]\nfoo = 1\ntracking = 'x'\n[size]\nmax_total_lines = 'a'\n",
            "test.toml",
        )
    message = str(err.value)
    assert message.startswith("test.toml: ")
    for part in ("unknown key project.foo", "size.max_total_lines", "project.tracking"):
        assert part in message


def test_infra_rules_are_set_in_tiers_infra() -> None:
    config = parse("[tiers.infra]\npaths = ['ops/*']\n")
    assert config.data["tiers_infra"] == {"paths": ["ops/*"]}
    # The other [tiers] keys keep their defaults.
    assert config.data["tiers"]["split_toml"] == ["pyproject.toml"]


def test_tiers_infra_with_an_underscore_is_refused() -> None:
    with pytest.raises(ConfigError, match=r"use \[tiers\.infra\]"):
        parse("[tiers_infra]\npaths = []\n")
    with pytest.raises(ConfigError, match=r"not \[tiers_infra\]"):
        parse("[tiers.infra]\npaths = []\n[tiers_infra]\npaths = []\n")


def test_an_unknown_key_in_tiers_infra_is_refused() -> None:
    with pytest.raises(ConfigError, match="bogus"):
        parse("[tiers.infra]\nbogus = 1\n")


def test_a_list_replaces_the_default_rather_than_adding_to_it() -> None:
    config = parse("[tiers]\ntier_c = ['secrets/*']\n")
    assert config.data["tiers"]["tier_c"] == ["secrets/*"]
    assert "Dockerfile" not in config.tier_c_paths()
    # The factory's own files stay Tier C whatever the list says.
    assert ".factory/*" in config.tier_c_paths()


def test_parsing_never_changes_the_defaults() -> None:
    before = copy.deepcopy(config_mod.DEFAULTS)
    parse("[tiers]\ntier_c = ['x']\n[project]\nowner = 'me'\n")
    assert config_mod.DEFAULTS == before


def test_an_empty_owner_is_a_warning() -> None:
    assert any("project.owner is empty" in w for w in defaults().warnings)
    assert parse("[project]\nowner = 'me'\n").warnings == []


def test_the_removed_board_section_is_refused_once_with_the_fix() -> None:
    """A config written before the board went is refused, saying to delete the section."""
    text = (
        "[project]\nowner = 'me'\n[github]\nproject_owner = 'me'\nproject_number = 3\n"
    )
    with pytest.raises(ConfigError) as err:
        parse(text, "test.toml")
    message = str(err.value)
    assert message.count("removed section [github]: delete it and its lines") == 1
    assert "decision record 0035" in message
    assert "unknown key" not in message
    # With the section gone, the same config loads cleanly.
    assert parse("[project]\nowner = 'me'\n").warnings == []


# --- the default tier tables ------------------------------------------------------------

DEFAULT_TIER_C = (
    ".factory/*",
    "CLAUDE.md",
    "docs/AUTOMATION.md",
    "docs/PROJECT_CONCEPT.md",
    "docs/milestones/*",
    ".claude/*",
    ".github/*",
)
DEFAULT_TIER_B = (
    "docs/PROJECT_PLAN.md",
    "docs/ARCHITECTURE.md",
    "docs/REVIEW.md",
    "docs/decisions/*",
)


@pytest.mark.parametrize("pattern", DEFAULT_TIER_C)
def test_default_tier_c_includes_the_factorys_own_files(pattern: str) -> None:
    assert pattern in defaults().tier_c_paths()


@pytest.mark.parametrize("pattern", DEFAULT_TIER_B)
def test_default_tier_b_includes_the_decide_and_record_documents(pattern: str) -> None:
    assert pattern in defaults().tier_b_paths()


@pytest.mark.parametrize(
    ("path", "expected"),
    [
        (".factory/config.toml", "C"),
        ("CLAUDE.md", "C"),
        ("src/CLAUDE.md", "C"),  # Claude Code loads a nested one too
        ("docs/AUTOMATION.md", "C"),
        ("docs/PROJECT_CONCEPT.md", "C"),
        ("docs/milestones/phase-1.md", "C"),
        (".claude/settings.json", "C"),
        (".github/workflows/ci.yml", "C"),
        (".gitignore", "C"),
        ("Dockerfile", "C"),
        ("Makefile", "C"),
        ("tests/conftest.py", "B"),  # test infrastructure
        ("src/conftest.py", "C"),
        ("docs/PROJECT_PLAN.md", "B"),
        ("docs/ARCHITECTURE.md", "B"),
        ("docs/REVIEW.md", "B"),
        ("docs/decisions/0001-x.md", "B"),
        ("uv.lock", "B"),
        ("web/package.json", "B"),
        ("infra/main.tf", "C"),
        ("docs/PROJECT_NARRATIVE.md", "A"),
        ("docs/DEFERRED_WORK.md", "A"),
        ("docs/phases/phase-1.md", "A"),
        ("src/app.py", "A"),
    ],
)
def test_the_default_tables_classify_a_new_project(path: str, expected: str) -> None:
    tier.use_config(defaults())
    assert tier_of(path) == expected


def test_default_size_limits_count_docs_as_neither_source_nor_tests() -> None:
    tier.use_config(defaults())
    files = [tier.ChangedFile("docs/guide.md", 900), tier.ChangedFile("src/a.py", 401)]
    assert tier.classify(files, False).blocks == [
        "401 source lines changed (limit 400): split it"
    ]


def test_default_checks_need_every_reported_check() -> None:
    assert defaults().get("checks", "required") == []


# --- document paths -------------------------------------------------------------------


def test_decisions_can_live_in_docs_adr() -> None:
    tier.use_config(parse("[docs]\ndecisions = 'docs/adr'\n"))
    assert tier_of("docs/adr/0002-x.md") == "B"
    assert tier_of("docs/decisions/x.md") == "A"


def test_a_folder_path_may_end_with_a_slash() -> None:
    config = parse("[docs]\ndecisions = 'docs/adr/'\nmilestones = 'reports/'\n")
    assert "docs/adr/*" in config.tier_b_paths()
    assert "reports/*" in config.tier_c_paths()


def test_moved_documents_take_their_tier_with_them() -> None:
    text = (
        "[docs]\nautomation = 'process/AUTOMATION.md'\nplan = 'PLAN.md'\n"
        "concept = 'about/CONCEPT.md'\nreview = 'process/REVIEW.md'\n"
    )
    tier.use_config(parse(text))
    assert tier_of("process/AUTOMATION.md") == "C"
    assert tier_of("about/CONCEPT.md") == "C"
    assert tier_of("docs/AUTOMATION.md") == "A"
    assert tier_of("process/REVIEW.md") == "B"
    assert tier_of("docs/REVIEW.md") == "A"
    # A document named without a folder matches that name in any folder.
    assert tier_of("PLAN.md") == "B"
    assert tier_of("old/PLAN.md") == "B"


def test_the_evaluation_expectations_are_tier_b() -> None:
    config = fixture_config()
    for path in ("eval/urls.yaml", "eval/boilerplate.txt", "backend/src/app/eval/*"):
        assert path in config.tier_b_paths()


def test_doc_pattern_adds_a_wildcard_only_to_folders() -> None:
    config = defaults()
    assert config.doc_pattern("decisions") == "docs/decisions/*"
    assert config.doc_pattern("phases") == "docs/phases/*"
    assert config.doc_pattern("plan") == "docs/PROJECT_PLAN.md"


# --- matches ----------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("path", "pattern", "expected"),
    [
        ("CLAUDE.md", "CLAUDE.md", True),
        ("a/b/CLAUDE.md", "CLAUDE.md", True),  # no `/`: the name, in any folder
        ("a/b/x.lock", "*.lock", True),
        ("requirements-dev.txt", "requirements*.txt", True),
        ("docs/a/b.md", "docs/*", True),  # `*` crosses folders
        ("src/a/b.py", "src/*.py", True),
        ("other/docs/x.md", "docs/x.md", False),  # with `/`: the whole path
        ("docs/x.md", "docs/x.md", True),
        ("claude.md", "CLAUDE.md", False),  # case matters
        ("CLAUDE.md.bak", "CLAUDE.md", False),
        ("docs", "docs/*", False),
    ],
)
def test_matches(path: str, pattern: str, expected: bool) -> None:
    assert matches(path, [pattern]) is expected


def test_matches_any_of_several_patterns() -> None:
    assert matches("a/Makefile", ("*.py", "Makefile"))
    assert not matches("a/b.txt", ("*.py", "Makefile"))
    assert not matches("a/b.txt", ())


# --- loading from a repo --------------------------------------------------------------


def write_config(root: Path, text: str) -> None:
    (root / ".factory").mkdir(exist_ok=True)
    (root / ".factory" / "config.toml").write_text(text, encoding="utf-8")


def test_load_reads_the_working_tree(tmp_path: Path, git_env: None) -> None:
    root = make_repo(tmp_path)
    write_config(root, "[project]\nrepo = 'example/app'\nowner = 'owner-login'\n")
    config = config_mod.load(root)
    assert (config.repo, config.owner) == ("example/app", "owner-login")
    assert config.source.endswith(".factory/config.toml")


def test_load_without_a_file_gives_the_defaults(tmp_path: Path, git_env: None) -> None:
    root = make_repo(tmp_path)
    config = config_mod.load(root)
    assert config.source.startswith("defaults")
    assert config.data["checks"] == defaults().data["checks"]


@pytest.mark.parametrize(
    ("url", "expected"),
    [
        ("https://github.com/example/app.git", "example/app"),
        ("https://github.com/example/app", "example/app"),
        ("git@github.com:example/app.git", "example/app"),
        ("ssh://git@github.com/example/app.git", "example/app"),
        ("https://gitlab.com/example/app.git", ""),
    ],
)
def test_the_repo_is_read_from_the_origin_remote(
    tmp_path: Path, git_env: None, url: str, expected: str
) -> None:
    git("init", "--quiet", str(tmp_path), cwd=tmp_path)
    git("remote", "add", "origin", url, cwd=tmp_path)
    assert config_mod.detect_repo(tmp_path) == expected
    assert config_mod.load(tmp_path).repo == expected


def test_the_gate_reads_the_config_on_the_default_branch_not_the_branch(
    tmp_path: Path, git_env: None
) -> None:
    root = make_repo(tmp_path)
    write_config(
        root, "[project]\nowner = 'owner-login'\n[size]\nmax_source_lines = 400\n"
    )
    git("add", ".factory/config.toml", cwd=root)
    git("commit", "--quiet", "-m", "config", cwd=root)
    git("push", "--quiet", "origin", "HEAD:main", cwd=root)
    # A branch loosens its own copy; the gate must not take that.
    write_config(
        root, "[project]\nowner = 'owner-login'\n[size]\nmax_source_lines = 9999\n"
    )
    gate = config_mod.load_for_gate(root)
    assert gate.get("size", "max_source_lines") == 400
    assert gate.source == "origin/main:.factory/config.toml"
    assert config_mod.load(root).get("size", "max_source_lines") == 9999


def test_the_gate_falls_back_to_the_working_tree_and_says_so(
    tmp_path: Path, git_env: None
) -> None:
    root = make_repo(tmp_path)
    write_config(root, "[project]\nowner = 'owner-login'\n")
    gate = config_mod.load_for_gate(root)
    assert gate.owner == "owner-login"
    assert any("no .factory/config.toml on origin/main yet" in w for w in gate.warnings)


def test_the_default_tier_b_list_holds_the_terraform_provider_lock() -> None:
    assert ".terraform.lock.hcl" in defaults().tier_b_paths()


def test_the_default_generated_list_holds_the_terraform_provider_lock() -> None:
    assert ".terraform.lock.hcl" in defaults().data["size"]["generated"]
