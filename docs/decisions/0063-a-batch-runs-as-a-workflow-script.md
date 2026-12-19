# 0063: A batch runs as a workflow script, and the delivery manager makes its judgement calls

- **Status:** Accepted
- **Superseded in part by:** [0064](0064-the-batch-workflow-is-a-named-plugin-workflow.md) (the lead passes the script's path to the Workflow tool; it now runs the named workflow `gc-factory:batch`, with a copy in its scratch folder as fallback)
- **Date:** 2026-12-17
- **Related:** supersedes in part [0005](0005-the-two-gear-model.md), [0012](0012-fixed-batches-with-overlap-at-closing.md) and [0048](0048-long-work-and-delivery-manager-rounds.md); [0061](0061-a-rework-skips-a-second-review-only-when-it-is-test-commits.md), [0062](0062-the-batch-workflow-is-javascript-under-scripts.md); tasks #229 (the script), #230 (this switch-over) and #217 ([`docs/PHASE_5_FINDINGS.md`](../PHASE_5_FINDINGS.md), "What a live run showed"); [`docs/phases/phase-5.md`](../phases/phase-5.md)

## Context

Until this record, Gear 2 was a delivery manager: a background subagent, fresh for each batch, that started each task's test author, worker and reviewer, read every report, handled review defects and merged through the gate ([0005](0005-the-two-gear-model.md), [0012](0012-fixed-batches-with-overlap-at-closing.md)). Two things made that costly.

- **Rounds.** An agent a subagent starts runs in the foreground, so the delivery manager started several agents in one message and could do nothing else until the slowest finished ([0048](0048-long-work-and-delivery-manager-rounds.md)). One slow reviewer held up every other task in the batch.
- **Model turns on routine steps.** The delivery manager read a brief of about 2,600 words and ran a model turn for every step of every task, though most steps follow one fixed order: build, review, deliver.

Task #217 showed that the lead's own session can run a script with Claude Code's Workflow tool: the call returns at once, the session stays free, the run's agents run side by side, and its end wakes the lead (register entries CC-17 to CC-21, CC-23, CC-24). Task #229 built that script, `scripts/workflows/batch.js` ([0062](0062-the-batch-workflow-is-javascript-under-scripts.md)). This record switches the lead over to it.

## Decision

1. **The lead runs each batch as one batch-workflow run.** It calls the Workflow tool with the script's path (`gc-factory workflow path batch`) and the batch as `args`: each task with its test-first and high-risk flags, carried PRs and branches as items with the stage they start `from`, the consuming tasks and the `parallel:` limit. No delivery-manager session runs a batch.
2. **The delivery manager makes one judgement call at a time.** Where a stage doesn't come back clean, the script calls `gc-factory:delivery-manager` with one PR or stopped task, and it answers with one action: `rework`, `second-review`, `deliver`, `mark-ready`, `accept`, `escalate` or `park`. Its brief holds only the judgement rules. It starts no agents, frees no worktrees and edits no code. The script holds the limits: at most two reviews, at most six judgement calls per task, and an escalation when a delivery finds a PR at the same unready stage twice.
3. **Escalations reach the lead in the run's result,** with the merged PRs, the Tier C PRs marked ready, the usage pause, the `Confirm later` entries, the reviewers' plain notes and the friction. An escalated PR is then the lead's, and goes into a later run as an item that starts `from` its stage.
4. **Two runs at most.** When the waiter reports `closing:` for a batch, the lead may start a second run from Ready tasks that share no files with the first batch's open PRs and don't depend on them; never a third. Each run holds only its own items, so the runs need no messages between them, and the lead owns any open PR no running run holds.
5. **A run ends with the lead's session.** The lead doesn't end its session while a run is going. A new session never resumes an old run: it starts a new one with the open PRs and pushed branches as carried items, each with its branch.
6. **Every rework after a review goes to a second review,** a test-only one included. Decision [0061](0061-a-rework-skips-a-second-review-only-when-it-is-test-commits.md) lets the gate accept a rework of only `test:` commits without a new review, provided someone reads its diff; the script has no step that reads a diff before delivery, so the brief sends such a rework to `second-review` instead.

What stays from the records this supersedes in part: the two gears and the lead's role (0005); fixed batches of about 5 to 8 tasks, each run working only on its own tasks and PRs, and at most two at once with the older closing (0012); long tasks as the lead's one-offs, outside any batch, and the time limit on every test (0048, points 1 to 3).

What goes: the delivery manager as a background subagent that runs a batch (0005); the `Closing:`, `Not yours:` and `Yours now:` messages, and ownership through the lead's messages (0012); the lead's nudge and take-over of a silent delivery manager (0048, point 4), since a run has no session to nudge and the result lists every PR it stopped on; and the rounds (0048, point 5).

## Alternatives

- **Keep the delivery manager, with a shorter brief.** It still works in rounds, and still pays a model turn for every routine step.
- **A background delivery manager that runs the workflow.** A background subagent has no Workflow tool (CC-24), so this can't be built.
- **Resume a cut-off run with `resumeFromRunId`.** Resume works only in the same session (CC-23), and it starts a cut-off agent again from the beginning while that agent's worktree may still hold the branch. A new run with carried items frees the branch first.
- **Let the script take a test-only rework straight to delivery.** It would need a step that reads the diff, which 0061 asks for; that is a change to the script, left as a follow-up.

## Consequences

- Each task moves on its own, so one slow agent holds up only its own task, and the routine ordering costs no model turns. The delivery manager's brief is about 1,200 words, against about 2,600.
- A PR that needs the lead waits until the run ends. A `Needs human` item or an evaluation reaches the lead with the batch's result, not mid-batch.
- The owner can stop a run that misbehaves in `/workflows`; its PRs are then orphans, which the lead's status check picks up for a later run.
- The lead's session must stay open while a run goes, and a lead in the default permission mode may get a prompt for the Workflow tool; that is still unconfirmed (CC-18).
- A rework of only test commits costs a second review it could have skipped, until the script gains a diff-read step.
