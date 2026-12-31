"""`gc-factory steps [TOPIC] [--reset TIME | --check TIME]`: the lead's steps for one case, printed when it arises.

The lead's start skill keeps each case's purpose and its limits and names a topic here for the
how-to, so a session that never meets the case never reads it. For a usage pause, `--reset`
takes the reset time as `gc-factory usage` printed it (local time with its offset) and the
output includes the one-shot check's `CronCreate` call; for a weekly pause, `--check` takes the
time from its `weekly pause: check again at` line instead. Read-only; nothing here reads GitHub except
the topic `release`, which reads the default branch's config as the merge gate does.
"""

from __future__ import annotations

import argparse
import sys
from datetime import datetime, timedelta

from . import config

CHECK_PROMPT = 'Lead usage check: follow /gc-factory:lead-start "Usage pauses".'

_PAUSE_CHECK = """\
When the check fires, run `gc-factory usage`. If neither limit is at the threshold, start the
waiter again (step 1) and start a new run, with the paused batch's `open` items as carried items
and its `notStarted` tasks (from its result or the handoff note). If a limit is still high,
schedule another check."""

TOPICS: dict[str, str] = {
    "design": """\
Design problem, a blocked agent or an oversized PR: decide it, or call in the architect. For a
split, open one sub-task per part (`docs/AUTOMATION.md` §7.2).""",
    "evaluation": """\
Evaluation for PR <P>: subagents may not be able to run the project's evaluation, so you do. In
a checkout of the PR's branch, run the evaluation command in `CLAUDE.md` ("Commands"), commit its
generated results to the branch if the project keeps them, push
(`git push origin task-<ID>-<slug>`), then post this comment. Before is the score named in
`CLAUDE.md` from the default branch's latest results, and After is the new one. A fall needs a
`Reason:` line, which also goes in the Phase Log.

  ## Evaluation scores
  Before: <score>
  After: <score>
  Checked at <first 7 characters of the new head SHA>

Then start a run with that PR as an item `from: "ready-for-delivery-review"`. A change to the
evaluation's expectations or scorer is a `Confirm later` entry that shows the score before and
after it.""",
    "needs-human": """\
Needs human: for the stop-the-line list, treat it as stop-the-line (`gc-factory steps
stop-the-line`), or decide it, add a `Confirm later` entry to the PR header, and mark the item
"**Resolved** in <head SHA>: <decision>". A residual risk that matters, at any review, always goes
to the human by the referral (`gc-factory steps referral`), and you can't settle it.""",
    "second-review": """\
A PR that failed its second review: judge what is left against "Cost of failure" in `CLAUDE.md`,
then choose:
- the architect revises a wrong task;
- accept what is cheap ("**Resolved** in <head SHA>: accepted, <reason>");
- park the PR (add `hold`, then `gc-factory tier queue --label`);
- refer it to the human (`gc-factory steps referral`);
- or a third review, for a failure that matters, on the rework only, with the reason in the
  Phase Log: a one-off worker, a one-off reviewer told "Third review.", then a run from its
  stage.

A defect that matters is never merged on an unreviewed fix and never accepted as cheap.

After a failed third review: one more narrow review of that fix, with the reason in the Phase
Log, or refer it to the human. Nothing else.""",
    "referral": """\
Referral to the human: a residual risk that matters, which rework can only reduce, always goes
this way, at any review.
1. Add the `hold` label and run `gc-factory tier queue --label`.
2. Ask in the chat with what remains, your recommended answer and which figures are estimates.
3. Record the answer in the Phase Log (an accepted risk with `gc-factory log note --risk
   <title>`) and mark the item resolved.
4. After the human answers, you remove `hold`.

A Tier C PR stays a draft until then, and the workflow doesn't mark a held PR ready.""",
    "stop-the-line": """\
Stop-the-line (`docs/AUTOMATION.md` §6): record the shortest exact question or steps on the task
(a comment on the issue, headed `**Agent note:**`), mark it `needs-human`, and tell the human in
the chat. Other work continues.""",
    "owner-comment": """\
An unactioned owner comment: turn it into a change (a one-off rework, "Task messages" in the
lead skill) or a follow-up task.

Agents and the owner post as the same GitHub user, so tell an owner comment from an agent's by
time (no agent was running when it was posted) or, failing that, by content: an agent's carries a
heading such as "Independent review" or "Delivery review", or its attribution line. Rework or a
push puts a Tier C PR back to draft (`gh pr ready <P> --undo`, then run
`gc-factory tier queue --label` so `merge-now` comes off).""",
    "method-upgrade": """\
The project's method is older than the plugin's: `gc-factory lead start` printed `method: project
<a>, plugin <b>`. Never upgrade without the owner's yes.

Don't ask if an open task or PR already does the upgrade, or if the owner declined this plugin
version (the handoff note or `gc-factory log show` says so).

Otherwise ask the owner, in the chat and in your first report: "I've seen the project's method is
behind the plugin (<a>, against <b>). Would you like me to upgrade the method?" Say in a sentence
what it changes (`gc-factory upgrade --dry-run` lists it), that project-specific text is kept, and
that they merge the PR. Carry on with other work meanwhile.

On a yes:
1. File a task for the upgrade in the current phase's milestone.
2. In a worktree on a branch `task-<ID>-factory-upgrade`, run `gc-factory upgrade` and commit its
   output unedited.
3. Add a narrative entry saying what the upgrade changed, where the project needs one.
4. Open a PR closing the task, then put it into a run as an item `from: "needs-review"`.

On a no: `gc-factory log note` naming the plugin version declined, and keep a line for it in the
handoff note, which outlasts the phase's log. Don't ask again until the plugin's version
changes.""",
    "other": """\
Anything else (an agent that returned nothing twice, a step that failed): read the PR's stage in
`gc-factory tier queue`, and put it into the next run from there.""",
    "stalled": """\
A `stalled:` line names a PR that has sat ready for delivery, so its workflow item has stopped.
While its run goes, the run's result will list it. Once no run holds it, it is an orphan
(`gc-factory steps orphan`). The waiter repeats the line at 40 and 60 minutes while the PR stays
in that stage, then stops.""",
    "hung": """\
A `hung:` line names a workflow agent with no activity for `--hung-minutes` (`--run`), and says
what to do. A delivery step is never quiet for long, because each one waits about 8 minutes at
most. A build agent running one long command can be: for a project with commands that long, pass
a higher `--hung-minutes` when you start the waiter again. Stopping a run doesn't stop a delivery
that has begun: it finishes through the merge gate, or stops by itself.""",
    "needs-human-pr": """\
A `needs-human:` line names a PR whose "For human review" section holds an unresolved
**Needs human:** item. Read the item with `gh pr view <P>` and handle it as a `[Needs human]`
comment, by the Needs human rule (`gc-factory steps needs-human`).""",
    "unreachable": """\
Exit 3 (`unreachable:`): start the waiter again once. If that exits 3 too, tell the owner GitHub
can't be read.""",
    "waiter-error": """\
Any other exit (a usage error, or a crash with a traceback): tell the owner the exit code and its
last line, and start the waiter again once. If it fails the same way, tell the owner you can't
watch GitHub until it is fixed.""",
    "orphan": """\
Orphans are yours: an open PR that no running workflow run holds (its run ended, or nobody has it
yet). Act on an orphan only when it needs agent work: its `gc-factory tier queue` stage is
`rework`, `ci-failing`, `needs-review`, `ready-for-delivery-review` or `ready-to-merge`, or it has
an unactioned owner comment. `awaiting-owner` and `held` orphans need nothing unless
`gc-factory tier queue` prints a `!` line under them, so leave them until something changes, and
never start a run for them. For one that needs work, start a run with it as an item `from` its
stage, with its `branch`, within the two-at-most rule, or put it in the next batch's run. Record
it in the handoff note. A conflicting Tier C PR that no run holds is an orphan at stage
`rework`.""",
    "pause-5h": f"""\
5-hour limit: schedule a one-shot check for a few minutes after the reset. Note the pause and
the check's time in the handoff. {_PAUSE_CHECK}""",
    "pause-weekly": f"""\
Weekly limit: `gc-factory usage` prints a `weekly pause:` line after the `pause:` line, which
says which case applies (from the owner's `[limits]` settings). In every case, start no new
batches and stop the waiter's background command, so that nothing runs against the remaining
allowance. A check you delete on the owner's word also comes out of the handoff note.

- `check again at <time>`: the weekly threshold rises then, for the last five hours before the
  reset. Schedule a one-shot check for a few minutes after that time (`gc-factory steps
  pause-weekly --check "<time>"` prints the call). Tell the owner the pause and that time, and
  note both in the handoff. When the check fires, run `gc-factory usage`. If neither limit is at
  its threshold, resume as below; that work carries on past the reset without waiting for the
  owner, whatever `weekly_resume` says. If the weekly limit still pauses, follow its new `weekly
  pause:` line. If `CronCreate` refuses the time, wait for the owner.
- `wait for the owner`: flag the pause and the reset time for the human, leaving the
  remaining allowance for their use, and wait for their word. Note it in the handoff. Start the
  waiter again (step 1) when work resumes.
- `resume after the reset`: schedule a one-shot check for a few minutes after the weekly reset.
  {_PAUSE_CHECK} If `CronCreate` refuses a check that far ahead, follow `wait for the owner`.
  Tell the owner the pause and the time it resumes, and note both in the handoff.""",
    "kept-back": """\
An earlier agent's work was left behind, which is normal after a usage cut-off: a worktree in
`gc-factory lead start`'s "Kept back" list that is unmerged or has uncommitted changes. Check
its PR (`gh pr list --head <branch>`). A workflow run doesn't look on the board for leftovers,
so put each left-behind PR and branch in the next run as a carried item with its `branch`
(`gc-factory steps carried`). Kept `wf_` worktrees are a workflow's agents', handled the same
way. `lead start` removes merged worktrees itself, leftover files and all, and clean ones whose
commit a PR closed unmerged holds.""",
    "triage": """\
Triage. Run `gc-factory task triage` if you haven't: only the owner's requests are triaged, and
it prints only the numbers of other people's, which you neither read nor pass to an agent. For
the owner's:
- start `subagent_type: gc-factory:architect` with `isolation: worktree` and the task
  "Triage <A>, <B>", whether or not a phase design is in progress. One architect handles all
  open triage requests. If one is already running, `SendMessage` it the IDs instead. Triage
  doesn't wait for a batch to finish, and it doesn't count towards `parallel:`. During a usage
  pause, leave it until work resumes.
- Its report gives each request's outcome. Add each to the Phase Log follow-ups with that
  outcome (a task ID, carried forward to a later phase, or dropped with the reason), and pass
  any `needs-human` question to the owner in the chat. A request that became `agent-ready`
  joins the next batch once `gc-factory board show` lists it as Ready, like any other.""",
    "long-task": """\
A task `gc-factory board show` marks `long` never goes into a batch: start its test author,
then its worker, yourself with `isolation: worktree` and `run_in_background: true`, as
one-offs. When the worker opens its PR, it is an orphan (`gc-factory steps orphan`). One-off
workers and reviewers you start count against the `parallel` you pass to the next run.

Long jobs: while a job runs outside any agent (for example a training run a worker launched
detached), run `gc-factory watch plan <job> --expect <duration>` and follow what it prints.""",
    "carried": """\
A carried PR or branch is a batch item with `from`: its `gc-factory tier queue` stage
(`needs-review`, `rework`, `ci-failing`, `ready-for-delivery-review` or `ready-to-merge`) with
`pr`, or `tests-committed` for a branch with tests and no PR. Give its `branch` whenever an
agent's worktree may still hold it, so the run frees it first.""",
    "chain": """\
The batch workflow takes no chain yet: a chain's tasks go in as separate items, in order, each
once it is Ready.""",
    "pause-override": """\
Human override of the usage pause. Only on the owner's word in the conversation, run
`gc-factory usage --threshold <percent>`, which lasts until the weekly reset:
- to carry on past the weekly threshold: their number, or 98;
- to stop: their number, or what `gc-factory config get --gate limits.pause_at` prints, which
  also holds back the late rise;
- to go back to normal: `default`.

After saving a number, delete any check scheduled for this weekly pause (`CronList`, then
`CronDelete`) and take it out of the handoff note. If they said to carry on and a run has
already paused, start a new one with its held-back work.""",
    "release": """\
In the report PR: raise the version wherever the project keeps it (such as `pyproject.toml`'s
`[project] version`, `package.json`'s `version`, a `__version__`) to the next minor version after
the higher of the newest `v*` tag (`git tag --list 'v*' --sort=-v:refname`) and the version the
project already declares, or `0.1.0` with neither. A project with no version file only tags. Start
"What was built" with `Release: v<version>`. With `[milestones] sign_off = "none"`, a version file
that makes the report PR Tier C goes in the second PR, and the release waits for that PR's merge:
note the pending release where you will read it when that PR merges (the owner-notes task, or the
next phase's log), not in this phase's log, which the report PR closes. With sign-off off, a
release that waits for the owner (that second PR, a workflow that a release would trigger, or a
refused command) doesn't hold up the next phase: give the owner what they need, note the pending
release and carry on.

Once it merges, first check `.github/workflows/`: if a workflow runs on an event that creating a
tag and release fires (`release` or `create` under `on:`, `tags:` under `push:`, or a `push` with
no `branches:` or `tags:` filter, as in `on: push` or `on: [push, ...]`), give the owner the
command below instead of running it. Otherwise run `gh release create v<version> --target <the
full SHA of the merge commit that raised the version> --title v<version> --notes-file <file>`, the
notes being the report's "What was built" and its link. If the command is refused, give the owner
the command. Then `git fetch origin --tags`, check `git rev-parse v<version>^{commit}` is that
commit, and record the release in the Phase Log. Never move or delete a tag: a wrong release is
followed by a patch release.

A release the owner asks for mid-phase takes the same steps, as a patch raise in a PR of its
own.""",
}

