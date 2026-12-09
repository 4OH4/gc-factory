"""Tests for `gc-factory protect` and doctor's branch-protection lines (no network).

GitHub is faked at `gh.run`, answering by the endpoint and the `-X` method and recording every
write. The recorded choice comes from a stubbed `config.load_for_gate`, except in the tests
about reading the default branch, which use local git repositories.
"""

from __future__ import annotations

import copy
import json
import subprocess
from pathlib import Path
from typing import Any

import pytest
from gc_factory import config as config_mod
from gc_factory import doctor, gh, protect, tier
from support import OWNER, REPO, fixture_config, git, make_repo

ROOT = Path(__file__).resolve().parents[1]
ADMIN = {"actor_id": 5, "actor_type": "RepositoryRole", "bypass_mode": "always"}
WRITE = {"actor_id": 4, "actor_type": "RepositoryRole", "bypass_mode": "always"}
PULL_REQUEST = {
    "type": "pull_request",
    "parameters": {
        "required_approving_review_count": 0,
        "dismiss_stale_reviews_on_push": False,
        "require_code_owner_review": False,
        "require_last_push_approval": False,
        "required_review_thread_resolution": False,
    },
}
LINEAR = {"type": "required_linear_history"}
RULES = [PULL_REQUEST, {"type": "non_fast_forward"}, {"type": "deletion"}]


def ruleset(**changes: Any) -> dict[str, Any]:
    """A `gc-factory` ruleset that meets the choice `admin_bypass = true`, with changes."""
    full: dict[str, Any] = {
        "id": 7,
        "name": "gc-factory",
        "target": "branch",
        "enforcement": "active",
        "conditions": {"ref_name": {"include": ["~DEFAULT_BRANCH"], "exclude": []}},
        "rules": copy.deepcopy(RULES),
        "bypass_actors": [ADMIN],
    }
    return {**full, **changes}


def without(*types: str) -> list[dict[str, Any]]:
    return [r for r in copy.deepcopy(RULES) if r["type"] not in types]


def result(code: int, out: str = "", err: str = "") -> subprocess.CompletedProcess[str]:
    return subprocess.CompletedProcess(["gh"], code, out, err)


class FakeGitHub:
    """`gh.run` for the repository's settings and rulesets, recording every call."""

    def __init__(self) -> None:
        self.ruleset: dict[str, Any] | None = None
        self.other = {"id": 8, "name": "owners-own"}
        self.private = False
        self.admin = True
        self.delete_branch_on_merge = False
        self.rulesets_error = ""  # a gh error text, such as "gh: Upgrade (HTTP 403)"
        self.calls: list[tuple[str, str, Any]] = []

    @property
    def writes(self) -> list[tuple[str, str, Any]]:
        return [c for c in self.calls if c[0] != "GET"]

    def __call__(
        self, *args: str, input_text: str | None = None
    ) -> subprocess.CompletedProcess[str]:
        assert args[0] == "api", args
        method = args[args.index("-X") + 1] if "-X" in args else "GET"
        path = args[1].removeprefix(f"repos/{REPO}")
        body = json.loads(input_text) if input_text else None
        if "-F" in args:
            body = args[args.index("-F") + 1]
        self.calls.append((method, path, body))
        if method != "GET":
            return result(0, "{}")
        if path == "":
            repo = {
                "default_branch": "main",
                "private": self.private,
                "delete_branch_on_merge": self.delete_branch_on_merge,
                "permissions": {"admin": self.admin},
            }
            return result(0, json.dumps(repo))
        if self.rulesets_error:
            return result(1, "", self.rulesets_error)
        if path.startswith("/rulesets?"):
            listed = [self.other] + ([self.ruleset] if self.ruleset else [])
            return result(
                0, json.dumps([{"id": r["id"], "name": r["name"]} for r in listed])
            )
        if self.ruleset and path == f"/rulesets/{self.ruleset['id']}":
            return result(0, json.dumps(self.ruleset))
        return result(1, "", f"gh: Not Found (HTTP 404) {path}")


