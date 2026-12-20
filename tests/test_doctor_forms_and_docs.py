"""Tests for `doctor.check_issue_forms` and for where the method's plugin-only sections live
(no network)."""

from __future__ import annotations

from pathlib import Path

import pytest
from gc_factory import cli, doctor, setup
from support import git

FORMS = ("agent-task.yml", "needs-human.yml", "idea-or-bug.yml", "config.yml")


def write_forms(root: Path, skip: tuple[str, ...] = (), **bodies: str) -> None:
    folder = root / ".github/ISSUE_TEMPLATE"
    folder.mkdir(parents=True)
    for name in FORMS:
        if name not in skip:
            (folder / name).write_text(
                bodies.get(name, "name: A form\nbody: []\n"), encoding="utf-8"
            )


def about(checks: list[doctor.Check], status: str, form: str) -> list[doctor.Check]:
    return [c for c in checks if c.status == status and form in f"{c.name} {c.detail}"]


def test_forms_all_present_and_filled_give_an_ok_line(tmp_path: Path) -> None:
    write_forms(tmp_path)
    checks = doctor.check_issue_forms(tmp_path)
    assert checks and all(c.status == doctor.OK for c in checks)


def test_a_form_with_an_unfilled_placeholder_fails_naming_the_file(
    tmp_path: Path,
) -> None:
    # The line PR #35 left behind when it copied two forms by hand.
    write_forms(
        tmp_path, **{"agent-task.yml": "body:\n  - options:\n      - {{AREA}}\n"}
    )
    checks = doctor.check_issue_forms(tmp_path)
    assert len(about(checks, doctor.FAIL, "agent-task.yml")) == 1
    assert not about(checks, doctor.FAIL, "needs-human.yml")


@pytest.mark.parametrize("form", FORMS)
def test_a_missing_form_warns_naming_the_file(tmp_path: Path, form: str) -> None:
    write_forms(tmp_path, skip=(form,))
    checks = doctor.check_issue_forms(tmp_path)
    assert len(about(checks, doctor.WARN, form)) == 1
    assert not [c for c in checks if c.status == doctor.FAIL]


def test_with_no_forms_folder_every_form_warns(tmp_path: Path) -> None:
    checks = doctor.check_issue_forms(tmp_path)
    for form in FORMS:
        assert about(checks, doctor.WARN, form), form


def test_run_checks_includes_the_form_checks(
    tmp_path: Path, git_env: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = tmp_path / "r"
    git("init", "-q", "-b", "main", str(root), cwd=tmp_path)
    git("remote", "add", "origin", "https://github.com/example-owner/r.git", cwd=root)
    monkeypatch.chdir(root)
    cli.main(["init", "--owner", "example-owner", "--name", "R"])
    form = root / ".github/ISSUE_TEMPLATE/agent-task.yml"
    form.write_text(
        form.read_text(encoding="utf-8") + "\n# - {{AREA}}\n", encoding="utf-8"
    )
    assert about(doctor.run_checks(root, offline=True), doctor.FAIL, "agent-task.yml")


def test_the_shipped_templates_hold_no_area_placeholder() -> None:
    for path in setup.TEMPLATES.rglob("*"):
        if path.is_file():
            assert "{{AREA}}" not in path.read_text(encoding="utf-8"), path.name