SUMMARIES = {
    "design": "a design problem, a blocked agent or an oversized PR",
    "evaluation": "an escalation asking for the project's evaluation",
    "needs-human": "an escalation with a Needs human item",
    "second-review": "a PR that failed its second review",
    "referral": "refer a residual risk that matters to the human",
    "stop-the-line": "a stop-the-line item",
    "owner-comment": "an unactioned owner comment",
    "method-upgrade": "the project's method is older than the plugin's, a `method:` line",
    "other": "any other escalation",
    "stalled": "the waiter printed `stalled:`",
    "hung": "the waiter printed `hung:`",
    "needs-human-pr": "the waiter printed `needs-human:`",
    "unreachable": "the waiter exited 3 (`unreachable:`)",
    "waiter-error": "the waiter exited any other way",
    "orphan": "an open PR that no running workflow run holds",
    "pause-5h": "a 5-hour usage pause (--reset TIME gives the check's schedule)",
    "pause-weekly": "a weekly usage pause (--reset or --check TIME gives the check's schedule)",
    "kept-back": "work an earlier agent left behind, listed under 'Kept back'",
    "triage": "the owner's requests waiting for triage, or a `triage:` line",
    "long-task": "a `long` task, or a job that runs outside any agent",
    "carried": "a carried PR or branch in a batch",
    "chain": "a chain of tasks in a batch",
    "pause-override": "the owner tells you to pause or carry on",
    "release": "the milestone's release, if `[release] at_milestone` is on",
}
SCHEDULED = ("pause-5h", "pause-weekly")


