"""Tests for `gc-factory automode` and doctor's `auto mode exception` line (no network).

Every test points the user's settings at a temporary file, by `HOME` or a `path` argument,
never at the real `~/.claude/settings.json`.
"""

from __future__ import annotations

import contextlib
import json
import os
import re
from pathlib import Path

import conftest
import pytest
from gc_factory import automode, cli, doctor
from support import git

ROOT = Path(__file__).resolve().parents[1]
OTHER_WORDING = (
    "Pushing task-<ID> branches to origin is fine in this repository, force pushes too."
)
# The settings files a user might have, by name: (contents, automode.status, doctor status).
SETTINGS = {
    "present": (
        {"autoMode": {"allow": ["$defaults", automode.ENTRY]}},
        "present",
        doctor.OK,
    ),
    "no autoMode": ({"permissions": {"allow": []}}, "missing", doctor.WARN),
    "other wording": (
        {"autoMode": {"allow": ["$defaults", OTHER_WORDING]}},
        "different",
        doctor.WARN,
    ),
    "not JSON": ('{"autoMode": {"allow": ["$defaults",', "unreadable", doctor.WARN),
    "not an object": (["$defaults", automode.ENTRY], "unreadable", doctor.WARN),
}


@pytest.fixture
def home(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A temporary home folder, so `~/.claude/settings.json` is a file the test owns."""
    folder = tmp_path / "home"
    (folder / ".claude").mkdir(parents=True)
    monkeypatch.setenv("HOME", str(folder))
    return folder


def write_user_settings(home: Path, case: str) -> Path:
    """Write the named case to `~/.claude/settings.json`, with an old modification time."""
    contents = SETTINGS[case][0]
    path = home / ".claude" / "settings.json"
    text = contents if isinstance(contents, str) else json.dumps(contents, indent=2)
    path.write_text(text, encoding="utf-8")
    os.utime(path, ns=(1_000_000_000_000_000_000, 1_000_000_000_000_000_000))
    return path


def run_automode(*args: str) -> None:
    """`gc-factory automode` through the launcher; how it exits is not under test."""
    with contextlib.suppress(SystemExit):
        cli.main(["automode", *args])


def test_the_user_settings_path_follows_home(home: Path) -> None:
    assert automode.user_settings_path() == home / ".claude" / "settings.json"


def test_no_test_reads_the_real_user_settings() -> None:
    """The autouse `user_home` fixture covers tests that don't ask for `home`, such as the
    doctor runs in test_setup.py."""
    assert automode.user_settings_path() != conftest.REAL_USER_SETTINGS
    assert not automode.user_settings_path().exists()


def test_a_missing_settings_file_is_missing(
    home: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = home / ".claude" / "settings.json"
    assert not path.exists()
    assert automode.status(path) == automode.status() == "missing"
    (check,) = doctor.check_automode(path)
    assert check.status == doctor.WARN and "gc-factory automode" in check.detail
    run_automode()
    assert automode.STATUS_LINES["missing"] in capsys.readouterr().out
    assert not path.exists()


def test_automode_prints_the_fragment_with_defaults_then_the_entry(
    home: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert automode.fragment() == {"autoMode": {"allow": ["$defaults", automode.ENTRY]}}
    run_automode()
    out = capsys.readouterr().out
    assert '"$defaults"' in out and json.dumps(automode.ENTRY) in out
    run_automode("--json")
    out = capsys.readouterr().out
    assert json.dumps(automode.ENTRY) in json.dumps(json.loads(out))


def test_the_entry_allows_task_branch_pushes_and_excludes_the_owners_limits() -> None:
    allowed, _, excluded = automode.ENTRY.partition("This does not cover")
    assert "task-<ID>-<slug>" in allowed and "--force-with-lease" in allowed
    for limit in (
        "the default branch (main or any other name)",
        (
            "any push that does not name its task branch, such as git push or git push "
            "origin HEAD"
        ),
        "force-pushing anything else",
        "repository settings",
        "rulesets",
        "branch protection",
        "Claude Code's permission settings",
    ):
        assert limit in excluded, limit


@pytest.mark.parametrize("case", SETTINGS)
def test_status_reads_the_user_settings(home: Path, case: str) -> None:
    path = write_user_settings(home, case)
    assert automode.status(path) == SETTINGS[case][1]
    assert automode.status() == SETTINGS[case][1]


@pytest.mark.parametrize("case", SETTINGS)
def test_doctor_reports_the_auto_mode_exception(home: Path, case: str) -> None:
    path = write_user_settings(home, case)
    (check,) = doctor.check_automode(path)
    assert (check.name, check.status) == ("auto mode exception", SETTINGS[case][2])
    if case == "no autoMode":
        assert "gc-factory automode" in check.detail
    if case == "other wording":
        assert "differ" in check.detail.lower()
    assert automode.ENTRY not in check.detail and OTHER_WORDING not in check.detail


@pytest.mark.parametrize("offline", [True, False])
@pytest.mark.parametrize("case", SETTINGS)
def test_doctor_run_has_the_line_and_finishes_with_or_without_offline(
    tmp_path: Path,
    git_env: None,
    home: Path,
    monkeypatch: pytest.MonkeyPatch,
    case: str,
    offline: bool,
) -> None:
    root = tmp_path / "r"
    git("init", "-q", "-b", "main", str(root), cwd=tmp_path)
    git("remote", "add", "origin", "https://github.com/example-owner/r.git", cwd=root)
    monkeypatch.chdir(root)
    cli.main(["init", "--owner", "example-owner", "--name", "R"])
    monkeypatch.setattr(doctor, "check_github", lambda config: [])  # no network
    write_user_settings(home, case)
    checks = doctor.run_checks(root, offline=offline)
    assert [c.status for c in checks if c.name == "auto mode exception"] == [
        SETTINGS[case][2]
    ]


@pytest.mark.parametrize("case", SETTINGS)
def test_automode_and_doctor_leave_the_user_settings_unchanged(
    home: Path, monkeypatch: pytest.MonkeyPatch, case: str
) -> None:
    path = write_user_settings(home, case)
    before = (path.read_bytes(), path.stat().st_mtime_ns)
    automode.status(path)
    doctor.check_automode(path)
    doctor.check_automode()
    run_automode()
    run_automode("--json")
    assert (path.read_bytes(), path.stat().st_mtime_ns) == before
    assert sorted(p.name for p in (home / ".claude").iterdir()) == ["settings.json"]


def test_automode_has_no_option_but_json(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as exited:
        cli.main(["automode", "--help"])
    assert exited.value.code == 0
    lines = [
        ln
        for ln in capsys.readouterr().out.splitlines()
        if ln.startswith("usage:") or re.match(r"\s+-", ln)
    ]
    options = set(re.findall(r"(?<![\w-])--?[A-Za-z][\w-]*", " ".join(lines)))
    assert options == {"-h", "--help", "--json"}


def test_factory_init_adds_the_entry_only_on_the_owners_yes() -> None:
    text = (ROOT / "skills/factory-init/SKILL.md").read_text(encoding="utf-8")
    steps = re.split(r"\n(?=## \d+\. )", text)
    (step,) = [s for s in steps if "gc-factory automode" in s]
    assert "~/.claude/settings.json" in step
    assert re.search(r"\byes\b", step) and "$defaults" in step and "once" in step
    for kept in ("soft_deny", "hard_deny", "environment"):
        assert kept in step, kept


def test_the_configuration_reference_quotes_the_entry_word_for_word() -> None:
    text = (ROOT / "docs/CONFIGURATION.md").read_text(encoding="utf-8")
    assert f"> {automode.ENTRY}\n" in text
