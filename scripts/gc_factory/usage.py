"""Print how much of the 5-hour and weekly usage limits is used, and when each resets,
then `parallel: <n>`, the number of issues allowed in progress at once.

  gc-factory usage [--threshold PERCENT|default]

The delivery manager runs this before starting a task (docs/AUTOMATION.md §11). The
thresholds and weekly_resume are [limits] in .factory/config.toml, read once per run as the
merge gate reads it: the default branch's copy, never the working tree's (except that, as
for the gate, a new repository whose default branch has no config yet uses the working
tree's). If that can't be read, per threshold the lowest of the plugin's default, the
working tree's value and the last fetched copy of the default branch applies, weekly_resume
is off, and the first line says so. It reads
the endpoint behind Claude Code's own /usage view, using the local login token. The
token only ever goes in the request header: it is never printed or saved, and no
response is cached.

The endpoint is undocumented, so a failed lookup prints "usage unavailable" followed by "parallel: <n>" and exits 0:
if usage can't be read, work continues as normal.

Not every package has a 5-hour limit. When the reply's 5-hour entry is empty, none is in
force: the weekly limit alone applies, and parallel_low tasks may run until it pauses.

The 5-hour limit pauses at pause_at. The weekly limit pauses at the first of these that
applies: the threshold --threshold saved, until the weekly reset it was saved for; in the
last FINAL_HOURS before the reset, the higher of pause_at and weekly_final_pause_at;
pause_at. The saved threshold is a file in the repository's common git directory, so every
worktree reads the same one, and it holds only the percentage and its expiry. The lead sets
it only on the owner's word. `--threshold default` removes it.

On a weekly pause it also prints what the lead should do: check again when the last
FINAL_HOURS start, if the higher threshold would then let work carry on, or else what
weekly_resume says.

Requirements: Python 3.11+ (standard library only).
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any, NoReturn

# relies on AN-02 (the endpoint and its reply shape) and AN-01 (the two windows)
USAGE_URL = "https://api.anthropic.com/api/oauth/usage"
# relies on CC-06 (the login token in this file)
CREDENTIALS = Path.home() / ".claude" / ".credentials.json"
TIMEOUT = 10
# Tasks allowed in progress at once: many while the 5-hour window has room, fewer as it
# fills, none near the limit. The unreadable figure is used when usage can't be read.
# These are the defaults; main() takes [limits] from the project's config.
PAUSE_AT = 90.0
WEEKLY_FINAL_PAUSE_AT = 98.0
LOW_USAGE_AT = 50.0
PARALLEL_LOW = 10
PARALLEL_HIGH = 5
UNREADABLE_PARALLEL = 3
WEEKLY_RESUME = False
# The hours before the weekly reset in which WEEKLY_FINAL_PAUSE_AT applies: one 5-hour window.
FINAL_HOURS = 5


def apply_limits(limits: dict[str, Any]) -> None:
    """Take the thresholds from [limits] in the project's config."""
    global PAUSE_AT, LOW_USAGE_AT, PARALLEL_LOW, PARALLEL_HIGH, UNREADABLE_PARALLEL
    global WEEKLY_RESUME, WEEKLY_FINAL_PAUSE_AT
    PAUSE_AT = float(limits["pause_at"])
    WEEKLY_FINAL_PAUSE_AT = float(limits["weekly_final_pause_at"])
    LOW_USAGE_AT = float(limits["low_usage_at"])
    PARALLEL_LOW = int(limits["parallel_low"])
    PARALLEL_HIGH = int(limits["parallel_high"])
    UNREADABLE_PARALLEL = int(limits["parallel_unreadable"])
    WEEKLY_RESUME = limits.get("weekly_resume") is True


THRESHOLDS = (
    "pause_at",
    "weekly_final_pause_at",
    "low_usage_at",
    "parallel_low",
    "parallel_high",
    "parallel_unreadable",
)


def working_limits() -> dict[str, Any] | None:
    """[limits] from the working tree's config, or None if it can't be read."""
    try:
        from . import config as config_mod

        return dict(config_mod.load().data["limits"])
    except (Exception, SystemExit):  # noqa: BLE001
        return None