@pytest.fixture
def github(monkeypatch: pytest.MonkeyPatch) -> FakeGitHub:
    fake = FakeGitHub()
    monkeypatch.setattr(gh, "run", fake)
    return fake


def choose(monkeypatch: pytest.MonkeyPatch, choice: bool | None) -> None:
    """Stub the gate's config with `[branch_protection] admin_bypass` set, or unset."""
    section = (
        ""
        if choice is None
        else f"[branch_protection]\nadmin_bypass = {str(choice).lower()}\n"
    )
    text = f'[project]\nrepo = "{REPO}"\nowner = "{OWNER}"\n\n{section}'
    config = config_mod.parse(text, "stub.toml")
    monkeypatch.setattr(config_mod, "load_for_gate", lambda cwd=None: config)


@pytest.fixture
def cli(capsys: pytest.CaptureFixture[str]) -> Any:
    """Run `gc-factory protect <argv>`: returns (exit code, everything it printed)."""

    def run(*argv: str) -> tuple[int, str]:
        code: Any = 0
        try:
            protect.main(list(argv))
        except SystemExit as err:
            code = err.code
            if isinstance(code, str):
                print(code)
                code = 1
        captured = capsys.readouterr()
        return code or 0, (captured.out + captured.err).lower()

    return run


def check(name: str) -> doctor.Check:
    checks = doctor.check_protection(fixture_config())
    return next(c for c in checks if c.name == name)


# --- creating ------------------------------------------------------------------------------


def test_creates_the_ruleset_with_the_admin_bypass_and_turns_on_auto_delete(
    github: FakeGitHub, monkeypatch: pytest.MonkeyPatch, cli: Any
) -> None:
    choose(monkeypatch, True)
    code, out = cli()
    assert code == 0
    [(_, _, body)] = [c for c in github.writes if c[:2] == ("POST", "/rulesets")]
    assert (body["name"], body["target"], body["enforcement"]) == (
        "gc-factory",
        "branch",
        "active",
    )
    assert body["conditions"] == {
        "ref_name": {"include": ["~DEFAULT_BRANCH"], "exclude": []}
    }
    assert {r["type"] for r in body["rules"]} == {
        "pull_request",
        "non_fast_forward",
        "deletion",
    }
    pull = next(r for r in body["rules"] if r["type"] == "pull_request")
    assert pull["parameters"]["required_approving_review_count"] == 0
    assert body["bypass_actors"] == [ADMIN]
    assert ("PATCH", "", "delete_branch_on_merge=true") in github.writes
    assert "branch protection" in out and "delete head branches" in out


def test_a_recorded_no_bypass_creates_a_ruleset_with_no_bypass_actors(
    github: FakeGitHub, monkeypatch: pytest.MonkeyPatch, cli: Any
) -> None:
    choose(monkeypatch, False)
    cli()
    [(_, _, body)] = [c for c in github.writes if c[:2] == ("POST", "/rulesets")]
    assert body["bypass_actors"] == []


def test_an_unset_choice_is_refused_when_applying_and_means_no_bypass_in_a_dry_run(
    github: FakeGitHub, monkeypatch: pytest.MonkeyPatch, cli: Any
) -> None:
    choose(monkeypatch, None)
    code, out = cli()
    assert code == 1 and "recorded" in out
    assert github.writes == []
    code, out = cli("--dry-run")
    assert code == 0 and "would" in out
    assert github.writes == []


# --- the choice is read from the default branch --------------------------------------------


@pytest.fixture
def gate_repo(
    tmp_path: Path,
    git_env: None,
    github: FakeGitHub,
    monkeypatch: pytest.MonkeyPatch,
) -> Path:
    """A clone of a local bare origin whose slug reads as REPO; GitHub's default is main."""
    monkeypatch.setenv("GIT_ALLOW_PROTOCOL", "file")
    monkeypatch.setattr(config_mod, "detect_repo", lambda cwd=None: REPO)
    root = make_repo(tmp_path)
    monkeypatch.chdir(root)
    monkeypatch.setattr(tier, "_CONFIG", None)
    return root


