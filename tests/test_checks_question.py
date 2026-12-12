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


def run_for(pr: int | None, *seconds: int | None) -> dict[str, Any]:
    prs = [] if pr is None else [{"number": pr}]
    return {"pull_requests": prs, "jobs": [job(s) for s in seconds]}


def test_estimate_rounds_each_job_up_and_scales_by_runs_per_pr() -> None:
    runs = [run_for(pr, 61, 30) for pr in (1, 1, 2, 2)]  # 2 + 1 = 3 minutes a run
    assert doctor.estimate_minutes(runs) == (6, 90)


def test_estimate_bills_nothing_for_a_job_with_no_start_time() -> None:
    assert doctor.estimate_minutes([run_for(1, None, 60)]) == (1, 30)


def test_estimate_leaves_runs_with_no_pull_request_out_of_the_per_pr_count() -> None:
    runs = [run_for(1, 60), run_for(None, 60), run_for(None, 60)]
    per_pr, nightly = doctor.estimate_minutes(runs)
    assert (per_pr, nightly) == (1, 30)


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
    runs = numbered([run_for(pr, 61, 30) for pr in (1, 1, 2, 2)])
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
    fake_github(monkeypatch, numbered([run_for(1, 60)]), private=private)
    assert minutes_line(actions_config(where)) == []


def test_check_github_includes_the_line_and_offline_skips_it(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    config = actions_config()
    fake_github(monkeypatch, numbered([run_for(1, 60)]))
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
