"""Tests for `gc-factory init`, `settings`, `upgrade` and `doctor` in fresh repos (no network)."""

from __future__ import annotations

import json
import re
import shlex
import tomllib
from pathlib import Path

import pytest

from gc_factory import cli, config as config_mod, doctor, setup
from support import fixture_config, git

ROOT = Path(__file__).resolve().parents[1]


def fresh_repo(tmp_path: Path, git_env: None) -> Path:
    root = tmp_path / "fresh"
    git("init", "-q", "-b", "main", str(root), cwd=tmp_path)
    git("remote", "add", "origin", "https://github.com/example-owner/fresh.git", cwd=root)
    return root


def run_init(root: Path, monkeypatch: pytest.MonkeyPatch, *extra: str) -> None:
    monkeypatch.chdir(root)
    cli.main(["init", "--owner", "example-owner", "--name", "Fresh", "--areas", "core,api", *extra])


@pytest.mark.parametrize("mode", ["github", "backlog"])
def test_init_installs_the_convention(
    tmp_path: Path, git_env: None, monkeypatch: pytest.MonkeyPatch, mode: str
) -> None:
    root = fresh_repo(tmp_path, git_env)
    run_init(root, monkeypatch, "--mode", mode)
    for path in ("CLAUDE.md", "README.md", ".factory/config.toml", "docs/PROJECT_CONCEPT.md",
                 "docs/ARCHITECTURE.md", "docs/PROJECT_PLAN.md", "docs/AUTOMATION.md",
                 "docs/REVIEW.md", "docs/DEFERRED_WORK.md", "docs/PROJECT_NARRATIVE.md",
                 "docs/decisions/0000-template.md", "docs/phases/phase-N.md",
                 "docs/milestones/phase-N.md", ".github/pull_request_template.md"):
        assert (root / path).exists(), path
    assert (root / "docs/BACKLOG.md").exists() == (mode == "backlog")
    assert (root / ".github/ISSUE_TEMPLATE/agent-task.yml").exists() == (mode == "github")
    assert not (root / ".github/workflows/claude.yml").exists()
    assert ".claude/worktrees/" in (root / ".gitignore").read_text(encoding="utf-8")