def write_config(root: Path, bypass: str | None, **project: str) -> None:
    section = (
        "" if bypass is None else f"[branch_protection]\nadmin_bypass = {bypass}\n"
    )
    extra = "".join(f'{k} = "{v}"\n' for k, v in project.items())
    text = f'[project]\nrepo = "{REPO}"\nowner = "{OWNER}"\n{extra}\n{section}'
    (root / ".factory").mkdir(exist_ok=True)
    (root / ".factory" / "config.toml").write_text(text, encoding="utf-8")


def commit_config(root: Path, bypass: str | None) -> None:
    write_config(root, bypass)
    git("add", ".factory/config.toml", cwd=root)
    git("commit", "--quiet", "-m", "config", cwd=root)
    git("push", "--quiet", "origin", "HEAD:main", cwd=root)


def test_the_working_trees_choice_and_branch_name_never_replace_the_default_branchs(
    gate_repo: Path, github: FakeGitHub, cli: Any
) -> None:
    commit_config(gate_repo, None)
    write_config(gate_repo, "true", default_branch="nope")
    code, out = cli()
    assert code == 1 and "recorded" in out and github.writes == []

    commit_config(gate_repo, "false")
    write_config(gate_repo, "true", default_branch="nope")
    github.ruleset = (
        ruleset()
    )  # has the admin bypass the default branch's config refuses
    found = check("branch protection")
    assert found.status == doctor.FAIL and "RepositoryRole 5" in found.detail
    cli()
    [(_, path, body)] = [c for c in github.writes if c[0] == "PUT"]
    assert path == "/rulesets/7" and body["bypass_actors"] == []


@pytest.mark.parametrize("dry_run", [[], ["--dry-run"]])
def test_an_unreadable_default_branch_stops_both_commands_without_a_fallback(
    gate_repo: Path, github: FakeGitHub, tmp_path: Path, cli: Any, dry_run: list[str]
) -> None:
    write_config(gate_repo, "true")
    git("remote", "set-url", "origin", str(tmp_path / "gone.git"), cwd=gate_repo)
    git("update-ref", "-d", "refs/remotes/origin/main", cwd=gate_repo)
    code, out = cli(*dry_run)
    assert code == 1 and "can't read the default branch" in out
    assert github.writes == []
    found = check("branch protection")
    assert (
        found.status == doctor.FAIL and "can't read the default branch" in found.detail
    )


def test_a_default_branch_with_no_config_uses_the_working_trees_and_says_so(
    gate_repo: Path, github: FakeGitHub, cli: Any
) -> None:
    write_config(gate_repo, "true")
    code, out = cli()
    assert code == 0 and "working tree" in out
    [(_, _, body)] = [c for c in github.writes if c[:2] == ("POST", "/rulesets")]
    assert body["bypass_actors"] == [ADMIN]


def test_a_working_tree_for_another_repository_stops_without_a_traceback(
    gate_repo: Path, github: FakeGitHub, monkeypatch: pytest.MonkeyPatch, cli: Any
) -> None:
    write_config(gate_repo, "true")
    monkeypatch.setattr(config_mod, "detect_repo", lambda cwd=None: "other/repo")
    code, out = cli()
    assert code == 1 and "other/repo" in out and github.writes == []
    found = check("branch protection")
    assert found.status == doctor.FAIL and "other/repo" in found.detail


# --- dry runs, no-ops and tightening -------------------------------------------------------


@pytest.mark.parametrize("weak", [False, True])
def test_a_dry_run_says_would_and_makes_no_write(
    github: FakeGitHub, monkeypatch: pytest.MonkeyPatch, cli: Any, weak: bool
) -> None:
    choose(monkeypatch, True)
    github.ruleset = ruleset(enforcement="disabled") if weak else None
    code, out = cli("--dry-run")
    assert code == 0 and "would" in out and "(dry run: nothing changed)" in out
    assert github.writes == []


def test_settings_already_in_place_are_reported_and_not_written(
    github: FakeGitHub, monkeypatch: pytest.MonkeyPatch, cli: Any
) -> None:
    choose(monkeypatch, True)
    github.ruleset = ruleset()
    github.delete_branch_on_merge = True
    code, out = cli()
    assert code == 0 and "in place" in out and github.writes == []


