"""Tests for `gc-factory task list` in github mode: the owner's open issues, and never the
Phase Log issue (no network)."""

from __future__ import annotations

from typing import Any

import pytest

from gc_factory import config as config_mod
from gc_factory import gh, tasks
from support import OWNER, REPO, fixture_config


def listed_issue(n: int, title: str) -> dict[str, Any]:
    return {
        "number": n,
        "title": title,
        "state": "open",
        "body": "",
        "labels": [],
        "user": {"login": OWNER},
    }


def test_task_list_leaves_out_the_phase_log_issue(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    listing = [
        listed_issue(12, "Parse dates"),
        listed_issue(36, "Phase 4 log"),
        listed_issue(37, "Phase 4 log notes"),
    ]

    def api(repo: str, path: str, *extra: str, paginate: bool = False) -> Any:
        assert repo == REPO and path.startswith("issues")
        return listing

    monkeypatch.setattr(config_mod, "load", lambda *a, **k: fixture_config())
    monkeypatch.setattr(gh, "api", api)
    tasks.main(["list"])
    numbers = [line.split()[0] for line in capsys.readouterr().out.splitlines()]
    assert numbers == ["#12", "#37"]
