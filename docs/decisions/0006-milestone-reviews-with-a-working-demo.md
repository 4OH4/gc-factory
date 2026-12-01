# 0006: Milestone reviews with a working demo

- **Status:** Accepted; that building waits for the owner's sign-off superseded in part by [0041](0041-milestone-sign-off-can-be-turned-off.md), for a project that turns sign-off off
- **Date:** 2026-10-31
- **Related:** [0005](0005-the-two-gear-model.md), [0007](0007-decide-and-record-reversible-decisions.md), [0011](0011-phase-designs-and-milestone-reports-are-files.md), [0021](0021-process-steps-are-defaults.md), [0029](0029-milestone-reports-are-tier-c.md); [`skills/lead-milestone/SKILL.md`](../../skills/lead-milestone/SKILL.md); the first project's [Phase 3 milestone report](https://github.com/4OH4/news-bot/blob/main/docs/milestones/phase-3.md)

## Context

If the human reviews each PR, the human is the bottleneck. If the human reviews nothing, decisions pile up unconfirmed and work drifts from what the human wants. The factory needs one planned point where the human's attention goes furthest. Reading diffs gives the human less than using the software does.

## Decision

Each phase ends in a milestone, which is the one planned human touch point. Everything else is the exception.

- **The demo.** Each phase must end with something the human can run. The lead runs as much of the demo as it can from a clean checkout and says which steps are untested.
- **The report.** The lead writes the milestone report: how to try it, the goal check, every decision to confirm with how to undo it, what was built, deferred work, risks, process measures and review, the next phase, and the cost of failure for it.
- **Sign-off.** The human merges the report's PR. Building the next phase waits for that positive sign-off. Nothing moves on by itself, and no time limit applies. Where an exit criterion mentions elapsed time, the report gives the evidence so far and the human judges when it is enough. The architect may draft the next phase's design before sign-off, because only building waits.
- **Between milestones,** the human follows the work through the lead chat and the factory's state on GitHub or in the repo. Either is enough, so no push notifications are needed.

A rejected decision becomes a task in the next phase, and doesn't block sign-off unless the human says so.

## Consequences

- Nothing is built on decisions the human hasn't confirmed, and the human spends time on working software.
- A phase that waits for sign-off stops building. Fixes during the review go through Gear 2 as normal.
- The report must be short enough to read in a few minutes, or the touch point becomes a burden.