def last_fetched_limits() -> dict[str, Any] | None:
    """[limits] from the copy of the default branch this clone last fetched, read locally
    (no fetch, no gh). The branch is the target of refs/remotes/origin/HEAD, else the
    default's name, never one from the working tree's config. None on any failure."""
    try:
        from . import config as config_mod

        head = config_mod.git(
            *config_mod.IGNORE_REPLACE_REFS,
            "symbolic-ref",
            "--quiet",
            "refs/remotes/origin/HEAD",
        )
        ref = head.stdout.strip() if head.returncode == 0 else ""
        if not ref:
            branch = config_mod.DEFAULTS["project"]["default_branch"]
            ref = f"refs/remotes/origin/{branch}"
        shown = config_mod.git(
            *config_mod.IGNORE_REPLACE_REFS,
            "show",
            f"{ref}:{config_mod.CONFIG_PATH}",
        )
        if shown.returncode != 0:
            return None
        return dict(config_mod.parse(shown.stdout).data["limits"])
    except (Exception, SystemExit):  # noqa: BLE001
        return None


def fallback_limits(sources: list[dict[str, Any]]) -> dict[str, Any]:
    """The strictest values known: per threshold, the lowest of the plugin's default and
    each source. parallel_high is capped at parallel_low, so the result never allows more
    tasks than any one source would at some usage. weekly_resume is off."""
    from . import config as config_mod

    result = dict(config_mod.DEFAULTS["limits"])
    for key in THRESHOLDS:
        result[key] = min(src[key] for src in [result, *sources] if key in src)
    result["parallel_high"] = min(result["parallel_high"], result["parallel_low"])
    result["weekly_resume"] = False
    return result


def gate_limits() -> tuple[dict[str, Any], str | None]:
    """[limits] as the merge gate reads it (the default branch's config) and None, or, if
    that can't be read, the strictest known values and the reason."""
    try:
        from . import config as config_mod

        return dict(config_mod.load_for_gate().data["limits"]), None
    except (Exception, SystemExit) as exc:  # noqa: BLE001  gh.run exits on a timeout
        text = str(exc.code) if isinstance(exc, SystemExit) else str(exc)
        lines = text.strip().splitlines()
        reason = (lines[0] if lines else type(exc).__name__)[:120]
    sources = [s for s in (working_limits(), last_fetched_limits()) if s is not None]
    return fallback_limits(sources), reason


def now() -> datetime:
    return datetime.now(UTC)


def threshold_path(cwd: Path | None = None) -> Path:
    """The saved weekly threshold's file, the same one from every worktree."""
    from . import config as config_mod

    result = config_mod.git(
        "rev-parse", "--path-format=absolute", "--git-common-dir", cwd=cwd
    )
    if result.returncode != 0:
        raise FileNotFoundError("not in a git repository")
    return Path(result.stdout.strip()) / "gc-factory" / "usage-threshold.json"


def save_threshold(percent: float, until: datetime, cwd: Path | None = None) -> None:
    path = threshold_path(cwd)
    path.parent.mkdir(parents=True, exist_ok=True)
    # Atomic: agents in other worktrees read this file at any time.
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=f".{path.stem}.", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump({"percent": percent, "until": until.isoformat()}, handle)
        os.replace(tmp, path)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise


def saved_threshold(
    now: datetime, cwd: Path | None = None
) -> tuple[float, datetime] | None:
    """The saved weekly threshold and its expiry, or None when none is in force. A file that
    can't be read or makes no sense counts as none, so that it never stops a reading."""
    try:
        data = json.loads(threshold_path(cwd).read_text(encoding="utf-8"))
        percent, until = data["percent"], datetime.fromisoformat(data["until"])
        if 0 < percent <= 100 and now < until:
            return float(percent), until
    except Exception:  # noqa: BLE001
        return None
    return None


def weekly_threshold(
    resets_at: datetime | None, now: datetime, saved: float | None
) -> float:
    """The weekly use at which work pauses: the saved threshold, else the late rise in the
    last FINAL_HOURS before the reset, else PAUSE_AT."""
    if saved is not None:
        return saved
    if resets_at and timedelta(0) < resets_at - now <= timedelta(hours=FINAL_HOURS):
        return max(PAUSE_AT, WEEKLY_FINAL_PAUSE_AT)
    return PAUSE_AT