def cron_after(reset: datetime, minutes: int = 5) -> str:
    """The five-field cron expression, in the reset's own local time, for a check `minutes` later.

    A minute of :00 or :30 moves one minute later, because those are the minutes everything else
    schedules on.
    """
    at = reset + timedelta(minutes=minutes)  # relies on CC-04
    if at.minute in (0, 30):
        at += timedelta(minutes=1)
    return f"{at.minute} {at.hour} {at.day} {at.month} *"


def text(topic: str, after: str | None = None) -> str:
    """The topic's steps; for a usage pause with a time, also the `CronCreate` call for a check
    a few minutes after it."""
    if topic not in TOPICS:
        raise ValueError(topic)
    body = TOPICS[topic].strip()
    if after is not None and topic in SCHEDULED:
        cron = cron_after(datetime.fromisoformat(after))
        body += (
            "\n\nCronCreate call (cron fields are local time; pinned minute, hour, day and "
            f"month):\n  cron: {cron}\n  recurring: false\n  prompt: {CHECK_PROMPT}"
        )
    return body


def release_text(at_milestone: bool | None, reason: str = "") -> str:
    """The release topic. `at_milestone` None means the setting couldn't be read."""
    if at_milestone is not True:
        off = (
            "release: off\nNo version raise, tag or release at milestones "
            "(`[release] at_milestone` is off)."
        )
        if at_milestone is None:
            off += f"\nThe setting couldn't be read from the default branch: {reason}."
        return off
    return "release: on\n" + TOPICS["release"].strip()