def test_the_written_config_is_valid_and_strict(
    tmp_path: Path, git_env: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = fresh_repo(tmp_path, git_env)
    run_init(root, monkeypatch, "--mode", "backlog", "--source", "src/*,lib/*")
    config = config_mod.parse((root / ".factory/config.toml").read_text(encoding="utf-8"))
    assert config.repo == "example-owner/fresh"
    assert config.owner == "example-owner"
    assert config.tracking == "backlog"
    assert config.data["project"]["areas"] == ["core", "api"]
    assert config.data["size"]["source"] == ["src/*", "lib/*"]
    assert config.data["checks"]["required"] == []
    assert ".factory/*" in config.tier_c_paths()


def test_the_written_config_follows_the_default_infra_paths(
    tmp_path: Path, git_env: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    # A copied list would go stale when the plugin's default changes.
    root = fresh_repo(tmp_path, git_env)
    run_init(root, monkeypatch, "--mode", "github")
    text = (root / ".factory/config.toml").read_text(encoding="utf-8")
    assert "paths" not in tomllib.loads(text).get("tiers", {}).get("infra", {})
    assert config_mod.parse(text).infra_paths() == config_mod.defaults().infra_paths()


def test_the_written_config_keeps_every_default_tier_b_entry(
    tmp_path: Path, git_env: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    # A list set in config replaces the default, so a stale copy would loosen the rule.
    root = fresh_repo(tmp_path, git_env)
    run_init(root, monkeypatch, "--mode", "github")
    written = config_mod.parse((root / ".factory/config.toml").read_text(encoding="utf-8"))
    assert set(config_mod.defaults().tier_b_paths()) <= set(written.tier_b_paths())


def test_area_options_are_expanded(tmp_path: Path, git_env: None, monkeypatch: pytest.MonkeyPatch) -> None:
    root = fresh_repo(tmp_path, git_env)
    run_init(root, monkeypatch, "--mode", "github")
    form = (root / ".github/ISSUE_TEMPLATE/agent-task.yml").read_text(encoding="utf-8")
    assert "        - core\n        - api\n" in form
    assert "{{AREA}}" not in form


def test_init_never_overwrites(tmp_path: Path, git_env: None, monkeypatch: pytest.MonkeyPatch,
                               capsys: pytest.CaptureFixture[str]) -> None:
    root = fresh_repo(tmp_path, git_env)
    (root / "CLAUDE.md").write_text("# Ours\n", encoding="utf-8")
    run_init(root, monkeypatch, "--mode", "github")
    assert (root / "CLAUDE.md").read_text(encoding="utf-8") == "# Ours\n"
    assert "kept (already there" in capsys.readouterr().out


def test_dry_run_writes_nothing(tmp_path: Path, git_env: None, monkeypatch: pytest.MonkeyPatch) -> None:
    root = fresh_repo(tmp_path, git_env)
    run_init(root, monkeypatch, "--mode", "github", "--dry-run")
    assert sorted(p.name for p in root.iterdir()) == [".git"]


def test_settings_snippet_names_the_repo_and_branch(
    tmp_path: Path, git_env: None, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    root = fresh_repo(tmp_path, git_env)
    run_init(root, monkeypatch, "--mode", "backlog")
    capsys.readouterr()
    cli.main(["settings"])
    snippet = json.loads(capsys.readouterr().out)
    assert "Bash(gc-factory:*)" in snippet["permissions"]["allow"]
    assert "Bash(git push origin main:*)" in snippet["permissions"]["deny"]
    assert not any(rule.startswith("Write(") for rule in snippet["permissions"]["deny"])


def test_doctor_after_init_fails_only_on_the_human_steps(
    tmp_path: Path, git_env: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = fresh_repo(tmp_path, git_env)
    run_init(root, monkeypatch, "--mode", "backlog")
    failing = {c.name for c in doctor.run_checks(root, offline=True) if c.status == doctor.FAIL}
    assert failing == {"cost of failure", "settings snippet"}

    (root / ".claude").mkdir()
    (root / ".claude/settings.json").write_text(setup.snippet(config_mod.load(root)), encoding="utf-8")
    claude = (root / "CLAUDE.md").read_text(encoding="utf-8")
    claude = (claude.replace("{{STAGE}}", "development").replace("{{CHEAP}}", "a wrong total")
              .replace("{{MATTERS}}", "lost data"))
    (root / "CLAUDE.md").write_text(claude, encoding="utf-8")
    failing = {c.name for c in doctor.run_checks(root, offline=True) if c.status == doctor.FAIL}
    assert failing == set()


def test_doctor_reports_a_broken_backlog(tmp_path: Path, git_env: None, monkeypatch: pytest.MonkeyPatch) -> None:
    root = fresh_repo(tmp_path, git_env)
    run_init(root, monkeypatch, "--mode", "backlog")
    (root / "docs/BACKLOG.md").write_text(
        "# Backlog\n\n## T1: a\n- **Status:** agent-ready\n- **Depends on:** T9\n\n"
        "## T1: b\n- **Status:** agent-ready\n- **Depends on:** none\n",
        encoding="utf-8",
    )
    found = {c.name: c for c in doctor.run_checks(root, offline=True)}
    assert found["backlog"].status == doctor.FAIL
    assert "T1 appears twice" in found["backlog"].detail
    assert "T9" in found["backlog"].detail


def test_upgrade_keeps_the_project_sections(
    tmp_path: Path, git_env: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = fresh_repo(tmp_path, git_env)
    run_init(root, monkeypatch, "--mode", "github")
    automation = root / "docs/AUTOMATION.md"
    text = automation.read_text(encoding="utf-8")
    old = text.replace("Method version: 0.1.0", "Method version: 0.0.9").replace(
        "## 3. Principles", "## 3. Principles (old wording)"
    )
    old = old.rstrip("\n") + "\n\nWe run the delivery manager on Opus here.\n"
    automation.write_text(old, encoding="utf-8")
    claude = root / "CLAUDE.md"
    ctext = claude.read_text(encoding="utf-8")
    ctext = ctext.replace("Conventional commits:", "Old commit rule:").replace(
        "## Code conventions", "## Code conventions\n\nUse tabs."
    )
    claude.write_text(ctext, encoding="utf-8")

    cli.main(["upgrade"])
    upgraded = automation.read_text(encoding="utf-8")
    assert setup.method_version(upgraded) == setup.plugin_method_version()
    assert "(old wording)" not in upgraded
    assert upgraded.rstrip().endswith("We run the delivery manager on Opus here.")
    cupgraded = claude.read_text(encoding="utf-8")
    assert "Old commit rule:" not in cupgraded and "Conventional commits:" in cupgraded
    assert "Use tabs." in cupgraded


def test_every_template_placeholder_is_known_or_left_for_the_skill() -> None:
    """A typo in a placeholder would be left in a project's files for ever."""
    known = {"{{REPO}}", "{{OWNER}}", "{{DEFAULT_BRANCH}}", "{{TRACKING_MODE}}", "{{AREAS}}",
             "{{SOURCE_PATHS}}", "{{SETUP_COMMAND}}", "{{PROJECT_NAME}}",
             "{{TODAY}}", "{{AREA}}"}
    for_skill = {"{{PROJECT_SUMMARY}}", "{{COMMAND_SETUP}}", "{{COMMAND_WORKTREE_SETUP}}",
                 "{{COMMAND_LINT}}", "{{COMMAND_TEST}}", "{{STAGE}}", "{{CHEAP}}", "{{MATTERS}}",
                 "{{PURPOSE}}", "{{MOTIVATIONS}}", "{{USERS}}", "{{IN_SCOPE}}", "{{OUT_OF_SCOPE}}",
                 "{{SUCCESS}}", "{{PHASE_0_TITLE}}", "{{PHASE_0_EXIT}}", "{{PHASE_0_DEMO}}",
                 "{{ADOPTION_ENTRY}}"}
    found: set[str] = set()
    for path in setup.TEMPLATES.rglob("*"):
        if path.is_file():
            found |= set(setup.PLACEHOLDER_RE.findall(path.read_text(encoding="utf-8")))
    assert found - known - for_skill == set()


# --- no route to merge except the gate (#31) ---------------------------------------------


def spaced(text: str) -> str:
    """Runs of spaces and tabs read as one space, as Claude Code compares commands and rules."""
    return re.sub(r"[ \t]{2,}|\t", " ", text.strip())


def wildcard(pattern: str) -> re.Pattern[str]:
    """A wildcard rule as Claude Code 2.1.333 reads it: each `*` matches any text, `\\*` is a
    literal star, and `x *` (one star, at the end after a space) also matches plain `x`."""
    pieces = [re.escape(p.replace("\0", "*")) for p in pattern.replace("\\*", "\0").split("*")]
    if len(pieces) == 2 and pieces[1] == "" and pieces[0].endswith(" "):
        pieces[0] = pieces[0][:-1] + "(?: |$)"
    return re.compile(".*".join(pieces), re.DOTALL)


def rule_matches(rule: str, command: str) -> bool:
    """`Bash(x:*)` is a prefix rule, matching `x` or `x ` and more, so `task-:*` never matches
    `task-31`; a `*` inside it is not expanded. A rule with any other unescaped `*` is a wildcard
    rule. Anything else must be the whole command. (Claude Code also refuses an allow rule whose
    `*` abuts the command's name, such as `Bash(python*)`; no rule here does that.)"""
    found = re.fullmatch(r"Bash\((.*)\)", rule, re.DOTALL)
    if not found:
        return False
    pattern, command = spaced(found.group(1)), spaced(command)
    if pattern.endswith(":*"):
        prefix = pattern[:-2]
        return command == prefix or command.startswith(prefix + " ")
    if re.search(r"(?<!\\)\*", pattern):
        return wildcard(pattern).fullmatch(command) is not None
    return command == pattern


def variants(command: str) -> list[str]:
    """The forms Claude Code checks a command in: as typed, without a leading `timeout <n>`,
    and (for deny rules) with the shell's quotes removed."""
    bare = re.sub(r"^timeout\s+\d+[smhd]?\s+", "", command.strip())
    return [command, bare, " ".join(shlex.split(bare))]


def denies(rules: list[str], command: str) -> bool:
    """Whether any of these rules matches the command, in any form Claude Code checks."""
    return any(rule_matches(rule, form) for rule in rules for form in variants(command))


def allows(command: str) -> bool:
    """Whether the snippet lets an agent run the command without a prompt: an allow rule matches
    it as typed or without `timeout`, and no deny rule matches it in any form (deny wins)."""
    rules = json.loads(setup.snippet(fixture_config()))["permissions"]
    forms = variants(command)[:2]
    allowed = any(rule_matches(rule, form) for rule in rules["allow"] for form in forms)
    return allowed and not denies(rules["deny"], command)


@pytest.mark.parametrize(
    "command",
    [
        "git push origin task-31-status-command",
        "timeout 120 git push origin task-31-status-command",
        "git push -u origin task-31-status-command",
        "timeout 120 git push -u origin task-31-status-command",
        "git push --force-with-lease origin task-31-status-command",
        "git push origin --delete task-31-status-command",
        "timeout 120 git push origin --delete task-31-status-command",
        "git archive --output=/tmp/scratch/head.tar HEAD",
        "git archive --output=/tmp/scratch/base.tar 0123abc -- scripts/gc_factory/status.py",
    ],
)
def test_snippet_allows_the_task_branch_pushes_and_archive_the_briefs_use(command: str) -> None:
    assert allows(command)


@pytest.mark.parametrize(
    "command",
    [
        # a refspec whose destination is the default branch
        "git push origin task-31-x:main",
        "git push origin task-31-x:refs/heads/main",
        "git push origin task-31-x:heads/main",
        "git push -u origin task-31-x:main",
        "git push -u origin task-31-x:refs/heads/main",
        "git push --force-with-lease origin task-31-x:main",
        "git push --force-with-lease origin task-31-x:refs/heads/main",
        "git push origin HEAD:main",
        "git push origin HEAD:refs/heads/main",
        "git push -u origin HEAD:main",
        "git push origin +HEAD:main",
        "git push origin :main",
        "timeout 120 git push origin task-31-x:main",
        'git push origin "task-31-x:main"',
        # a second refspec or option after an allowed task branch
        "git push origin task-31-x main",
        "git push origin task-31-x HEAD",
        "git push origin task-31-x :",
        "git push origin task-31-x +main",
        "git push origin task-31-x\tmain",
        "git push origin --delete task-31-x main",
        "git push origin task-31-x --delete main",
        # a pattern or shell glob in the task branch
        "git push origin 'task-*:*'",
        "git push origin task-*",
        "git push origin task-x?main",
        "git push origin task-x[!-]main",
        # the default branch named directly
        "git push origin main",
        "git push -u origin main",
        "git push origin --delete main",
        "git push origin -d main",
        "git push upstream main --no-verify",
        "git push origin --delete main task-31-x",
        # an archive fetched from elsewhere, which can run a command
        "git archive --output=/tmp/scratch/x.tar --remote=/tmp/elsewhere HEAD",
    ],
)
def test_snippet_refuses_pushes_that_reach_the_default_branch(command: str) -> None:
    assert not allows(command)
    deny = json.loads(setup.snippet(fixture_config()))["permissions"]["deny"]
    assert denies(deny, command)


def test_snippet_has_no_allow_rule_that_never_matches() -> None:
    """A prefix rule whose last word is cut short (`task-:*`, `--output=:*`) never matches."""
    allow = json.loads(setup.snippet(fixture_config()))["permissions"]["allow"]
    assert [r for r in allow if re.search(r"[-=/]:\*\)$", r)] == []


def test_snippet_deny_rules_are_read_as_intended() -> None:
    """A deny rule ending `:*` is a prefix rule, so its other `*`s would be literal text."""
    deny = json.loads(setup.snippet(fixture_config()))["permissions"]["deny"]
    assert [r for r in deny if r.endswith(":*)") and "*" in r[:-3]] == []


@pytest.mark.parametrize(
    "command",
    [
        "gh api repos/{owner}/{repo}/pulls/5/merge -X PUT",
        'gh api "repos/{owner}/{repo}/pulls/5/merge" -X PUT',
        "gh api repos/example/app/pulls/5/merge -X PUT",
        "gh api -X PUT repos/{owner}/{repo}/pulls/5/merge",
        "gh api graphql -f query='mutation { enablePullRequestAutoMerge(input: {pullRequestId: \"x\"}) { clientMutationId } }'",
        "gh api repos/{owner}/{repo}/merges -f base=main -f head=task-31-x",
    ],
)
def test_snippet_denies_the_rest_merge_endpoint(command: str) -> None:
    deny = json.loads(setup.snippet(fixture_config()))["permissions"]["deny"]
    assert denies(deny, command)


def test_snippet_allows_no_gh_api_or_gh_project_command() -> None:
    allow = json.loads(setup.snippet(fixture_config()))["permissions"]["allow"]
    assert [r for r in allow if r.startswith(("Bash(gh api", "Bash(gh project"))] == []


def test_configuration_doc_no_longer_says_the_snippet_allows_the_board_or_rest_api() -> None:
    text = (ROOT / "docs/CONFIGURATION.md").read_text(encoding="utf-8")
    section = text.split("## The settings snippet", 1)[1].split("\n## ", 1)[0]
    [allows] = [ln for ln in section.splitlines() if ln.startswith("- **allows**")]
    assert "board" not in allows and "REST" not in allows


def test_no_brief_or_skill_calls_gh_api_except_factory_inits_user_read() -> None:
    files = [*ROOT.glob("agents/*.md"), *ROOT.glob("skills/**/*.md")]
    hits = [
        f"{p.relative_to(ROOT)}: {text[m.start():m.start() + 60]!r}"
        for p in files
        for text in [p.read_text(encoding="utf-8")]
        for m in re.finditer(r"gh api\b", text)
        if not (p.parent.name == "factory-init" and text.startswith("gh api user", m.start()))
    ]
    assert hits == []


@pytest.mark.parametrize("path", ["agents/delivery-manager.md", "templates/docs/AUTOMATION.md"])
def test_tier_queue_is_not_described_as_listing_every_open_pr(path: str) -> None:
    lines = (ROOT / path).read_text(encoding="utf-8").splitlines()
    assert [ln for ln in lines if "tier queue" in ln and "every open PR" in ln] == []
