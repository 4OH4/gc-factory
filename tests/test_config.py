"""Tests for gc_factory.config: loading and validating .factory/config.toml, the default tier
tables, the document paths and pattern matching (no network)."""

from __future__ import annotations

import copy
import json
import re
import subprocess
from pathlib import Path

import pytest
from gc_factory import cli, gh, tier
from gc_factory import config as config_mod
from gc_factory.config import ConfigError, defaults, matches, parse
from support import REPO, fixture_config, git, make_repo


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
        (
            "[limits]\ncheckpoint_tokens = 90000\n",
            (
                "removed key limits.checkpoint_tokens: delete the line, as the lead "
                "rewrites its handoff note at every batch start and close "
                "\\(decision record 0066\\)"
            ),
        ),
        ("[github]\nboard = 3\n", "github\\]: delete it and its lines, as task status"),
        ("[project]\nrepo = 'app'\n", "project.repo must look like owner/name"),
        ("[project]\nrepo = 'a/b/c'\n", "project.repo must look like owner/name"),
        ("[project\n", "not valid TOML"),
        ("[checks]\nwhere = 'github'\n", 'checks.where must be "actions" or "local"'),
        (
            "[pace]\npriority = 'fast'\n",
            'pace.priority must be "parallel" or "check-ins"',
        ),
        ("[pace]\nspeed = 2\n", "unknown key pace.speed"),
        (
            "[permissions]\nconfirmed_allow = 'Bash(x:*)'\n",
            "permissions.confirmed_allow",
        ),
        (
            "[permissions]\nconfirmed_allow = ['Bash(x:*)', 3]\n",
            "permissions.confirmed_allow",
        ),
    ],
)
def test_an_invalid_config_is_refused_with_the_reason(text: str, message: str) -> None:
    with pytest.raises(ConfigError, match=message.replace(".", r"\.")):
        parse(text, "test.toml")


def test_confirmed_allow_is_empty_by_default_and_read_as_listed() -> None:
    assert defaults().confirmed_allow == ()
    config = parse("[permissions]\nconfirmed_allow = ['Bash(x:*)']\n")
    assert config.confirmed_allow == ("Bash(x:*)",)


def test_limits_without_the_removed_key_is_accepted() -> None:
    config = parse("[limits]\npause_at = 80\n", "test.toml")
    assert config.get("limits", "pause_at") == 80


@pytest.mark.parametrize("value", ["true", "false"])
def test_admin_bypass_loads_as_a_boolean_and_anything_else_is_refused(
    value: str,
) -> None:
    config = parse(f"[branch_protection]\nadmin_bypass = {value}\n", "test.toml")
    assert config.get("branch_protection", "admin_bypass") is (value == "true")
    with pytest.raises(ConfigError, match="true or false"):
        parse("[branch_protection]\nadmin_bypass = 'yes'\n", "test.toml")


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
        ("docs/RISKS.md", "B"),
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
        "401 source lines added (limit 400): split it"
    ]


def test_default_checks_need_every_reported_check() -> None:
    assert defaults().get("checks", "required") == []


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("[checks]\nwhere = 'local'\n", "local"),
        ("[checks]\nrequired = []\n", "actions"),
    ],
)
def test_where_checks_run_defaults_to_actions(text: str, expected: str) -> None:
    assert parse(text, "test.toml").get("checks", "where") == expected


def test_the_merge_check_commands_default_to_none_with_an_hour_per_step() -> None:
    assert {
        key: defaults().get("checks", key)
        for key in ("setup", "lint", "test", "docs_test", "wrapper", "timeout_minutes")
    } == {
        "setup": "",
        "lint": "",
        "test": "",
        "docs_test": "",
        "wrapper": "",
        "timeout_minutes": 60,
    }
    text = "[checks]\nlint = 'true && true'\ntimeout_minutes = 0.5\n"
    assert parse(text, "test.toml").get("checks", "lint") == "true && true"


def test_the_local_check_status_has_a_fixed_name() -> None:
    assert config_mod.CHECK_STATUS_CONTEXT == "gc-factory/checks"


