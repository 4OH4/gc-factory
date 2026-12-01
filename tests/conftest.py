"""Shared set-up: import the scripts, judge by the test project's config, isolate git."""

from __future__ import annotations

import sys
from collections.abc import Iterator
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

from gc_factory import tier  # noqa: E402
from gc_factory.config import Config  # noqa: E402

from support import fixture_config  # noqa: E402

# Test modules that build recorded data at import time read `tier.cfg()` during collection,
# before any fixture runs. Without this they would read this repo's own config instead.
tier.use_config(fixture_config())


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
def git_env(tmp_path_factory: pytest.TempPathFactory, monkeypatch: pytest.MonkeyPatch) -> None:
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
