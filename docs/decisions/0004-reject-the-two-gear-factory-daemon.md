# 0004: Reject the Two-Gear Factory daemon

- **Status:** Accepted
- **Date:** 2026-10-31
- **Related:** [0003](0003-risk-tiers-from-the-diff-and-the-merge-gate.md), [0005](0005-the-two-gear-model.md), [0002](0002-independent-review-is-the-acceptance-gate.md); [case study: the review bottleneck](../case-studies/news-bot.md#the-review-bottleneck)

## Context

By late October 2026, work was queuing for the owner: six PRs waited 11 days. A "Two-Gear Factory" daemon was proposed, a background process that would keep agents working through the backlog, with passing tests as its gate. Before choosing it, the queue was measured. Of 25 tiered PRs, only 3 were eligible for an agent to merge, and the rest were held by path rules. The bottleneck was the rules for what agents may merge, not a shortage of agents producing work.

## Decision

We will not build the daemon. Three reasons:

- **It adds supply to a queue that was already stuck.** More PRs waiting for the same human would not deliver faster.
- **Its test-only gate misses the defects that matter.** Review found more than 40 defects in work that had passed its tests ([0002](0002-independent-review-is-the-acceptance-gate.md)).
- **It conflicts with the default branch's ruleset**, which the human sets to protect that branch.

Instead, the tier rules were redrawn so agents could merge most work safely ([0003](0003-risk-tiers-from-the-diff-and-the-merge-gate.md)), and the useful part of the proposal, a split between planning and delivery, was kept as the two-gear model ([0005](0005-the-two-gear-model.md)).

## Consequences

- The factory runs inside Claude Code sessions, with no process outside them. Work stops when the lead's session ends, and the next session picks it up ([0013](0013-pace-against-usage-limits.md)).
- The lesson carries to any project: measure the bottleneck before designing a fix.
- Revisit if a process outside the session becomes cheap and safe to run; the deferred items on scheduled and event-started routines cover that.
