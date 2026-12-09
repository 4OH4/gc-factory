"""Tests for gc_factory.bootstrap: the labels each mode needs and the milestones from the plan
(no network)."""

from __future__ import annotations

import json
import subprocess

import pytest
from gc_factory import bootstrap, doctor, gh
from support import fixture_config


def names(labels: list[tuple[str, str, str]]) -> list[str]:
    return [name for name, _, _ in labels]


def test_bootstrap_creates_the_gate_and_status_labels_once_each_and_no_size_or_area_label() -> (
    None
):
    labels = names(bootstrap.labels_for(fixture_config()))
    assert len(labels) == len(set(labels))
    for name in ("agent-ready", "needs-human", "blocked", "triage", "process"):
        assert name in labels
    for name in ("tier:A", "tier:B", "tier:C", "agent-merged", "hold"):
        assert name in labels
    assert [n for n in labels if n.startswith(("size:", "area:"))] == []


def test_bootstrap_creates_merge_now_as_a_pr_label() -> None:
    assert "merge-now" in names(bootstrap.PR_LABELS)
    assert "merge-now" in names(bootstrap.labels_for(fixture_config()))


def test_doctor_names_merge_now_when_it_is_missing(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    config = fixture_config()
    have = [n for n in names(bootstrap.labels_for(config)) if n != "merge-now"]
    page = json.dumps([[{"name": n} for n in have]])
    monkeypatch.setattr(
        gh, "run", lambda *a, **k: subprocess.CompletedProcess(["gh", *a], 0, page, "")
    )
    monkeypatch.setattr(doctor, "check_protection", lambda config: [])  # no real remote
    labels = next(c for c in doctor.check_github(config) if c.name == "labels")
    assert "merge-now" in labels.detail and labels.status == doctor.FAIL


def test_every_label_has_a_colour_and_a_description() -> None:
    for name, colour, description in bootstrap.labels_for(fixture_config()):
        assert len(colour) == 6 and int(colour, 16) >= 0, name
        assert description, name


PLAN = """# Plan

### Phase 0: Foundations

Text.

## Phase 1 - Extraction spike, the key risk test

#### Phase 2. Pipeline on the cloud

### Phase 3 – Reader client

### Phase 4

### Phase 4B: Lessons from the first project

### Phase 5: Automate the loop

### Phase 4Bonus: not a phase

### Phase five: not a number

Phase 6: not a heading
"""


def test_one_milestone_per_numbered_phase_heading() -> None:
    assert bootstrap.milestones_from_plan(PLAN) == [
        ("Phase 0", "Foundations"),
        ("Phase 1", "Extraction spike, the key risk test"),
        ("Phase 2", "Pipeline on the cloud"),
        ("Phase 3", "Reader client"),
        (
            "Phase 4",
            "",
        ),  # a phase heading with no title is still a phase, as the Phase Log counts it
        ("Phase 4B", "Lessons from the first project"),
        ("Phase 5", "Automate the loop"),
    ]


@pytest.mark.parametrize("plan", ["", "# Plan\n\nNo phases yet.\n"])
def test_a_plan_without_phases_gives_no_milestones(plan: str) -> None:
    assert bootstrap.milestones_from_plan(plan) == []


@pytest.mark.parametrize("heading", ["### Phase 4b: Lessons", "## Phase 04B - Lessons"])
def test_a_phase_heading_is_normalised_to_its_phase_name(heading: str) -> None:
    assert bootstrap.milestones_from_plan(f"# Plan\n\n{heading}\n") == [
        ("Phase 4B", "Lessons")
    ]