def test_a_ruleset_with_no_bypass_meets_a_choice_that_allows_one(
    github: FakeGitHub, monkeypatch: pytest.MonkeyPatch, cli: Any
) -> None:
    choose(monkeypatch, True)
    github.ruleset = ruleset(bypass_actors=[])
    github.delete_branch_on_merge = True
    cli()
    assert github.writes == []
    assert check("branch protection").status == doctor.OK


def test_tightening_sends_one_put_that_keeps_the_owners_rules_and_stricter_values(
    github: FakeGitHub, monkeypatch: pytest.MonkeyPatch, cli: Any
) -> None:
    choose(monkeypatch, True)
    strict = copy.deepcopy(PULL_REQUEST)
    strict["parameters"]["required_approving_review_count"] = 1
    github.ruleset = ruleset(
        enforcement="disabled",
        rules=[strict, {"type": "non_fast_forward"}, LINEAR],
    )
    github.delete_branch_on_merge = True
    cli()
    [(method, path, body)] = github.writes
    assert (method, path) == ("PUT", "/rulesets/7")
    types = [r["type"] for r in body["rules"]]
    assert body["enforcement"] == "active"
    assert "deletion" in types and "required_linear_history" in types
    pull = next(r for r in body["rules"] if r["type"] == "pull_request")
    assert pull["parameters"]["required_approving_review_count"] == 1


def test_tightening_puts_the_default_branch_back_into_the_rulesets_scope(
    github: FakeGitHub, monkeypatch: pytest.MonkeyPatch, cli: Any
) -> None:
    choose(monkeypatch, True)
    github.ruleset = ruleset(
        conditions={"ref_name": {"include": [], "exclude": ["~DEFAULT_BRANCH"]}}
    )
    github.delete_branch_on_merge = True
    cli()
    [(_, _, body)] = github.writes
    assert body["conditions"]["ref_name"] == {
        "include": ["~DEFAULT_BRANCH"],
        "exclude": [],
    }


def test_a_bypass_the_choice_doesnt_allow_fails_doctor_and_is_removed_by_protect(
    github: FakeGitHub, monkeypatch: pytest.MonkeyPatch, cli: Any
) -> None:
    choose(monkeypatch, True)
    github.ruleset = ruleset(bypass_actors=[ADMIN, WRITE])
    github.delete_branch_on_merge = True
    found = check("branch protection")
    assert found.status == doctor.FAIL and "RepositoryRole 4" in found.detail
    cli()
    [(_, _, body)] = github.writes
    assert body["bypass_actors"] == [ADMIN]


# --- what protect never does ---------------------------------------------------------------

STARTS: dict[str, dict[str, Any]] = {
    "none": {"ruleset": None, "auto": False},
    "weak": {"ruleset": ruleset(enforcement="disabled", rules=[LINEAR]), "auto": False},
    "strict": {"ruleset": ruleset(bypass_actors=[WRITE]), "auto": True},
}


@pytest.mark.parametrize("start", STARTS)
@pytest.mark.parametrize("choice", [True, False, None])
def test_no_run_deletes_loosens_or_touches_anything_else(
    github: FakeGitHub,
    monkeypatch: pytest.MonkeyPatch,
    cli: Any,
    start: str,
    choice: bool | None,
) -> None:
    choose(monkeypatch, choice)
    github.ruleset = copy.deepcopy(STARTS[start]["ruleset"])
    github.delete_branch_on_merge = STARTS[start]["auto"]
    cli()
    cli("--dry-run")
    for method, path, body in github.writes:
        assert method in {"POST", "PUT", "PATCH"}
        assert path in {"", "/rulesets", "/rulesets/7"}  # never the owner's ruleset 8
        if method == "PATCH":
            assert body == "delete_branch_on_merge=true"
        if method == "PUT":
            assert {"required_linear_history"} & {r["type"] for r in body["rules"]} == (
                {"required_linear_history"} if start == "weak" else set()
            )
        if method != "GET" and isinstance(body, dict):
            assert ADMIN not in body["bypass_actors"] or choice is True


