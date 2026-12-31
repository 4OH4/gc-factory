"""`gc-factory init --checks`, and the `merge check` and `actions minutes` lines of doctor."""

from __future__ import annotations

import json
import subprocess
import tomllib
from pathlib import Path
from typing import Any

import pytest
from gc_factory import cli, doctor, gh, setup
from support import fixture_config, git

WORKFLOWS = setup.TEMPLATES / "github" / "workflows"
CI = ".github/workflows/ci.yml"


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


def init(root: Path, monkeypatch: pytest.MonkeyPatch, *extra: str) -> dict[str, Any]:
    monkeypatch.chdir(root)
    cli.main(["init", "--owner", "example-owner", "--name", "Fresh", *extra])
    text = (root / ".factory/config.toml").read_text(encoding="utf-8")
    return tomllib.loads(text)


@pytest.mark.parametrize(
    ("flags", "where", "template", "required"),
    [
        ([], "local", "ci-local.yml", []),
        (["--checks", "local"], "local", "ci-local.yml", []),
        (["--checks", "actions"], "actions", "ci.yml", ["checks"]),
    ],
)
def test_init_writes_where_the_matching_workflow_and_required(
    tmp_path: Path,
    git_env: None,
    monkeypatch: pytest.MonkeyPatch,
    flags: list[str],
    where: str,
    template: str,
    required: list[str],
) -> None:
    root = fresh_repo(tmp_path, git_env)
    data = init(root, monkeypatch, *flags)
    assert data["checks"]["where"] == where
    assert data["checks"]["required"] == required
    installed = (root / CI).read_text(encoding="utf-8")
    expected = setup.render(
        (WORKFLOWS / template).read_text(encoding="utf-8"),
        {"{{DEFAULT_BRANCH}}": "main"},
    )
    other = "ci.yml" if template == "ci-local.yml" else "ci-local.yml"
    other_text = setup.render(
        (WORKFLOWS / other).read_text(encoding="utf-8"), {"{{DEFAULT_BRANCH}}": "main"}
    )
    assert installed == expected
    assert installed != other_text
    assert not setup.PLACEHOLDER_RE.findall(installed)


