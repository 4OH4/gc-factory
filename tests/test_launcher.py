"""Tests for `gc-factory launcher` and doctor's `owner's terminal` line (no network).

Every test sets HOME, CLAUDE_CONFIG_DIR and PATH to folders under `tmp_path`, and never
reads the developer's real files.
"""

from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

import pytest
from gc_factory import cli, doctor, launcher
from support import git

STUB = "#!/usr/bin/env bash\necho stub\n"


class World:
    """A fake home, Claude config folder, plugin bin and PATH, all under tmp_path."""

    def __init__(self, root: Path) -> None:
        self.home = root / "home"
        self.config = root / "claude-config"
        self.plugin_bin = root / "plugin" / "bin"
        self.local_bin = self.home / ".local" / "bin"
        self.cached_bin = self.config / "plugins" / "cache" / "x" / "bin"
        for folder in (self.home, self.config, self.plugin_bin, self.cached_bin):
            folder.mkdir(parents=True)

    def stub(self, folder: Path, text: str = STUB) -> Path:
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / "gc-factory"
        path.write_text(text, encoding="utf-8")
        path.chmod(0o755)
        return path

    def path(self, *folders: Path) -> str:
        return os.pathsep.join(str(f) for f in folders)

    def env(self, path: str) -> dict[str, str]:
        return {
            "HOME": str(self.home),
            "CLAUDE_CONFIG_DIR": str(self.config),
            "PATH": path,
        }


@pytest.fixture
def world(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> World:
    w = World(tmp_path)
    for key, value in w.env(str(w.plugin_bin)).items():
        monkeypatch.setenv(key, value)
    return w


def test_plugin_own_and_cached_copies_are_not_the_owners_command(world: World) -> None:
    world.stub(world.plugin_bin)
    world.stub(world.cached_bin)
    path = world.path(world.plugin_bin, world.cached_bin)
    assert launcher.owner_command(path, world.plugin_bin) is None
    assert launcher.status(world.local_bin, path, world.plugin_bin) == "missing"


def test_an_executable_in_local_bin_is_found(world: World) -> None:
    world.stub(world.plugin_bin)
    mine = world.stub(world.local_bin)
    path = world.path(world.plugin_bin, world.local_bin)
    assert launcher.owner_command(path, world.plugin_bin) == mine
    assert launcher.status(world.local_bin, path, world.plugin_bin) == "found"


def test_an_installed_launcher_off_the_path_is_not_on_path(world: World) -> None:
    launcher.install(world.local_bin)
    path = world.path(world.plugin_bin)
    assert launcher.status(world.local_bin, path, world.plugin_bin) == "not-on-path"


def test_install_creates_the_folder_and_writes_an_executable_script(
    world: World,
) -> None:
    assert not world.local_bin.exists()
    launcher.install(world.local_bin)
    target = world.local_bin / "gc-factory"
    text = target.read_text(encoding="utf-8")
    assert text.startswith("#!/usr/bin/env bash\n" + launcher.MARKER)
    assert text == launcher.SCRIPT
    assert os.access(target, os.X_OK) and target.stat().st_mode & 0o777 == 0o755


def test_install_refuses_a_file_it_did_not_write(
    world: World, capsys: pytest.CaptureFixture[str]
) -> None:
    other = world.stub(world.local_bin, "#!/bin/sh\necho mine\n")
    assert launcher.install(world.local_bin).startswith("refused")
    assert other.read_text(encoding="utf-8") == "#!/bin/sh\necho mine\n"
    with pytest.raises(SystemExit) as exited:
        launcher.main(["--install", "--dir", str(world.local_bin)])
    assert exited.value.code == 1
    assert other.read_text(encoding="utf-8") == "#!/bin/sh\necho mine\n"


def test_install_replaces_an_older_launcher_that_carries_the_marker(
    world: World,
) -> None:
    old = world.stub(world.local_bin, f"#!/usr/bin/env bash\n{launcher.MARKER}\nold\n")
    launcher.install(world.local_bin)
    assert old.read_text(encoding="utf-8") == launcher.SCRIPT


def write_plugins(world: World, plugins: dict[str, list[dict[str, str]]]) -> None:
    folder = world.config / "plugins"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "installed_plugins.json").write_text(
        json.dumps({"version": 2, "plugins": plugins}), encoding="utf-8"
    )


def run_launcher(world: World, *args: str) -> subprocess.CompletedProcess[str]:
    launcher.install(world.local_bin)
    env = world.env(os.environ["PATH"] + os.pathsep + "/usr/bin" + os.pathsep + "/bin")
    return subprocess.run(
        [str(world.local_bin / "gc-factory"), *args],
        check=False,
        env=env,
        capture_output=True,
        text=True,
        timeout=30,
    )