LIMITS = (("5-hour", "five_hour"), ("weekly", "seven_day"))


@dataclass
class Limit:
    name: str
    percent: float
    resets_at: str  # as printed
    reset: datetime | None = None  # the same time, or None when it can't be read


def read_token(credentials: Path = CREDENTIALS) -> str:
    token: str = json.loads(credentials.read_text(encoding="utf-8"))["claudeAiOauth"][
        "accessToken"
    ]
    return token


def request_usage(token: str) -> Any:
    request = urllib.request.Request(
        USAGE_URL,
        headers={
            "Authorization": f"Bearer {token}",
            "anthropic-beta": "oauth-2025-04-20",
        },
    )
    with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
        return json.load(response)


def parse_reset(value: Any) -> datetime | None:
    try:
        return datetime.fromisoformat(str(value)).astimezone()
    except ValueError:
        return None


def local_time(moment: datetime) -> str:
    """Local time with its offset, as cron schedules need local time."""
    return moment.astimezone().strftime("%Y-%m-%d %H:%M %z")


def format_reset(value: Any) -> str:
    """A reset time as printed; one that can't be read is shown as it came."""
    if not value:
        return "unknown"
    moment = parse_reset(value)
    return local_time(moment) if moment else str(value)


def parse_usage(payload: dict[str, Any]) -> list[Limit]:
    """The limits from the endpoint's reply: both, or the weekly one alone when the 5-hour
    entry is there but empty (null, or a null utilization). Raises KeyError, TypeError or
    ValueError if anything else is missing or malformed, so a partial reading can't look
    like low usage."""
    five_hour = payload["five_hour"]
    no_five_hour = five_hour is None or (
        isinstance(five_hour, dict)
        and "utilization" in five_hour
        and five_hour["utilization"] is None
    )
    return [
        Limit(
            name,
            float(payload[key]["utilization"]),
            format_reset(payload[key].get("resets_at")),
            parse_reset(payload[key].get("resets_at")),
        )
        for name, key in LIMITS
        if not (no_five_hour and key == "five_hour")
    ]


def parallel_limit(limits: list[Limit], weekly_at: float) -> int:
    """How many issues may be in progress at once, from the 5-hour use (weekly only pauses).
    With no 5-hour limit, PARALLEL_LOW until the weekly pause."""
    if reached(limits, weekly_at):
        return 0
    five_hour = next((lim.percent for lim in limits if lim.name == "5-hour"), None)
    if five_hour is None or five_hour <= LOW_USAGE_AT:
        return PARALLEL_LOW
    return PARALLEL_HIGH


def reached(limits: list[Limit], weekly_at: float) -> dict[str, float]:
    """Each limit at or above its threshold, with that threshold."""
    thresholds = {"5-hour": PAUSE_AT, "weekly": weekly_at}
    return {
        lim.name: thresholds[lim.name]
        for lim in limits
        if lim.percent >= thresholds[lim.name]
    }


def weekly_pause_line(weekly: Limit, at: datetime, saved: bool) -> str:
    """What the lead does on a weekly pause: check again when the late rise starts, if work
    could then carry on, or else what weekly_resume says."""
    if (
        weekly.reset
        and not saved
        and at < (rise := weekly.reset - timedelta(hours=FINAL_HOURS))
        and PAUSE_AT < WEEKLY_FINAL_PAUSE_AT
        and weekly.percent < WEEKLY_FINAL_PAUSE_AT
    ):
        return f"weekly pause: check again at {local_time(rise)}"
    if WEEKLY_RESUME:
        return "weekly pause: resume after the reset ([limits] weekly_resume)"
    return "weekly pause: wait for the owner ([limits] weekly_resume is off)"


