# 0005: The two-gear model

- **Status:** Accepted; that a delivery manager, a background subagent, runs each batch superseded by [0063](0063-a-batch-runs-as-a-workflow-script.md): a batch runs as a workflow script, which calls the delivery manager for judgement calls
- **Date:** 2026-10-31
- **Related:** [0004](0004-reject-the-two-gear-factory-daemon.md), [0006](0006-milestone-reviews-with-a-working-demo.md), [0012](0012-fixed-batches-with-overlap-at-closing.md); [`agents/`](../../agents/), [`skills/lead-start/SKILL.md`](../../skills/lead-start/SKILL.md)

## Context

From 2026-10-11, one lead session planned the work and also ran up to three workers directly. Planning and delivery competed for its attention and its context, and nobody owned the reversible decisions that came up mid-delivery. A phase also produces far more agent reports than one context can hold. This record replaces that setup.

## Decision

Work runs in two gears.

- **Gear 1: are we building the right thing?** The **lead** is the main session and owns delivery of the phase: its goals, and its fit with later phases. It makes the decisions that reach it from Gear 2. The **architect** is a fresh subagent per phase or epic that turns the phase into a phase design and tasks with acceptance examples, and triages the owner's rough requests. Keeping it separate keeps long planning work out of the lead's context.
- **Gear 2: is it built right?** A **delivery manager**, a background subagent, runs one batch of tasks ([0012](0012-fixed-batches-with-overlap-at-closing.md)). For each task it starts a **test author**, a **worker** and a **reviewer**, then merges through the gate.

Design problems found in Gear 2 go back up to Gear 1. The lead reads batch reports, not diffs or per-agent results, and sends task IDs rather than restating tasks. Model defaults: Opus for the lead, architect and reviewer; Sonnet for the rest, with Opus for high-risk or design-heavy tasks.

Alternatives considered: one session doing both, which is the setup this replaces; and two top-level sessions side by side, which needed cross-session messaging and is kept as the fallback. A pilot batch confirmed that a subagent can start and manage its own subagents in the background.

## Consequences

- One agent is accountable for the phase, and its context stays on the phase rather than on individual PRs.
- More agents run per task, which costs usage.
- The nesting depends on subagents being able to start subagents. If that changes, the fallback is two sessions.
