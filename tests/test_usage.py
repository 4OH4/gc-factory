"""Tests for gc_factory.usage: reading both usage limits, offline."""

from __future__ import annotations

import io
import json
import re
import subprocess
import time
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from functools import partial
from pathlib import Path
from typing import Any, Self

import pytest
from gc_factory import config as config_mod
from gc_factory import usage

TOKEN = "sk-test-secret-token"  # invented
REPLY = {
    "five_hour": {"utilization": 42.4, "resets_at": "2026-10-31T21:00:00+00:00"},
    "seven_day": {"utilization": 12.0, "resets_at": "2026-11-03T09:30:00Z"},
}


def all_lines(payload: Any) -> list[str]:
    result: list[str] = usage.read_limits(lambda: TOKEN, lambda token: payload)
    return result


def lines(payload: Any) -> list[str]:
    """The report without the `parallel:` line, which has its own tests below."""
    return [line for line in all_lines(payload) if not line.startswith("parallel:")]


def parallel(five: float, week: float = 10.0) -> str:
    """The `parallel:` line for the given usage percentages."""
    payload = {
        "five_hour": {**REPLY["five_hour"], "utilization": five},
        "seven_day": {**REPLY["seven_day"], "utilization": week},
    }
    found = [line for line in all_lines(payload) if line.startswith("parallel:")]
    assert len(found) == 1, found
    return found[0]