def test_the_launcher_runs_the_user_scope_copy_and_passes_arguments(
    world: World,
) -> None:
    entries = []
    for scope in ("project", "user"):
        root = world.config / "installs" / scope
        world.stub(root / "bin", f'#!/usr/bin/env bash\necho "ran {scope} $@"\n')
        entries.append({"scope": scope, "installPath": str(root)})
    write_plugins(world, {"gc-factory@some-market": entries})
    result = run_launcher(world, "version")
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == "ran user version"


@pytest.mark.parametrize("case", ["no file", "no key"])
def test_the_launcher_names_the_problem_and_exits_1(world: World, case: str) -> None:
    if case == "no key":
        write_plugins(world, {"other@market": [{"scope": "user", "installPath": "/x"}]})
    result = run_launcher(world, "version")
    assert result.returncode == 1
    assert "claude plugin install" in result.stderr
    assert len(result.stderr.strip().splitlines()) == 1
    assert result.stdout == ""


def test_launcher_command_prints_status_script_and_never_installed_plugins(
    world: World, capsys: pytest.CaptureFixture[str]
) -> None:
    write_plugins(
        world, {"gc-factory@m": [{"scope": "user", "installPath": "/secret"}]}
    )
    launcher.main(["--dir", str(world.local_bin)])
    out = capsys.readouterr().out
    assert launcher.SCRIPT in out and "--install" in out
    assert "/secret" not in out
    assert not world.local_bin.exists()
    launcher.main(["--install", "--dir", str(world.local_bin)])
    assert "/secret" not in capsys.readouterr().out
    assert (world.local_bin / "gc-factory").exists()


def test_help_lists_launcher(capsys: pytest.CaptureFixture[str]) -> None:
    cli.main(["help"])
    assert "gc-factory launcher" in capsys.readouterr().out


def test_launcher_is_routed_through_the_cli(
    world: World, capsys: pytest.CaptureFixture[str]
) -> None:
    cli.main(["launcher", "--dir", str(world.local_bin)])
    out = capsys.readouterr().out
    assert launcher.SCRIPT in out and "owner's terminal: missing" in out
    assert not world.local_bin.exists()
    cli.main(["launcher", "--install", "--dir", str(world.local_bin)])
    assert (world.local_bin / "gc-factory").exists()


def test_a_non_executable_file_is_not_found(world: World) -> None:
    stub = world.stub(world.local_bin)
    stub.chmod(0o644)
    path = world.path(world.plugin_bin, world.local_bin)
    assert launcher.owner_command(path, world.plugin_bin) is None
    assert launcher.status(world.local_bin, path, world.plugin_bin) == "missing"


@pytest.mark.parametrize("case", ["missing", "not-on-path", "found"])
def test_doctor_line_for_the_owners_terminal_is_never_a_fail(
    world: World, case: str
) -> None:
    path = world.path(world.plugin_bin)
    if case == "found":
        world.stub(world.local_bin)
        path = world.path(world.plugin_bin, world.local_bin)
    if case == "not-on-path":
        launcher.install(world.local_bin)
    (check,) = doctor.check_launcher(path, world.plugin_bin, world.local_bin)
    assert check.name == "owner's terminal"
    if case == "found":
        assert check.status == doctor.OK and str(world.local_bin) in check.detail
    else:
        assert check.status == doctor.WARN
    if case == "missing":
        assert "gc-factory launcher --install" in check.detail
    if case == "not-on-path":
        assert str(world.local_bin) in check.detail and "PATH" in check.detail


@pytest.mark.parametrize("offline", [True, False])
def test_doctor_run_has_the_line_without_changing_the_exit_status(
    world: World,
    tmp_path: Path,
    git_env: None,
    monkeypatch: pytest.MonkeyPatch,
    offline: bool,
) -> None:
    root = tmp_path / "project"
    monkeypatch.setenv("PATH", "/usr/bin" + os.pathsep + "/bin")  # git, for set-up
    git("init", "-q", "-b", "main", str(root), cwd=tmp_path)
    git("remote", "add", "origin", "https://github.com/example-owner/r.git", cwd=root)
    monkeypatch.chdir(root)
    cli.main(["init", "--owner", "example-owner", "--name", "R"])
    for key, value in world.env(str(world.plugin_bin)).items():
        monkeypatch.setenv(key, value)
    monkeypatch.setattr(doctor, "check_github", lambda config: [])
    checks = doctor.run_checks(root, offline=offline)
    lines = [c for c in checks if c.name == "owner's terminal"]
    assert len(lines) == 1 and lines[0].status == doctor.WARN
    assert "--install" in lines[0].detail
