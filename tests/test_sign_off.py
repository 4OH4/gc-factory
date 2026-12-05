"""Tests for `[milestones] sign_off`: with "none", agents merge milestone reports (no network).

Each test sets its own small project's config as the gate's rules (`use_small_project`).
"""

from __future__ import annotations

import pytest
from gc_factory import config as config_mod
from gc_factory import doctor, tier
from gc_factory.config import ConfigError
from support import gate_failures_with, use_small_project

F = tier.ChangedFile
REPORT = "docs/milestones/phase-3.md"
SIGN_OFF_NONE = '[milestones]\nsign_off = "none"\n'
REPORT_TIER_B = f'touches {REPORT} (Tier B: [milestones] sign_off is "none")'


def classify(*paths: str, needs_human: bool = False) -> tier.Classification:
    return tier.classify([F(p, 1) for p in paths], needs_human)


def test_by_default_the_owner_signs_off_and_reports_stay_tier_c() -> None:
    config = use_small_project()
    assert config_mod.DEFAULTS["milestones"]["sign_off"] == "owner"
    assert config.sign_off == "owner"
    result = classify(REPORT)
    assert result.tier == "C"
    assert f"touches {REPORT}" in result.reasons


def test_with_sign_off_none_a_report_pr_is_tier_b_naming_the_setting() -> None:
    config = use_small_project(SIGN_OFF_NONE)
    assert config.sign_off == "none"
    assert "docs/milestones/*" not in config.tier_c_paths()
    assert "docs/milestones/*" in config.tier_b_paths()
    result = classify(REPORT, "docs/PROJECT_PLAN.md", "docs/PROJECT_NARRATIVE.md")
    assert result.tier == "B"
    assert REPORT_TIER_B in result.reasons


@pytest.mark.parametrize(
    ("also", "needs_human"),
    [("CLAUDE.md", False), ("docs/AUTOMATION.md", False), (None, True)],
)
def test_with_sign_off_none_other_tier_c_reasons_still_win(
    also: str | None, needs_human: bool
) -> None:
    use_small_project(SIGN_OFF_NONE)
    paths = [REPORT, also] if also else [REPORT]
    assert classify(*paths, needs_human=needs_human).tier == "C"


def test_with_sign_off_none_the_configured_reports_folder_is_tier_b() -> None:
    use_small_project(SIGN_OFF_NONE + '\n[docs]\nmilestones = "reports"\n')
    assert classify("reports/phase-2.md").tier == "B"


def test_with_sign_off_none_the_gate_still_needs_a_confirm_later_entry() -> None:
    use_small_project(SIGN_OFF_NONE)
    result = classify(REPORT)
    assert result.tier == "B"
    assert gate_failures_with(result, "Closes #70 · Tier B") == [
        (
            "Tier B, but the header has no **Confirm later:** entry: add one directly below "
            "the header line, with what was decided, the reason and how to undo it"
        )
    ]
    entry = "Closes #70 · Tier B\n**Confirm later:** sign-off is off; revert to undo."
    assert gate_failures_with(result, entry) == []


@pytest.mark.parametrize(
    ("value", "accepted"),
    [
        ('"owner"', True),
        ('"none"', True),
        ('"None"', False),
        ('"nobody"', False),
        ("false", False),
    ],
)
def test_sign_off_accepts_only_owner_or_none(value: str, accepted: bool) -> None:
    text = f"[milestones]\nsign_off = {value}\n"
    if accepted:
        assert config_mod.parse(text, "x.toml").sign_off == value.strip('"')
    else:
        with pytest.raises(
            ConfigError, match='milestones.sign_off must be "owner" or "none"'
        ):
            config_mod.parse(text, "x.toml")


@pytest.mark.parametrize(
    ("toml", "warned"),
    [(SIGN_OFF_NONE, True), ('[milestones]\nsign_off = "owner"\n', False), ("", False)],
)
def test_doctor_warns_only_when_sign_off_is_off(toml: str, warned: bool) -> None:
    config = use_small_project(toml)
    lines = [c for c in doctor.check_autonomy(config) if c.name == "milestone sign-off"]
    assert [c.status for c in lines] == ([doctor.WARN] if warned else [])


def test_with_sign_off_none_and_early_project_each_reason_names_its_setting() -> None:
    use_small_project(SIGN_OFF_NONE + "\n[tiers]\nearly_project = true\n")
    result = classify(REPORT, "Makefile")
    assert result.tier == "B"
    assert result.reasons == [
        "touches Makefile (Tier B: [tiers] early_project)",
        REPORT_TIER_B,
    ]