def report(limits: list[Limit]) -> list[str]:
    at = now()
    saved = saved_threshold(at)
    weekly = next(lim for lim in limits if lim.name == "weekly")
    weekly_at = weekly_threshold(weekly.reset, at, saved[0] if saved else None)
    has_five_hour = any(lim.name == "5-hour" for lim in limits)
    lines = [] if has_five_hour else ["5-hour: no limit in force"]
    lines += [
        f"{lim.name}: {lim.percent:.0f}% used, resets {lim.resets_at}" for lim in limits
    ]
    if weekly_at != PAUSE_AT:
        when = (
            f"until {local_time(saved[1])}"
            if saved
            else f"in the last {FINAL_HOURS} hours before the reset"
        )
        lines.append(
            f"threshold: weekly {weekly_at:g}% {when} (normally {PAUSE_AT:g}%)"
        )
    over = reached(limits, weekly_at)
    if over:
        if len(set(over.values())) == 1:
            text = f"{' and '.join(over)} at or above {next(iter(over.values())):g}%"
        else:
            text = " and ".join(f"{n} at or above {t:g}%" for n, t in over.items())
        lines.append(f"pause: {text}")
        if "weekly" in over:
            lines.append(weekly_pause_line(weekly, at, saved is not None))
    elif not has_five_hour:
        lines.append(f"ok: weekly below {weekly_at:g}%")
    elif weekly_at == PAUSE_AT:
        lines.append(f"ok: both limits below {PAUSE_AT:g}%")
    else:
        lines.append(f"ok: 5-hour below {PAUSE_AT:g}%, weekly below {weekly_at:g}%")
    lines.append(f"parallel: {parallel_limit(limits, weekly_at)}")
    return lines


def read_limits(
    token_reader: Callable[[], str] = read_token,
    fetcher: Callable[[str], Any] = request_usage,
) -> list[str]:
    try:
        return report(parse_usage(fetcher(token_reader())))
    except Exception as exc:  # noqa: BLE001
        # Only the type: the text of an HTTP or parsing error could echo a header or the
        # credentials file. Any failure here must leave work running, not stop it.
        return [
            f"usage unavailable ({type(exc).__name__})",
            f"parallel: {UNREADABLE_PARALLEL}",
        ]


def threshold_arg(text: str) -> float | str:
    if text == "default":
        return text
    try:
        percent = float(text)
    except ValueError:
        percent = 0
    if not 0 < percent <= 100:  # also refuses nan
        raise argparse.ArgumentTypeError(
            f"takes a percentage above 0 and at most 100, or 'default', not {text!r}"
        )
    return percent


def set_threshold(percent: float) -> list[Limit]:
    """Save the weekly threshold until the weekly reset, and return the reading that gave the
    reset time. Exits 2, saving nothing, when there is no reset time ahead to expire at."""
    try:
        limits = parse_usage(request_usage(read_token()))
    except Exception as exc:  # noqa: BLE001  only the type, as in read_limits
        refuse(f"usage unavailable ({type(exc).__name__})")
    until = next(lim.reset for lim in limits if lim.name == "weekly")
    if until is None:
        refuse("the reply has no weekly reset time that can be read")
    if until <= now():
        refuse("the weekly reset time has passed")
    save_threshold(percent, until)
    return limits


def refuse(reason: str) -> NoReturn:
    print(f"threshold not changed: {reason}", file=sys.stderr)
    sys.exit(2)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        prog="gc-factory usage", description=__doc__.split("\n\n")[0]
    )
    parser.add_argument(
        "--threshold",
        type=threshold_arg,
        metavar="PERCENT|default",
        help="pause at this weekly percentage until the weekly reset, on the owner's word "
        "only; 'default' goes back to the configured one",
    )
    threshold = parser.parse_args(argv or []).threshold
    reading: list[Limit] | None = None
    try:
        if threshold == "default":
            threshold_path().unlink(missing_ok=True)
        elif threshold is not None:
            reading = set_threshold(threshold)
    except (OSError, subprocess.SubprocessError) as exc:  # the file, or git
        refuse(str(exc))
    limits, reason = gate_limits()
    apply_limits(limits)
    if reason:
        print(
            "limits: the strictest known values (can't read [limits] from the "
            f"default branch: {reason})"
        )
    print("\n".join(read_limits() if reading is None else report(reading)))
    sys.exit(0)