def test_tightened_never_adds_a_bypass_or_lowers_a_parameter() -> None:
    original = ruleset(bypass_actors=[])
    assert protect.tightened(original, True)["bypass_actors"] == []
    strict = copy.deepcopy(PULL_REQUEST)
    strict["parameters"]["required_approving_review_count"] = 2
    body = protect.tightened(ruleset(rules=[strict]), False)
    pull = next(r for r in body["rules"] if r["type"] == "pull_request")
    assert pull["parameters"]["required_approving_review_count"] == 2
    assert body["bypass_actors"] == []


def test_protect_has_no_option_but_dry_run(
    capsys: pytest.CaptureFixture[str],
) -> None:
    with pytest.raises(SystemExit):
        protect.main(["--help"])
    words = (
        capsys.readouterr().out.replace(",", " ").replace("[", " ").replace("]", " ")
    )
    options = {
        w
        for w in words.split()
        if w.startswith("-") and w[1:2].isalpha() or w.startswith("--")
    }
    assert options == {"-h", "--help", "--dry-run"}


# --- failures and plans without protection -------------------------------------------------


def test_a_private_repository_without_rulesets_still_gets_auto_delete(
    github: FakeGitHub, monkeypatch: pytest.MonkeyPatch, cli: Any
) -> None:
    choose(monkeypatch, True)
    github.private = True
    github.rulesets_error = "gh: Upgrade to GitHub Pro (HTTP 403)"
    code, out = cli()
    assert code == 0 and "not available" in out and "plan" in out
    assert github.writes == [("PATCH", "", "delete_branch_on_merge=true")]
    found = check("branch protection")
    assert found.status == doctor.WARN and "plan" in found.detail.lower()


def test_an_account_without_admin_rights_is_told_an_admin_must_run_it(
    github: FakeGitHub, monkeypatch: pytest.MonkeyPatch, cli: Any
) -> None:
    choose(monkeypatch, True)
    github.admin = False
    code, out = cli()
    assert code == 1 and "admin" in out and github.writes == []


# --- doctor ---------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("choice", "existing", "status", "words"),
    [
        (False, None, doctor.FAIL, "gc-factory protect"),
        (None, None, doctor.WARN, "admin_bypass"),
        (None, ruleset(), doctor.FAIL, "admin_bypass"),
        (True, ruleset(enforcement="disabled"), doctor.FAIL, "enforcement"),
    ],
)
def test_doctor_judges_the_ruleset_against_the_recorded_choice(
    github: FakeGitHub,
    monkeypatch: pytest.MonkeyPatch,
    choice: bool | None,
    existing: dict[str, Any] | None,
    status: str,
    words: str,
) -> None:
    choose(monkeypatch, choice)
    github.ruleset = existing
    found = check("branch protection")
    assert found.status == status and words in found.detail
    if choice is None and existing:  # the config PR comes before the owner's run
        assert found.detail.index("admin_bypass") < found.detail.index(
            "gc-factory protect"
        )


def test_doctor_reports_auto_delete_and_skips_both_lines_offline(
    github: FakeGitHub, monkeypatch: pytest.MonkeyPatch
) -> None:
    choose(monkeypatch, True)
    assert check("delete head branches").status == doctor.WARN
    github.delete_branch_on_merge = True
    assert check("delete head branches").status == doctor.OK
    names = [c.name for c in doctor.run_checks(ROOT, offline=True)]
    assert names and "branch protection" not in names
    assert "delete head branches" not in names


# --- the worker's additions ----------------------------------------------------------------


def test_a_403_on_a_public_repositorys_rulesets_stops_without_a_write(
    github: FakeGitHub, monkeypatch: pytest.MonkeyPatch, cli: Any
) -> None:
    choose(monkeypatch, True)
    github.rulesets_error = "gh: Resource not accessible by integration (HTTP 403)"
    code, out = cli()
    assert code == 1 and "admin" in out and "not available" not in out
    assert github.writes == []
    assert check("branch protection").status == doctor.WARN


