# 0016: State the cost of failure, and reserve Defect for what justifies rework

- **Status:** Accepted; that merging the milestone report confirms the cost of failure superseded in part by [0041](0041-milestone-sign-off-can-be-turned-off.md): with sign-off off, a separate Tier C PR confirms it
- **Date:** 2026-11-01
- **Related:** [0002](0002-independent-review-is-the-acceptance-gate.md), [0006](0006-milestone-reviews-with-a-working-demo.md), [0017](0017-a-firm-review-limit.md); case study: [stating the cost of failure](../case-studies/news-bot.md#stating-the-cost-of-failure), [settling the rule before rework](../case-studies/news-bot.md#settling-the-rule-before-rework)

## Context

An agent can only judge how much a problem matters if it knows what failure costs. Without that, reviewers treated every gap as a defect: on the first project, rare and cheap cases took four and five review rounds, and warnings to the human outgrew the project's stage.

## Decision

Each project keeps a short cost-of-failure statement in its `CLAUDE.md`: its stage, the failures that are cheap and the failures that matter. Review depth, rework and warnings follow it.

- **Ownership.** The human owns it and the lead keeps it current. Agents never settle it alone. It lives in `CLAUDE.md` because every agent has that file in context, and that file is Tier C, so agents can't lower their own scrutiny.
- **When it is set.** At each milestone. The report states the lead's understanding for the next phase and what changed, and merging the report confirms it.
- **Keeping it current.** The lead re-reads it each session and names the line it relied on when it records a decision. It proposes a change as a Tier C PR when the human corrects it, or when the project gains a non-developer user, data that can't be recreated, new spending or anything newly public. A higher cost applies at once; a lower one waits for the merge.
- **What counts as a defect.** The reviewer lists everything it finds, but marks an item **Defect:** only if it states the concrete failure and its cost, and it breaks an acceptance example or a hard rule, matches a failure that matters in the statement, or would be seen routinely. Any estimated cost over budget is a defect. A rare case with a cheap outcome is a plain note.
- **What it can't do.** It never relaxes the stop-the-line list, the tiers, the architecture rules or a task's acceptance examples.

## Consequences

- Effort goes where failure matters, and the human sees the lead's understanding in use and can correct it.
- The statement changes as the project does. On the first project it gained the owner's feedback data, then their personal history and a bill that grows with use, over two milestones.
