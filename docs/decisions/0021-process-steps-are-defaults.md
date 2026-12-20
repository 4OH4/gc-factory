# 0021: Process steps are defaults, which the human can waive

- **Status:** Superseded by [0070](0070-the-lead-waives-a-process-step-itself.md)
- **Date:** 2026-11-01
- **Related:** [0003](0003-risk-tiers-from-the-diff-and-the-merge-gate.md), [0006](0006-milestone-reviews-with-a-working-demo.md), [0007](0007-decide-and-record-reversible-decisions.md), [0015](0015-a-curated-phase-log.md); [PR 167](https://github.com/4OH4/news-bot/pull/167)

## Context

The factory's steps exist so that nothing is lost and work stays efficient. An agent can use judgement, so rigid steps would only become barriers: a step that adds nothing in a given case still costs time. Equally, a phase can be worth closing before every task in it is done.

## Decision

- **Steps are defaults.** The lead can propose skipping or reordering a step. The human agrees in the chat, and the lead records it in one line in the Phase Log.
- **Outside this:** the stop-the-line items, the tiers, the architecture rules, and merging only through `gc-factory tier merge`. These are never waived this way.
- **Work can carry forward at a milestone.** The milestone can be prepared once the phase's work is done, or once the human has agreed what carries forward to the next phase.

## Consequences

- The process bends to the case in hand, with a record of each exception.
- The safety rules stay fixed, so waiving a step never loosens an agent's limits.
- A related lesson: don't change a design to work around process friction. Fix the friction, for example by giving a step an owner.
