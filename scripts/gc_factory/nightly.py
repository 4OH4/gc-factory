"""The last scheduled CI result, reduced to one line (read-only).

The scheduled run of the CI workflow, daily or weekly as `[checks] scheduled_run` says, is the
one check that agents can't influence. In local mode (`[checks] where = "local"`) GitHub runs
nothing else, so a failure there means the clean machine and the local merge check disagree,
or a PR that changed only documents merged with its full tests skipped. With `"none"` there
is no scheduled run and nothing is read. This module reads the default branch's latest
scheduled run through GitHub's REST API and says what happened, with the one instruction
that applies, so the lead needs no rule of its own: `gc-factory lead start` prints the line
every time and `gc-factory status --since` prints it when it is news.

Every read is a GET through `gh.run`, and a failed read gives an `unreadable` result rather
than ending the command.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any

from . import gh
from .config import Config

# relies on GH-15: GitHub starts a scheduled run minutes late, sometimes more under load, but
# within 2 hours of its due time. LATE_AFTER is the daily limit, and also how long one run may
# stay unfinished whatever the schedule.
GRACE = timedelta(hours=2)
INTERVALS = {"daily": timedelta(days=1), "weekly": timedelta(days=7)}
LATE_AFTER = INTERVALS["daily"] + GRACE
RECENT_RUNS = 10
BILLING_URL = "https://github.com/settings/billing"
STAMP = "%Y-%m-%dT%H:%M:%SZ"


@dataclass
class Nightly:
    # "passed", "failed", "running", "didnt-run", "didnt-finish", "none" or "unreadable"
    kind: str
    # the run's completion for passed, failed and ended results; its creation for every other
    # result that has a run; None when there is none
    when: datetime | None = None
    sha: str = ""
    # the run's page, except the workflow's page for disabled, late and never-ran results
    url: str = ""
    reason: str = ""  # for didnt-run, didnt-finish and unreadable
    late_at: datetime | None = (
        None  # when it became (or becomes) late: status's news rule
    )
    done_at: datetime | None = None  # when the latest run completed
    # why a run didn't happen or didn't finish: "billing", "startup", "disabled",
    # "never-ran", "late", "missing", "stuck" or "ended"
    cause: str = ""


class Unreadable(Exception):
    pass


def late_after(schedule: str) -> timedelta:
    """How long after the last scheduled run the next one is late, for "daily" or "weekly"."""
    return INTERVALS[schedule] + GRACE


def parse(stamp: str) -> datetime:
    """Any ISO 8601 timestamp GitHub returns, as an aware UTC datetime."""
    when = datetime.fromisoformat(stamp)
    if when.tzinfo is None:
        return when.replace(tzinfo=UTC)
    return when.astimezone(UTC)


def show(when: datetime) -> str:
    return when.astimezone(UTC).strftime("%Y-%m-%d %H:%M UTC")


def get(repo: str, path: str) -> Any:
    """The parsed JSON of one GET; `Unreadable` with GitHub's message when it fails."""
    try:
        result = gh.run("api", f"repos/{repo}/{path}")
    except SystemExit as err:  # gh.run exits on a timeout or a missing gh
        raise Unreadable(" ".join(str(err).split())) from err
    if result.returncode != 0:
        raise Unreadable(" ".join(result.stderr.split()) or "gh failed")
    try:
        return json.loads(result.stdout)
    except ValueError as err:
        raise Unreadable("GitHub's answer wasn't JSON") from err


def never_started(repo: str, run_id: int) -> bool:
    """True when no job of the run ran a step: GitHub refused to start it, as it does when the
    account's spending limit is reached (relies on GH-13)."""
    jobs = get(repo, f"actions/runs/{run_id}/jobs").get("jobs", [])
    return all(not job.get("steps") for job in jobs)