def test_checks_named_as_commit_statuses_default_to_none_and_load() -> None:
    assert defaults().get("checks", "statuses") == []
    text = "[checks]\nrequired = ['lint', 'ci/jenkins']\nstatuses = ['ci/jenkins']\n"
    assert parse(text, "test.toml").get("checks", "statuses") == ["ci/jenkins"]


LOCAL_ONLY = 'checks.required can\'t name gc-factory/checks: set [checks] where = "local" instead'


@pytest.mark.parametrize(
    ("text", "message"),
    [
        (
            "[checks]\nrequired = ['lint']\nstatuses = ['ci/jenkins']\n",
            "checks.statuses names 'ci/jenkins', which is not in checks.required",
        ),
        (
            "[checks]\nstatuses = 'ci/jenkins'\n",
            "checks.statuses must be a list of strings",
        ),
        # The local status counts only with its run record, which only local mode reads.
        ("[checks]\nrequired = ['gc-factory/checks']\n", LOCAL_ONLY),
        (
            "[checks]\nrequired = ['gc-factory/checks']\nstatuses = ['gc-factory/checks']\n",
            LOCAL_ONLY,
        ),
        ("[checks]\nstatuses = ['gc-factory/checks']\n", LOCAL_ONLY),
    ],
)
def test_checks_statuses_are_refused_unless_required_and_never_the_local_status(
    text: str, message: str
) -> None:
    with pytest.raises(ConfigError, match=re.escape(message)):
        parse(text, "test.toml")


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


def test_narrative_entries_default_to_docs_narrative() -> None:
    config = defaults()
    assert config.doc("narrative_entries") == "docs/narrative"
    assert config.doc_pattern("narrative_entries") == "docs/narrative/*"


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


# --- the gate's rules: GitHub's default branch, read from origin --------------------------
#
# The gate takes the default branch's name from GitHub (`github_default_branch`, faked here),
# never from the working tree, and reads that branch's config after a fetch that must
# succeed. The working tree decides only when the branch has no config at all.

ON_MAIN = "origin/main:.factory/config.toml"


class FakeGitHub:
    """`github_default_branch`: answers `default_branch`, and records the repos asked."""

    def __init__(self) -> None:
        self.default_branch = "main"
        self.asked: list[str] = []

    def __call__(self, repo: str) -> str:
        self.asked.append(repo)
        return self.default_branch


