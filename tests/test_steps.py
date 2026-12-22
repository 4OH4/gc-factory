"""Tests for gc_factory.steps: the lead's how-to for one case, printed on demand (no network)."""

from __future__ import annotations

from datetime import datetime

import pytest
from gc_factory import cli, steps
from gc_factory import config as config_mod

TOPICS = (
    "design",
    "evaluation",
    "needs-human",
    "second-review",
    "referral",
    "stop-the-line",
    "owner-comment",
    "other",
    "stalled",
    "hung",
    "needs-human-pr",
    "unreachable",
    "waiter-error",
    "orphan",
    "pause-5h",
    "pause-weekly",
    "release",
    "kept-back",
    "triage",
    "long-task",
    "carried",
    "pause-override",
    "chain",
)
PROMPT = 'Lead usage check: follow /gc-factory:lead-start "Usage pauses".'


def run(
    argv: list[str], capsys: pytest.CaptureFixture[str]
) -> tuple[int | str | None, str]:
    code: int | str | None = 0
    try:
        steps.main(argv)
    except SystemExit as stop:
        code = stop.code
    captured = capsys.readouterr()
    return code, captured.out + captured.err


def test_every_topic_the_task_names_has_text() -> None:
    assert set(TOPICS) <= set(steps.TOPICS)
    assert all(steps.TOPICS[t].strip() for t in TOPICS)


def test_pause_5h_prints_the_cron_call_for_five_minutes_after_the_reset(
    capsys: pytest.CaptureFixture[str],
) -> None:
    code, out = run(["pause-5h", "--reset", "2026-12-21T09:12:00+00:00"], capsys)
    assert code == 0
    assert "17 9 21 12 *" in out
    assert "recurring: false" in out
    assert PROMPT in out


def test_a_check_that_would_fall_on_the_hour_or_half_hour_moves_a_minute_later() -> (
    None
):
    reset = datetime.fromisoformat("2026-12-21T14:55:00+00:00")
    assert steps.cron_after(reset) == "1 15 21 12 *"
    half = datetime.fromisoformat("2026-12-21T14:25:00+00:00")
    assert steps.cron_after(half) == "31 14 21 12 *"


def test_the_cron_expression_is_in_the_resets_own_local_time() -> None:
    reset = datetime.fromisoformat("2026-12-21T09:12:00+01:00")
    assert steps.cron_after(reset) == "17 9 21 12 *"
    assert steps.cron_after(reset, minutes=10) == "22 9 21 12 *"


def test_an_unknown_topic_exits_2_and_lists_the_topics(
    capsys: pytest.CaptureFixture[str],
) -> None:
    code, out = run(["nonsense"], capsys)
    assert code == 2
    assert all(t in out for t in TOPICS)
    with pytest.raises(ValueError):
        steps.text("nonsense")


def test_no_topic_lists_every_topic_one_line_each(
    capsys: pytest.CaptureFixture[str],
) -> None:
    code, out = run([], capsys)
    assert code == 0
    lines = out.splitlines()
    for topic in TOPICS:
        assert len([x for x in lines if x.split()[:1] == [topic]]) == 1


def test_the_method_upgrade_topic_prints_and_is_listed(
    capsys: pytest.CaptureFixture[str],
) -> None:
    code, out = run(["method-upgrade"], capsys)
    assert code == 0, out
    assert out.strip() == steps.TOPICS["method-upgrade"].strip()
    _, listed = run([], capsys)
    assert [x for x in listed.splitlines() if x.split()[:1] == ["method-upgrade"]]


def test_the_command_is_registered_in_the_launcher_and_its_help(
    capsys: pytest.CaptureFixture[str],
) -> None:
    cli.main(["help"])
    assert "gc-factory steps" in capsys.readouterr().out
    cli.main(["steps", "stalled"])
    assert capsys.readouterr().out.strip() == steps.TOPICS["stalled"].strip()


def test_the_second_review_topic_says_what_follows_a_failed_third_review() -> None:
    text = steps.TOPICS["second-review"]
    assert "third" in text and "Phase Log" in text and "human" in text