def read_nightly(config: Config, now: datetime | None = None) -> Nightly:
    now = now or datetime.now(UTC)
    if config.get("checks", "scheduled_run") == "none":
        return Nightly("none")
    try:
        return _read(config, now)
    except Unreadable as err:
        return Nightly("unreadable", reason=str(err))
    except ValueError as err:
        return Nightly("unreadable", reason=f"a timestamp wasn't readable ({err})")


def _read(config: Config, now: datetime) -> Nightly:
    repo, name = config.repo, config.get("checks", "nightly_workflow")
    local = config.get("checks", "where") == "local"
    schedule = config.get("checks", "scheduled_run")
    limit = late_after(schedule)
    try:
        workflow = get(repo, f"actions/workflows/{name}")
    except Unreadable as err:
        if "404" not in str(err) and "Not Found" not in str(err):
            raise
        if not local:
            return Nightly("none")
        return Nightly(
            "didnt-run",
            cause="missing",
            reason=f"there is no workflow {name} on GitHub",
        )
    url = workflow.get("html_url", "")
    branch = config.default_branch
    runs = get(
        repo,
        f"actions/workflows/{name}/runs?event=schedule&branch={branch}&per_page={RECENT_RUNS}",
    ).get("workflow_runs", [])
    run = runs[0] if runs else None

    if run:
        created = parse(run["created_at"])
    else:
        created = parse(workflow["created_at"])
    late_at = created + limit
    # relies on GH-14: GitHub disables a scheduled workflow after inactivity
    # (disabled_inactivity), and its runs then stop.
    if workflow.get("state", "active") != "active":
        return Nightly(
            "didnt-run",
            cause="disabled",
            when=created,
            url=url,
            late_at=late_at,
            reason=f"the workflow is disabled ({workflow['state']})",
        )
    if run is None:
        if not local or now - created <= limit:
            return Nightly("none")
        return Nightly(
            "didnt-run",
            cause="never-ran",
            url=url,
            late_at=late_at,
            reason="no scheduled run has happened since it was set up",
        )

    sha = run.get("head_sha", "")
    if run.get("status") != "completed":
        if now - created > LATE_AFTER:
            return Nightly(
                "didnt-finish",
                when=created,
                sha=sha,
                url=run["html_url"],
                late_at=created + LATE_AFTER,
                cause="stuck",
                reason=f"still {run.get('status')} after 26 hours",
            )
        # relies on GH-15: a run that is not finished while no scheduled run has passed or
        # failed for two late limits (52 hours daily) is stuck, even if this run is new.
        finished = [r for r in runs if r.get("conclusion") in ("success", "failure")]
        clock = parse((finished[0] if finished else runs[-1])["created_at"])
        if now - clock > 2 * limit:
            return Nightly(
                "didnt-finish",
                when=created,
                sha=sha,
                url=run["html_url"],
                late_at=clock + 2 * limit,
                cause="stuck",
                reason=(
                    f"still {run.get('status')}, and no scheduled run has passed or failed "
                    f"since {show(clock)}"
                ),
            )
        return Nightly("running", when=created, sha=sha, url=run["html_url"])
    done = parse(run["updated_at"])
    # A run that failed or ended is news once, when it completes: no late_at.
    base = {"sha": sha, "done_at": done}
    conclusion = run.get("conclusion")
    # relies on GH-17: GitHub ends a run it couldn't start as completed, startup_failure.
    if conclusion == "startup_failure":
        return Nightly(
            "didnt-run",
            when=created,
            url=run["html_url"],
            cause="startup",
            reason=(
                "GitHub couldn't start the run (startup_failure); the run's page says why, "
                "often an invalid workflow file"
            ),
            **base,
        )
    if conclusion == "failure":
        if never_started(repo, run["id"]):
            return Nightly(
                "didnt-run",
                when=created,
                url=run["html_url"],
                cause="billing",
                reason=(
                    "GitHub never started the run's jobs, which is what a spending-limit "
                    "or billing stop looks like"
                ),
                **base,
            )
        return Nightly("failed", when=done, url=run["html_url"], **base)
    if conclusion != "success":
        # relies on GH-12: GitHub may report a job that hit its time limit as cancelled, so
        # none of these is read as the run before it.
        reason = {"timed_out": "timed out"}.get(conclusion, conclusion)
        return Nightly(
            "didnt-finish",
            when=done,
            url=run["html_url"],
            reason=reason,
            cause="ended",
            **base,
        )
    base["late_at"] = late_at
    if now - created > limit:
        ago = "a week" if schedule == "weekly" else "26 hours"
        return Nightly(
            "didnt-run",
            when=created,
            url=url,
            reason=f"the last scheduled run was over {ago} ago",
            late_at=late_at,
            sha=sha,
            cause="late",
        )
    return Nightly("passed", when=done, url=run["html_url"], **base)


