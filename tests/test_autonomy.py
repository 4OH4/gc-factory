"""Tests for doctor.check_autonomy: the settings that are on are listed (no network)."""

from __future__ import annotations

from gc_factory import config as config_mod
from gc_factory import doctor


def test_weekly_resume_on_is_listed_as_ok() -> None:
    config = config_mod.parse("[limits]\nweekly_resume = true\n")
    found = [c for c in doctor.check_autonomy(config) if c.name == "weekly resume"]
    assert len(found) == 1
    assert found[0].status == doctor.OK
    assert "resumes at the reset without waiting for you" in found[0].detail


def test_a_default_config_lists_no_autonomy_setting() -> None:
    assert doctor.check_autonomy(config_mod.defaults()) == []
