# 0055: Long jobs are watched by a script that exits on a change, not by model turns

- **Status:** Accepted
- **Date:** 2026-12-14
- **Related:** [0043](0043-options-go-in-config-and-commands-not-briefs.md), [0048](0048-long-work-and-delivery-manager-rounds.md); tasks #108 (the Claude Code check this depends on) and #109; `scripts/gc_factory/watch.py`; `docs/DEPENDENCY_ASSUMPTIONS.md` (CC-03)

## Context

Some projects run jobs that take hours outside any agent: a long GPU training run, launched detached by a worker so that no agent waits on it. The method had no notion of such a job. On the first alpha-test project the lead session stayed open all day to watch a run of about a day, against the plugin's idle-shutdown rule. Each 15-minute status check also ran the project's status command over ssh. Every check found a healthy run and nothing new on GitHub. The tokens were few. The real costs were a session held open for nothing, which kept finished agents' worktrees locked, and noise in the Phase Log. Overnight nothing watched at all: the session closed in the afternoon, the run finished early the next morning, and the finish was noticed hours later.

Judging whether a run is learning sensibly needs a model. Noticing that it has finished, crashed or gone silent doesn't.

## What task #108 found

Whether this design could work depended on how Claude Code treats a background command (CC-03 in the register), tested in the VS Code extension on version 2.1.334:

- An idle session wakes by itself when a background command exits: about 1 second after it did, with nothing else scheduled to wake it.
- It also wakes after `/compact`: about 5 seconds, with no prompt from the owner.
- A command that ran 8 h 20 min (30,000 s) ran to the end, and woke the idle session about 4 seconds after it exited. Nothing ended it early, so no time limit is built in.

So the standard variant is built: a background command that exits on a change. There is no exit code for a time limit, no hourly polling look in place of the watcher, and no addition to the lead's "After compaction" steps (the watcher survives compaction; `lead start` picks jobs up after a restart).

## Decision

- **A script polls, and the lead runs it as one background command.** `gc-factory watch run <job>` runs the project's status command every few minutes, prints nothing while the job is healthy, and exits with one line when it finishes (exit 0), fails (1), goes stale (2) or can't be reached (3), which wakes the lead. A healthy job costs no model turns. The loop is Python, not a shell loop, so the contract, the heartbeat judgement and the failure count live in one tested module, with the clock, the sleep and the status call replaceable in tests.
- **Not a watching agent, and not model polling.** An agent that waits still costs turns and is one more session to coordinate. The job needs nothing alive to keep it running, so nothing should wait on it.
- **Two scheduled looks, no more.** One at the job's first health check (about 50 minutes in, because runs fail early and that check is the one that matters), where a model judges whether the run is learning sensibly. One a little after the expected finish, in case the watcher has not reported (it dies with the session, and the session may have restarted). There is no look at the expected finish itself, because the watcher reports the finish, and none at regular intervals, because that is the cost this removes.
- **The status command's contract.** Exit code 0 and a last line whose first word is `running`, `finished`, `failed` or `stale`; `running` may carry `heartbeat_age=<seconds>`, measured on the job's own machine so the two machines' clocks don't matter. Anything else, including a non-zero exit, no output or no answer within 120 seconds, counts as a failure of the command; `failures_allowed` in a row end the watch as `unreachable`, and one good answer resets the count.
- **The command is read from the default branch only.** It runs through the shell, so `watch` reads `[watch]` with `config.load_for_gate`, as the merge gate reads its rules. An agent's branch could otherwise point it at any command, outside the settings snippet's deny rules. If the default branch can't be read, or has no config yet (where `load_for_gate` would fall back to the working tree), `watch` stops and runs nothing. The config file is Tier C, so only the owner's merge sets the command.
- **Records in the git directory.** One JSON file per job under `<git common dir>/gc-factory/watch/`, shared by every worktree and never committed. `lead start` and `finish` list recorded jobs, with `watcher running` or `no watcher: run gc-factory watch plan <job>`, so a restarted session picks a job up with no skill text.
- **The lead's skill grows by one line and one condition.** No brief and no `CLAUDE.md` template text changes (decision record 0043): the project-specific parts are in config and the exact steps are in the command's output.

## Limits

- The watcher wakes only an open session and dies with it.
- An open session keeps finished agents' worktrees locked, so for jobs much longer than a day the lead ends the session and starts a new one, which costs only the start-up checks.
- `CronCreate` may refuse a look that far ahead; the plan says to skip it and note the expected finish in the handoff.

## Options weighed

- **A dedicated watching agent (rejected).** Costs turns while it waits, and is another session to coordinate.
- **Hourly model checks in place of the watcher (not built).** This was the fallback if a background exit didn't wake an idle session. #108 found that it does.
- **A status command in `CLAUDE.md` "Lead checks" (rejected).** It runs at every 15-minute check, which is the cost being removed.