def test_init_prints_the_choice(
    tmp_path: Path,
    git_env: None,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    root = fresh_repo(tmp_path, git_env)
    init(root, monkeypatch)
    assert "checks: local" in capsys.readouterr().out


def test_init_keeps_a_projects_own_workflow_and_still_writes_where(
    tmp_path: Path, git_env: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = fresh_repo(tmp_path, git_env)
    flows = root / ".github" / "workflows"
    flows.mkdir(parents=True)
    (flows / "tests.yml").write_text(
        "name: tests\non:\n  pull_request:\n", encoding="utf-8"
    )
    data = init(root, monkeypatch, "--checks", "actions")
    assert data["checks"]["where"] == "actions"
    assert data["checks"]["required"] == []
    assert not (root / CI).exists()


def test_init_refuses_an_unknown_mode_and_names_the_two_values(
    tmp_path: Path,
    git_env: None,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    root = fresh_repo(tmp_path, git_env)
    with pytest.raises(SystemExit) as caught:
        init(root, monkeypatch, "--checks", "remote")
    assert caught.value.code == 2
    err = capsys.readouterr().err
    assert "local" in err and "actions" in err


def check_for(config: Any) -> doctor.Check:
    (check,) = doctor.check_merge_check(config)
    assert check.name == "merge check"
    return check


@pytest.mark.parametrize("empty", ["lint", "test"])
def test_merge_check_fails_in_local_mode_without_a_lint_or_test_command(
    empty: str,
) -> None:
    values = {"checks__lint": "ruff check", "checks__test": "pytest"}
    values[f"checks__{empty}"] = ""
    check = check_for(fixture_config(checks__where="local", **values))
    assert check.status == doctor.FAIL
    assert empty in check.detail


@pytest.mark.parametrize("where", ["local", "actions"])
def test_merge_check_is_ok_and_names_the_mode(where: str) -> None:
    config = fixture_config(
        checks__where=where, checks__lint="ruff check", checks__test="pytest"
    )
    check = check_for(config)
    assert check.status == doctor.OK
    assert check.detail.startswith(where)


def job(seconds: int | None) -> dict[str, str | None]:
    if seconds is None:
        return {"started_at": None, "completed_at": None}
    return {
        "started_at": "2026-01-01T00:00:00Z",
        "completed_at": f"2026-01-01T00:{seconds // 60:02d}:{seconds % 60:02d}Z",
    }


def run_for(
    branch: str | None, *seconds: int | None, prs: list[int] | None = None
) -> dict[str, Any]:
    """A run on `branch`; `pull_requests` is empty unless `prs` names open PRs, as for a merged PR."""
    return {
        "head_branch": branch,
        "pull_requests": [{"number": n} for n in prs or []],
        "jobs": [job(s) for s in seconds],
    }


def test_estimate_rounds_each_job_up_and_scales_by_runs_per_pr() -> None:
    branches = ("task-1-a", "task-1-a", "task-2-b", "task-2-b")
    runs = [run_for(b, 61, 30) for b in branches]  # 2 + 1 = 3 minutes a run
    assert doctor.estimate_minutes(runs) == (6, 90)


def test_estimate_bills_nothing_for_a_job_with_no_start_time() -> None:
    assert doctor.estimate_minutes([run_for("task-1-a", None, 60)]) == (1, 30)


def test_estimate_is_the_mean_number_of_runs_per_branch() -> None:
    branches = ["task-1-a"] + ["task-2-b"] * 2 + ["task-3-c"] * 3
    assert doctor.estimate_minutes([run_for(b, 60) for b in branches]) == (2, 30)


def test_estimate_counts_a_merged_prs_runs_whether_or_not_pull_requests_is_filled() -> (
    None
):
    runs = [run_for("task-1-a", 60, prs=[1]), run_for("task-1-a", 60)]
    assert doctor.estimate_minutes(runs) == (2, 30)


@pytest.mark.parametrize("missing", [None, ""])
def test_estimate_leaves_runs_with_no_branch_out_of_the_per_pr_count(
    missing: str | None,
) -> None:
    runs = [run_for("task-1-a", 60), run_for(missing, 60), run_for(missing, 60)]
    assert doctor.estimate_minutes(runs) == (1, 30)


def test_estimate_tolerates_a_run_with_no_head_branch_key() -> None:
    bare = {"jobs": [job(60)]}
    assert doctor.estimate_minutes([run_for("task-1-a", 60), bare]) == (1, 30)


REPO = fixture_config().repo


def fake_github(
    monkeypatch: pytest.MonkeyPatch,
    runs: list[dict[str, Any]] | None,
    private: bool = True,
    fail_runs: bool = False,
) -> list[str]:
    """Fake `gh.run`, matching exact paths: `repos/<repo>`, `actions/runs...` and `actions/runs/<id>/jobs`."""
    calls: list[str] = []
    by_id = {r["id"]: r for r in runs or []}

    def reply(args: tuple[str, ...], out: Any, code: int = 0) -> Any:
        err = "boom" if code else ""
        return subprocess.CompletedProcess(["gh", *args], code, json.dumps(out), err)

    def fake(*args: str, **_: Any) -> Any:
        path = next(a for a in args if a.startswith("repos/"))
        calls.append(path)
        base, _, query = path.partition("?")
        parts = base.split("/")  # repos, owner, name, ...
        if base == f"repos/{REPO}/labels":
            return reply(args, [[]])
        if base == f"repos/{REPO}":
            return reply(args, {"private": private})
        if base == f"repos/{REPO}/actions/runs":
            assert "event=pull_request" in query and "status=completed" in query
            if fail_runs:
                return reply(args, {}, 1)
            return reply(args, {"workflow_runs": list(by_id.values())})
        if parts[3:5] == ["actions", "runs"] and parts[-1] == "jobs":
            return reply(args, {"jobs": by_id[int(parts[5])]["jobs"]})
        raise AssertionError(f"unexpected gh call: {path}")

    monkeypatch.setattr(gh, "run", fake)
    return calls


def numbered(runs: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [{**r, "id": 100 + i} for i, r in enumerate(runs)]


def minutes_line(config: Any) -> list[doctor.Check]:
    return [c for c in doctor.check_actions_minutes(config)]


def actions_config(where: str = "actions") -> Any:
    return fixture_config(checks__where=where)


def test_actions_minutes_warns_with_the_estimate_from_recent_runs(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    runs = numbered(
        [run_for(b, 61, 30) for b in ("task-1-a", "task-1-a", "task-2-b", "task-2-b")]
    )
    fake_github(monkeypatch, runs)
    (check,) = minutes_line(actions_config())
    assert check.name == "actions minutes"
    assert check.status == doctor.WARN
    assert "about 6 billed minutes per merged PR" in check.detail
    assert "about 90 a month" in check.detail
    assert 'where = "local"' in check.detail


def test_actions_minutes_gives_the_rule_of_thumb_when_there_are_no_runs(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fake_github(monkeypatch, [])
    (check,) = minutes_line(actions_config())
    assert check.status == doctor.WARN
    assert doctor.ROUGH_MINUTES_PER_PR in check.detail
    assert "rule of thumb" in check.detail


def test_actions_minutes_warns_when_github_cannot_be_read(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fake_github(monkeypatch, [], fail_runs=True)
    (check,) = minutes_line(actions_config())
    assert check.status == doctor.WARN
    assert check.detail.startswith("can't estimate:")


@pytest.mark.parametrize(("where", "private"), [("actions", False), ("local", True)])
def test_no_actions_minutes_line_for_a_public_repository_or_local_mode(
    monkeypatch: pytest.MonkeyPatch, where: str, private: bool
) -> None:
    fake_github(monkeypatch, numbered([run_for("task-1-a", 60)]), private=private)
    assert minutes_line(actions_config(where)) == []


def test_check_github_includes_the_line_and_offline_skips_it(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    config = actions_config()
    fake_github(monkeypatch, numbered([run_for("task-1-a", 60)]))
    monkeypatch.setattr(doctor, "check_protection", lambda config: [])
    assert "actions minutes" in [c.name for c in doctor.check_github(config)]

    def no_network(*args: str, **kwargs: Any) -> Any:
        raise AssertionError("offline doctor called gh")

    monkeypatch.setattr(gh, "run", no_network)
    names = [c.name for c in doctor.run_checks(tmp_path, offline=True)]
    assert "actions minutes" not in names


def test_merge_check_does_not_count_an_unfilled_placeholder_as_a_command() -> None:
    config = fixture_config(
        checks__where="local", checks__lint="{{COMMAND_LINT}}", checks__test="pytest"
    )
    check = check_for(config)
    assert check.status == doctor.FAIL
    assert "lint" in check.detail


def test_offline_doctor_includes_the_merge_check_line(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(doctor, "check_config", lambda root: (fixture_config(), []))
    assert "merge check" in [c.name for c in doctor.run_checks(tmp_path, offline=True)]


def test_actions_minutes_warns_rather_than_exiting_when_gh_times_out(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def slow(*args: str, **kwargs: Any) -> Any:
        raise SystemExit("timed out after 60s: gh api repos/x")

    monkeypatch.setattr(gh, "run", slow)
    (check,) = minutes_line(actions_config())
    assert check.status == doctor.WARN
    assert check.detail.startswith("can't estimate:")


def kept_config(root: Path, where: str | None) -> bytes:
    """A Python repository holding a config, as `init` finds it on a second run."""
    (root / "pyproject.toml").write_text("[project]\nname = 'x'\n", encoding="utf-8")
    text = '[project]\nowner = "example-owner"\n'
    if where is not None:
        text += f'\n[checks]\nwhere = "{where}"\n'
    path = root / ".factory" / "config.toml"
    path.parent.mkdir()
    path.write_text(text, encoding="utf-8")
    return path.read_bytes()


def snapshot(root: Path) -> dict[str, bytes]:
    return {
        str(p.relative_to(root)): p.read_bytes()
        for p in sorted(root.rglob("*"))
        if p.is_file() and ".git" not in p.relative_to(root).parts
    }


@pytest.mark.parametrize(
    ("where", "template", "note"),
    [(None, "ci.yml", "checks: actions"), ("local", "ci-local.yml", "checks: local")],
)
def test_init_follows_a_kept_configs_mode_when_checks_is_not_given(
    tmp_path: Path,
    git_env: None,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    where: str | None,
    template: str,
    note: str,
) -> None:
    root = fresh_repo(tmp_path, git_env)
    before = kept_config(root, where)
    init(root, monkeypatch)
    out = capsys.readouterr().out
    (line,) = [ln for ln in out.splitlines() if ln.startswith("checks:")]
    assert line.startswith(note)
    assert "(from the kept .factory/config.toml)" in line
    expected = setup.render(
        (WORKFLOWS / template).read_text(encoding="utf-8"),
        {"{{DEFAULT_BRANCH}}": "main"},
    )
    assert (root / CI).read_text(encoding="utf-8") == expected
    assert (root / ".factory/config.toml").read_bytes() == before


def test_init_refuses_a_checks_that_disagrees_with_a_kept_config_and_writes_nothing(
    tmp_path: Path,
    git_env: None,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    root = fresh_repo(tmp_path, git_env)
    kept_config(root, None)
    before = snapshot(root)
    with pytest.raises(SystemExit) as caught:
        init(root, monkeypatch, "--checks", "local")
    assert caught.value.code not in (0, None)
    message = str(caught.value.code) + capsys.readouterr().err
    assert (
        '--checks local: the kept .factory/config.toml has [checks] where = "actions"'
        in message
    )
    assert snapshot(root) == before


def test_init_accepts_a_checks_that_matches_a_kept_config(
    tmp_path: Path, git_env: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = fresh_repo(tmp_path, git_env)
    kept_config(root, None)
    init(root, monkeypatch, "--checks", "actions")
    assert (root / CI).exists()


def test_init_prints_the_gitignore_line_before_the_checks_line(
    tmp_path: Path,
    git_env: None,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    root = fresh_repo(tmp_path, git_env)
    init(root, monkeypatch)
    lines = capsys.readouterr().out.splitlines()
    ignore = next(i for i, ln in enumerate(lines) if ln.startswith("  .gitignore:"))
    checks = next(i for i, ln in enumerate(lines) if ln.startswith("checks:"))
    assert checks == ignore + 1
    assert lines[ignore - 1].startswith("  ")  # the last written file


def test_estimate_counts_one_run_per_pr_when_no_run_names_a_branch() -> None:
    runs = [run_for(None, 90) for _ in range(3)]
    assert doctor.estimate_minutes(runs) == (2, 60)


def test_init_without_a_kept_config_prints_no_kept_config_note(
    tmp_path: Path,
    git_env: None,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    init(fresh_repo(tmp_path, git_env), monkeypatch)
    (line,) = [
        ln for ln in capsys.readouterr().out.splitlines() if ln.startswith("checks:")
    ]
    assert "(from the kept .factory/config.toml)" not in line


def crons(root: Path) -> list[str]:
    lines = (root / CI).read_text(encoding="utf-8").splitlines()
    return [line.strip() for line in lines if line.strip().startswith("- cron:")]


def files_in(root: Path) -> list[Path]:
    return sorted(p for p in root.rglob("*") if ".git" not in p.parts)


def keep_weekly_config(root: Path) -> None:
    (root / ".factory").mkdir()
    (root / ".factory/config.toml").write_text(
        '[project]\nrepo = "example-owner/fresh"\nowner = "example-owner"\n\n'
        '[checks]\nwhere = "local"\nscheduled_run = "weekly"\n',
        encoding="utf-8",
    )


@pytest.mark.parametrize(
    ("flags", "value", "cron", "said"),
    [
        ([], None, "17 3 * * *", "nightly"),
        (["--scheduled-run", "daily"], None, "17 3 * * *", "nightly"),
        (["--scheduled-run", "weekly"], "weekly", "17 3 * * 1", "weekly"),
        (["--scheduled-run", "none"], "none", None, "not at all"),
    ],
)
def test_init_writes_the_schedule_and_installs_the_matching_workflow(
    tmp_path: Path,
    git_env: None,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    flags: list[str],
    value: str | None,
    cron: str | None,
    said: str,
) -> None:
    root = fresh_repo(tmp_path, git_env)
    data = init(root, monkeypatch, *flags)
    assert data["checks"].get("scheduled_run") == value
    out = capsys.readouterr().out
    (printed,) = [line for line in out.splitlines() if line.startswith("checks:")]
    assert said in printed
    assert (root / "tests/test_project.py").is_file()
    if cron is None:
        assert not (root / CI).exists()
        return
    assert crons(root) == [f'- cron: "{cron}"']
    if value is None:  # daily: the template, unchanged
        assert (root / CI).read_text(encoding="utf-8") == setup.render(
            (WORKFLOWS / "ci-local.yml").read_text(encoding="utf-8"),
            {"{{DEFAULT_BRANCH}}": "main"},
        )


@pytest.mark.parametrize(
    ("kept", "flags"),
    [
        (False, ["--checks", "actions", "--scheduled-run", "weekly"]),
        (False, ["--checks", "actions", "--scheduled-run", "none"]),
        (False, ["--with-ci", "--scheduled-run", "none"]),
        (True, ["--scheduled-run", "none"]),
    ],
)
def test_init_refuses_a_schedule_that_does_not_fit_and_writes_nothing(
    tmp_path: Path,
    git_env: None,
    monkeypatch: pytest.MonkeyPatch,
    kept: bool,
    flags: list[str],
) -> None:
    root = fresh_repo(tmp_path, git_env)
    if kept:
        keep_weekly_config(root)
    before = files_in(root)
    with pytest.raises(SystemExit) as caught:
        init(root, monkeypatch, *flags)
    assert "scheduled" in str(caught.value)  # init's own refusal, not a usage error
    assert files_in(root) == before


def test_init_installs_the_kept_configs_schedule(
    tmp_path: Path, git_env: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = fresh_repo(tmp_path, git_env)
    keep_weekly_config(root)
    init(root, monkeypatch)
    assert crons(root) == ['- cron: "17 3 * * 1"']