def test_an_exclusion_beside_the_default_branch_falls_short_and_is_emptied(
    github: FakeGitHub, monkeypatch: pytest.MonkeyPatch, cli: Any
) -> None:
    choose(monkeypatch, True)
    scope = {"ref_name": {"include": ["~DEFAULT_BRANCH"], "exclude": ["refs/heads/x"]}}
    github.ruleset = ruleset(conditions=scope)
    github.delete_branch_on_merge = True
    found = check("branch protection")
    assert found.status == doctor.FAIL and "refs/heads/x" in found.detail
    cli()
    [(_, _, body)] = github.writes
    assert body["conditions"]["ref_name"]["exclude"] == []


def test_a_failed_write_exits_1_and_names_the_failure(
    github: FakeGitHub, monkeypatch: pytest.MonkeyPatch, cli: Any
) -> None:
    choose(monkeypatch, True)

    def refuse_post(*args: str, input_text: str | None = None) -> Any:
        if "POST" in args:
            return result(1, "", "gh: Validation Failed (HTTP 422)")
        return github(*args, input_text=input_text)

    monkeypatch.setattr(gh, "run", refuse_post)
    code, out = cli()
    assert code == 1 and "failed to create" in out and "http 422" in out


# --- the target, and each shortfall from an otherwise compliant ruleset -------------------


def test_a_non_branch_target_fails_doctor_and_is_left_to_the_owner(
    github: FakeGitHub, monkeypatch: pytest.MonkeyPatch, cli: Any
) -> None:
    choose(monkeypatch, True)
    github.ruleset = ruleset(target="tag")
    github.delete_branch_on_merge = True
    found = check("branch protection")
    assert found.status == doctor.FAIL and "targets tag" in found.detail
    code, out = cli("--dry-run")
    assert code == 0 and "targets tag" in out and "the owner retargets" in out
    assert github.writes == []
    code, out = cli()
    assert code == 1 and "targets tag" in out and github.writes == []
    github.delete_branch_on_merge = False  # the other setting is still turned on
    code, out = cli()
    assert code == 1 and github.writes == [("PATCH", "", "delete_branch_on_merge=true")]


def test_a_missing_rule_alone_fails_doctor_and_protect_adds_it(
    github: FakeGitHub, monkeypatch: pytest.MonkeyPatch, cli: Any
) -> None:
    choose(monkeypatch, True)
    github.ruleset = ruleset(rules=without("deletion"))
    github.delete_branch_on_merge = True
    found = check("branch protection")
    assert found.status == doctor.FAIL and "no deletion rule" in found.detail
    cli()
    [(method, _, body)] = github.writes
    assert method == "PUT" and "deletion" in {r["type"] for r in body["rules"]}


def test_a_scope_without_the_default_branch_alone_fails_doctor_and_protect_adds_it(
    github: FakeGitHub, monkeypatch: pytest.MonkeyPatch, cli: Any
) -> None:
    choose(monkeypatch, True)
    scope = {"ref_name": {"include": ["refs/heads/main"], "exclude": []}}
    github.ruleset = ruleset(conditions=scope)
    github.delete_branch_on_merge = True
    found = check("branch protection")
    assert found.status == doctor.FAIL
    assert "doesn't include ~DEFAULT_BRANCH" in found.detail
    cli()
    [(_, _, body)] = github.writes
    assert body["conditions"]["ref_name"]["include"] == [
        "refs/heads/main",
        "~DEFAULT_BRANCH",
    ]


def test_an_unset_choice_plans_no_bypass_in_a_dry_run(
    github: FakeGitHub, monkeypatch: pytest.MonkeyPatch, cli: Any
) -> None:
    choose(monkeypatch, None)
    github.delete_branch_on_merge = True
    code, out = cli("--dry-run")
    assert code == 0 and "would create ruleset gc-factory" in out
    assert "no bypass)" in out and "admin bypass" not in out
    github.ruleset = ruleset()  # the admin bypass falls short of an unset choice
    code, out = cli("--dry-run")
    assert code == 0 and "would tighten" in out and "repositoryrole 5" in out
    assert github.writes == []
