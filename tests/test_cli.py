"""Tests for gc_factory.cli: the one launcher that dispatches every command (no network)."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import gc_factory
import pytest
from gc_factory import cli
from gc_factory import config as config_mod
from support import fixture_config

ROOT = Path(__file__).resolve().parents[1]


def test_version_prints_the_package_version(capsys: pytest.CaptureFixture[str]) -> None:
    cli.main(["version"])
    assert capsys.readouterr().out == f"{gc_factory.__version__}\n"


@pytest.mark.parametrize("argv", [["help"], ["--help"], ["-h"], []])
def test_help_lists_the_commands(
    argv: list[str], capsys: pytest.CaptureFixture[str]
) -> None:
    cli.main(argv)
    out = capsys.readouterr().out
    assert out.startswith("`gc-factory <command> ...`")
    commands = (
        "tier",
        "board",
        "task",
        "pr",
        "status",
        "log",
        "phase",
        "lead",
        "narrative",
        "usage",
        "config",
        "checks",
    )
    for command in commands:
        assert f"gc-factory {command}" in out


def test_help_lists_protect_and_indents_every_command_line(
    capsys: pytest.CaptureFixture[str],
) -> None:
    cli.main(["help"])
    lines = [x for x in capsys.readouterr().out.splitlines() if "gc-factory " in x]
    assert any(x.strip().startswith("gc-factory protect") for x in lines[1:])
    assert all(x.startswith("  gc-factory ") for x in lines[1:])


def test_an_unknown_command_exits_with_a_pointer_to_help() -> None:
    with pytest.raises(
        SystemExit, match="unknown command 'nope'; run `gc-factory help`"
    ):
        cli.main(["nope"])


def test_a_command_is_handed_the_rest_of_the_arguments(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from gc_factory import tier

    seen: list[list[str]] = []
    monkeypatch.setattr(tier, "main", lambda argv: seen.append(argv))
    cli.main(["tier", "classify", "70", "--label"])
    assert seen == [["classify", "70", "--label"]]


def test_a_config_error_is_a_clean_exit(monkeypatch: pytest.MonkeyPatch) -> None:
    from gc_factory import usage

    def broken(argv: list[str]) -> None:
        raise config_mod.ConfigError(".factory/config.toml: unknown key project.foo")

    monkeypatch.setattr(usage, "main", broken)
    with pytest.raises(SystemExit, match="unknown key project.foo"):
        cli.main(["usage"])


@pytest.fixture
def use_fixture_config(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(config_mod, "load", lambda cwd=None: fixture_config())


@pytest.mark.parametrize(
    ("key", "expected"),
    [
        ("project.default_branch", "main"),
        ("project.owner", "owner-login"),
        ("checks.required", '["lint", "test", "docker"]'),
        ("size.max_source_lines", "400"),
    ],
)
def test_config_get_prints_one_value(
    key: str,
    expected: str,
    use_fixture_config: None,
    capsys: pytest.CaptureFixture[str],
) -> None:
    cli.main(["config", "get", key])
    assert capsys.readouterr().out == f"{expected}\n"


def test_config_get_prints_the_six_default_infra_paths(
    use_fixture_config: None, capsys: pytest.CaptureFixture[str]
) -> None:
    cli.main(["config", "get", "tiers.infra.paths"])
    paths = json.loads(capsys.readouterr().out)
    assert len(paths) == 6
    assert {
        "infra/*",
        "*.tf",
        "*.tf.json",
        "*.tfvars",
        "*.tfvars.json",
        "*.tftpl",
    } == set(paths)


def test_config_get_an_unknown_key_exits(use_fixture_config: None) -> None:
    with pytest.raises(SystemExit, match="no such key: project.nope"):
        cli.main(["config", "get", "project.nope"])


def test_config_show_prints_the_merged_config(
    use_fixture_config: None, capsys: pytest.CaptureFixture[str]
) -> None:
    cli.main(["config", "show"])
    data = json.loads(capsys.readouterr().out)
    assert data["project"]["repo"] == "example/app"
    assert len(data["tiers_infra"]["paths"]) == 6
    assert "*.tftpl" in data["tiers_infra"]["paths"]
    assert "conditional" not in data["checks"]


def test_config_check_reports_an_invalid_file(monkeypatch: pytest.MonkeyPatch) -> None:
    def broken(cwd: Path | None = None) -> config_mod.Config:
        return config_mod.parse("[project]\nrepo = 'app'\n", "x.toml")

    monkeypatch.setattr(config_mod, "load", broken)
    with pytest.raises(SystemExit, match="project.repo must look like"):
        cli.main(["config", "check"])


def test_the_launcher_runs_from_any_folder(tmp_path: Path) -> None:
    result = subprocess.run(
        [str(ROOT / "bin" / "gc-factory"), "version"],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        check=False,
    )
    assert (result.returncode, result.stdout) == (0, f"{gc_factory.__version__}\n")


def test_the_entry_script_imports_the_package_beside_it(tmp_path: Path) -> None:
    result = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "gc_factory_cli.py"), "help"],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0 and "gc-factory tier" in result.stdout


def test_config_get_gate_reads_the_gates_copy(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    gate = config_mod.parse("[limits]\nweekly_resume = true\n")
    monkeypatch.setattr(config_mod, "load_for_gate", lambda cwd=None: gate)
    monkeypatch.setattr(config_mod, "load", lambda cwd=None: config_mod.defaults())
    cli.main(["config", "get", "--gate", "limits.weekly_resume"])
    assert capsys.readouterr().out == "true\n"


def test_config_get_gate_failing_to_read_exits_with_the_gate_message(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def unreadable(cwd: Path | None = None) -> config_mod.Config:
        raise config_mod.ConfigError("could not reach GitHub")

    monkeypatch.setattr(config_mod, "load_for_gate", unreadable)
    with pytest.raises(SystemExit, match="the merge gate's rules can't be read"):
        cli.main(["config", "get", "--gate", "limits.weekly_resume"])


def test_config_get_without_gate_reads_the_working_tree(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    def no_gate(cwd: Path | None = None) -> config_mod.Config:
        raise AssertionError("must not read the gate's copy")

    monkeypatch.setattr(config_mod, "load_for_gate", no_gate)
    monkeypatch.setattr(
        config_mod,
        "load",
        lambda cwd=None: config_mod.parse("[limits]\nweekly_resume = true\n"),
    )
    cli.main(["config", "get", "limits.weekly_resume"])
    assert capsys.readouterr().out == "true\n"
