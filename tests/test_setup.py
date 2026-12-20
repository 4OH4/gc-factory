"""Tests for `gc-factory init`, `settings`, `upgrade` and `doctor` in fresh repos (no network)."""

from __future__ import annotations

import json
import re
import shlex
import tomllib
from pathlib import Path

import pytest
from gc_factory import cli, doctor, setup
from gc_factory import config as config_mod
from gc_factory.config import Config
from support import fixture_config, git

ROOT = Path(__file__).resolve().parents[1]


def fresh_repo(tmp_path: Path, git_env: None) -> Path:
    root = tmp_path / "fresh"
    git("init", "-q", "-b", "main", str(root), cwd=tmp_path)
    git(
        "remote",
        "add",
        "origin",
        "https://github.com/example-owner/fresh.git",
        cwd=root,
    )
    return root


def run_init(root: Path, monkeypatch: pytest.MonkeyPatch, *extra: str) -> None:
    monkeypatch.chdir(root)
    cli.main(["init", "--owner", "example-owner", "--name", "Fresh", *extra])


def test_init_installs_the_convention(
    tmp_path: Path, git_env: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = fresh_repo(tmp_path, git_env)
    run_init(root, monkeypatch)
    for path in (
        "CLAUDE.md",
        "README.md",
        ".factory/config.toml",
        "docs/PROJECT_CONCEPT.md",
        "docs/ARCHITECTURE.md",
        "docs/PROJECT_PLAN.md",
        "docs/AUTOMATION.md",
        "docs/REVIEW.md",
        "docs/DEFERRED_WORK.md",
        "docs/PROJECT_NARRATIVE.md",
        "docs/decisions/0000-template.md",
        "docs/phases/phase-N.md",
        "docs/milestones/phase-N.md",
        ".github/pull_request_template.md",
    ):
        assert (root / path).exists(), path
    assert (root / ".github/ISSUE_TEMPLATE/agent-task.yml").exists()
    assert not (root / ".github/workflows/claude.yml").exists()
    assert ".claude/worktrees/" in (root / ".gitignore").read_text(encoding="utf-8")


def test_the_written_config_is_valid_and_strict(
    tmp_path: Path, git_env: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = fresh_repo(tmp_path, git_env)
    (root / "package.json").write_text("{}\n", encoding="utf-8")
    run_init(root, monkeypatch, "--source", "src/*,lib/*")
    config = config_mod.parse(
        (root / ".factory/config.toml").read_text(encoding="utf-8")
    )
    assert config.repo == "example-owner/fresh"
    assert config.owner == "example-owner"
    assert "areas" not in config.data["project"]
    assert config.data["size"]["source"] == ["src/*", "lib/*"]
    assert config.data["checks"]["required"] == []
    assert ".factory/*" in config.tier_c_paths()


def test_the_written_config_follows_the_default_infra_paths(
    tmp_path: Path, git_env: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    # A copied list would go stale when the plugin's default changes.
    root = fresh_repo(tmp_path, git_env)
    run_init(root, monkeypatch)
    text = (root / ".factory/config.toml").read_text(encoding="utf-8")
    assert "paths" not in tomllib.loads(text).get("tiers", {}).get("infra", {})
    assert config_mod.parse(text).infra_paths() == config_mod.defaults().infra_paths()


def test_the_written_config_keeps_every_default_tier_b_entry(
    tmp_path: Path, git_env: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    # A list set in config replaces the default, so a stale copy would loosen the rule.
    root = fresh_repo(tmp_path, git_env)
    run_init(root, monkeypatch)
    written = config_mod.parse(
        (root / ".factory/config.toml").read_text(encoding="utf-8")
    )
    assert set(config_mod.defaults().tier_b_paths()) <= set(written.tier_b_paths())


def test_the_installed_forms_have_no_area_dropdown_or_placeholder(
    tmp_path: Path, git_env: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = fresh_repo(tmp_path, git_env)
    run_init(root, monkeypatch)
    for form in (root / ".github/ISSUE_TEMPLATE").glob("*.yml"):
        text = form.read_text(encoding="utf-8")
        assert "{{AREA}}" not in text, form.name
        assert "id: area" not in text, form.name


@pytest.mark.parametrize(
    ("flags", "recorded"),
    [(["--admin-bypass"], True), (["--no-admin-bypass"], False), ([], None)],
)
def test_init_records_the_branch_protection_choice_or_leaves_it_unset(
    tmp_path: Path,
    git_env: None,
    monkeypatch: pytest.MonkeyPatch,
    flags: list[str],
    recorded: bool | None,
) -> None:
    root = fresh_repo(tmp_path, git_env)
    run_init(root, monkeypatch, *flags)
    written = tomllib.loads((root / ".factory/config.toml").read_text(encoding="utf-8"))
    if recorded is None:
        assert "branch_protection" not in written
    else:
        assert written["branch_protection"] == {"admin_bypass": recorded}


def test_init_never_overwrites(
    tmp_path: Path,
    git_env: None,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    root = fresh_repo(tmp_path, git_env)
    (root / "CLAUDE.md").write_text("# Ours\n", encoding="utf-8")
    run_init(root, monkeypatch)
    assert (root / "CLAUDE.md").read_text(encoding="utf-8") == "# Ours\n"
    assert "kept (already there" in capsys.readouterr().out


def test_dry_run_writes_nothing(
    tmp_path: Path, git_env: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = fresh_repo(tmp_path, git_env)
    run_init(root, monkeypatch, "--dry-run")
    assert sorted(p.name for p in root.iterdir()) == [".git"]


def test_settings_snippet_names_the_repo_and_branch(
    tmp_path: Path,
    git_env: None,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    root = fresh_repo(tmp_path, git_env)
    run_init(root, monkeypatch)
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
    run_init(root, monkeypatch)
    failing = {
        c.name for c in doctor.run_checks(root, offline=True) if c.status == doctor.FAIL
    }
    assert failing == {"cost of failure", "settings snippet"}

    (root / ".claude").mkdir()
    (root / ".claude/settings.json").write_text(
        setup.snippet(config_mod.load(root)), encoding="utf-8"
    )
    claude = (root / "CLAUDE.md").read_text(encoding="utf-8")
    claude = (
        claude.replace("{{STAGE}}", "development")
        .replace("{{CHEAP}}", "a wrong total")
        .replace("{{MATTERS}}", "lost data")
    )
    (root / "CLAUDE.md").write_text(claude, encoding="utf-8")
    failing = {
        c.name for c in doctor.run_checks(root, offline=True) if c.status == doctor.FAIL
    }
    assert failing == set()


def test_upgrade_keeps_the_project_sections(
    tmp_path: Path, git_env: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = fresh_repo(tmp_path, git_env)
    run_init(root, monkeypatch)
    automation = root / "docs/AUTOMATION.md"
    text = automation.read_text(encoding="utf-8")
    plugin_version = setup.plugin_method_version()
    old = text.replace(
        f"Method version: {plugin_version}", "Method version: 0.0.9"
    ).replace("## 3. Principles", "## 3. Principles (old wording)")
    assert setup.method_version(old) != plugin_version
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
    known = {
        "{{REPO}}",
        "{{OWNER}}",
        "{{DEFAULT_BRANCH}}",
        "{{SOURCE_PATHS}}",
        "{{SETUP_COMMAND}}",
        "{{PROJECT_NAME}}",
        "{{TODAY}}",
    }
    for_skill = {
        "{{PROJECT_SUMMARY}}",
        "{{COMMAND_SETUP}}",
        "{{COMMAND_WORKTREE_SETUP}}",
        "{{COMMAND_LINT}}",
        "{{COMMAND_TEST}}",
        "{{STAGE}}",
        "{{CHEAP}}",
        "{{MATTERS}}",
        "{{PURPOSE}}",
        "{{MOTIVATIONS}}",
        "{{USERS}}",
        "{{IN_SCOPE}}",
        "{{OUT_OF_SCOPE}}",
        "{{SUCCESS}}",
        "{{PHASE_0_TITLE}}",
        "{{PHASE_0_EXIT}}",
        "{{PHASE_0_DEMO}}",
        "{{ADOPTION_ENTRY}}",
    }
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
    raw = pattern.replace("\\*", "\0").split("*")
    pieces = [re.escape(p.replace("\0", "*")) for p in raw]
    if len(raw) == 2 and raw[1] == "" and raw[0].endswith(" "):
        pieces[0] = re.escape(raw[0][:-1].replace("\0", "*")) + "(?: |$)"
    return re.compile(".*".join(pieces), re.DOTALL)


def test_wildcard_keeps_an_escaped_star_in_a_rule_that_ends_in_a_star() -> None:
    pattern = wildcard("echo \\* *")
    assert pattern.fullmatch("echo *") and pattern.fullmatch("echo * x")
    assert not pattern.fullmatch("echo x")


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


def allows(command: str, config: Config | None = None) -> bool:
    """Whether the snippet lets an agent run the command without a prompt: an allow rule matches
    it as typed (so a `timeout` prefix fails), and no deny rule matches it in any form (deny
    wins)."""
    rules = json.loads(setup.snippet(config or fixture_config()))["permissions"]
    allowed = any(rule_matches(rule, command) for rule in rules["allow"])
    return allowed and not denies(rules["deny"], command)


@pytest.mark.parametrize(
    "command",
    [
        "git push origin task-31-status-command",
        "git push -u origin task-31-status-command",
        "git push --force-with-lease origin task-31-status-command",
        "git push origin --delete task-31-status-command",
        "git archive --output=/tmp/scratch/head.tar HEAD",
        "git archive --output=/tmp/scratch/base.tar 0123abc -- scripts/gc_factory/status.py",
    ],
)
def test_snippet_allows_the_task_branch_pushes_and_archive_the_briefs_use(
    command: str,
) -> None:
    assert allows(command)


# --- the briefs' push commands, as the snippet reads them (#77) ---------------------------

# Every file an agent's instructions come from.
PUSH_SOURCES = ("agents/*.md", "skills/*/SKILL.md", "templates/docs/AUTOMATION.md")
# The owner's own push of a new repository's default branch, which no agent runs.
OWNER_PUSHES = {("skills/factory-init/SKILL.md", "git push -u origin <branch>")}
PLACEHOLDERS = {"<ID>": "12", "<slug>": "x", "<branch>": "task-12-x"}


def push_problems(name: str, text: str) -> list[str]:
    """Each `git push` command in backticks in `text` (from the file `name`) that the snippet
    doesn't allow exactly as written: no allow rule matches it as typed (so a `timeout` prefix
    fails), or a deny rule matches it in any form."""
    rules = json.loads(setup.snippet(fixture_config()))["permissions"]
    problems = []
    for span in re.findall(r"`([^`\n]*\bgit push\b[^`\n]*)`", text):
        if span.startswith("Bash(") or span.strip() == "git push":
            continue  # a rule or a bare mention, not a command
        if (name, span) in OWNER_PUSHES:
            continue
        command = span
        for placeholder, value in PLACEHOLDERS.items():
            command = command.replace(placeholder, value)
        allowed = any(rule_matches(rule, command) for rule in rules["allow"])
        if not allowed or denies(rules["deny"], command):
            problems.append(f"{name}: {span}")
    return problems


def test_every_push_in_the_briefs_skills_and_method_is_allowed_as_written() -> None:
    files = sorted({p for pattern in PUSH_SOURCES for p in ROOT.glob(pattern)})
    texts = {str(p.relative_to(ROOT)): p.read_text(encoding="utf-8") for p in files}
    problems = [
        bad for name, text in texts.items() for bad in push_problems(name, text)
    ]
    assert problems == []
    briefs = " ".join(t for n, t in texts.items() if n.startswith("agents/"))
    for form in (
        "`git push -u origin task-<ID>-<slug>`",
        "`git push origin task-<ID>-<slug>`",
        "`git push origin --delete task-<ID>-<slug>`",
    ):
        assert form in briefs, form  # the check above found the briefs' pushes
    for name, form in (
        ("skills/lead-start/SKILL.md", "`git push origin task-<ID>-<slug>`"),
        ("skills/factory-init/SKILL.md", "`git push -u origin task-factory-init`"),
    ):
        # each skill's push is a command the check above reads
        assert form in texts[name], name


@pytest.mark.parametrize(
    "span",
    [
        "timeout 120 git push origin task-<ID>-<slug>",
        "timeout 120 git push -u origin task-12-x",
        "git push origin main",
    ],
)
def test_the_push_check_catches_a_push_the_snippet_does_not_allow_as_written(
    span: str,
) -> None:
    text = f"Push the branch (`{span}`) at once."
    assert push_problems("agents/worker.md", text) == [f"agents/worker.md: {span}"]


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


@pytest.mark.parametrize(
    "command",
    [
        "gh api repos/{owner}/{repo}/statuses/0123abc -f state=success -f context=gc-factory/checks",
        "gh api -X POST repos/example/app/statuses/0123abc -f state=success",
        'gh api --method POST "repos/{owner}/{repo}/statuses/0123abc" -f state=failure',
        "gh api repos/{owner}/{repo}/commits/0123abc/statuses",
    ],
)
def test_snippet_denies_posting_or_listing_commit_statuses(command: str) -> None:
    deny = json.loads(setup.snippet(fixture_config()))["permissions"]["deny"]
    assert "Bash(gh api *statuses*)" in deny
    assert denies(deny, command)


@pytest.mark.parametrize(
    "command",
    ["gh api user --jq .login", "gh pr checks 5", "gh run list", "gh run view 12"],
)
def test_snippet_does_not_deny_the_status_free_gh_commands(command: str) -> None:
    deny = json.loads(setup.snippet(fixture_config()))["permissions"]["deny"]
    assert not denies(deny, command)


def test_snippet_allows_no_gh_api_or_gh_project_command() -> None:
    allow = json.loads(setup.snippet(fixture_config()))["permissions"]["allow"]
    assert [r for r in allow if r.startswith(("Bash(gh api", "Bash(gh project"))] == []


def test_no_brief_or_skill_calls_gh_api_except_factory_inits_user_read() -> None:
    files = [*ROOT.glob("agents/*.md"), *ROOT.glob("skills/**/*.md")]
    hits = [
        f"{p.relative_to(ROOT)}: {text[m.start() : m.start() + 60]!r}"
        for p in files
        for text in [p.read_text(encoding="utf-8")]
        for m in re.finditer(r"gh api\b", text)
        if not (
            p.parent.name == "factory-init"
            and text.startswith("gh api user", m.start())
        )
    ]
    assert hits == []


def test_wildcard_rule_with_one_trailing_star_after_a_space_matches_the_bare_command() -> (
    None
):
    pattern = wildcard("git status *")
    assert pattern.fullmatch("git status")
    assert pattern.fullmatch("git status -s")
    assert not pattern.fullmatch("git statusx")


TRUNK_PUSHES = [
    "git push origin task-31-x:trunk",
    "git push origin task-31-x:refs/heads/trunk",
    "git push -u origin HEAD:trunk",
    "git push --force-with-lease origin task-31-x:trunk",
    "git push origin :trunk",
    "timeout 120 git push origin task-31-x:trunk",
    "git push origin task-31-x trunk",
    "git push origin trunk",
    "git push -u origin trunk",
    "git push origin --delete trunk",
    "git push origin -d trunk",
    "git push origin --delete trunk task-31-x",
]


def test_snippet_for_another_default_branch_names_only_that_branch() -> None:
    trunk = fixture_config(project__default_branch="trunk")
    deny = json.loads(setup.snippet(trunk))["permissions"]["deny"]
    assert [r for r in deny if re.search(r"\bmain\b", r)] == []
    for command in TRUNK_PUSHES:
        assert denies(deny, command), command
        assert not allows(command, trunk), command
    for command in ("git push origin task-31-x", "git push origin --delete task-31-x"):
        assert allows(command, trunk), command


def settings_repo(
    tmp_path: Path, git_env: None, monkeypatch: pytest.MonkeyPatch, *extra: str
) -> Path:
    root = fresh_repo(tmp_path, git_env)
    run_init(root, monkeypatch, *extra)
    (root / ".claude").mkdir()
    return root


def write_settings(
    root: Path,
    deny: list[str],
    allow: list[str] | None = None,
    name: str = "settings.json",
) -> None:
    rules = {"allow": ["Bash(gc-factory:*)"] if allow is None else allow, "deny": deny}
    (root / ".claude" / name).write_text(
        json.dumps({"permissions": rules}), encoding="utf-8"
    )


def settings_check(root: Path) -> doctor.Check:
    (check,) = [
        c for c in doctor.run_checks(root, offline=True) if c.name == "settings snippet"
    ]
    return check


def snippet_deny(root: Path) -> list[str]:
    return json.loads(setup.snippet(config_mod.load(root)))["permissions"]["deny"]


def test_doctor_fails_settings_that_hold_only_the_pre_widening_deny_rules(
    tmp_path: Path, git_env: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = settings_repo(tmp_path, git_env, monkeypatch)
    old = [
        "Bash(gh pr merge:*)",
        "Edit(./.claude/settings.json)",
        "Bash(git push origin main:*)",
    ]
    write_settings(root, old)
    check = settings_check(root)
    assert check.status == doctor.FAIL
    missing = len(snippet_deny(root)) - len(old)
    assert f"{missing}" in check.detail
    first_missing = next(r for r in snippet_deny(root) if r not in old)
    assert first_missing in check.detail
    assert "gc-factory settings" in check.detail


def test_doctor_fails_settings_without_the_commit_status_deny_rule(
    tmp_path: Path, git_env: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = settings_repo(tmp_path, git_env, monkeypatch)
    rule = "Bash(gh api *statuses*)"
    write_settings(root, [r for r in snippet_deny(root) if r != rule])
    check = settings_check(root)
    assert check.status == doctor.FAIL
    assert rule in check.detail
    assert "gc-factory settings" in check.detail


def test_doctor_accepts_the_whole_snippet_plus_a_project_rule(
    tmp_path: Path, git_env: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = settings_repo(tmp_path, git_env, monkeypatch)
    write_settings(root, [*snippet_deny(root), "Bash(rm -rf:*)"])
    assert settings_check(root).status == doctor.OK


def test_doctor_reads_deny_rules_split_across_both_settings_files(
    tmp_path: Path, git_env: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = settings_repo(tmp_path, git_env, monkeypatch)
    deny = snippet_deny(root)
    write_settings(root, deny[::2])
    write_settings(root, deny[1::2], allow=[], name="settings.local.json")
    assert settings_check(root).status == doctor.OK


def test_doctor_checks_the_snippet_for_the_projects_default_branch(
    tmp_path: Path, git_env: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = settings_repo(tmp_path, git_env, monkeypatch, "--default-branch", "trunk")
    deny = snippet_deny(root)
    assert any("trunk" in r for r in deny)
    write_settings(root, deny)
    assert settings_check(root).status == doctor.OK
    write_settings(root, [r.replace("trunk", "main") for r in deny])
    assert settings_check(root).status == doctor.FAIL


def test_doctor_names_five_missing_deny_rules_and_counts_the_rest(
    tmp_path: Path, git_env: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = settings_repo(tmp_path, git_env, monkeypatch)
    deny = snippet_deny(root)
    write_settings(root, deny[:-7])
    check = settings_check(root)
    assert check.status == doctor.FAIL
    assert all(rule in check.detail for rule in deny[-7:-2])
    assert not any(rule in check.detail for rule in deny[-2:])
    assert "and 2 more" in check.detail


def test_doctor_still_fails_settings_without_the_gc_factory_allow_rule(
    tmp_path: Path, git_env: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = settings_repo(tmp_path, git_env, monkeypatch)
    write_settings(root, snippet_deny(root), allow=[])
    assert settings_check(root).status == doctor.FAIL


def test_doctor_says_rule_not_rules_when_one_deny_rule_is_missing(
    tmp_path: Path, git_env: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = settings_repo(tmp_path, git_env, monkeypatch)
    deny = snippet_deny(root)
    write_settings(root, deny[:-1])
    check = settings_check(root)
    assert check.status == doctor.FAIL
    assert f"deny lacks 1 rule: {deny[-1]}" in check.detail
    assert "1 rules" not in check.detail
    write_settings(root, deny[:-2])
    assert "deny lacks 2 rules: " in settings_check(root).detail


def snippet_allow(root: Path) -> list[str]:
    return json.loads(setup.snippet(config_mod.load(root)))["permissions"]["allow"]


def extra_allow_warnings(root: Path) -> list[doctor.Check]:
    return [
        c
        for c in doctor.run_checks(root, offline=True)
        if c.status == doctor.WARN
        and c.name != "auto mode exception"
        and ".claude/settings" in c.detail
    ]


def test_doctor_warns_about_an_allow_rule_added_in_the_local_settings_file(
    tmp_path: Path, git_env: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = settings_repo(tmp_path, git_env, monkeypatch)
    allow, deny = snippet_allow(root), snippet_deny(root)
    write_settings(root, deny, allow=allow)
    write_settings(root, [], allow=["Bash(curl:*)"], name="settings.local.json")
    assert settings_check(root).status == doctor.OK
    (warning,) = extra_allow_warnings(root)
    assert ".claude/settings.local.json" in warning.detail
    assert "Bash(curl:*)" in warning.detail
    assert ".claude/settings.json" not in warning.detail.replace(
        ".claude/settings.local.json", ""
    )


def test_doctor_does_not_warn_when_both_files_hold_only_snippet_rules(
    tmp_path: Path, git_env: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = settings_repo(tmp_path, git_env, monkeypatch)
    write_settings(root, snippet_deny(root), allow=snippet_allow(root))
    write_settings(root, [], allow=snippet_allow(root)[:1], name="settings.local.json")
    assert extra_allow_warnings(root) == []


def test_doctor_shows_five_extra_allow_rules_and_counts_the_rest(
    tmp_path: Path, git_env: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = settings_repo(tmp_path, git_env, monkeypatch)
    extra = [f"Bash(tool{n}:*)" for n in range(7)]
    write_settings(root, snippet_deny(root), allow=[*snippet_allow(root), *extra])
    (warning,) = extra_allow_warnings(root)
    assert all(rule in warning.detail for rule in extra[:5])
    assert not any(rule in warning.detail for rule in extra[5:])
    assert "and 2 more" in warning.detail


def test_doctor_reports_the_missing_deny_failure_before_the_extra_allow_warning(
    tmp_path: Path, git_env: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = settings_repo(tmp_path, git_env, monkeypatch)
    deny = snippet_deny(root)
    write_settings(root, deny[:-1], allow=[*snippet_allow(root), "Bash(curl:*)"])
    checks = doctor.run_checks(root, offline=True)
    fail = next(i for i, c in enumerate(checks) if c.name == "settings snippet")
    assert checks[fail].status == doctor.FAIL
    assert deny[-1] in checks[fail].detail
    warning = extra_allow_warnings(root)[0]
    assert "Bash(curl:*)" in warning.detail
    assert checks.index(warning) > fail


def test_doctor_names_both_files_and_both_rules_when_each_adds_an_allow_rule(
    tmp_path: Path, git_env: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = settings_repo(tmp_path, git_env, monkeypatch)
    allow = snippet_allow(root)
    write_settings(root, snippet_deny(root), allow=[*allow, "Bash(curl:*)"])
    write_settings(root, [], allow=["Bash(wget:*)"], name="settings.local.json")
    (warning,) = extra_allow_warnings(root)
    assert ".claude/settings.json" in warning.detail
    assert ".claude/settings.local.json" in warning.detail
    assert "Bash(curl:*)" in warning.detail and "Bash(wget:*)" in warning.detail


def test_doctor_gives_no_settings_warning_when_neither_file_exists(
    tmp_path: Path, git_env: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = settings_repo(tmp_path, git_env, monkeypatch)
    for name in ("settings.json", "settings.local.json"):
        (root / ".claude" / name).unlink(missing_ok=True)
    assert extra_allow_warnings(root) == []


@pytest.mark.parametrize(
    "name, content",
    [
        ("settings.local.json", "[1, 2]"),
        ("settings.json", "{not json"),
        ("settings.local.json", '{"permissions": []}'),
        ("settings.json", '{"permissions": {"allow": "Bash(curl:*)"}}'),
        ("settings.local.json", '{"permissions": {"deny": "Bash(curl:*)"}}'),
    ],
)
def test_doctor_warns_about_a_settings_file_it_cannot_read_as_settings(
    tmp_path: Path,
    git_env: None,
    monkeypatch: pytest.MonkeyPatch,
    name: str,
    content: str,
) -> None:
    root = settings_repo(tmp_path, git_env, monkeypatch)
    write_settings(root, snippet_deny(root), allow=snippet_allow(root))
    (root / ".claude" / name).write_text(content, encoding="utf-8")
    (warning,) = extra_allow_warnings(root)
    assert f".claude/{name}" in warning.detail
    assert not any(len(rule) == 1 for rule in warning.detail.split())


def test_doctor_warns_about_a_settings_file_that_cannot_be_read(
    tmp_path: Path, git_env: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = settings_repo(tmp_path, git_env, monkeypatch)
    write_settings(root, snippet_deny(root), allow=snippet_allow(root))
    path = root / ".claude" / "settings.local.json"
    path.write_bytes(b"\xff\xfe not utf-8")
    (warning,) = extra_allow_warnings(root)
    assert ".claude/settings.local.json" in warning.detail


@pytest.mark.parametrize(
    "content", ['{"permissions": {"allow": ["Bash(ls:*)"]}}', "{}"]
)
def test_doctor_gives_no_settings_files_warning_for_an_ordinary_local_file(
    tmp_path: Path, git_env: None, monkeypatch: pytest.MonkeyPatch, content: str
) -> None:
    root = settings_repo(tmp_path, git_env, monkeypatch)
    write_settings(root, snippet_deny(root), allow=snippet_allow(root))
    (root / ".claude" / "settings.local.json").write_text(content, encoding="utf-8")
    checks = doctor.run_checks(root, offline=True)
    assert [c for c in checks if c.name == "settings files"] == []


def test_doctor_reports_a_settings_file_whose_existence_cannot_be_checked(
    tmp_path: Path, git_env: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = settings_repo(tmp_path, git_env, monkeypatch)
    write_settings(root, snippet_deny(root), allow=snippet_allow(root))
    real_exists = Path.exists

    def exists(self: Path, *args: object, **kwargs: object) -> bool:
        if self.name == "settings.json" and self.parent.name == ".claude":
            raise PermissionError("cannot list .claude")
        return real_exists(self, *args, **kwargs)  # type: ignore[arg-type]

    monkeypatch.setattr(Path, "exists", exists)
    warnings = [
        c
        for c in doctor.run_checks(root, offline=True)
        if c.name == "settings files" and c.status == doctor.WARN
    ]
    (warning,) = warnings
    assert ".claude/settings.json" in warning.detail


def test_doctor_says_the_owner_fixes_or_removes_an_unreadable_settings_file(
    tmp_path: Path, git_env: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = settings_repo(tmp_path, git_env, monkeypatch)
    write_settings(root, snippet_deny(root), allow=snippet_allow(root))
    (root / ".claude" / "settings.local.json").write_text("{not json", encoding="utf-8")
    (warning,) = extra_allow_warnings(root)
    assert "owner" in warning.detail


# The uv lint and test commands, which init writes to [checks] in the config, not CLAUDE.md.
UV_LINT = ("uv run ruff check .", "uv run ruff format --check .")
UV_TEST = "uv run pytest -q --timeout=300"


def job_names(workflow: str) -> list[str]:
    """The names of the top-level jobs in a workflow file (`jobs:` children, two-space indent)."""
    jobs = workflow.split("\njobs:\n", 1)[1]
    return re.findall(r"^  ([\w-]+):\s*$", jobs, re.MULTILINE)


@pytest.mark.parametrize("marker", [None, "pyproject.toml"])
def test_init_defaults_to_uv_ruff_and_pytest_with_a_ci_workflow(
    tmp_path: Path,
    git_env: None,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    marker: str | None,
) -> None:
    # An empty repository and a Python one get the same defaults.
    root = fresh_repo(tmp_path, git_env)
    if marker:
        (root / marker).write_text("[project]\nname = 'fresh'\n", encoding="utf-8")
    run_init(root, monkeypatch, "--checks", "actions")
    claude = (root / "CLAUDE.md").read_text(encoding="utf-8")
    assert "uv sync" in claude and "gc-factory checks" in claude
    assert "uv run" not in claude  # the lint and test commands are in the config
    assert "{{COMMAND_" not in claude
    written = config_mod.parse(
        (root / ".factory/config.toml").read_text(encoding="utf-8")
    )
    assert written.get("checks", "setup") == "uv sync"
    assert all(command in written.get("checks", "lint") for command in UV_LINT)
    assert written.get("checks", "test") == UV_TEST
    workflow = (root / ".github/workflows/ci.yml").read_text(encoding="utf-8")
    assert job_names(workflow) == ["checks"]
    capsys.readouterr()
    cli.main(["config", "get", "checks"])
    assert json.loads(capsys.readouterr().out)["required"] == ["checks"]
    capsys.readouterr()
    cli.main(["config", "get", "lead.setup_command"])
    assert capsys.readouterr().out.strip() == "uv sync"


def test_init_proposes_no_uv_for_a_project_that_is_not_python(
    tmp_path: Path, git_env: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = fresh_repo(tmp_path, git_env)
    (root / "package.json").write_text("{}\n", encoding="utf-8")
    run_init(root, monkeypatch)
    assert "uv " not in (root / "CLAUDE.md").read_text(encoding="utf-8")
    assert not (root / ".github/workflows/ci.yml").exists()
    config = config_mod.parse(
        (root / ".factory/config.toml").read_text(encoding="utf-8")
    )
    assert config.data["checks"]["required"] == []
    assert "uv" not in config.get("lead", "setup_command")


def test_the_template_config_leaves_required_checks_empty() -> None:
    # Record 0030: only init writes the names, alongside the workflow it installs.
    text = (ROOT / "templates/factory/config.toml").read_text(encoding="utf-8")
    filled = setup.render(
        text,
        {
            "{{REPO}}": "o/r",
            "{{OWNER}}": "o",
            "{{DEFAULT_BRANCH}}": "main",
            "{{SOURCE_PATHS}}": '["*"]',
            "{{SETUP_COMMAND}}": "",
        },
    )
    assert tomllib.loads(filled)["checks"]["required"] == []


@pytest.mark.parametrize(
    "command",
    [
        "uv sync",
        "uv run pytest -q",
        "uv run ruff check .",
        "uv run ruff format --check .",
    ],
)
def test_snippet_allows_the_uv_commands_by_name(command: str) -> None:
    assert allows(command)


@pytest.mark.parametrize(
    "command",
    [
        "uv run python -c 'print(1)'",
        "uv run ./deploy.sh",
        "uv run",
        "uv pip install x",
        "uv add x",
    ],
)
def test_snippet_does_not_allow_other_uv_commands(command: str) -> None:
    assert not allows(command)


def test_init_leaves_required_checks_empty_when_it_keeps_the_projects_ci(
    tmp_path: Path, git_env: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = fresh_repo(tmp_path, git_env)
    (root / "pyproject.toml").write_text("[project]\nname = 'p'\n", encoding="utf-8")
    ci = root / ".github/workflows/ci.yml"
    ci.parent.mkdir(parents=True)
    own = "name: CI\njobs:\n  build:\n    runs-on: ubuntu-latest\n"
    ci.write_text(own, encoding="utf-8")
    run_init(root, monkeypatch)
    assert ci.read_text(encoding="utf-8") == own
    config = config_mod.parse(
        (root / ".factory/config.toml").read_text(encoding="utf-8")
    )
    assert config.data["checks"]["required"] == []


@pytest.mark.parametrize("filename", ["main.tf", "Package.swift", "app.csproj"])
def test_a_repository_with_other_files_is_not_treated_as_empty(
    tmp_path: Path, git_env: None, monkeypatch: pytest.MonkeyPatch, filename: str
) -> None:
    root = fresh_repo(tmp_path, git_env)
    (root / filename).write_text("x\n", encoding="utf-8")
    run_init(root, monkeypatch)
    assert not (root / ".github/workflows/ci.yml").exists()
    assert "uv " not in (root / "CLAUDE.md").read_text(encoding="utf-8")


def test_a_repository_with_only_readme_licence_and_gitignore_is_empty(
    tmp_path: Path, git_env: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = fresh_repo(tmp_path, git_env)
    for name in ("README.md", "LICENSE", ".gitignore"):
        (root / name).write_text("x\n", encoding="utf-8")
    run_init(root, monkeypatch)
    assert (root / ".github/workflows/ci.yml").exists()


def test_a_python_marker_wins_over_another_build_file(
    tmp_path: Path, git_env: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = fresh_repo(tmp_path, git_env)
    (root / "package.json").write_text("{}\n", encoding="utf-8")
    (root / "pyproject.toml").write_text("[project]\nname = 'p'\n", encoding="utf-8")
    run_init(root, monkeypatch)
    assert (root / ".github/workflows/ci.yml").exists()


def test_the_workflow_is_the_actions_mode_template_with_no_placeholders_left(
    tmp_path: Path, git_env: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = fresh_repo(tmp_path, git_env)
    run_init(root, monkeypatch, "--default-branch", "trunk")
    workflow = (root / ".github/workflows/ci.yml").read_text(encoding="utf-8")
    assert "python-version" not in workflow
    assert "push:" not in workflow
    assert not re.search(r"\{\{[A-Z_]+\}\}", workflow)
    # The merge gate waits for check runs named by `name:`, which must match the job keys.
    assert re.findall(r"^    name: (\w+)$", workflow, re.MULTILINE) == ["checks"]
    assert job_names(workflow) == ["checks"]


@pytest.mark.parametrize(
    "command", ["make deps", 'pip install -e ".[dev]" && echo a\\b']
)
def test_setup_command_replaces_uv_sync_in_claude_md_and_config(
    tmp_path: Path, git_env: None, monkeypatch: pytest.MonkeyPatch, command: str
) -> None:
    root = fresh_repo(tmp_path, git_env)
    run_init(root, monkeypatch, "--setup-command", command)
    claude = (root / "CLAUDE.md").read_text(encoding="utf-8")
    assert command in claude
    assert "uv sync" not in claude
    config = config_mod.parse(
        (root / ".factory/config.toml").read_text(encoding="utf-8")
    )
    assert config.get("checks", "setup") == command
    assert config.get("lead", "setup_command") == command


def test_toml_escape_gives_a_basic_string_that_reads_back_as_the_input() -> None:
    text = 'a\\b "c"'
    escaped = setup.toml_escape(text)
    assert escaped == 'a\\\\b \\"c\\"'
    assert tomllib.loads(f'key = "{escaped}"')["key"] == text


def python_repo_with_workflow(
    tmp_path: Path,
    git_env: None,
    name: str | None,
    on: str = "pull_request",
) -> Path:
    root = fresh_repo(tmp_path, git_env)
    (root / "pyproject.toml").write_text("[project]\nname = 'p'\n", encoding="utf-8")
    if name:
        workflow = root / ".github/workflows" / name
        workflow.parent.mkdir(parents=True)
        text = f"name: T\non: {on}\njobs:\n  build:\n    runs-on: x\n"
        workflow.write_text(text, "utf-8")
    return root


def required_checks(root: Path) -> list[str]:
    text = (root / ".factory/config.toml").read_text(encoding="utf-8")
    return config_mod.parse(text).data["checks"]["required"]


@pytest.mark.parametrize("name", ["tests.yml", "build.yaml"])
def test_init_keeps_the_projects_own_ci_workflow_whatever_its_name(
    tmp_path: Path,
    git_env: None,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    name: str,
) -> None:
    root = python_repo_with_workflow(tmp_path, git_env, name)
    run_init(root, monkeypatch)
    assert not (root / ".github/workflows/ci.yml").exists()
    assert f"existing CI: {name}" in capsys.readouterr().out
    assert required_checks(root) == []


@pytest.mark.parametrize("name", ["claude.yml", None])
def test_init_writes_ci_when_the_only_workflow_is_the_plugins_or_none(
    tmp_path: Path, git_env: None, monkeypatch: pytest.MonkeyPatch, name: str | None
) -> None:
    root = python_repo_with_workflow(tmp_path, git_env, name)
    run_init(root, monkeypatch, "--checks", "actions")
    assert (root / ".github/workflows/ci.yml").exists()
    assert required_checks(root) == ["checks"]


@pytest.mark.parametrize(
    "text",
    [
        "on: pull_request\n",
        "on: [push, pull_request]\n",
        '"on":\n  pull_request:\n    branches: [main]\n',
        "'on':\n  pull_request:\n",
        "on:\n  - push\n  - pull_request\n",
    ],
)
def test_a_workflow_triggered_by_pull_request_runs_on_pull_requests(
    text: str,
) -> None:
    assert setup.runs_on_pull_requests(text)


@pytest.mark.parametrize(
    "text",
    [
        "on: push\n",
        "on: release\n",
        "on:\n  pull_request_target:\n",
        (
            "on: push\njobs:\n  a:\n    steps:\n"
            "      - run: echo ${{ github.event.pull_request.number }}\n"
        ),
        "on: push\n# pull_request: disabled\n",
        "on:\n  push:\n  # pull_request:\n",
        "name: T\njobs:\n  a:\n    runs-on: x\n",
    ],
)
def test_a_workflow_not_triggered_by_pull_request_does_not_run_on_pull_requests(
    text: str,
) -> None:
    assert not setup.runs_on_pull_requests(text)


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("on: {pull_request: {branches: [main]}}\n", True),
        ("on:\n- push\n- pull_request\njobs:\n  a: {}\n", True),
        ("on:\n  push:\n    branches: [main]\n  pull_request:\n", True),
        ("on: push  # pull_request\n", False),
        ("on:\n  workflow_call:\n    inputs:\n      pull_request:\n", False),
        ("on:\n  push:\njobs:\n  pull_request:\n    runs-on: x\n", False),
    ],
)
def test_only_an_event_directly_under_on_counts_as_a_pull_request_trigger(
    text: str, expected: bool
) -> None:
    assert setup.runs_on_pull_requests(text) is expected


def test_init_keeps_a_codeql_workflow_as_ci_and_writes_no_ci_yml(
    tmp_path: Path,
    git_env: None,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    root = python_repo_with_workflow(
        tmp_path, git_env, "codeql.yml", on="[push, pull_request]"
    )
    run_init(root, monkeypatch)
    assert not (root / ".github/workflows/ci.yml").exists()
    assert "existing CI: codeql.yml" in capsys.readouterr().out
    assert required_checks(root) == []


def test_with_ci_installs_ci_yml_beside_the_projects_own_workflow(
    tmp_path: Path,
    git_env: None,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    root = python_repo_with_workflow(tmp_path, git_env, "codeql.yml")
    own = (root / ".github/workflows/codeql.yml").read_text(encoding="utf-8")
    run_init(root, monkeypatch, "--with-ci", "--checks", "actions")
    assert (root / ".github/workflows/ci.yml").exists()
    assert required_checks(root) == setup.UV_CHECKS
    assert (root / ".github/workflows/codeql.yml").read_text("utf-8") == own
    assert "existing CI: codeql.yml" in capsys.readouterr().out


def test_init_writes_ci_when_the_only_workflow_does_not_run_on_pull_requests(
    tmp_path: Path,
    git_env: None,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    root = python_repo_with_workflow(tmp_path, git_env, "publish.yml", on="release")
    run_init(root, monkeypatch, "--checks", "actions")
    assert (root / ".github/workflows/ci.yml").exists()
    assert required_checks(root) == setup.UV_CHECKS
    out = capsys.readouterr().out
    assert "existing workflow, not run on pull requests: publish.yml" in out


def test_init_lists_each_kept_workflow_by_whether_it_runs_on_pull_requests(
    tmp_path: Path,
    git_env: None,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    root = python_repo_with_workflow(tmp_path, git_env, "tests.yml")
    publish = root / ".github/workflows/publish.yml"
    publish.write_text("name: P\non: release\njobs: {}\n", encoding="utf-8")
    run_init(root, monkeypatch)
    out = capsys.readouterr().out
    assert not (root / ".github/workflows/ci.yml").exists()
    assert required_checks(root) == []
    assert "existing CI: tests.yml" in out
    assert "existing workflow, not run on pull requests: publish.yml" in out


def test_a_push_only_ci_yml_is_kept_and_with_ci_refuses_to_replace_it(
    tmp_path: Path,
    git_env: None,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    root = python_repo_with_workflow(tmp_path, git_env, "ci.yml", on="push")
    ci = root / ".github/workflows/ci.yml"
    own = ci.read_text(encoding="utf-8")
    run_init(root, monkeypatch)
    assert ci.read_text(encoding="utf-8") == own
    assert required_checks(root) == []
    assert "not run on pull requests: ci.yml" in capsys.readouterr().out
    (root / ".factory/config.toml").unlink()
    with pytest.raises(SystemExit, match="already exists"):
        run_init(root, monkeypatch, "--with-ci")
    assert ci.read_text(encoding="utf-8") == own
    assert not (root / ".factory/config.toml").exists()


def test_with_ci_refuses_a_project_without_the_uv_defaults_and_writes_nothing(
    tmp_path: Path, git_env: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = fresh_repo(tmp_path, git_env)
    (root / "package.json").write_text("{}\n", encoding="utf-8")
    with pytest.raises(SystemExit, match="needs the uv defaults"):
        run_init(root, monkeypatch, "--with-ci")
    assert not (root / ".factory").exists()
    assert not (root / ".github").exists()


def test_dry_run_lists_ci_yml_and_the_not_on_pull_requests_workflow(
    tmp_path: Path,
    git_env: None,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    root = python_repo_with_workflow(tmp_path, git_env, "publish.yml", on="release")
    run_init(root, monkeypatch, "--dry-run")
    out = capsys.readouterr().out
    assert ".github/workflows/ci.yml" in out
    assert "existing workflow, not run on pull requests: publish.yml" in out
    assert not (root / ".factory").exists()
    assert not (root / ".github/workflows/ci.yml").exists()


def test_dry_run_reports_the_kept_workflow_and_writes_nothing(
    tmp_path: Path,
    git_env: None,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    root = python_repo_with_workflow(tmp_path, git_env, "tests.yml")
    run_init(root, monkeypatch, "--dry-run")
    assert "existing CI: tests.yml" in capsys.readouterr().out
    assert not (root / ".factory").exists()
    assert not (root / ".github/workflows/ci.yml").exists()


# --- the known-risks document: init, upgrade and doctor ----------------------------------

RISK_PARTS = ("Risk", "How", "Limit", "Accepted because", "Decided", "Would close it")


def new_documents(root: Path) -> doctor.Check:
    return next(
        c for c in doctor.run_checks(root, offline=True) if c.name == "new documents"
    )


def old_project(
    tmp_path: Path,
    git_env: None,
    monkeypatch: pytest.MonkeyPatch,
    risks: str = "docs/RISKS.md",
) -> Path:
    """A project set up before the risks document existed."""
    root = fresh_repo(tmp_path, git_env)
    run_init(root, monkeypatch)
    if risks != "docs/RISKS.md":
        cfg = root / ".factory/config.toml"
        cfg.write_text(
            cfg.read_text(encoding="utf-8").replace(
                "[docs]\n", f'[docs]\nrisks = "{risks}"\n', 1
            ),
            encoding="utf-8",
        )
        (root / "docs/RISKS.md").unlink()
    (root / risks).unlink(missing_ok=True)
    return root


def test_init_installs_the_risks_document_and_doctor_is_ok_with_it(
    tmp_path: Path, git_env: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = fresh_repo(tmp_path, git_env)
    run_init(root, monkeypatch)
    text = (root / "docs/RISKS.md").read_text(encoding="utf-8")
    assert "{{" not in text
    assert new_documents(root).status == doctor.OK


def test_the_risks_template_names_the_six_parts_the_command_checks() -> None:
    text = (setup.TEMPLATES / "docs" / "RISKS.md").read_text(encoding="utf-8")
    for part in RISK_PARTS:
        assert f"**{part}:**" in text


def test_a_project_without_the_risks_document_gets_a_warning_not_a_failure(
    tmp_path: Path, git_env: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = old_project(tmp_path, git_env, monkeypatch)
    check = new_documents(root)
    assert check.status == doctor.WARN
    assert "docs/RISKS.md" in check.detail and "gc-factory upgrade" in check.detail
    checks = doctor.run_checks(root, offline=True)
    assert next(c for c in checks if c.name == "documents").status == doctor.OK


def test_upgrade_adds_a_missing_risks_document_and_dry_run_writes_nothing(
    tmp_path: Path,
    git_env: None,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    root = old_project(tmp_path, git_env, monkeypatch)
    capsys.readouterr()
    cli.main(["upgrade", "--dry-run"])
    assert "would add docs/RISKS.md" in capsys.readouterr().out
    assert not (root / "docs/RISKS.md").exists()
    cli.main(["upgrade"])
    assert "added docs/RISKS.md" in capsys.readouterr().out
    template = (setup.TEMPLATES / "docs" / "RISKS.md").read_text(encoding="utf-8")
    assert (root / "docs/RISKS.md").read_text(encoding="utf-8") == template
    cli.main(["upgrade"])
    assert "already up to date" in capsys.readouterr().out


@pytest.mark.parametrize("path", ["docs/RISKS.md", "docs/OPERATING.md"])
def test_upgrade_never_changes_an_existing_added_document(
    tmp_path: Path,
    git_env: None,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    path: str,
) -> None:
    root = fresh_repo(tmp_path, git_env)
    run_init(root, monkeypatch)
    own = b"# Ours\n\n## 1. Ours\n"
    (root / path).write_bytes(own)
    capsys.readouterr()
    cli.main(["upgrade"])
    assert (root / path).read_bytes() == own
    out = capsys.readouterr().out
    assert path not in out and "already up to date" in out


def test_upgrade_adds_only_the_documents_the_convention_gained(
    tmp_path: Path, git_env: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    assert setup.added_doc_paths(config_mod.defaults()) == (
        "docs/RISKS.md",
        "docs/OPERATING.md",
    )
    root = old_project(tmp_path, git_env, monkeypatch)
    (root / "docs/DEFERRED_WORK.md").unlink(missing_ok=True)
    cli.main(["upgrade"])
    assert not (root / "docs/DEFERRED_WORK.md").exists()


def test_upgrade_and_doctor_follow_a_configured_risks_path(
    tmp_path: Path, git_env: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = old_project(tmp_path, git_env, monkeypatch, risks="notes/risks.md")
    assert "notes/risks.md" in new_documents(root).detail
    cli.main(["upgrade"])
    assert (root / "notes/risks.md").is_file()
    assert not (root / "docs/RISKS.md").exists()
    assert new_documents(root).status == doctor.OK


def test_an_added_document_is_rendered_from_its_template(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    template = tmp_path / "RISKS.md"
    template.write_text("# Known risks in {{PROJECT_NAME}}\n", encoding="utf-8")
    notes = tmp_path / "OPERATING.md"
    notes.write_text("# Operating notes\n", encoding="utf-8")
    pairs = [(template, "docs/RISKS.md"), (notes, "docs/OPERATING.md")]
    monkeypatch.setattr(setup, "file_map", lambda *a, **k: pairs)
    root = tmp_path / "project"
    filled = {"{{PROJECT_NAME}}": "Demo"}
    lines = setup.add_documents(root, config_mod.defaults(), filled, dry_run=False)
    assert lines[0] == "added docs/RISKS.md"
    text = (root / "docs/RISKS.md").read_text(encoding="utf-8")
    assert text == "# Known risks in Demo\n"


@pytest.mark.parametrize("dry_run", [True, False])
def test_a_dangling_symlink_at_an_added_document_is_left_alone(
    tmp_path: Path, dry_run: bool
) -> None:
    link = tmp_path / "docs/RISKS.md"
    link.parent.mkdir()
    link.symlink_to(tmp_path / "elsewhere.md")
    lines = setup.add_documents(tmp_path, config_mod.defaults(), {}, dry_run=dry_run)
    assert not [line for line in lines if "docs/RISKS.md" in line]
    assert link.is_symlink() and not (tmp_path / "elsewhere.md").exists()


# --- the operating notes: init, upgrade and doctor ---------------------------------------

NOTES = "docs/OPERATING.md"
IMPORT_LINE = "@docs/OPERATING.md"
PROPOSE = (
    "  then propose moving operating know-how out of CLAUDE.md's project sections into it, "
    'in a Tier C PR of its own (the test is in CLAUDE.md, "Operating notes")'
)
WORKFLOW_RE = re.compile(
    r"<!-- gc-factory:begin workflow -->\n.*?<!-- gc-factory:end workflow -->",
    re.DOTALL,
)


def test_init_installs_the_operating_notes_and_claude_md_imports_them(
    tmp_path: Path, git_env: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = fresh_repo(tmp_path, git_env)
    run_init(root, monkeypatch)
    assert (root / NOTES).is_file()
    workflow = WORKFLOW_RE.search((root / "CLAUDE.md").read_text(encoding="utf-8"))
    assert workflow and IMPORT_LINE in workflow.group(0).splitlines()


def test_the_notes_template_and_claude_mds_subsection_stay_short() -> None:
    notes = (setup.TEMPLATES / "docs" / "OPERATING.md").read_text(encoding="utf-8")
    assert len(notes.split()) < 80
    lines = (setup.TEMPLATES / "CLAUDE.md").read_text(encoding="utf-8").splitlines()
    start = lines.index("### Operating notes")
    assert lines.index("### The human's role") < start
    end = lines.index(IMPORT_LINE)
    assert start < end < lines.index("<!-- gc-factory:end workflow -->")
    assert len(" ".join(lines[start:end]).split()) < 80


def test_upgrade_adds_the_operating_notes_and_their_import_and_keeps_project_sections(
    tmp_path: Path,
    git_env: None,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    root = fresh_repo(tmp_path, git_env)
    run_init(root, monkeypatch)
    (root / NOTES).unlink(missing_ok=True)
    claude = root / "CLAUDE.md"
    old = WORKFLOW_RE.sub(
        lambda _: (
            "<!-- gc-factory:begin workflow -->\n## Workflow\n\nOld rules.\n"
            "<!-- gc-factory:end workflow -->"
        ),
        claude.read_text(encoding="utf-8"),
    ).replace("## Code conventions", "## Code conventions\n\nUse tabs.")
    claude.write_text(old, encoding="utf-8")
    capsys.readouterr()

    cli.main(["upgrade", "--dry-run"])
    assert f"would add {NOTES}" in capsys.readouterr().out.splitlines()
    assert not (root / NOTES).exists()
    assert claude.read_text(encoding="utf-8") == old

    cli.main(["upgrade"])
    out = capsys.readouterr().out.splitlines()
    assert out[out.index(f"added {NOTES}") + 1] == PROPOSE
    template = (setup.TEMPLATES / "docs" / "OPERATING.md").read_text(encoding="utf-8")
    assert (root / NOTES).read_text(encoding="utf-8") == template
    new = claude.read_text(encoding="utf-8")
    workflow = WORKFLOW_RE.search(new)
    assert workflow and IMPORT_LINE in workflow.group(0).splitlines()
    assert setup.BLOCK_RE.sub("", new) == setup.BLOCK_RE.sub("", old)


def test_upgrade_dry_run_proposes_no_move_of_notes_it_has_not_added(
    tmp_path: Path,
    git_env: None,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    root = fresh_repo(tmp_path, git_env)
    run_init(root, monkeypatch)
    (root / NOTES).unlink()
    capsys.readouterr()
    cli.main(["upgrade", "--dry-run"])
    out = capsys.readouterr().out.splitlines()
    assert f"would add {NOTES}" in out
    assert PROPOSE not in out


def test_upgrade_names_existing_notes_that_claude_md_starts_importing(
    tmp_path: Path,
    git_env: None,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    root = fresh_repo(tmp_path, git_env)
    run_init(root, monkeypatch)
    own = b"# Runbook\n\n@docs/deploy.md\n"
    (root / NOTES).write_bytes(own)
    claude = root / "CLAUDE.md"
    claude.write_text(
        WORKFLOW_RE.sub(
            "<!-- gc-factory:begin workflow -->\nOld.\n<!-- gc-factory:end workflow -->",
            claude.read_text(encoding="utf-8"),
        ),
        encoding="utf-8",
    )
    capsys.readouterr()
    for run, verb in ((["--dry-run"], "would keep"), ([], "kept")):
        cli.main(["upgrade", *run])
        assert f"{verb} {setup.KEPT_NOTES}" in capsys.readouterr().out.splitlines()
    assert "docs/OPERATING.md, which CLAUDE.md now imports" in setup.KEPT_NOTES
    assert (root / NOTES).read_bytes() == own
    cli.main(["upgrade"])
    assert capsys.readouterr().out.strip() == "already up to date"


def test_a_project_without_the_operating_notes_gets_a_warning_naming_them(
    tmp_path: Path, git_env: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = fresh_repo(tmp_path, git_env)
    run_init(root, monkeypatch)
    (root / NOTES).unlink(missing_ok=True)
    check = new_documents(root)
    assert check.status == doctor.WARN
    assert NOTES in check.detail and "gc-factory upgrade" in check.detail


FIRST_TEST = "tests/test_project.py"
FIRST_TEST_TEMPLATE = ROOT / "templates" / FIRST_TEST


def init_output(
    root: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    *extra: str,
) -> str:
    run_init(root, monkeypatch, *extra)
    return capsys.readouterr().out


def test_init_writes_a_first_test_into_an_empty_repository(
    tmp_path: Path,
    git_env: None,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    root = fresh_repo(tmp_path, git_env)
    (root / "README.md").write_text("x\n", encoding="utf-8")
    out = init_output(root, monkeypatch, capsys)
    assert (root / FIRST_TEST).is_file()
    assert FIRST_TEST in out


@pytest.mark.parametrize(
    ("existing", "build_file"),
    [
        ("tests/test_parser.py", "pyproject.toml"),
        ("test_cli.py", "pyproject.toml"),
        ("pkg/parser_test.py", "pyproject.toml"),
        ("tests/.keep", "pyproject.toml"),
        ("test/.keep", "pyproject.toml"),
    ],
)
def test_init_writes_no_first_test_when_the_project_has_tests(
    tmp_path: Path,
    git_env: None,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    existing: str,
    build_file: str,
) -> None:
    root = fresh_repo(tmp_path, git_env)
    (root / build_file).write_text("[project]\nname = 'p'\n", encoding="utf-8")
    (root / existing).parent.mkdir(parents=True, exist_ok=True)
    (root / existing).write_text("", encoding="utf-8")
    out = init_output(root, monkeypatch, capsys)
    assert not (root / FIRST_TEST).exists()
    assert FIRST_TEST not in out


def test_init_writes_no_first_test_when_the_project_is_not_python(
    tmp_path: Path,
    git_env: None,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    root = fresh_repo(tmp_path, git_env)
    (root / "package.json").write_text("{}\n", encoding="utf-8")
    init_output(root, monkeypatch, capsys)
    assert not (root / FIRST_TEST).exists()


def test_init_writes_the_first_test_without_the_ci_workflow(
    tmp_path: Path,
    git_env: None,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Local mode's `gc-factory checks` runs the same test command.
    root = fresh_repo(tmp_path, git_env)
    run_init(root, monkeypatch, "--checks", "local")
    assert (root / FIRST_TEST).is_file()


def test_init_never_overwrites_an_existing_first_test(
    tmp_path: Path, git_env: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    # No other test file exists to make has_tests true, so only the no-overwrite rule protects it.
    root = fresh_repo(tmp_path, git_env)
    (root / "pyproject.toml").write_text("[project]\nname = 'p'\n", encoding="utf-8")
    (root / "tests").mkdir()
    (root / FIRST_TEST).write_text("# mine\n", encoding="utf-8")
    run_init(root, monkeypatch)
    assert (root / FIRST_TEST).read_text(encoding="utf-8") == "# mine\n"


def test_dry_run_lists_the_first_test_and_writes_nothing(
    tmp_path: Path,
    git_env: None,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    root = fresh_repo(tmp_path, git_env)
    out = init_output(root, monkeypatch, capsys, "--dry-run")
    assert "would write" in out and FIRST_TEST in out
    assert not (root / "tests").exists()


@pytest.mark.parametrize(
    ("files", "expected"),
    [
        ([], False),
        (["README.md", "src/app.py"], False),
        (["tests/test_a.py"], True),
        (["test/x.txt"], True),
        (["test_cli.py"], True),
        (["pkg/parser_test.py"], True),
        ([".venv/lib/test_x.py"], False),
        ([".claude/worktrees/w/test_x.py"], False),
        ([".git/hooks/test_x.py"], False),
    ],
)
def test_has_tests_finds_test_folders_and_files_outside_tooling_folders(
    tmp_path: Path, files: list[str], expected: bool
) -> None:
    for name in files:
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
    assert setup.has_tests(tmp_path) is expected


def test_file_map_adds_the_first_test_only_when_asked() -> None:
    config = fixture_config()
    targets = [t for _, t in setup.file_map(config, False, python=True)]
    assert FIRST_TEST not in targets
    pairs = setup.file_map(config, False, python=True, first_test=True)
    assert (FIRST_TEST_TEMPLATE, FIRST_TEST) in pairs


def run_template(tmp_path: Path, pyproject: str | None) -> None:
    """Copy the template into a project's tests/ folder and call its one test."""
    import importlib.util

    assert FIRST_TEST_TEMPLATE.is_file()
    (tmp_path / "tests").mkdir()
    if pyproject is not None:
        (tmp_path / "pyproject.toml").write_text(pyproject, encoding="utf-8")
    target = tmp_path / FIRST_TEST
    target.write_text(FIRST_TEST_TEMPLATE.read_text(encoding="utf-8"), encoding="utf-8")
    spec = importlib.util.spec_from_file_location("first_test_copy", target)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.test_pyproject_names_the_project()


def test_the_first_test_passes_when_pyproject_names_the_project(
    tmp_path: Path,
) -> None:
    run_template(tmp_path, "[project]\nname = 'demo'\nversion = '0'\n")


@pytest.mark.parametrize(
    "pyproject",
    [None, "[tool.x]\na = 1\n", "[project]\nversion = '0'\n", "[project]\nname = ''\n"],
)
def test_the_first_test_fails_without_a_project_name(
    tmp_path: Path, pyproject: str | None
) -> None:
    assert FIRST_TEST_TEMPLATE.is_file()
    with pytest.raises((AssertionError, FileNotFoundError, KeyError)):
        run_template(tmp_path, pyproject)


def test_the_first_test_template_imports_only_the_standard_library() -> None:
    imports = re.findall(
        r"^(?:import|from)\s+(\w+)",
        FIRST_TEST_TEMPLATE.read_text(encoding="utf-8"),
        re.MULTILINE,
    )
    assert set(imports) <= {"tomllib", "pathlib", "__future__"}
