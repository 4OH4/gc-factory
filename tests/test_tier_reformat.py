"""Tests for the guards in tier.first_commit_reformat that a confirmed reformat must pass
(no network). In each case the review names the first commit as formatting only."""

from __future__ import annotations

from typing import Any

import pytest
from gc_factory import tier

BASE = "0ba5e00" + "6" * 33
F = "abc1234" + "5" * 33
W1 = "9f8e7d6" + "1" * 33
W2 = "7e57c0d" + "2" * 33
OTHER = "3e60e0d" + "7" * 33


def commit(sha: str, *parents: str) -> dict[str, Any]:
    return {
        "sha": sha,
        "commit": {"message": "x"},
        "parents": [{"sha": p} for p in parents],
    }


@pytest.mark.parametrize(
    ("commits", "head"),
    [
        # one line, but the last commit is not the PR's head
        ([commit(F, BASE), commit(W1, F)], OTHER),
        # the first commit is a merge
        ([commit(F, BASE, OTHER), commit(W1, F)], W1),
        # listed F, W1, W2 but the history is base, W1, F, W2
        ([commit(F, W1), commit(W1, BASE), commit(W2, F)], W2),
    ],
    ids=["last-is-not-head", "first-is-a-merge", "history-out-of-order"],
)
def test_a_first_commit_that_is_not_one_clean_line_does_not_count_as_a_reformat(
    commits: list[dict[str, Any]], head: str
) -> None:
    reformat, notes = tier.first_commit_reformat(["abc1234"], commits, head)

    assert reformat is None
    assert len(notes) == 1