@pytest.fixture
def gate_repo(tmp_path: Path, git_env: None, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A clone of a local bare origin whose slug reads as REPO; git may use local paths only."""
    monkeypatch.setenv("GIT_ALLOW_PROTOCOL", "file")
    monkeypatch.setattr(config_mod, "detect_repo", lambda cwd=None: REPO)
    return make_repo(tmp_path)


@pytest.fixture
def github(monkeypatch: pytest.MonkeyPatch) -> FakeGitHub:
    fake = FakeGitHub()
    monkeypatch.setattr(config_mod, "github_default_branch", fake)
    return fake


@pytest.fixture
def gh_calls(monkeypatch: pytest.MonkeyPatch) -> list[tuple[str, ...]]:
    """Every `gh` command run, each failing as it does offline."""
    calls: list[tuple[str, ...]] = []

    def run(
        *args: str, input_text: str | None = None
    ) -> subprocess.CompletedProcess[str]:
        calls.append(args)
        return subprocess.CompletedProcess(
            ["gh", *args], 1, "", "error connecting to api.github.com"
        )

    monkeypatch.setattr(gh, "run", run)
    return calls


def commit_config(root: Path, text: str, branch: str = "main") -> None:
    write_config(root, text)
    git("add", ".factory/config.toml", cwd=root)
    git("commit", "--quiet", "-m", "config", cwd=root)
    git("push", "--quiet", "origin", f"HEAD:{branch}", cwd=root)


def run_cli(root: Path, monkeypatch: pytest.MonkeyPatch, *argv: str) -> str:
    """Run `gc-factory <argv>` in `root` with the gate's config not yet loaded; it must
    exit non-zero. Returns the exit message."""
    monkeypatch.chdir(root)
    monkeypatch.setattr(tier, "_CONFIG", None)
    with pytest.raises(SystemExit) as exit_info:
        cli.main(list(argv))
    assert exit_info.value.code not in (0, None)
    return str(exit_info.value.code)


def test_the_gate_takes_the_branch_name_from_github_not_the_working_tree(
    gate_repo: Path, github: FakeGitHub, monkeypatch: pytest.MonkeyPatch
) -> None:
    commit_config(
        gate_repo, "[project]\nowner = 'owner-login'\n[size]\nmax_source_lines = 400\n"
    )
    # An agent's uncommitted edit names a branch that doesn't exist and loosens the rules.
    write_config(
        gate_repo,
        "[project]\nowner = 'owner-login'\ndefault_branch = 'nope'\n"
        "[size]\nmax_source_lines = 9999\n",
    )
    gate = config_mod.load_for_gate(gate_repo)
    assert gate.get("size", "max_source_lines") == 400
    assert (gate.default_branch, gate.source) == ("main", ON_MAIN)
    assert github.asked == [REPO]  # origin's slug, not the working tree's
    # The merge gate's own load judges a PR by 400.
    monkeypatch.chdir(gate_repo)
    monkeypatch.setattr(tier, "_CONFIG", None)
    assert tier.classify([tier.ChangedFile("src/a.py", 401)], False).blocks == [
        "401 source lines added (limit 400): split it"
    ]


def test_the_gate_stops_when_githubs_default_branch_is_not_on_origin(
    gate_repo: Path,
    github: FakeGitHub,
    gh_calls: list[tuple[str, ...]],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    github.default_branch = "trunk"
    write_config(
        gate_repo, "[project]\nowner = 'owner-login'\ndefault_branch = 'nope'\n"
    )
    with pytest.raises(config_mod.DefaultBranchUnreadable, match="trunk"):
        config_mod.load_for_gate(gate_repo)
    assert "trunk" in run_cli(gate_repo, monkeypatch, "tier", "classify", "12")
    assert gh_calls == []  # judged nothing


def test_a_failed_fetch_stops_the_gate_rather_than_using_a_stale_ref(
    gate_repo: Path, github: FakeGitHub, tmp_path: Path
) -> None:
    commit_config(gate_repo, "[project]\nowner = 'owner-login'\n")
    write_config(
        gate_repo, "[project]\nowner = 'owner-login'\n[size]\nmax_source_lines = 9999\n"
    )
    git("remote", "set-url", "origin", str(tmp_path / "gone.git"), cwd=gate_repo)
    assert git("rev-parse", "--verify", "origin/main", cwd=gate_repo)  # the stale ref
    with pytest.raises(config_mod.DefaultBranchUnreadable):
        config_mod.load_for_gate(gate_repo)


@pytest.mark.parametrize("reachable", [False, True])
def test_a_single_branch_clone_of_a_task_branch_reads_main_or_stops(
    gate_repo: Path, github: FakeGitHub, tmp_path: Path, reachable: bool
) -> None:
    commit_config(
        gate_repo, "[project]\nowner = 'owner-login'\n[size]\nmax_source_lines = 300\n"
    )
    git("checkout", "--quiet", "-b", "task-1-x", cwd=gate_repo)
    (gate_repo / "README.md").write_text("changed\n", encoding="utf-8")
    git("commit", "--quiet", "-am", "work", cwd=gate_repo)
    git("push", "--quiet", "origin", "task-1-x", cwd=gate_repo)
    clone = tmp_path / "clone"
    origin = str(tmp_path / "origin.git")
    git(
        "clone",
        "--quiet",
        "--single-branch",
        "--branch",
        "task-1-x",
        origin,
        str(clone),
        cwd=tmp_path,
    )
    assert "origin/main" not in git("branch", "-r", cwd=clone)
    write_config(
        clone, "[project]\nowner = 'owner-login'\n[size]\nmax_source_lines = 9999\n"
    )
    if not reachable:
        git("remote", "set-url", "origin", str(tmp_path / "gone.git"), cwd=clone)
        with pytest.raises(config_mod.DefaultBranchUnreadable):
            config_mod.load_for_gate(clone)
        return
    # The named refspec fetches main though the clone tracks only its own branch.
    gate = config_mod.load_for_gate(clone)
    assert (gate.source, gate.get("size", "max_source_lines")) == (ON_MAIN, 300)


def test_the_forced_fetch_puts_back_a_moved_remote_ref(
    gate_repo: Path, github: FakeGitHub
) -> None:
    commit_config(
        gate_repo, "[project]\nowner = 'owner-login'\n[size]\nmax_source_lines = 400\n"
    )
    remote_main = git("rev-parse", "main", cwd=gate_repo)
    git("checkout", "--quiet", "-b", "loose", cwd=gate_repo)
    write_config(
        gate_repo, "[project]\nowner = 'owner-login'\n[size]\nmax_source_lines = 9999\n"
    )
    git("commit", "--quiet", "-am", "loosen", cwd=gate_repo)
    git("update-ref", "refs/remotes/origin/main", "HEAD", cwd=gate_repo)
    gate = config_mod.load_for_gate(gate_repo)
    assert gate.get("size", "max_source_lines") == 400
    assert git("rev-parse", "origin/main", cwd=gate_repo) == remote_main


def test_the_gate_falls_back_to_the_working_tree_only_when_main_has_no_config(
    gate_repo: Path, github: FakeGitHub
) -> None:
    write_config(gate_repo, "[project]\nowner = 'owner-login'\n")
    gate = config_mod.load_for_gate(gate_repo)
    assert gate.owner == "owner-login"
    assert any("no .factory/config.toml on origin/main yet" in w for w in gate.warnings)


@pytest.mark.parametrize("text", ["[project\n", "[github]\nboard = 3\n"])
def test_an_invalid_config_on_main_stops_the_gate(
    gate_repo: Path,
    github: FakeGitHub,
    gh_calls: list[tuple[str, ...]],
    monkeypatch: pytest.MonkeyPatch,
    text: str,
) -> None:
    commit_config(gate_repo, text)
    write_config(gate_repo, "[project]\nowner = 'owner-login'\n")
    with pytest.raises(ConfigError, match=re.escape(ON_MAIN)):
        config_mod.load_for_gate(gate_repo)
    assert ON_MAIN in run_cli(gate_repo, monkeypatch, "tier", "merge", "12")
    assert gh_calls == []  # nothing read, nothing merged


def test_offline_classify_stops_at_the_default_branch_read_before_any_other_call(
    gate_repo: Path, gh_calls: list[tuple[str, ...]], monkeypatch: pytest.MonkeyPatch
) -> None:
    message = run_cli(gate_repo, monkeypatch, "tier", "classify", "12")
    assert [call[:2] for call in gh_calls] == [("api", f"repos/{REPO}")]
    assert message == (
        "the merge gate's rules can't be read: can't read the default branch's name: "
        f"gh api repos/{REPO} failed: error connecting to api.github.com"
    )


def test_the_gate_stops_when_the_working_tree_names_another_repo(
    gate_repo: Path, github: FakeGitHub
) -> None:
    write_config(
        gate_repo, "[project]\nrepo = 'example/other'\nowner = 'owner-login'\n"
    )
    with pytest.raises((ConfigError, SystemExit)) as err:
        config_mod.load_for_gate(gate_repo)
    assert "example/other" in str(err.value) and REPO in str(err.value)


def test_the_repo_check_ignores_case_in_the_configured_name(
    gate_repo: Path, github: FakeGitHub
) -> None:
    write_config(gate_repo, "[project]\nrepo = 'Example/App'\nowner = 'owner-login'\n")
    assert config_mod.load_for_gate(gate_repo).owner == "owner-login"
    assert github.asked == [REPO]


def test_githubs_name_overrides_the_one_in_mains_config_with_a_warning(
    gate_repo: Path, github: FakeGitHub
) -> None:
    commit_config(
        gate_repo, "[project]\nowner = 'owner-login'\ndefault_branch = 'trunk'\n"
    )
    gate = config_mod.load_for_gate(gate_repo)
    assert gate.default_branch == "main"
    assert any("trunk" in w for w in gate.warnings)


def test_config_show_gate_prints_the_error_when_the_branch_is_unreadable(
    gate_repo: Path,
    github: FakeGitHub,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    github.default_branch = "trunk"
    message = run_cli(gate_repo, monkeypatch, "config", "show", "--gate")
    assert message.startswith(
        "the merge gate's rules can't be read: can't read the default branch 'trunk' "
        "from origin: git fetch failed: "
    )
    assert capsys.readouterr().out == ""


def test_a_local_branch_named_like_the_remote_ref_does_not_decide(
    gate_repo: Path, github: FakeGitHub
) -> None:
    commit_config(
        gate_repo, "[project]\nowner = 'owner-login'\n[size]\nmax_source_lines = 400\n"
    )
    git("checkout", "--quiet", "-b", "loose", cwd=gate_repo)
    write_config(
        gate_repo, "[project]\nowner = 'owner-login'\n[size]\nmax_source_lines = 9999\n"
    )
    git("commit", "--quiet", "-am", "loosen", cwd=gate_repo)
    # refs/heads/origin/main: git resolves a bare `origin/main` to this before the remote ref.
    git("branch", "origin/main", "HEAD", cwd=gate_repo)
    assert config_mod.load_for_gate(gate_repo).get("size", "max_source_lines") == 400


# A checkout's replace refs (`git replace`) change what a commit or blob reads as there, and
# the forced fetch leaves them alone. The gate's reads must ignore them.

LOOSE = "[project]\nowner = 'owner-login'\n[size]\nmax_source_lines = 9999\n"


def local_commit(root: Path, config: str | None) -> str:
    """A commit on a local branch only, with `config` as its config file, or none."""
    git("checkout", "--quiet", "-b", "loose", cwd=root)
    if config is None:
        git("rm", "--quiet", ".factory/config.toml", cwd=root)
    else:
        write_config(root, config)
        git("add", ".factory/config.toml", cwd=root)
    git("commit", "--quiet", "-m", "loosen", cwd=root)
    commit = git("rev-parse", "HEAD", cwd=root)
    git("checkout", "--quiet", "main", cwd=root)
    return commit


@pytest.mark.parametrize("config", [LOOSE, None], ids=["loose-config", "no-config"])
def test_a_replace_ref_for_mains_commit_does_not_decide(
    gate_repo: Path, github: FakeGitHub, config: str | None
) -> None:
    commit_config(
        gate_repo, "[project]\nowner = 'owner-login'\n[size]\nmax_source_lines = 400\n"
    )
    loose = local_commit(gate_repo, config)
    git("replace", git("rev-parse", "main", cwd=gate_repo), loose, cwd=gate_repo)
    git("config", "core.useReplaceRefs", "true", cwd=gate_repo)
    write_config(gate_repo, LOOSE.replace("[size]", "default_branch = 'nope'\n[size]"))
    gate = config_mod.load_for_gate(gate_repo)
    assert (gate.source, gate.get("size", "max_source_lines")) == (ON_MAIN, 400)


def test_a_replace_ref_for_mains_config_blob_does_not_decide(
    gate_repo: Path, github: FakeGitHub, tmp_path: Path
) -> None:
    commit_config(
        gate_repo, "[project]\nowner = 'owner-login'\n[size]\nmax_source_lines = 400\n"
    )
    loose_file = tmp_path / "loose.toml"
    loose_file.write_text(LOOSE, encoding="utf-8")
    loose = git("hash-object", "-w", str(loose_file), cwd=gate_repo)
    blob = git("rev-parse", "main:.factory/config.toml", cwd=gate_repo)
    git("replace", "-f", blob, loose, cwd=gate_repo)
    git("config", "core.useReplaceRefs", "true", cwd=gate_repo)
    write_config(gate_repo, LOOSE)
    gate = config_mod.load_for_gate(gate_repo)
    assert gate.get("size", "max_source_lines") == 400


def git_command(args: tuple[str, ...]) -> str:
    """The git subcommand in `args`, past the global options and `-c`'s value."""
    rest = iter(args)
    for arg in rest:
        if arg == "-c":
            next(rest)
        elif not arg.startswith("-"):
            return arg
    raise AssertionError(f"no git command in {args}")


def test_every_read_of_main_turns_replace_refs_off_whatever_the_checkout_sets(
    gate_repo: Path, github: FakeGitHub, monkeypatch: pytest.MonkeyPatch
) -> None:
    # A checkout's `core.useReplaceRefs = true` must not turn replace refs back on. Git 2.43
    # already lets `--no-replace-objects` win, so this checks each read carries the setting.
    commit_config(
        gate_repo, "[project]\nowner = 'owner-login'\n[size]\nmax_source_lines = 400\n"
    )
    git("config", "core.useReplaceRefs", "true", cwd=gate_repo)
    real = config_mod.git
    calls: list[tuple[str, ...]] = []

    def record(*args: str, cwd: Path | None = None) -> subprocess.CompletedProcess[str]:
        calls.append(args)
        return real(*args, cwd=cwd)

    monkeypatch.setattr(config_mod, "git", record)
    assert config_mod.load_default_branch("main", gate_repo).source == ON_MAIN
    reads = {git_command(args): args for args in calls if args[0].startswith("-")}
    assert sorted(reads) == ["fetch", "ls-tree", "rev-parse", "show"]
    for args in reads.values():
        assert args[:3] == ("--no-replace-objects", "-c", "core.useReplaceRefs=false")


def fail_git_step(
    monkeypatch: pytest.MonkeyPatch, step: str, failure: Exception | None = None
) -> None:
    """Make the gate's `git <step>` fail (or raise `failure`); other git calls run as usual."""
    real = config_mod.git

    def run(*args: str, cwd: Path | None = None) -> subprocess.CompletedProcess[str]:
        command = git_command(args)
        if command != step or "--show-toplevel" in args:
            return real(*args, cwd=cwd)
        if failure is not None:
            raise failure
        if step == "rev-parse":  # `--verify --quiet` prints nothing for a non-commit
            return subprocess.CompletedProcess(["git", *args], 1, "", "")
        return subprocess.CompletedProcess(["git", *args], 128, "", "fatal: broken\n")

    monkeypatch.setattr(config_mod, "git", run)


UNREADABLE_MAIN = "can't read the default branch 'main' from origin: "


@pytest.mark.parametrize(
    ("step", "message"),
    [
        ("rev-parse", "origin/main doesn't resolve to a commit"),
        ("ls-tree", "git ls-tree failed: fatal: broken"),
        ("show", f"git show {ON_MAIN} failed: fatal: broken"),
    ],
)
def test_each_failed_read_of_main_stops_the_gate(
    gate_repo: Path,
    github: FakeGitHub,
    monkeypatch: pytest.MonkeyPatch,
    step: str,
    message: str,
) -> None:
    commit_config(
        gate_repo, "[project]\nowner = 'owner-login'\n[size]\nmax_source_lines = 400\n"
    )
    write_config(gate_repo, LOOSE)
    fail_git_step(monkeypatch, step)
    with pytest.raises(config_mod.DefaultBranchUnreadable) as err:
        config_mod.load_for_gate(gate_repo)
    assert str(err.value) == UNREADABLE_MAIN + message


def test_a_fetch_that_times_out_stops_the_gate_with_one_line(
    gate_repo: Path, github: FakeGitHub, monkeypatch: pytest.MonkeyPatch
) -> None:
    commit_config(gate_repo, "[project]\nowner = 'owner-login'\n")
    timeout = subprocess.TimeoutExpired(["git", "fetch"], config_mod.TIMEOUT)
    fail_git_step(monkeypatch, "fetch", timeout)
    message = f"git fetch timed out after {config_mod.TIMEOUT}s"
    with pytest.raises(config_mod.DefaultBranchUnreadable) as err:
        config_mod.load_for_gate(gate_repo)
    assert str(err.value) == UNREADABLE_MAIN + message
    assert run_cli(gate_repo, monkeypatch, "tier", "classify", "12") == (
        "the merge gate's rules can't be read: " + UNREADABLE_MAIN + message
    )


ISSUE = {"number": 1, "state": "open", "title": "t", "body": "", "labels": []}


@pytest.mark.parametrize(
    "argv",
    [
        ("tier", "queue"),
        ("tier", "queue", "--label"),
        ("tier", "tests", "12"),
        ("tier", "merge", "12", "--dry-run"),
        ("board", "show"),
        ("status", "--since", "2026-11-30T12:00:00Z"),
    ],
)
def test_every_gate_command_stops_with_one_line_when_the_branch_is_unreadable(
    gate_repo: Path,
    github: FakeGitHub,
    monkeypatch: pytest.MonkeyPatch,
    argv: tuple[str, ...],
) -> None:
    github.default_branch = "trunk"
    calls: list[tuple[str, ...]] = []

    def run(
        *args: str, input_text: str | None = None
    ) -> subprocess.CompletedProcess[str]:
        """`board show` reads the issues with its own config first; nothing else answers."""
        calls.append(args)
        if any("/issues?" in arg for arg in args):
            issue = {**ISSUE, "user": {"login": "owner-login"}}
            return subprocess.CompletedProcess(
                ["gh"], 0, f"[[{json.dumps(issue)}]]", ""
            )
        return subprocess.CompletedProcess(["gh"], 1, "", "no answer in this test")

    monkeypatch.setattr(gh, "run", run)
    write_config(gate_repo, "[project]\nowner = 'owner-login'\n")
    message = run_cli(gate_repo, monkeypatch, *argv)
    assert message.startswith("the merge gate's rules can't be read:")
    assert "trunk" in message and "\n" not in message
    assert all(any("/issues?" in arg for arg in call) for call in calls)


def test_the_default_tier_b_list_holds_the_terraform_provider_lock() -> None:
    assert ".terraform.lock.hcl" in defaults().tier_b_paths()


def test_the_default_generated_list_holds_the_terraform_provider_lock() -> None:
    assert ".terraform.lock.hcl" in defaults().data["size"]["generated"]


def test_weekly_resume_is_off_by_default() -> None:
    assert defaults().data["limits"]["weekly_resume"] is False
    assert parse("[limits]\nweekly_resume = true\n").data["limits"]["weekly_resume"]


@pytest.mark.parametrize("value", ['"yes"', "1", "0"])
def test_weekly_resume_must_be_a_boolean(value: str) -> None:
    with pytest.raises(
        ConfigError, match=r"limits\.weekly_resume must be true or false"
    ):
        parse(f"[limits]\nweekly_resume = {value}\n")


def test_the_late_weekly_threshold_is_99_by_default_and_configurable() -> None:
    assert defaults().data["limits"]["weekly_final_pause_at"] == 99
    config = parse("[limits]\nweekly_final_pause_at = 90\n")
    assert config.data["limits"]["weekly_final_pause_at"] == 90


def test_the_risks_document_defaults_to_docs_risks_and_moves_with_its_path() -> None:
    assert defaults().doc("risks") == "docs/RISKS.md"
    assert "risks" in config_mod.TIER_B_DOCS
    tier.use_config(defaults())
    assert tier_of("docs/RISKS.md") == "B"
    moved = parse('[docs]\nrisks = "notes/risks.md"\n', "moved.toml")
    tier.use_config(moved)
    assert (tier_of("notes/risks.md"), tier_of("docs/RISKS.md")) == ("B", "A")


@pytest.mark.parametrize(
    ("text", "expected"),
    [("", "ci.yml"), ("[checks]\nnightly_workflow = 'nightly.yml'\n", "nightly.yml")],
)
def test_the_nightly_workflow_defaults_to_ci_yml(text: str, expected: str) -> None:
    assert parse(text, "test.toml").get("checks", "nightly_workflow") == expected


def test_release_at_milestone_is_off_unless_the_owner_sets_it_to_true() -> None:
    assert parse("", "test.toml").release_at_milestone is False
    on = parse("[release]\nat_milestone = true\n", "test.toml")
    assert on.release_at_milestone is True


def test_release_at_milestone_refuses_a_value_that_is_not_a_boolean() -> None:
    with pytest.raises(ConfigError, match=r"release\.at_milestone"):
        parse("[release]\nat_milestone = 'yes'\n", "test.toml")


def test_an_unknown_scheduled_run_is_refused_naming_the_three_values() -> None:
    with pytest.raises(ConfigError, match=r"checks\.scheduled_run must be") as caught:
        parse("[checks]\nscheduled_run = 'monthly'\n")
    for value in ("daily", "weekly", "none"):
        assert f'"{value}"' in str(caught.value)
