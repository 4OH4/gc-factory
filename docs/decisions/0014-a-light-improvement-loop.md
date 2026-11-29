# 0014: A light improvement loop

- **Status:** Accepted
- **Date:** 2026-10-31
- **Related:** [0006](0006-milestone-reviews-with-a-working-demo.md), [0015](0015-a-curated-phase-log.md); [case study: what the measures showed](../case-studies/news-bot.md#what-the-measures-showed)

## Context

A way of working only improves if someone measures it and owns the changes. Without a source for the numbers and an owner for the changes, friction would stay in place. Heavy instrumentation would cost more than it saves before anyone knows which numbers matter. The same day, recording learnings was added, because the human wanted to reuse the method on other projects and the evidence was freshest then.

## Decision

- **Measures at each milestone,** with starting targets adjusted after the first milestone: PRs merged by agents on product code (at least 80%); stop-the-line events (as few as possible, each with a reason); agent-merged PRs later reverted or needing a behaviour fix (at most 1 in 10); decisions the human overturns (at most 1 in 5); rework rounds per PR and defects review found that tests should have caught (both falling); and tasks reworked because the plan was wrong, usage pauses and usage per task (reported).
- **Friction recorded as it happens.** Workers, test authors and reviewers may add one `**Friction:**` line to their reports. Each batch report has a Friction section, and the lead merges it into the Phase Log.
- **Reviewed once per milestone.** The milestone report's Process review gives every friction item, proposal and untracked follow-up a status with evidence: address, accept or defer.
- **At most three `process` tasks per phase,** opened after sign-off, each saying what should improve and which measure shows it. Further items go to `docs/DEFERRED_WORK.md`. Process changes follow the normal tiers, so changes to the automation are Tier C.
- **Learnings.** The lead updates the learnings section of `docs/AUTOMATION.md` at each milestone, including what didn't work.

Automated metrics wait until one or two milestones show which numbers matter.

## Consequences

- Changes to the method come from evidence, a few at a time.
- Some measures have no source yet (usage per task, overturned decisions), so they are reported as unknown.
- If a failure rate is exceeded, the tier rules tighten through a Tier C PR.
