# 0011: Phase designs and milestone reports are files, reviewed by PR

- **Status:** Accepted
- **Date:** 2026-10-31
- **Related:** [0005](0005-the-two-gear-model.md), [0006](0006-milestone-reviews-with-a-working-demo.md), [0015](0015-a-curated-phase-log.md), [0029](0029-milestone-reports-are-tier-c.md)

## Context

A phase design (the approach, the demo, the epics and the task graph) and a milestone report (what the phase delivered and what the human confirmed) are lasting records. They could live in issues or comments, or in the repo with the code.

## Decision

Both are files in `docs/`, at `docs/phases/phase-<n>.md` and `docs/milestones/phase-<n>.md`, and both arrive by PR.

- **The phase design** goes in as the phase's first PR, from the architect. The lead checks it, then it takes the normal route without a test author: an independent reviewer, then a delivery manager merges it. It can merge before the previous phase's sign-off, because only building waits. Mid-phase design changes take the same route.
- **The milestone report** is written by the lead, gets an independent review, and is merged by the human ([0029](0029-milestone-reports-are-tier-c.md)). Its PR also marks the phase done in `docs/PROJECT_PLAN.md`.

The running record during a phase is the Phase Log instead ([0015](0015-a-curated-phase-log.md)), because it changes too often for a PR per update.

## Consequences

- The records sit with the code they describe, and are reviewed like it.
- Each needs an owner for its PR. On the first project, phase designs briefly moved to an issue, only because nobody owned the file's PR; the fix was to assign an owner, not to change the design. The lesson: don't shape a design around process friction.
