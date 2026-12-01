"""Print how much of the 5-hour and weekly usage limits is used, and when each resets,
then `parallel: <n>`, the number of issues allowed in progress at once.

  gc-factory usage

The delivery manager runs this before starting a task (docs/AUTOMATION.md §11). The
thresholds are [limits] in .factory/config.toml. It reads
the endpoint behind Claude Code's own /usage view, using the local login token. The
token only ever goes in the request header: it is never printed or saved, and no
response is cached.

The endpoint is undocumented, so a failed lookup prints "usage unavailable" followed by "parallel: <n>" and exits 0:
if usage can't be read, work continues as normal.

On a weekly pause it also prints what the lead should do, from [limits] weekly_resume as
the merge gate reads it: the default branch's copy, never the working tree's (except
that, as for the gate, a new repository whose default branch has no config yet falls back
to the working tree's).

Requirements: Python 3.11+ (standard library only).
"""

from __future__ import annotations

import contextlib
import json
import sys
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

USAGE_URL = "https://api.anthropic.com/api/oauth/usage"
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


def apply_limits(limits: dict[str, Any]) -> None:
    """Take the thresholds from [limits] in the project's config."""
    global PAUSE_AT, LOW_USAGE_AT, PARALLEL_LOW, PARALLEL_HIGH, UNREADABLE_PARALLEL
    PAUSE_AT = float(limits["pause_at"])
    LOW_USAGE_AT = float(limits["low_usage_at"])
    PARALLEL_LOW = int(limits["parallel_low"])
    PARALLEL_HIGH = int(limits["parallel_high"])
    UNREADABLE_PARALLEL = int(limits["parallel_unreadable"])


def weekly_resume() -> bool:
    """[limits] weekly_resume as the merge gate reads it, from the default branch on
    GitHub, so an uncommitted edit or a checked-out branch can't turn it on (until the default
    branch has a config file, the gate falls back to the working tree's, and so does this). Any failure
    to read it means off: the lead then waits for the owner."""
    try:
        from . import config as config_mod

        return config_mod.load_for_gate().data["limits"]["weekly_resume"] is True
    except (Exception, SystemExit):  # noqa: BLE001  gh.run exits on a timeout or no gh
        return False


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
            # Read only here, so the network read happens only on a weekly pause.
            lines.append(
                "weekly pause: resume after the reset ([limits] weekly_resume)"
                if weekly_resume()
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
    # A bad config must not stop pacing: the defaults apply.
    with contextlib.suppress(Exception):
        from . import config as config_mod

        apply_limits(config_mod.load().data["limits"])
    print("\n".join(read_limits()))
    sys.exit(0)