def nightly_line(result: Nightly, where: str, schedule: str = "daily") -> str:
    """The one line for `result`, with the instruction for `[checks] where`; "" for none."""
    label = "weekly" if schedule == "weekly" else "nightly"
    kind, sha = result.kind, result.sha[:7]
    when = show(result.when) if result.when else ""
    if kind == "none":
        return ""
    if kind == "passed":
        return f"{label}: passed at {when} on {sha}"
    if kind == "running":
        return f"{label}: running since {when}"
    if kind == "unreadable":
        return f"{label}: can't read: {result.reason}"
    if kind == "failed":
        head = f"{label}: FAILED at {when} on {sha}: {result.url}."
        if where == "local":
            return (
                f"{head} Stop the line: GitHub's full run fails on the default branch. "
                "Either its clean machine differs from the local check, or a PR that changed "
                "only documents merged with its full tests skipped. Unless a needs-human task already links this run, file "
                "one with the link and the commits since the last pass, and tell the owner "
                "(docs/AUTOMATION.md §6)."
            )
        return (
            f"{head} The default branch is broken: unless a task already links this run, "
            "open a fix task with the link."
        )
    if kind == "didnt-finish" and result.cause == "stuck":
        return (
            f"{label}: didn't finish: the run created at {when} on {sha} is {result.reason}"
            f": {result.url}. Tell the owner; only they can cancel or re-run it."
        )
    if kind == "didnt-finish":
        note = (
            " (GitHub also reports a run that hit its time limit this way)"
            if result.reason == "cancelled"
            else ""
        )
        return (
            f"{label}: didn't finish at {when} on {sha}: the run ended as {result.reason}"
            f"{note}: {result.url}. Tell the owner; only they can re-run it or raise its "
            "time limit."
        )
    fixes = {
        "billing": f"raise the spending limit or check billing at {BILLING_URL}; the "
        f"refused run is {result.url}",
        "startup": f"read the run at {result.url}",
        "disabled": f"re-enable the workflow at {result.url}",
        "never-ran": f"check the workflow's runs at {result.url}, and billing at {BILLING_URL}",
        "late": f"check the workflow's runs at {result.url}, and billing at {BILLING_URL}",
    }
    fix = fixes.get(result.cause, "install the CI workflow on the default branch")
    return (
        f"{label}: didn't run since {when or 'it was set up'}: {result.reason}. "
        f"Tell the owner; only they can fix it ({fix})."
    )


def is_news(result: Nightly, since: datetime, now: datetime) -> bool:
    """Whether the result is new since `since`: the latest run completed after it, or it
    became late after it and by now. A problem reading is always news."""
    if result.kind == "unreadable":
        return True
    if result.done_at is not None and since < result.done_at <= now:
        return result.kind != "running"
    return result.late_at is not None and since < result.late_at <= now


def line_for(config: Config) -> tuple[Nightly, str]:
    result = read_nightly(config)
    where, schedule = (config.get("checks", k) for k in ("where", "scheduled_run"))
    return result, nightly_line(result, where, schedule)
