"""Shared set-up: import the scripts, judge by the test project's config, isolate git."""

from __future__ import annotations

import sys
from collections.abc import Iterator
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

from gc_factory import tier
from gc_factory.config import Config
from support import fixture_config

# Test modules that build recorded data at import time read `tier.cfg()` during collection,
# before any fixture runs. Without this they would read this repo's own config instead.
tier.use_config(fixture_config())

# The developer's own Claude Code settings, which no test may read (see `user_home`).
REAL_USER_SETTINGS = Path.home() / ".claude" / "settings.json"


@pytest.fixture(autouse=True)
def user_home(
    tmp_path_factory: pytest.TempPathFactory, monkeypatch: pytest.MonkeyPatch
) -> Path:
    """An empty temporary home folder, so nothing a test runs reads the developer's files.

    Autouse, because `doctor.run_checks` reads `~/.claude/settings.json` (the auto-mode
    exception), and every test that runs doctor whole would otherwise read the real one.
    """
    home = tmp_path_factory.mktemp("user-home")
    monkeypatch.setenv("HOME", str(home))
    return home


@pytest.fixture(autouse=True)
def project_config() -> Iterator[Config]:
    """The test project's config (tests/fixtures/project.toml), as the gate's rules.

    Autouse, because `tier` keeps its config in a module global: every test starts from the
    fixture whatever the test before it set.
    """
    config = fixture_config()
    tier.use_config(config)
    yield config
    tier.use_config(fixture_config())


@pytest.fixture
def git_env(
    tmp_path_factory: pytest.TempPathFactory, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A git identity for temporary repos, and none of the user's own git settings."""
    home = tmp_path_factory.mktemp("git-home")
    gitconfig = home / ".gitconfig"
    gitconfig.write_text(
        "[user]\n\tname = Test\n\temail = test@example.invalid\n"
        "[commit]\n\tgpgsign = false\n[init]\n\tdefaultBranch = main\n",
        encoding="utf-8",
    )
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(gitconfig))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")


@pytest.fixture
def tmp_path(tmp_path: Path) -> Path:
    """A temporary folder nested as `back\\slash/back\\slash and space`.

    A path put into a shell command without `shlex.quote` then fails on every machine, CI
    included. The parent holds a backslash too because a space splits an unquoted path, and
    the first word must not end in a folder that exists (PR #178).
    """
    folder = tmp_path / "back\\slash" / "back\\slash and space"
    folder.mkdir(parents=True)
    return folder