@pytest.fixture(autouse=True)
def utc(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    monkeypatch.setenv("TZ", "UTC")
    time.tzset()
    yield
    monkeypatch.undo()
    time.tzset()


def gate_unreadable(cwd: Any = None) -> Any:
    raise config_mod.ConfigError("could not reach GitHub")


@pytest.fixture(autouse=True)
def default_thresholds(monkeypatch: pytest.MonkeyPatch) -> None:
    """`main` sets the module's thresholds from the config: put them back after each test,
    and give `main` the defaults rather than whatever config the working folder has. The
    gate's read of the default branch fails, so no test reaches GitHub."""
    for name, value in list(vars(usage).items()):
        if name.isupper():
            monkeypatch.setattr(usage, name, value)
    monkeypatch.setattr(config_mod, "load", lambda cwd=None: config_mod.defaults())
    monkeypatch.setattr(config_mod, "load_for_gate", gate_unreadable)
    # The last fetched copy of the default branch is the clone's own: none in tests.
    monkeypatch.setattr(usage, "last_fetched_limits", lambda: None, raising=False)


@pytest.fixture(autouse=True)
def fixed_clock_and_no_saved_threshold(
    tmp_path_factory: pytest.TempPathFactory, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A clock past REPLY's reset times, so no late rise or check time applies to the tests
    that use it, and a working folder outside any repository, so none reads a real saved
    threshold. The tests of those set both themselves (`Allowance`)."""
    monkeypatch.setattr(
        usage, "now", lambda: datetime(2026, 11, 4, 12, tzinfo=UTC), raising=False
    )
    monkeypatch.chdir(tmp_path_factory.mktemp("no-repo"))


def test_reads_both_limits_and_their_reset_times() -> None:
    assert lines(REPLY) == [
        "5-hour: 42% used, resets 2026-10-31 21:00 +0000",
        "weekly: 12% used, resets 2026-11-03 09:30 +0000",
        "ok: both limits below 90%",
    ]


@pytest.mark.parametrize(
    ("five", "week", "expected"),
    [
        (90.0, 10.0, "pause: 5-hour at or above 90%"),
        (10.0, 95.0, "pause: weekly at or above 90%"),
        (90.0, 90.0, "pause: 5-hour and weekly at or above 90%"),
    ],
)
def test_says_which_limit_calls_for_a_pause(
    five: float, week: float, expected: str
) -> None:
    payload = {
        "five_hour": {**REPLY["five_hour"], "utilization": five},
        "seven_day": {**REPLY["seven_day"], "utilization": week},
    }
    assert next(x for x in lines(payload) if x.startswith("pause:")) == expected


def test_just_below_the_threshold_is_ok() -> None:
    payload = {**REPLY, "seven_day": {**REPLY["seven_day"], "utilization": 89.9}}
    assert lines(payload)[-1] == "ok: both limits below 90%"


def test_a_missing_reset_time_still_shows_the_percentage() -> None:
    payload = {**REPLY, "seven_day": {"utilization": 12.0, "resets_at": None}}
    assert lines(payload)[1] == "weekly: 12% used, resets unknown"


def test_an_unreadable_reset_time_is_shown_as_it_came() -> None:
    payload = {**REPLY, "seven_day": {"utilization": 12.0, "resets_at": "next week"}}
    assert lines(payload)[1] == "weekly: 12% used, resets next week"


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"five_hour": REPLY["five_hour"]},  # no weekly figure: not a reading of "fine"
        {**REPLY, "seven_day": None},
        {**REPLY, "five_hour": {"utilization": "lots"}},
        ["unexpected"],
    ],
)
def test_a_malformed_reply_means_unavailable_not_low_usage(payload: Any) -> None:
    result = lines(payload)
    assert len(result) == 1
    assert result[0].startswith("usage unavailable (")


def test_a_failed_request_never_shows_the_token_and_exits_zero(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    def fail(token: str) -> Any:
        raise OSError(f"could not send Authorization: Bearer {token}")

    monkeypatch.setattr(
        config_mod, "load_for_gate", lambda cwd=None: config_mod.defaults()
    )
    monkeypatch.setattr(
        usage, "read_limits", partial(usage.read_limits, lambda: TOKEN, fail)
    )
    with pytest.raises(SystemExit) as exit_info:
        usage.main()
    assert exit_info.value.code == 0
    out = capsys.readouterr().out
    assert TOKEN not in out
    assert out == "usage unavailable (OSError)\nparallel: 3\n"


def test_missing_credentials_mean_unavailable(tmp_path: Path) -> None:
    def fetcher(token: str) -> Any:
        raise AssertionError("must not make a request with no token")

    result = usage.read_limits(
        lambda: usage.read_token(tmp_path / "none.json"), fetcher
    )
    assert result == ["usage unavailable (FileNotFoundError)", "parallel: 3"]


def test_reads_the_token_from_the_credentials_file(tmp_path: Path) -> None:
    file = tmp_path / "credentials.json"
    file.write_text(
        json.dumps({"claudeAiOauth": {"accessToken": TOKEN}}), encoding="utf-8"
    )
    assert usage.read_token(file) == TOKEN


def test_request_sends_the_token_only_in_the_header(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    seen: dict[str, Any] = {}

    class Reply(io.BytesIO):
        def __enter__(self) -> Self:
            return self

        def __exit__(self, *exc: object) -> None:
            return None

    def urlopen(request: Any, timeout: float) -> Reply:
        seen.update(
            url=request.full_url,
            auth=request.get_header("Authorization"),
            beta=request.get_header("Anthropic-beta"),
            t=timeout,
        )
        return Reply(json.dumps(REPLY).encode())

    monkeypatch.setattr(usage.urllib.request, "urlopen", urlopen)
    assert usage.request_usage(TOKEN) == REPLY
    assert seen == {
        "url": usage.USAGE_URL,
        "auth": f"Bearer {TOKEN}",
        "beta": "oauth-2025-04-20",
        "t": usage.TIMEOUT,
    }
    assert TOKEN not in seen["url"]


def test_nothing_is_written_to_disk(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    lines(REPLY)
    assert list(tmp_path.iterdir()) == []


@pytest.mark.parametrize(
    ("five", "week", "expected"),
    [
        (0.0, 0.0, "parallel: 10"),
        (40.0, 10.0, "parallel: 10"),
        (50.0, 10.0, "parallel: 10"),
        (50.1, 10.0, "parallel: 5"),
        (60.0, 10.0, "parallel: 5"),
        (89.9, 10.0, "parallel: 5"),
        (90.0, 10.0, "parallel: 0"),
        (92.0, 10.0, "parallel: 0"),
        (100.0, 10.0, "parallel: 0"),
        (10.0, 90.0, "parallel: 0"),
        (10.0, 91.0, "parallel: 0"),
    ],
)
def test_parallel_limit_follows_five_hour_usage(
    five: float, week: float, expected: str
) -> None:
    assert parallel(five, week) == expected


def test_low_usage_prints_parallel_10_and_ok() -> None:
    payload = {
        "five_hour": {**REPLY["five_hour"], "utilization": 40.0},
        "seven_day": {**REPLY["seven_day"], "utilization": 10.0},
    }
    result = all_lines(payload)
    assert "parallel: 10" in result
    assert any(line.startswith("ok:") for line in result)
    assert not any(line.startswith("pause:") for line in result)


def test_high_usage_prints_parallel_0_and_pause() -> None:
    result = all_lines(
        {
            "five_hour": {**REPLY["five_hour"], "utilization": 92.0},
            "seven_day": {**REPLY["seven_day"], "utilization": 10.0},
        }
    )
    assert "parallel: 0" in result
    assert any(line.startswith("pause:") for line in result)


def test_a_weekly_limit_of_91_pauses_even_with_low_five_hour_use() -> None:
    result = all_lines(
        {
            "five_hour": {**REPLY["five_hour"], "utilization": 5.0},
            "seven_day": {**REPLY["seven_day"], "utilization": 91.0},
        }
    )
    assert "parallel: 0" in result
    assert any(line.startswith("pause:") for line in result)


def test_unreadable_usage_keeps_the_old_limit_of_3() -> None:
    result = all_lines({})
    assert result[0].startswith("usage unavailable (")
    assert "parallel: 3" in result


def test_unreadable_usage_prints_parallel_3_and_exits_zero(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    def fail(token: str) -> Any:
        raise OSError("down")

    monkeypatch.setattr(
        config_mod, "load_for_gate", lambda cwd=None: config_mod.defaults()
    )
    monkeypatch.setattr(
        usage, "read_limits", partial(usage.read_limits, lambda: TOKEN, fail)
    )
    with pytest.raises(SystemExit) as exit_info:
        usage.main()
    assert exit_info.value.code == 0
    out = capsys.readouterr().out.splitlines()
    assert out[0] == "usage unavailable (OSError)"
    assert "parallel: 3" in out


# --- thresholds from [limits] -----------------------------------------------------------


LIMITS = (
    "[limits]\npause_at = 80.0\nlow_usage_at = 20.0\n"
    "parallel_low = 4\nparallel_high = 2\nparallel_unreadable = 1\n"
)


def run_main(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], payload: Any
) -> list[str]:
    monkeypatch.setattr(config_mod, "load", lambda cwd=None: config_mod.parse(LIMITS))
    monkeypatch.setattr(
        config_mod, "load_for_gate", lambda cwd=None: config_mod.parse(LIMITS)
    )
    reader = partial(usage.read_limits, lambda: TOKEN, lambda token: payload)
    monkeypatch.setattr(usage, "read_limits", reader)
    with pytest.raises(SystemExit) as exit_info:
        usage.main()
    assert exit_info.value.code == 0
    return capsys.readouterr().out.splitlines()


def test_the_thresholds_come_from_the_config(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    payload = {
        "five_hour": {**REPLY["five_hour"], "utilization": 30.0},
        "seven_day": {**REPLY["seven_day"], "utilization": 80.0},
    }
    assert run_main(monkeypatch, capsys, payload)[-3:] == [
        "pause: weekly at or above 80%",
        "weekly pause: wait for the owner ([limits] weekly_resume is off)",
        "parallel: 0",
    ]


def test_the_parallel_figures_come_from_the_config(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    payload = {
        "five_hour": {**REPLY["five_hour"], "utilization": 30.0},
        "seven_day": {**REPLY["seven_day"], "utilization": 10.0},
    }
    assert (
        run_main(monkeypatch, capsys, payload)[-1] == "parallel: 2"
    )  # above low_usage_at


def test_the_unreadable_figure_comes_from_the_config(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    assert run_main(monkeypatch, capsys, {}) == [
        "usage unavailable (KeyError)",
        "parallel: 1",
    ]


def test_a_bad_config_leaves_the_defaults(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    def broken(cwd: Any = None) -> Any:
        raise config_mod.ConfigError(".factory/config.toml: unknown key limits.nope")

    monkeypatch.setattr(config_mod, "load", broken)
    monkeypatch.setattr(
        usage, "read_limits", partial(usage.read_limits, lambda: TOKEN, lambda t: {})
    )
    with pytest.raises(SystemExit) as exit_info:
        usage.main()
    assert exit_info.value.code == 0
    assert capsys.readouterr().out.splitlines()[-1] == "parallel: 3"


# --- [limits] weekly_resume -------------------------------------------------------------

WAIT = "weekly pause: wait for the owner ([limits] weekly_resume is off)"
RESUME = "weekly pause: resume after the reset ([limits] weekly_resume)"


def payload_at(five: float, week: float) -> dict[str, Any]:
    return {
        "five_hour": {**REPLY["five_hour"], "utilization": five},
        "seven_day": {**REPLY["seven_day"], "utilization": week},
    }


def run_with_config(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    config_text: str,
    payload: Any,
    gate_text: str | None = None,
) -> list[str]:
    """`main` with `config_text` in the working tree and `gate_text` (by default the same)
    on the default branch, as the merge gate reads it."""
    gate = config_text if gate_text is None else gate_text
    monkeypatch.setattr(
        config_mod, "load", lambda cwd=None: config_mod.parse(config_text)
    )
    monkeypatch.setattr(
        config_mod, "load_for_gate", lambda cwd=None: config_mod.parse(gate)
    )
    reader = partial(usage.read_limits, lambda: TOKEN, lambda token: payload)
    monkeypatch.setattr(usage, "read_limits", reader)
    with pytest.raises(SystemExit):
        usage.main()
    return capsys.readouterr().out.splitlines()


ON = "[limits]\nweekly_resume = true\n"


def test_a_weekly_pause_without_the_setting_says_to_wait_for_the_owner(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    out = run_with_config(monkeypatch, capsys, "", payload_at(10.0, 95.0))
    assert out[-3:] == ["pause: weekly at or above 90%", WAIT, "parallel: 0"]


def test_a_weekly_pause_with_the_setting_says_to_resume_after_the_reset(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    out = run_with_config(monkeypatch, capsys, ON, payload_at(10.0, 95.0))
    assert out[-3:] == ["pause: weekly at or above 90%", RESUME, "parallel: 0"]


def test_both_limits_high_is_still_a_weekly_pause(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    out = run_with_config(monkeypatch, capsys, ON, payload_at(95.0, 95.0))
    assert RESUME in out


def test_a_five_hour_pause_has_no_weekly_line(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    out = run_with_config(monkeypatch, capsys, ON, payload_at(95.0, 10.0))
    assert not any(line.startswith("weekly pause:") for line in out)


def test_low_usage_output_is_unchanged_with_the_setting_on(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    out = run_with_config(monkeypatch, capsys, ON, payload_at(40.0, 10.0))
    assert out[2:] == ["ok: both limits below 90%", "parallel: 10"]
    assert len(out) == 4


def test_unreadable_usage_has_no_weekly_line(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    out = run_with_config(monkeypatch, capsys, ON, {})
    assert out == ["usage unavailable (KeyError)", "parallel: 3"]


def test_a_config_that_cannot_be_read_never_turns_resuming_on(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    def broken(cwd: Any = None) -> Any:
        raise config_mod.ConfigError(".factory/config.toml: not valid TOML")

    monkeypatch.setattr(config_mod, "load", broken)
    monkeypatch.setattr(config_mod, "load_for_gate", broken)
    reader = partial(usage.read_limits, lambda: TOKEN, lambda t: payload_at(10.0, 95.0))
    monkeypatch.setattr(usage, "read_limits", reader)
    with pytest.raises(SystemExit):
        usage.main()
    out = capsys.readouterr().out.splitlines()
    assert out[-3:] == ["pause: weekly at or above 90%", WAIT, "parallel: 0"]


def test_the_working_trees_copy_alone_never_turns_resuming_on(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    # An uncommitted edit, or a branch checked out in the lead's checkout, turns it on;
    # the default branch's copy, which the merge gate reads, leaves it off.
    out = run_with_config(monkeypatch, capsys, ON, payload_at(10.0, 95.0), gate_text="")
    assert out[-3:] == ["pause: weekly at or above 90%", WAIT, "parallel: 0"]


@pytest.mark.parametrize(
    "error",
    [
        config_mod.ConfigError("could not reach GitHub"),
        OSError("no git"),
        KeyError("x"),
        SystemExit(1),
    ],
)
def test_a_failed_gate_read_says_to_wait_for_the_owner(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    error: Exception,
) -> None:
    def failing(cwd: Any = None) -> Any:
        raise error

    monkeypatch.setattr(config_mod, "load", lambda cwd=None: config_mod.parse(ON))
    monkeypatch.setattr(config_mod, "load_for_gate", failing)
    reader = partial(usage.read_limits, lambda: TOKEN, lambda t: payload_at(10.0, 95.0))
    monkeypatch.setattr(usage, "read_limits", reader)
    with pytest.raises(SystemExit):
        usage.main()
    out = capsys.readouterr().out.splitlines()
    assert out[-3:] == ["pause: weekly at or above 90%", WAIT, "parallel: 0"]


# --- [limits] from the default branch, and the strictest known values when it can't be read ---

# The autouse fixture stubs this out; the tests on a real repository put it back.
REAL_LAST_FETCHED = getattr(usage, "last_fetched_limits", None)
STRICT = (
    "limits: the strictest known values (can't read [limits] from the default branch:"
)


def limits_text(**values: object) -> str:
    return "[limits]\n" + "".join(f"{k} = {v}\n" for k, v in values.items())


# `fetched=REAL` keeps the real last_fetched_limits, reading the clone the test sets up.
REAL = object()


class Run:
    """`main` with the working tree, the default branch and the last fetched copy faked.
    `gate` and `work` are config text, or an exception to raise; `fetched` is the last
    fetched copy's config text, None for no copy, or REAL to read it from the clone."""

    def __init__(self, monkeypatch: pytest.MonkeyPatch) -> None:
        self.mp = monkeypatch
        self.gate_calls = 0

    def __call__(
        self,
        capsys: pytest.CaptureFixture[str],
        payload: Any,
        *,
        gate: str | BaseException = "",
        work: str | BaseException = "",
        fetched: str | object | None = None,
    ) -> list[str]:
        def load(text: str | BaseException) -> Any:
            def fake(cwd: Any = None) -> Any:
                if isinstance(text, BaseException):
                    raise text
                return config_mod.parse(text)

            return fake

        def counting(cwd: Any = None) -> Any:
            self.gate_calls += 1
            return load(gate)(cwd)

        self.mp.setattr(config_mod, "load", load(work))
        self.mp.setattr(config_mod, "load_for_gate", counting)
        if fetched is not REAL:
            text = fetched if isinstance(fetched, str) else None
            self.mp.setattr(
                usage,
                "last_fetched_limits",
                lambda: None if text is None else config_mod.parse(text).data["limits"],
                raising=False,
            )
        reader = partial(usage.read_limits, lambda: TOKEN, lambda t: payload)
        self.mp.setattr(usage, "read_limits", reader)
        with pytest.raises(SystemExit) as exit_info:
            usage.main()
        assert exit_info.value.code == 0
        return capsys.readouterr().out.splitlines()


@pytest.fixture
def run(monkeypatch: pytest.MonkeyPatch) -> Run:
    return Run(monkeypatch)


def test_the_default_branchs_pause_at_beats_the_working_trees(
    run: Run, capsys: pytest.CaptureFixture[str]
) -> None:
    out = run(
        capsys,
        payload_at(92.0, 10.0),
        work=limits_text(pause_at=100),
        gate=limits_text(pause_at=90),
    )
    assert out[-2:] == ["pause: 5-hour at or above 90%", "parallel: 0"]


def test_the_default_branchs_parallel_low_beats_the_working_trees(
    run: Run, capsys: pytest.CaptureFixture[str]
) -> None:
    out = run(
        capsys,
        payload_at(20.0, 10.0),
        work=limits_text(parallel_low=50),
        gate=limits_text(parallel_low=10),
    )
    assert out[-1] == "parallel: 10"


def test_a_looser_merged_value_applies_when_the_read_succeeds(
    run: Run, capsys: pytest.CaptureFixture[str]
) -> None:
    out = run(capsys, payload_at(92.0, 10.0), gate=limits_text(pause_at=95))
    assert out[-2] == "ok: both limits below 95%"
    assert not any(line.startswith(("pause:", "limits:")) for line in out)


def test_unreadable_usage_uses_the_default_branchs_figure(
    run: Run, capsys: pytest.CaptureFixture[str]
) -> None:
    out = run(
        capsys,
        {},
        work=limits_text(parallel_unreadable=9),
        gate=limits_text(parallel_unreadable=2),
    )
    assert out == ["usage unavailable (KeyError)", "parallel: 2"]


@pytest.mark.parametrize(
    ("work", "gate", "expected"),
    [(ON, "", WAIT), ("", ON, RESUME)],
)
def test_weekly_resume_comes_from_the_default_branch(
    run: Run, capsys: pytest.CaptureFixture[str], work: str, gate: str, expected: str
) -> None:
    out = run(capsys, payload_at(10.0, 95.0), work=work, gate=gate)
    assert out[-3:] == ["pause: weekly at or above 90%", expected, "parallel: 0"]


@pytest.mark.parametrize(
    "payload", [payload_at(10.0, 95.0), payload_at(10.0, 10.0), {}]
)
def test_the_default_branch_is_read_exactly_once_per_run(
    run: Run, capsys: pytest.CaptureFixture[str], payload: Any
) -> None:
    run(capsys, payload, gate=ON)
    assert run.gate_calls == 1


def test_a_default_branch_with_no_config_file_uses_the_working_trees(
    run: Run, capsys: pytest.CaptureFixture[str]
) -> None:
    # load_for_gate returns the working tree's config, with a warning, as for the gate.
    text = limits_text(pause_at=80)
    out = run(capsys, payload_at(85.0, 10.0), work=text, gate=text)
    assert out[-2:] == ["pause: 5-hour at or above 80%", "parallel: 0"]
    assert not any(line.startswith("limits:") for line in out)


# --- when the read fails ---------------------------------------------------------------------


def unreadable() -> BaseException:
    return config_mod.DefaultBranchUnreadable("the fetch timed out")


def test_a_failed_read_uses_the_default_when_the_working_tree_is_looser(
    run: Run, capsys: pytest.CaptureFixture[str]
) -> None:
    out = run(
        capsys,
        payload_at(92.0, 10.0),
        gate=unreadable(),
        work=limits_text(pause_at=100),
    )
    assert out[0].startswith(STRICT)
    assert "the fetch timed out" in out[0]
    assert out[-2:] == ["pause: 5-hour at or above 90%", "parallel: 0"]


def test_a_failed_read_uses_the_last_fetched_copy_when_it_is_stricter(
    run: Run, capsys: pytest.CaptureFixture[str]
) -> None:
    out = run(
        capsys,
        payload_at(75.0, 10.0),
        gate=unreadable(),
        work=limits_text(pause_at=100),
        fetched=limits_text(pause_at=70),
    )
    assert out[-2:] == ["pause: 5-hour at or above 70%", "parallel: 0"]


def test_an_invalid_working_tree_cannot_hide_the_last_fetched_copy(
    run: Run, capsys: pytest.CaptureFixture[str]
) -> None:
    out = run(
        capsys,
        payload_at(75.0, 10.0),
        gate=config_mod.ConfigError("not valid TOML"),
        work=config_mod.ConfigError("not valid TOML"),
        fetched=limits_text(pause_at=70),
    )
    assert out[0].startswith(STRICT)
    assert out[-2:] == ["pause: 5-hour at or above 70%", "parallel: 0"]


def test_a_gate_read_that_exits_still_gives_the_working_trees_stricter_value(
    run: Run, capsys: pytest.CaptureFixture[str]
) -> None:
    out = run(
        capsys,
        payload_at(85.0, 10.0),
        gate=SystemExit(1),
        work=limits_text(pause_at=80),
    )
    assert out[0].startswith(STRICT)
    assert out[-2:] == ["pause: 5-hour at or above 80%", "parallel: 0"]


def test_the_reason_is_the_first_line_and_at_most_120_characters(
    run: Run, capsys: pytest.CaptureFixture[str]
) -> None:
    error = config_mod.DefaultBranchUnreadable("x" * 300 + "\nsecond line")
    out = run(capsys, payload_at(10.0, 10.0), gate=error)
    assert "second line" not in out[0]
    assert out[0] == f"{STRICT} {'x' * 120})"


def test_the_fallback_is_never_looser_than_the_defaults(
    run: Run, capsys: pytest.CaptureFixture[str]
) -> None:
    out = run(
        capsys,
        payload_at(92.0, 10.0),
        gate=unreadable(),
        work=limits_text(pause_at=95),
        fetched=limits_text(pause_at=95),
    )
    assert out[-2:] == ["pause: 5-hour at or above 90%", "parallel: 0"]


def test_the_fallback_caps_parallel_high_at_parallel_low() -> None:
    fetched = {"low_usage_at": 80, "parallel_low": 2, "parallel_high": 8}
    limits = usage.fallback_limits([fetched])
    assert limits["low_usage_at"] == 50
    assert limits["parallel_low"] == 2
    assert limits["parallel_high"] == 2
    assert limits["weekly_resume"] is False


def test_the_fallback_gives_what_the_last_fetched_copy_alone_would(
    run: Run, capsys: pytest.CaptureFixture[str]
) -> None:
    fetched = limits_text(low_usage_at=80, parallel_low=2, parallel_high=8)
    out = run(
        capsys,
        payload_at(60.0, 10.0),
        gate=unreadable(),
        work=config_mod.ConfigError("invalid"),
        fetched=fetched,
    )
    assert out[-1] == "parallel: 2"


def test_a_failed_read_never_turns_resuming_on(
    run: Run, capsys: pytest.CaptureFixture[str]
) -> None:
    out = run(capsys, payload_at(10.0, 95.0), gate=unreadable(), work=ON, fetched=ON)
    assert out[-3:] == ["pause: weekly at or above 90%", WAIT, "parallel: 0"]


def test_the_fallback_makes_no_network_call_and_reads_the_gate_once(
    run: Run,
    clone: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    # The real last_fetched_limits runs against a clone. Its git calls are recorded, not
    # refused: a fake that raises would be swallowed by the fallback's fail-open except.
    commit_config(clone, "main", limits_text(pause_at=70))
    real_git = config_mod.git
    git_calls: list[tuple[str, ...]] = []
    gh_calls: list[tuple[str, ...]] = []

    def record_git(
        *args: str, cwd: Path | None = None
    ) -> subprocess.CompletedProcess[str]:
        git_calls.append(args)
        return real_git(*args, cwd=cwd)

    def record_gh(*args: str, **kwargs: Any) -> Any:
        gh_calls.append(args)
        raise AssertionError("no gh call in the fallback")

    def forbidden(*args: Any, **kwargs: Any) -> Any:
        raise AssertionError("no network call in the fallback")

    monkeypatch.setattr(config_mod, "load_default_branch", forbidden)
    monkeypatch.setattr(config_mod, "git", record_git)
    monkeypatch.setattr(config_mod.gh, "run", record_gh)
    out = run(capsys, payload_at(75.0, 10.0), gate=unreadable(), fetched=REAL)
    assert run.gate_calls == 1
    # The clone's copy was read, so the recorded calls are the real function's.
    assert out[-2:] == ["pause: 5-hour at or above 70%", "parallel: 0"]
    assert any("show" in args for args in git_calls), git_calls
    network = {"fetch", "pull", "ls-remote", "remote", "push", "clone"}
    assert not [args for args in git_calls if network & set(args)], git_calls
    assert gh_calls == []


# --- the last fetched copy, from a real repository -------------------------------------------


def git(repo: Path, *args: str) -> None:
    subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True)


def commit_config(repo: Path, branch: str, text: str | None) -> None:
    """A commit with `text` as the config (or none), which refs/remotes/origin/<branch>
    points at, as a fetch leaves it."""
    if text is not None:
        (repo / ".factory").mkdir(exist_ok=True)
        (repo / ".factory" / "config.toml").write_text(text, encoding="utf-8")
        git(repo, "add", "-A")
    git(
        repo,
        "-c",
        "user.name=t",
        "-c",
        "user.email=t@example.invalid",
        "commit",
        "-q",
        "--allow-empty",
        "-m",
        "c",
    )
    git(repo, "update-ref", f"refs/remotes/origin/{branch}", "HEAD")


@pytest.fixture
def clone(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    assert REAL_LAST_FETCHED is not None, "usage.last_fetched_limits is missing"
    monkeypatch.setattr(usage, "last_fetched_limits", REAL_LAST_FETCHED)
    repo = tmp_path / "clone"
    repo.mkdir()
    git(repo, "init", "-q")
    monkeypatch.chdir(repo)
    return repo


def test_the_last_fetched_copy_follows_origin_head(clone: Path) -> None:
    commit_config(clone, "main", limits_text(parallel_low=10))
    commit_config(clone, "trunk", limits_text(parallel_low=4))
    git(clone, "symbolic-ref", "refs/remotes/origin/HEAD", "refs/remotes/origin/trunk")
    limits = usage.last_fetched_limits()
    assert limits is not None
    assert limits["parallel_low"] == 4


def test_the_last_fetched_copy_falls_back_to_origin_main(clone: Path) -> None:
    commit_config(clone, "main", limits_text(pause_at=70))
    limits = usage.last_fetched_limits()
    assert limits is not None
    assert limits["pause_at"] == 70


@pytest.mark.parametrize("text", [None, "[limits\nbroken"])
def test_a_missing_or_invalid_last_fetched_file_means_no_copy(
    clone: Path, text: str | None
) -> None:
    commit_config(clone, "main", text)
    assert usage.last_fetched_limits() is None


def test_no_remote_ref_means_no_copy(clone: Path) -> None:
    assert usage.last_fetched_limits() is None


def test_a_git_timeout_in_the_last_fetched_read_is_skipped_not_fatal(
    clone: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    def timeout(*args: Any, **kwargs: Any) -> Any:
        raise subprocess.TimeoutExpired("git", 1)

    monkeypatch.setattr(config_mod, "git", timeout)
    monkeypatch.setattr(
        config_mod, "load", lambda cwd=None: config_mod.parse(limits_text(pause_at=80))
    )
    reader = partial(usage.read_limits, lambda: TOKEN, lambda t: payload_at(85.0, 10.0))
    monkeypatch.setattr(usage, "read_limits", reader)
    with pytest.raises(SystemExit) as exit_info:
        usage.main()
    assert exit_info.value.code == 0
    assert capsys.readouterr().out.splitlines()[-2:] == [
        "pause: 5-hour at or above 80%",
        "parallel: 0",
    ]


# The last fetched copy, like the gate's read, ignores the checkout's replace refs
# (`git replace`), which would otherwise change what the copy's config reads as.


def rev(name: str) -> str:
    """The object `name` names in the current folder's repository."""
    return subprocess.run(
        ["git", "rev-parse", name], check=True, capture_output=True, text=True
    ).stdout.strip()


@pytest.mark.parametrize("target", ["commit", "blob"])
def test_a_replace_ref_cannot_loosen_the_last_fetched_copy(
    clone: Path, target: str
) -> None:
    path = "" if target == "commit" else ":.factory/config.toml"
    commit_config(clone, "main", limits_text(pause_at=70))
    commit_config(clone, "loose", limits_text(pause_at=100))
    strict, loose = rev(f"refs/remotes/origin/main{path}"), rev(f"origin/loose{path}")
    git(clone, "replace", "-f", strict, loose)
    git(clone, "update-ref", "-d", "refs/remotes/origin/loose")
    git(clone, "config", "core.useReplaceRefs", "true")
    limits = usage.last_fetched_limits()
    assert limits is not None
    assert limits["pause_at"] == 70


def test_every_git_call_in_the_last_fetched_read_ignores_replace_refs(
    clone: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    commit_config(clone, "main", limits_text(pause_at=70))
    real_git = config_mod.git
    calls: list[tuple[str, ...]] = []

    def record(*args: str, cwd: Path | None = None) -> subprocess.CompletedProcess[str]:
        calls.append(args)
        return real_git(*args, cwd=cwd)

    monkeypatch.setattr(config_mod, "git", record)
    limits = usage.last_fetched_limits()
    assert limits is not None
    assert limits["pause_at"] == 70
    assert any("show" in args for args in calls), calls
    for args in calls:
        assert args[:3] == ("--no-replace-objects", "-c", "core.useReplaceRefs=false")


# --- the weekly threshold: saved with --threshold, and the late rise ------------------------

NOW = datetime(2026, 12, 22, 13, 0, tzinfo=UTC)
CHECK = "weekly pause: check again at 2026-12-23 00:00 +0000"  # 16 hours to the reset
NO_RISE = "[limits]\nweekly_final_pause_at = 90\n"


class Allowance:
    """`gc-factory usage` run in a temporary repository, on a fixed clock. Only the endpoint,
    the login file and the config are faked, so every route to a reading goes through them."""

    def __init__(self, folder: Path, mp: pytest.MonkeyPatch) -> None:
        self.mp = mp
        self.now = NOW
        self.reply: Any = None  # an exception means the endpoint can't be reached
        self.config: str | BaseException = ""
        self.repo = folder / "repo"
        self.repo.mkdir()
        git(self.repo, "init", "-q")
        git(self.repo, "commit", "-q", "--allow-empty", "-m", "c")
        self.file = self.repo / ".git" / "gc-factory" / "usage-threshold.json"
        login = folder / "credentials.json"
        login.write_text(json.dumps({"claudeAiOauth": {"accessToken": TOKEN}}))
        mp.setattr(usage.read_token, "__defaults__", (login,))
        mp.setattr(usage.urllib.request, "urlopen", self.urlopen)
        mp.setattr(usage, "now", lambda: self.now, raising=False)
        mp.setattr(config_mod, "load_for_gate", self.load_for_gate)
        mp.chdir(self.repo)

    def urlopen(self, request: Any, timeout: float) -> io.BytesIO:
        if isinstance(self.reply, BaseException):
            raise self.reply
        return io.BytesIO(json.dumps(self.reply).encode())

    def load_for_gate(self, cwd: Any = None) -> Any:
        if isinstance(self.config, BaseException):
            raise self.config
        return config_mod.parse(self.config)

    def used(self, week: float, *, five: float = 10.0, hours: float = 16.0) -> None:
        """Set the reading, with the weekly reset `hours` from now."""
        self.reply = payload_at(five, week)
        reset = self.now + timedelta(hours=hours)
        self.reply["seven_day"]["resets_at"] = reset.isoformat()


@pytest.fixture
def allowance(
    tmp_path: Path, git_env: None, monkeypatch: pytest.MonkeyPatch
) -> Allowance:
    return Allowance(tmp_path, monkeypatch)


def command(capsys: pytest.CaptureFixture[str], *argv: str) -> tuple[Any, list[str]]:
    """The exit code, and the lines printed on either stream, which never show the token."""
    with pytest.raises(SystemExit) as exit_info:
        usage.main(list(argv))
    captured = capsys.readouterr()
    text = captured.out + captured.err
    assert TOKEN not in text
    return exit_info.value.code, text.splitlines()


def starting(out: list[str], prefix: str) -> list[str]:
    return [line for line in out if line.startswith(prefix)]


@pytest.mark.parametrize(
    ("week", "hours", "saved", "config", "pauses"),
    [
        pytest.param(98, 16, "98", "", True, id="at the saved threshold"),
        pytest.param(99, 16, "100", "", False, id="100 may be saved"),
        pytest.param(85, 2, "80", "", True, id="a saved 80 beats the late rise"),
        pytest.param(92, 5, None, "", False, id="exactly five hours before"),
        pytest.param(92, 5 + 1 / 60, None, "", True, id="a minute more than five"),
        pytest.param(99, 2, None, "", True, id="at the late rise's threshold"),
        pytest.param(92, 2, None, NO_RISE, True, id="the late rise off"),
        pytest.param(
            99.2, 2, None, limits_text(pause_at=99.5), False, id="never below pause_at"
        ),
    ],
)
def test_which_weekly_threshold_applies(
    allowance: Allowance,
    capsys: pytest.CaptureFixture[str],
    week: float,
    hours: float,
    saved: str | None,
    config: str,
    pauses: bool,
) -> None:
    allowance.config = config
    allowance.used(week, hours=hours)
    if saved is not None:
        assert command(capsys, "--threshold", saved)[0] == 0
    code, out = command(capsys)
    assert code == 0
    assert bool(starting(out, "pause: weekly")) is pauses, out
    assert ("parallel: 0" in out) is pauses


def test_a_saved_threshold_applies_from_every_worktree_until_the_reset(
    allowance: Allowance, capsys: pytest.CaptureFixture[str]
) -> None:
    allowance.used(92)
    _, before = command(capsys)
    assert starting(before, "pause:") and not starting(before, "threshold:")
    assert not allowance.file.exists()  # a plain reading writes nothing

    code, out = command(capsys, "--threshold", "98")
    assert code == 0
    assert not starting(out, "pause:")
    (line,) = starting(out, "threshold:")
    assert all(x in line for x in ("98%", "2026-12-23 05:00 +0000", "90%")), line
    (ok,) = starting(out, "ok:")
    assert "90%" in ok and "98%" in ok  # each limit's own threshold

    other = allowance.repo.parent / "other"
    git(allowance.repo, "worktree", "add", "-q", str(other))
    allowance.mp.chdir(other)
    assert command(capsys) == (0, out)
    assert usage.threshold_path().resolve() == allowance.file.resolve()
    assert list(allowance.file.parent.iterdir()) == [allowance.file]
    text = allowance.file.read_text(encoding="utf-8")
    assert len(json.loads(text)) == 2 and TOKEN not in text

    allowance.now += timedelta(hours=17)  # past the expiry, in the next week
    allowance.used(92, hours=160)
    assert starting(command(capsys)[1], "pause: weekly")


def test_the_late_rise_is_shown(
    allowance: Allowance, capsys: pytest.CaptureFixture[str]
) -> None:
    allowance.used(92, hours=2)
    (line,) = starting(command(capsys)[1], "threshold:")
    assert all(x in line for x in ("99%", "last 5 hours", "90%")), line


# `five` None is a reply with no 5-hour limit; `rise` None leaves the threshold unchecked.
@pytest.mark.parametrize(
    ("week", "five", "hours", "config", "paused", "rise"),
    [
        pytest.param(98.5, 10, 3, "", None, 99, id="98.5 is below the default"),
        pytest.param(99, 10, 3, "", "weekly at or above 99%", 99, id="99 pauses"),
        pytest.param(90, 10, 6, "", "weekly at or above 90%", None, id="six hours"),
        pytest.param(98.5, None, 3, "", None, 99, id="no 5-hour limit"),
        pytest.param(98.5, 40, 3, "", None, 99, id="5-hour at 40"),
        pytest.param(10, 90, 3, "", "5-hour at or above 90%", None, id="5-hour at 90"),
        pytest.param(
            98,
            10,
            3,
            limits_text(weekly_final_pause_at=98),
            "weekly at or above 98%",
            98,
            id="a configured 98",
        ),
        pytest.param(
            99.5,
            10,
            3,
            limits_text(weekly_final_pause_at=100),
            None,
            100,
            id="a configured 100",
        ),
    ],
)
def test_the_weekly_limit_in_the_last_five_hours(
    allowance: Allowance,
    capsys: pytest.CaptureFixture[str],
    week: float,
    five: float | None,
    hours: float,
    config: str,
    paused: str | None,
    rise: int | None,
) -> None:
    allowance.config = config
    allowance.used(week, five=five or 0, hours=hours)
    if five is None:
        allowance.reply["five_hour"] = None
    code, out = command(capsys)
    assert code == 0
    assert starting(out, "pause:") == ([f"pause: {paused}"] if paused else []), out
    assert ("parallel: 0" in out) is bool(paused)
    if rise:
        (line,) = starting(out, "threshold:")
        assert line.startswith(f"threshold: weekly {rise}% "), line


@pytest.mark.parametrize(("hours", "saved"), [(16, True), (2, False)])
def test_the_five_hour_limit_keeps_pause_at(
    allowance: Allowance, capsys: pytest.CaptureFixture[str], hours: int, saved: bool
) -> None:
    allowance.used(92, five=90, hours=hours)
    if saved:
        command(capsys, "--threshold", "98")
    _, out = command(capsys)
    (pause,) = starting(out, "pause:")
    assert pause.startswith("pause: 5-hour") and "90%" in pause
    assert not starting(out, "weekly pause:")
    assert "parallel: 0" in out


def test_an_unreadable_default_branch_keeps_the_saved_threshold_and_the_lowest_rise(
    allowance: Allowance, capsys: pytest.CaptureFixture[str]
) -> None:
    allowance.config = unreadable()
    allowance.mp.setattr(config_mod, "load", lambda cwd=None: config_mod.parse(NO_RISE))
    allowance.used(92, hours=2)
    assert starting(command(capsys)[1], "pause: weekly")
    command(capsys, "--threshold", "98")
    assert not starting(command(capsys)[1], "pause:")


@pytest.mark.parametrize(
    ("pattern", "replacement"),
    [
        (r"(?s)\A.*\Z", "{not json"),
        (r"(?s)\A.*\Z", "[]"),
        (r"\b98(\.0)?\b", "250"),
        (r"\b98(\.0)?\b", "NaN"),
        (r"\b98(\.0)?\b", '"lots"'),
    ],
)
def test_a_bad_saved_file_counts_as_nothing_saved(
    allowance: Allowance,
    capsys: pytest.CaptureFixture[str],
    pattern: str,
    replacement: str,
) -> None:
    allowance.used(92)
    command(capsys, "--threshold", "98")
    good = allowance.file.read_text(encoding="utf-8")
    bad, changes = re.subn(pattern, replacement, good)
    assert changes == 1, good
    allowance.file.write_text(bad, encoding="utf-8")
    code, out = command(capsys)
    assert code == 0
    assert starting(out, "pause: weekly") and CHECK in out


def test_threshold_default_removes_the_saved_one_without_the_endpoint(
    allowance: Allowance, capsys: pytest.CaptureFixture[str]
) -> None:
    allowance.used(92)
    command(capsys, "--threshold", "98")
    saved = usage.saved_threshold(NOW, allowance.repo)
    assert saved == (98.0, NOW + timedelta(hours=16))
    allowance.reply = OSError("down")
    for _ in range(2):  # with nothing left to remove, it still works
        code, out = command(capsys, "--threshold", "default")
        assert (code, out) == (0, ["usage unavailable (OSError)", "parallel: 3"])
        assert usage.saved_threshold(NOW, allowance.repo) is None


@pytest.mark.parametrize(
    "reply",
    [
        OSError("down"),
        payload_at(10.0, 92.0),  # its reset time has passed
        {**REPLY, "seven_day": {"utilization": 92.0}},
        {**REPLY, "seven_day": {"utilization": 92.0, "resets_at": "next week"}},
    ],
    ids=["unreachable", "reset passed", "no reset time", "unreadable reset time"],
)
def test_a_threshold_with_no_expiry_to_give_it_is_not_saved(
    allowance: Allowance, capsys: pytest.CaptureFixture[str], reply: Any
) -> None:
    allowance.reply = reply
    code, out = command(capsys, "--threshold", "98")
    assert code == 2
    assert len(out) == 1, out  # why, in one line
    assert not allowance.file.exists()


@pytest.mark.parametrize("error", [ValueError, OSError])
def test_an_error_holding_the_token_is_not_printed_by_threshold(
    allowance: Allowance, capsys: pytest.CaptureFixture[str], error: type[Exception]
) -> None:
    # http.client's error for a header it refuses quotes the header, token included.
    allowance.reply = error(f"Invalid header value b'Bearer {TOKEN}\\n'")
    code, out = command(capsys, "--threshold", "98")
    reason = f"usage unavailable ({error.__name__})"
    assert (code, out) == (2, [f"threshold not changed: {reason}"])  # nothing else
    assert not allowance.file.exists()


@pytest.mark.parametrize(
    "argv", [["--threshold", x] for x in ("0", "101", "nan", "lots")] + [["--nope"]]
)
def test_a_bad_argument_exits_2_and_saves_nothing(
    allowance: Allowance, capsys: pytest.CaptureFixture[str], argv: list[str]
) -> None:
    allowance.used(92)
    assert command(capsys, *argv)[0] == 2
    assert not allowance.file.exists()


@pytest.mark.parametrize(
    ("week", "hours", "config", "saved", "expected"),
    [
        pytest.param(92, 16, "", None, CHECK, id="a check at the late rise"),
        pytest.param(92, 16, ON, None, CHECK, id="with weekly_resume on"),
        pytest.param(99, 16, "", None, WAIT, id="the check would still pause"),
        pytest.param(99.5, 16, ON, None, RESUME, id="and with weekly_resume on"),
        pytest.param(92, 2, NO_RISE, None, WAIT, id="the late rise off, near"),
        pytest.param(92, 16, NO_RISE, None, WAIT, id="the late rise off, far"),
        pytest.param(92, 16, "", "91", WAIT, id="a threshold is saved"),
    ],
)
def test_the_weekly_pause_line_names_a_check_only_when_it_could_help(
    allowance: Allowance,
    capsys: pytest.CaptureFixture[str],
    week: float,
    hours: float,
    config: str,
    saved: str | None,
    expected: str,
) -> None:
    allowance.config = config
    allowance.used(week, hours=hours)
    if saved is not None:
        assert command(capsys, "--threshold", saved)[0] == 0
    (line,) = starting(command(capsys)[1], "weekly pause:")
    assert line.startswith(expected)


def test_a_failed_write_leaves_the_saved_threshold_and_no_other_file(
    allowance: Allowance, capsys: pytest.CaptureFixture[str]
) -> None:
    allowance.used(92)
    command(capsys, "--threshold", "98")

    def full(*args: Any) -> None:
        raise OSError("disk full")

    with allowance.mp.context() as mp:
        mp.setattr(usage.os, "replace", full)
        code, out = command(capsys, "--threshold", "95")
    assert (code, out) == (2, ["threshold not changed: disk full"])
    assert list(allowance.file.parent.iterdir()) == [allowance.file]
    assert usage.saved_threshold(NOW) == (98.0, NOW + timedelta(hours=16))


@pytest.mark.parametrize("value", ["98", "default"])
def test_a_git_timeout_never_stops_a_reading_but_refuses_a_change(
    allowance: Allowance, capsys: pytest.CaptureFixture[str], value: str
) -> None:
    allowance.used(92)
    command(capsys, "--threshold", "98")

    def slow(*args: str, cwd: Path | None = None) -> Any:
        raise subprocess.TimeoutExpired("git", 60)

    allowance.mp.setattr(config_mod, "git", slow)
    code, out = command(capsys)
    assert code == 0 and starting(out, "pause: weekly")
    code, out = command(capsys, "--threshold", value)
    assert code == 2 and len(out) == 1, out


def test_different_thresholds_are_each_named_in_a_pause_on_both(
    allowance: Allowance, capsys: pytest.CaptureFixture[str]
) -> None:
    allowance.used(98, five=90)
    _, out = command(capsys, "--threshold", "97.5")
    expected = "pause: 5-hour at or above 90% and weekly at or above 97.5%"
    assert starting(out, "pause:") == [expected]


# --- a package with no 5-hour limit: its entry in the reply is empty ------------------------

NO_FIVE = "5-hour: no limit in force"
EMPTY_ENTRY = {"utilization": None, "resets_at": None}


def weekly_only(week: float, entry: Any = None) -> dict[str, Any]:
    return {**payload_at(0.0, week), "five_hour": entry}


@pytest.mark.parametrize("entry", [None, EMPTY_ENTRY], ids=["null", "null percentage"])
def test_an_empty_five_hour_entry_reads_as_no_five_hour_limit(entry: Any) -> None:
    assert all_lines(weekly_only(12.0, entry)) == [
        NO_FIVE,
        "weekly: 12% used, resets 2026-11-03 09:30 +0000",
        "ok: weekly below 90%",
        "parallel: 10",
    ]


def test_without_a_five_hour_limit_weekly_use_does_not_reduce_parallel() -> None:
    assert all_lines(weekly_only(60.0))[-1] == "parallel: 10"


def test_the_five_hour_limit_applies_again_as_soon_as_the_reply_has_it() -> None:
    first = all_lines(weekly_only(12.0))
    assert first[0] == NO_FIVE and first[-1] == "parallel: 10"

    second = all_lines(payload_at(92.0, 12.0))
    assert second[-2:] == ["pause: 5-hour at or above 90%", "parallel: 0"]


@pytest.mark.parametrize(
    "payload",
    [
        pytest.param({"seven_day": REPLY["seven_day"]}, id="no 5-hour key"),
        pytest.param(
            {**REPLY, "five_hour": {"resets_at": None}}, id="no 5-hour percentage key"
        ),
        pytest.param({**REPLY, "five_hour": {"utilization": "lots"}}, id="5-hour text"),
        pytest.param({**REPLY, "seven_day": None}, id="null weekly"),
        pytest.param({"five_hour": None, "seven_day": None}, id="both null"),
        pytest.param({"five_hour": None}, id="no 5-hour limit, no weekly key"),
        pytest.param(
            {"five_hour": None, "seven_day": EMPTY_ENTRY},
            id="no 5-hour limit, null weekly percentage",
        ),
    ],
)
def test_only_an_empty_five_hour_entry_counts_as_no_limit(payload: Any) -> None:
    result = all_lines(payload)
    assert result[0].startswith("usage unavailable (")
    assert result[1:] == ["parallel: 3"]


@pytest.mark.parametrize(
    ("hours", "expected"),
    [
        pytest.param(
            16,
            ["pause: weekly at or above 90%", CHECK, "parallel: 0"],
            id="pauses before the late rise",
        ),
        pytest.param(
            2,
            ["ok: weekly below 99%", "parallel: 10"],
            id="carries on in the late rise",
        ),
    ],
)
def test_the_weekly_rules_hold_without_a_five_hour_limit(
    allowance: Allowance,
    capsys: pytest.CaptureFixture[str],
    hours: float,
    expected: list[str],
) -> None:
    allowance.used(95, hours=hours)
    allowance.reply["five_hour"] = None
    code, out = command(capsys)
    assert code == 0
    assert out[0] == NO_FIVE
    assert out[-len(expected) :] == expected


def test_a_weekly_threshold_can_be_saved_without_a_five_hour_limit(
    allowance: Allowance, capsys: pytest.CaptureFixture[str]
) -> None:
    allowance.used(92)
    allowance.reply["five_hour"] = None
    code, out = command(capsys, "--threshold", "95")
    assert code == 0, out
    assert usage.saved_threshold(NOW) == (95.0, NOW + timedelta(hours=16))
    assert out[0] == NO_FIVE
    assert out[-2:] == ["ok: weekly below 95%", "parallel: 10"]
