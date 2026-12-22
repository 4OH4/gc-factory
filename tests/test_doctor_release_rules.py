"""With `[release] at_milestone` on, the settings snippet carries the release permissions
and the doctor warns when the project's settings lack them."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from gc_factory import cli, doctor, setup
from gc_factory import config as config_mod

ALLOW = "Bash(gh release create:*)"
DENY = "Bash(gh release delete:*)"
CHECK = "release permissions"
PROJECT = "[project]\nrepo = 'me/app'\n"
OFF = PROJECT
ON = PROJECT + "[release]\nat_milestone = true\n"
EARLY = ON + "[tiers]\nearly_project = true\n"
TEMPLATE = (
    Path(__file__).resolve().parents[1] / "templates" / "settings" / "settings.json"
)


def printed_settings(
    root: Path,
    config_text: str,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> str:
    """What `gc-factory settings` prints in a project holding this config."""
    file = root / config_mod.CONFIG_PATH
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(config_text, encoding="utf-8")
    monkeypatch.chdir(root)
    cli.main(["settings"])
    return capsys.readouterr().out


def snippet_rules(config_text: str) -> dict[str, list[str]]:
    return json.loads(setup.snippet(config_mod.parse(config_text)))["permissions"]


def settings_checks(
    root: Path, config_text: str, **files: dict[str, list[str]]
) -> dict[str, doctor.Check]:
    """The doctor's settings checks by name. Each keyword is a settings file's stem
    (`settings`, `local`) with the rules it holds."""
    names = {"settings": "settings.json", "local": "settings.local.json"}
    (root / ".claude").mkdir(exist_ok=True)
    for stem, rules in files.items():
        (root / ".claude" / names[stem]).write_text(
            json.dumps({"permissions": rules}), encoding="utf-8"
        )
    checks = doctor.check_settings(root, config_mod.parse(config_text))
    return {c.name: c for c in checks}


def without(rules: dict[str, list[str]], *dropped: str) -> dict[str, list[str]]:
    return {k: [r for r in v if r not in dropped] for k, v in rules.items()}


@pytest.mark.parametrize(
    "config_text",
    [pytest.param(ON, id="on"), pytest.param(EARLY, id="on-with-early-project")],
)
def test_settings_prints_the_release_rules_when_the_project_releases(
    tmp_path: Path,
    config_text: str,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    out = printed_settings(tmp_path, config_text, monkeypatch, capsys)
    on = json.loads(out)["permissions"]
    off = snippet_rules(OFF)
    assert on["allow"] == [*off["allow"], ALLOW]
    assert on["deny"] == [*off["deny"], DENY]
    for rule in (ALLOW, DENY):  # laid out as the template's own rules are
        assert f'\n      "{rule}"\n' in out


@pytest.mark.parametrize(
    "config_text",
    [
        pytest.param(OFF, id="no-release-section"),
        pytest.param(PROJECT + "[release]\nat_milestone = false\n", id="false"),
    ],
)
def test_settings_prints_the_template_exactly_when_the_project_does_not_release(
    tmp_path: Path,
    config_text: str,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    expected = (
        TEMPLATE.read_text(encoding="utf-8")
        .replace("{{REPO}}", "me/app")
        .replace("{{DEFAULT_BRANCH}}", "main")
    )
    out = printed_settings(tmp_path, config_text, monkeypatch, capsys)
    assert out == expected + "\n"


def test_doctor_warns_but_does_not_fail_when_both_release_rules_are_missing(
    tmp_path: Path,
) -> None:
    checks = settings_checks(tmp_path, ON, settings=snippet_rules(OFF))
    assert checks["settings snippet"].status == doctor.OK
    warning = checks[CHECK]
    assert warning.status == doctor.WARN
    assert ALLOW in warning.detail and DENY in warning.detail
    assert "allow" in warning.detail and "deny" in warning.detail
    assert ".claude/settings.json" in warning.detail


def test_doctor_names_only_the_release_rule_that_is_missing(tmp_path: Path) -> None:
    rules = without(snippet_rules(ON), DENY)
    warning = settings_checks(tmp_path, ON, settings=rules)[CHECK]
    assert warning.status == doctor.WARN
    assert DENY in warning.detail
    assert ALLOW not in warning.detail


def test_doctor_reads_the_release_rules_across_both_settings_files(
    tmp_path: Path,
) -> None:
    checks = settings_checks(
        tmp_path,
        ON,
        settings=without(snippet_rules(ON), DENY),
        local={"deny": [DENY]},
    )
    assert checks[CHECK].status == doctor.OK


@pytest.mark.parametrize(
    ("config_text", "warned"),
    [pytest.param(ON, False, id="on"), pytest.param(OFF, True, id="off")],
)
def test_the_release_allow_rule_is_extra_only_when_the_project_does_not_release(
    tmp_path: Path, config_text: str, warned: bool
) -> None:
    rules = snippet_rules(OFF)
    rules["allow"].append(ALLOW)
    checks = settings_checks(tmp_path, config_text, settings=rules)
    extra = checks.get("extra allow rules")
    assert (extra is not None and ALLOW in extra.detail) is warned


def test_doctor_has_no_release_check_when_the_project_does_not_release(
    tmp_path: Path,
) -> None:
    checks = settings_checks(tmp_path, OFF, settings=snippet_rules(OFF))
    assert "settings snippet" in checks
    assert CHECK not in checks


def test_doctor_still_fails_on_another_missing_deny_rule_when_the_project_releases(
    tmp_path: Path,
) -> None:
    other = "Bash(gh pr merge:*)"
    rules = without(snippet_rules(ON), other)
    check = settings_checks(tmp_path, ON, settings=rules)["settings snippet"]
    assert check.status == doctor.FAIL
    assert other in check.detail
