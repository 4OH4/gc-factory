"""Print how much of the 5-hour and weekly usage limits is used, and when each resets,
then `parallel: <n>`, the number of issues allowed in progress at once.

  gc-factory usage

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

On a weekly pause it also prints what the lead should do, from weekly_resume.

Requirements: Python 3.11+ (standard library only).
"""

from __future__ import annotations

import json
import sys
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

# relies on AN-02 (the endpoint and its reply shape) and AN-01 (the two windows)
USAGE_URL = "https://api.anthropic.com/api/oauth/usage"
# relies on CC-06 (the login token in this file)
CREDENTIALS = Path.home() / ".claude" / ".credentials.json"
TIMEOUT = 10
# Tasks allowed in progress at once: many while the 5-hour window has room, fewer as it
# fills, none near the limit. The unreadable figure is used when usage can't be read.
# These are the defaults; main() takes [limits] from the project's config.
PAUSE_AT = 90.0
LOW_USAGE_AT = 50.0
PARALLEL_LOW = 10
PARALLEL_HIGH = 5
UNREADABLE_PARALLEL = 3
WEEKLY_RESUME = False


def apply_limits(limits: dict[str, Any]) -> None:
    """Take the thresholds from [limits] in the project's config."""
    global PAUSE_AT, LOW_USAGE_AT, PARALLEL_LOW, PARALLEL_HIGH, UNREADABLE_PARALLEL
    global WEEKLY_RESUME
    PAUSE_AT = float(limits["pause_at"])
    LOW_USAGE_AT = float(limits["low_usage_at"])
    PARALLEL_LOW = int(limits["parallel_low"])
    PARALLEL_HIGH = int(limits["parallel_high"])
    UNREADABLE_PARALLEL = int(limits["parallel_unreadable"])
    WEEKLY_RESUME = limits.get("weekly_resume") is True


THRESHOLDS = (
    "pause_at",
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


LIMITS = (("5-hour", "five_hour"), ("weekly", "seven_day"))


@dataclass
class Limit:
    name: str
    percent: float
    resets_at: str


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


def format_reset(value: Any) -> str:
    """A reset time in local time with its offset, as cron schedules need local time."""
    if not value:
        return "unknown"
    try:
        moment = datetime.fromisoformat(str(value))
    except ValueError:
        return str(value)
    return moment.astimezone().strftime("%Y-%m-%d %H:%M %z")


def parse_usage(payload: dict[str, Any]) -> list[Limit]:
    """Both limits from the endpoint's reply. Raises KeyError, TypeError or ValueError if
    a limit is missing or malformed, so a partial reading can't look like low usage."""
    return [
        Limit(
            name,
            float(payload[key]["utilization"]),
            format_reset(payload[key].get("resets_at")),
        )
        for name, key in LIMITS
    ]


def parallel_limit(limits: list[Limit]) -> int:
    """How many issues may be in progress at once, from the 5-hour use (weekly only pauses)."""
    if any(lim.percent >= PAUSE_AT for lim in limits):
        return 0
    five_hour = next(lim.percent for lim in limits if lim.name == "5-hour")
    return PARALLEL_LOW if five_hour <= LOW_USAGE_AT else PARALLEL_HIGH


def report(limits: list[Limit]) -> list[str]:
    lines = [
        f"{lim.name}: {lim.percent:.0f}% used, resets {lim.resets_at}" for lim in limits
    ]
    reached = [lim.name for lim in limits if lim.percent >= PAUSE_AT]
    if reached:
        lines.append(f"pause: {' and '.join(reached)} at or above {PAUSE_AT:.0f}%")
        if "weekly" in reached:
            lines.append(
                "weekly pause: resume after the reset ([limits] weekly_resume)"
                if WEEKLY_RESUME
                else "weekly pause: wait for the owner ([limits] weekly_resume is off)"
            )
    else:
        lines.append(f"ok: both limits below {PAUSE_AT:.0f}%")
    lines.append(f"parallel: {parallel_limit(limits)}")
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


def main(argv: list[str] | None = None) -> None:
    limits, reason = gate_limits()
    apply_limits(limits)
    if reason:
        print(
            "limits: the strictest known values (can't read [limits] from the "
            f"default branch: {reason})"
        )
    print("\n".join(read_limits()))
    sys.exit(0)