def listing() -> str:
    return "\n".join(f"{name:<15}{SUMMARIES[name]}" for name in TOPICS)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        prog="gc-factory steps", description=__doc__.split("\n\n")[0]
    )
    parser.add_argument("topic", nargs="?", help="the case; omit to list them")
    times = parser.add_mutually_exclusive_group()
    times.add_argument(
        "--reset",
        help="a usage pause's reset time as `gc-factory usage` printed it, with its offset",
    )
    times.add_argument(
        "--check",
        help="the time in `gc-factory usage`'s `weekly pause: check again at` line",
    )
    args = parser.parse_args(argv)
    if args.topic is None:
        print(listing())
        return
    if args.topic not in TOPICS:
        print(f"unknown topic {args.topic!r}; the topics are:\n{listing()}")
        sys.exit(2)
    if args.reset is not None and args.topic not in SCHEDULED:
        parser.error("--reset applies only to pause-5h and pause-weekly")
    if args.check is not None and args.topic != "pause-weekly":
        parser.error("--check applies only to pause-weekly")
    for option, value in (("--reset", args.reset), ("--check", args.check)):
        if value is None:
            continue
        try:
            datetime.fromisoformat(value)
        except ValueError:
            parser.error(
                f"{option} takes a time such as 2026-12-21T09:12:00+00:00, not {value!r}"
            )
    after = args.check or args.reset
    if (
        args.topic == "pause-weekly"
        and args.check is None
        and config.load().data["limits"]["weekly_resume"] is not True
    ):
        after = None  # only `resume after the reset` schedules a check at the reset
    if args.topic == "release":
        try:
            gate = config.load_for_gate()
        except config.ConfigError as err:
            print(release_text(None, config.gate_error(err)))
        except SystemExit as err:  # gh failed while reading the default branch
            print(release_text(None, str(err.code or "gh failed")))
        else:
            print(release_text(gate.release_at_milestone))
        return
    print(text(args.topic, after))
