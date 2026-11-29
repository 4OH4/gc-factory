# 0007: Decide and record reversible decisions

- **Status:** Accepted
- **Date:** 2026-10-31
- **Related:** [0006](0006-milestone-reviews-with-a-working-demo.md), [0015](0015-a-curated-phase-log.md), [0016](0016-cost-of-failure.md); [case study: where the line sits](../case-studies/news-bot.md#where-the-line-sits)

## Context

Most decisions in development are cheap to change later: a ranking weight, a data model, a dependency, a layout. Waiting for the human to approve each one costs more than an occasional correction. Some mistakes can't be undone, however good the automation: harm to third parties, a bill, a leaked secret, deleted data.

## Decision

Agents decide, unless a change falls into one of two groups.

- **Decide and record** is the default. The agent chooses sensibly and adds a `Confirm later` entry: the decision, the reason and how to undo it. It goes in the PR header, or straight into the Phase Log for decisions made outside a PR. A chosen dependency also states its licence and why it was picked. The milestone report lists every entry, and the human confirms them there.
- **Stop the line** applies when work needs credentials, secrets or a GitHub setting; a cloud change agents can't apply; a new paid service or an incompatible licence; a migration or deletion of data that can't be recreated; a user who is not also a developer; a change of project goal or an irreversible design choice the plan doesn't settle; or a project-specific item listed in its `CLAUDE.md`. The task pauses with the shortest exact question for the human, labelled `needs-human`, and other work continues.

Tier C changes, which the human merges, are the third group ([0003](0003-risk-tiers-from-the-diff-and-the-merge-gate.md)).

## Consequences

- Development keeps moving, and the human reviews decisions in one place at the milestone.
- Where the line sits takes judgement. The test is whether the change is reversible or bypasses something, and the reasoning goes in the entry. The case study's example is a paywalled page with an openly served copy elsewhere: keeping the copy was decide and record, because nothing was bypassed.
- Anything the human rejects becomes a normal task.
