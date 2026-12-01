"""Tests for doctor.check_autonomy: the settings that are on are listed (no network)."""

from __future__ import annotations

from pathlib import Path

import pytest
from gc_factory import cli, doctor
from gc_factory import config as config_mod
from support import git


def test_weekly_resume_on_is_listed_as_ok() -> None:
    config = config_mod.parse("[limits]\nweekly_resume = true\n")
    found = [c for c in doctor.check_autonomy(config) if c.name == "weekly resume"]
    assert len(found) == 1
    assert found[0].status == doctor.OK
    assert "resumes at the reset without waiting for you" in found[0].detail


def test_a_default_config_lists_no_autonomy_setting() -> None:
    assert doctor.check_autonomy(config_mod.defaults()) == []


def test_doctor_run_checks_lists_weekly_resume_when_it_is_on(
    tmp_path: Path, git_env: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = tmp_path / "r"
    git("init", "-q", "-b", "main", str(root), cwd=tmp_path)
    git("remote", "add", "origin", "https://github.com/example-owner/r.git", cwd=root)
    monkeypatch.chdir(root)
    cli.main(["init", "--owner", "example-owner", "--name", "R"])
    path = root / config_mod.CONFIG_PATH
    text = path.read_text(encoding="utf-8")
    on = text.replace("# weekly_resume = false", "weekly_resume = true")
    assert on != text
    path.write_text(on, encoding="utf-8")
    # The home folder is a temporary one (conftest); offline, so nothing reaches GitHub.
    checks = doctor.run_checks(root, offline=True)
    assert [c.status for c in checks if c.name == "weekly resume"] == [doctor.OK]
