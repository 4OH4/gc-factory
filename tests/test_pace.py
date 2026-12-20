"""Tests for `gc-factory pace`: what the project's priority (`[pace] priority`) means for
the run count, the batch size and the phase size, offline."""

from __future__ import annotations

from pathlib import Path

import pytest
from gc_factory import cli, tier
from gc_factory import config as config_mod
from gc_factory import pace as pace_mod
from support import FIXTURE

ROOT = Path(__file__).resolve().parents[1]

PARALLEL = [
    "priority: parallel work",
    "runs: up to 2 at once",
    "batch: about 5 to 8 tasks",
    (
        "phase: a phase with several distinct features, usually more than about ten tasks, "
        "gets named epics"
    ),
]
CHECK_INS = [
    "priority: check-ins",
    "runs: 1 at a time",
    "batch: about 3 to 4 tasks",
    "phase: about ten tasks at most",
]


@pytest.fixture
def project(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A checkout whose config is the test project's, as both the gate's and the checkout's."""
    (tmp_path / ".factory").mkdir()
    monkeypatch.chdir(tmp_path)
    return tmp_path


def configure(project: Path, extra: str) -> None:
    text = FIXTURE.read_text(encoding="utf-8") + extra
    (project / ".factory" / "config.toml").write_text(text, encoding="utf-8")
    tier.use_config(config_mod.parse(text, "test.toml"))


@pytest.mark.parametrize(
    ("extra", "prefixes", "tail"),
    [
        ("", PARALLEL, ["named epics, each demo-able by itself"]),
        (
            '\n[pace]\npriority = "check-ins"\n',
            CHECK_INS,
            ["the waiter prints no closing: line", "split a larger phase"],
        ),
    ],
    ids=["default", "check-ins"],
)
def test_pace_prints_the_four_lines_for_each_priority(
    project: Path,
    capsys: pytest.CaptureFixture[str],
    extra: str,
    prefixes: list[str],
    tail: list[str],
) -> None:
    configure(project, extra)

    cli.main(["pace"])

    lines = capsys.readouterr().out.splitlines()
    assert len(lines) == 4
    for line, prefix in zip(lines, prefixes, strict=True):
        assert line.startswith(prefix)
    assert all(phrase in "\n".join(lines) for phrase in tail)


@pytest.mark.parametrize(("priority", "runs"), [("parallel", 2), ("check-ins", 1)])
def test_pace_for_reads_the_run_count_from_the_config(priority: str, runs: int) -> None:
    text = FIXTURE.read_text(encoding="utf-8") + f'\n[pace]\npriority = "{priority}"\n'
    found = pace_mod.pace_for(config_mod.parse(text, "test.toml"))
    assert (found.priority, found.runs) == (priority, runs)


@pytest.mark.parametrize("path", ["skills/lead-start/SKILL.md", "agents/architect.md"])
def test_the_lead_and_the_architect_take_their_sizes_from_the_command(
    path: str,
) -> None:
    text = (ROOT / path).read_text(encoding="utf-8")
    assert "gc-factory pace" in text
    assert "5 to 8 tasks" not in text
    assert "more than about ten tasks" not in text
