"""The doctor's extra-allow warning leaves out rules listed in
`[permissions] confirmed_allow`."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from gc_factory import config as config_mod
from gc_factory import doctor

RELEASE = "Bash(gh release create:*)"
CURL = "Bash(curl:*)"
CHECK = "extra allow rules"


def confirmed(*rules: str) -> str:
    return f"[permissions]\nconfirmed_allow = {json.dumps(list(rules))}\n"


def project(root: Path, config_text: str, *allow: str) -> Path:
    """A project holding this config and these allow rules in settings.local.json."""
    for path, text in (
        (config_mod.CONFIG_PATH, "[project]\nrepo = 'me/app'\n" + config_text),
        (
            ".claude/settings.local.json",
            json.dumps({"permissions": {"allow": list(allow)}}),
        ),
    ):
        file = root / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(text, encoding="utf-8")
    return root


def test_doctor_does_not_warn_about_a_confirmed_rule(tmp_path: Path) -> None:
    root = project(tmp_path, confirmed(RELEASE), RELEASE)
    checks = doctor.run_checks(root, offline=True)
    assert "settings snippet" in [c.name for c in checks]
    assert CHECK not in [c.name for c in checks]


def test_doctor_prints_nothing_about_a_confirmed_rule_no_file_holds(
    tmp_path: Path,
) -> None:
    root = project(tmp_path, confirmed(RELEASE))
    checks = doctor.run_checks(root, offline=True)
    assert "settings snippet" in [c.name for c in checks]
    assert CHECK not in [c.name for c in checks]
    assert not any(RELEASE in c.detail for c in checks)


@pytest.mark.parametrize(
    ("config_text", "warned", "left_out"),
    [
        pytest.param(confirmed(RELEASE), [CURL], [RELEASE], id="one-confirmed"),
        pytest.param("", [RELEASE, CURL], [], id="no-permissions-section"),
        pytest.param(
            confirmed("Bash(gh release create)"),
            [RELEASE, CURL],
            [],
            id="matching-is-exact",
        ),
    ],
)
def test_the_warning_names_unconfirmed_rules_and_says_how_to_confirm_them(
    tmp_path: Path, config_text: str, warned: list[str], left_out: list[str]
) -> None:
    root = project(tmp_path, config_text, RELEASE, CURL)
    checks = doctor.check_extra_allow(root, config_mod.parse(config_text))
    [warning] = [c for c in checks if c.name == CHECK]
    assert warning.status == doctor.WARN
    for rule in warned:
        assert rule in warning.detail
    for rule in left_out:
        assert rule not in warning.detail
    assert "[permissions] confirmed_allow" in warning.detail
    assert config_mod.CONFIG_PATH in warning.detail
