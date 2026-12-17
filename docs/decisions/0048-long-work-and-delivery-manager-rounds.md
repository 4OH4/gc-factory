# 0048: Long work stays out of a delivery manager's rounds, and every test has a time limit

- **Status:** Accepted; points 4 (the nudge and take-over) and 5 (rounds) superseded by [0063](0063-a-batch-runs-as-a-workflow-script.md)
- **Date:** 2026-12-09
- **Related:** [0005](0005-the-two-gear-model.md) and [0012](0012-fixed-batches-with-overlap-at-closing.md), neither superseded; tasks #104 and #105

## Context

On the first alpha-test project the factory built, every agent a delivery manager started ran in the foreground: the start call returned only when that agent had finished. So a delivery manager worked in rounds. It started several agents in one message, then could neither act nor read the lead's messages until the slowest returned. One stall lasted about 3 hours, behind a worker running a long GPU job. Another lasted about 90 minutes, mostly behind a reviewer whose test run hung for over half an hour, because the project's tests had no time limit. Meanwhile the lead's nudges went unanswered and finished PRs waited.

Task #104 checked whether this still holds on current Claude Code. It does: nested starts run in the foreground. Decision 0005's pilot had found nested background starts working. The two gears stand; only that finding is out of date.

## Decision

1. **Mark long tasks.** The architect writes a `**Long-running:** <step and rough length>` line under Notes on any task whose agent would wait over about 10 minutes on one step. `gc-factory board show` reads it from the body it already fetches and prints `[agent, long]` or `[human, long]`. A job whose result nobody needs in order to carry on, such as a training run, is instead launched detached by the worker, which returns; the task names the status command that tells whether it is healthy.
2. **The lead runs long tasks.** A task marked `long` never goes into a batch. The lead, whose own starts do run in the background, starts its test author and worker as one-offs, counted towards `parallel:`. When the worker opens its PR, the existing orphan rule hands the PR to a delivery manager for review and merge, which are short.
3. **Every test has a time limit.** The default Python test command is `uv run pytest -q --timeout=300`, using `pytest-timeout`.
4. **A silent delivery manager is stalled.** If a PR stays `ready-for-delivery-review` or `ready-to-merge` for 50 minutes and the delivery manager has not answered the 20-minute nudge, the lead sends `Not yours: PR #<P> (taken over).` and handles the PR as an orphan.
5. **Rounds.** The delivery manager's brief stops asking for background starts it does not get, and says to start every agent it can in one message, then handle all the reports.

## Why

The long step is the one thing that makes a batch stall, so it goes where waiting is harmless. The mark is a line the architect already has a place for (beside `**Risk:** high`), the board reads it with the body it already fetches, and no label needs creating in each project.

`pytest-timeout` fails the test that ran over and carries on. Pytest's built-in `faulthandler_timeout` only prints tracebacks; the test keeps running, so a hang still blocks the batch. The limit is a flag in the test command, not a `pyproject.toml` setting, because the plugin does not write a project's `pyproject.toml`, and the command is the one place every agent and CI already run. Without the plugin installed the run stops at once with "unrecognized arguments: --timeout", which is loud. The 300 seconds fit a slow integration test and fail a hang well inside the 10-minute line; a project changes it in its own command. Delivery managers answer within one round and rounds are now short, so 50 minutes of silence means stuck.

## Alternatives

- **A one-task batch with its own delivery manager for each long task.** It would run beside the normal batch and break the "at most two, the older Closing" rule (0012). The lead's starts are already in the background, and the orphan rule already exists.
- **A whole-run limit with the coreutils `timeout` wrapper.** It does not say which test hung, and it is not on macOS by default.
- **A label or a size for long tasks.** Needs creating in every project, and a second place to keep in step with the task.

## The cost

`pytest-timeout` (MIT licence, a pytest-dev project) is a development dependency of each Python project the plugin sets up; the plugin's own scripts stay standard library. On non-Linux, non-macOS systems it uses a thread and a timeout ends the whole run. A long task needs the architect to mark it; an unmarked one still stalls a batch.
