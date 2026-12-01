"""Tests for `gh.api`'s pagination, with `gh.run` faked (no network)."""

from __future__ import annotations

import json
import subprocess
from typing import Any

import pytest
from gc_factory import gh
from support import REPO


@pytest.mark.parametrize(
    ("pages", "expected"),
    [
        (  # an endpoint whose pages are objects: the page objects, unjoined
            [
                {"total_count": 2, "check_runs": [{"name": "a"}]},
                {"check_runs": [{"name": "b"}]},
            ],
            [
                {"total_count": 2, "check_runs": [{"name": "a"}]},
                {"check_runs": [{"name": "b"}]},
            ],
        ),
        (
            [[{"number": 1}, {"number": 2}], [{"number": 3}]],
            [{"number": n} for n in (1, 2, 3)],
        ),
        ([[]], []),  # a list endpoint with nothing in it
    ],
    ids=["object-pages", "list-pages", "one-empty-list-page"],
)
def test_paginate_joins_list_pages_and_keeps_object_pages(
    monkeypatch: pytest.MonkeyPatch, pages: list[Any], expected: list[Any]
) -> None:
    asked: list[tuple[str, ...]] = []

    def run(
        *args: str, input_text: str | None = None
    ) -> subprocess.CompletedProcess[str]:
        asked.append(args)
        return subprocess.CompletedProcess(["gh", *args], 0, json.dumps(pages), "")

    monkeypatch.setattr(gh, "run", run)
    assert gh.api(REPO, "some/endpoint?per_page=100", paginate=True) == expected
    assert {"--paginate", "--slurp"} <= set(asked[0])