@pytest.mark.parametrize("resume", [False, True])
def test_pause_weekly_prints_its_cron_call_only_when_weekly_resume_is_on(
    resume: bool,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    config = config_mod.parse(f"[limits]\nweekly_resume = {str(resume).lower()}\n")
    monkeypatch.setattr(config_mod, "load", lambda cwd=None: config)
    monkeypatch.setattr(config_mod, "load_for_gate", lambda cwd=None: config)
    code, out = run(["pause-weekly", "--reset", "2026-12-21T09:12:00+00:00"], capsys)
    assert code == 0
    assert ("CronCreate call" in out) is resume


@pytest.mark.parametrize("resume", [False, True])
def test_pause_weekly_check_prints_its_cron_call_whatever_weekly_resume_says(
    resume: bool,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    config = config_mod.parse(f"[limits]\nweekly_resume = {str(resume).lower()}\n")
    monkeypatch.setattr(config_mod, "load", lambda cwd=None: config)
    code, out = run(["pause-weekly", "--check", "2026-12-23 00:00 +0000"], capsys)
    assert code == 0
    assert "CronCreate call" in out and PROMPT in out
    assert "cron: 5 0 23 12 *" in out


@pytest.mark.parametrize(
    "argv",
    [
        ["pause-5h", "--check", "2026-12-23 00:00 +0000"],
        ["pause-weekly", "--check", "soon"],
        ["pause-weekly", "--check", "2026-12-23 00:00 +0000"]
        + ["--reset", "2026-12-23 05:00 +0000"],
    ],
)
def test_a_check_that_does_not_apply_is_refused(
    argv: list[str], capsys: pytest.CaptureFixture[str]
) -> None:
    code, out = run(argv, capsys)
    assert code == 2
    assert "--check" in out and "unrecognized arguments" not in out


@pytest.mark.parametrize(
    ("at_milestone", "early_project", "first", "publishes"),
    [
        (False, False, "release: off", False),
        (True, True, "release: none", False),
        (True, False, "release: on", True),
    ],
)
def test_release_text_starts_with_the_line_that_says_which_case_it_is(
    at_milestone: bool, early_project: bool, first: str, publishes: bool
) -> None:
    text = steps.release_text(at_milestone, early_project)
    assert text.splitlines()[0] == first
    assert ("gh release create" in text) is publishes


@pytest.mark.parametrize("enabled", [False, True])
def test_the_release_topic_reads_the_default_branchs_config(
    enabled: bool,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    config = config_mod.parse(f"[release]\nat_milestone = {str(enabled).lower()}\n")
    monkeypatch.setattr(config_mod, "load_for_gate", lambda cwd=None: config)
    code, out = run(["release"], capsys)
    assert code == 0
    assert out.splitlines()[0] == ("release: on" if enabled else "release: off")


def test_the_release_topic_passes_early_project_from_the_default_branchs_config(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    config = config_mod.parse(
        "[release]\nat_milestone = true\n[tiers]\nearly_project = true\n"
    )
    monkeypatch.setattr(config_mod, "load_for_gate", lambda cwd=None: config)
    code, out = run(["release"], capsys)
    assert code == 0
    assert out.splitlines()[0] == "release: none"


def test_an_unreadable_default_branch_config_means_no_release_with_the_reason(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    def refuse(cwd: object = None) -> object:
        raise config_mod.ConfigError("bad toml in the fake")

    monkeypatch.setattr(config_mod, "load_for_gate", refuse)
    code, out = run(["release"], capsys)
    assert code == 0
    assert out.splitlines()[0] == "release: off"
    assert "bad toml in the fake" in out
    assert "gh release create" not in out


def test_a_failed_read_of_the_default_branch_through_gh_prints_release_off(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    def gh_fails(cwd: object = None) -> object:
        raise SystemExit("failed: gh api repos/o/r (HTTP 502)")  # as gh.run does

    monkeypatch.setattr(config_mod, "load_for_gate", gh_fails)
    code, out = run(["release"], capsys)
    assert code == 0
    assert out.splitlines()[0] == "release: off"
    assert "gh release create" not in out


def test_the_release_steps_check_for_workflows_before_gh_release_create() -> None:
    text = steps.release_text(True, False)
    assert ".github/workflows" in text
    assert text.index(".github/workflows") < text.index("gh release create")
