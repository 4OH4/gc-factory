# 0013: Pace against usage limits, rather than stop hard

- **Status:** Accepted; the wait after a weekly pause can be turned off, by [0040](0040-resume-after-the-weekly-reset.md), and the weekly threshold can be changed until the reset and rises before it, by [0078](0078-a-temporary-weekly-threshold-and-a-late-rise.md)
- **Date:** 2026-10-31
- **Related:** [0001](0001-parallel-work-limited-by-usage.md), [0004](0004-reject-the-two-gear-factory-daemon.md), [0019](0019-lead-context-checkpoint-and-compaction-hook.md), [0022](0022-status-checks-and-the-pr-queue.md); [case study: usage and parallelism](../case-studies/news-bot.md#usage-and-parallelism); [`scripts/gc_factory/usage.py`](../../scripts/gc_factory/usage.py)

## Context

Two usage limits apply: a 5-hour window and a weekly one, and agents are cut off when either reaches 100%. Before this decision, a local hook stopped work hard at the limit. Reaching the 5-hour limit costs no money and does no damage, only some repeated work, so a hard stop was out of proportion. The weekly limit needs more care: reaching it can stop development and the human's own use for days. Three rows were decided together: retire the hook, respect the weekly limit too, and don't restart from outside the lead's session for now.

## Decision

- **Pace, don't stop.** The delivery manager checks `gc-factory usage` before starting each task. At about 90% of either limit (`[limits] pause_at`) it starts no new agent, tells the lead which limit and when it resets, lets running agents finish, then reports and ends. If usage can't be read it carries on and tells the lead, so pacing can't turn off unnoticed.
- **The 5-hour window is for using fully.** For a 5-hour pause, the lead schedules a one-shot check for just after the reset, then starts a new delivery manager with the paused batch's open PRs and branches. A 5-hour pause doesn't count as idle.
- **The weekly limit is the human's too.** For a weekly pause, the lead starts no new batches and flags the pause and reset time, leaving what remains for the human. The human can tell the lead to pause, or to carry on past 90%.
- **No restart from outside the session, for now.** A scheduled check only fires while the lead's session is open. Otherwise the next `/lead-start` picks the work up.
- Workers and test authors commit and push regularly, so a cut-off loses little. The usage token is never printed or saved.

Restarting from outside the session was rejected for now because it needs a safe unattended setup, and pauses hadn't proved a problem.

## Consequences

- The allowance is used fully, with cheap recovery.
- Work stops when the lead's session closes. Revisit if pauses or idle time become costly; the deferred items on routines and cloud environments cover the spike.
