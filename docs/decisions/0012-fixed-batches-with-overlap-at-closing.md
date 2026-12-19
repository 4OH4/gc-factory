# 0012: Fixed batches, each owned by its delivery manager, overlapping at Closing

- **Status:** Accepted; the delivery manager per batch, its stages and ownership through the lead's messages superseded by [0063](0063-a-batch-runs-as-a-workflow-script.md): each batch is a workflow run that holds only its own items; fixed batches and at most two at once stand; at most two at once is the default of a setup choice, [0067](0067-pace-is-a-setup-choice.md)
- **Date:** 2026-10-31
- **Related:** [0001](0001-parallel-work-limited-by-usage.md), [0005](0005-the-two-gear-model.md), [0022](0022-status-checks-and-the-pr-queue.md); [case study: growing batches and the batch tail](../case-studies/news-bot.md#growing-batches-and-the-batch-tail); [`agents/delivery-manager.md`](../../agents/delivery-manager.md); [issue 309](https://github.com/4OH4/news-bot/issues/309)

## Context

A phase produces too many agent reports for the lead's context, so on 2026-10-31 Gear 2 went to a delivery manager subagent, fresh for each batch, to keep its context small. Running parallel top-level sessions was the alternative.

Two refinements followed. On 2026-11-07, batches became fixed: the lead had kept adding tasks to a running delivery manager, one batch grew from 3 to about 12 tasks over more than 2 hours, and its delivery manager lost track of reviewed PRs. With fixed batches, the next delivery manager started as soon as one reported. On 2026-11-15, batches were allowed to overlap: each batch's tail of review, rework and merge left agents idle, and approved PRs waited up to 17 minutes. The owner chose not to coordinate through GitHub state.

## Decision

- **Fixed batches.** A batch is about 5 to 8 tasks and about 2 hours of work, fixed when it starts. The lead doesn't add tasks to a running delivery manager; tasks that become Ready mid-batch wait for the next batch.
- **Own batch only.** A delivery manager works only on the tasks in its task message, the PRs that close them, and anything the lead names to it later.
- **Four stages:** Building (a task is still with a test author or worker), Closing (every task has a PR, and only review, rework, the Delivery review and merge remain; it tells the lead once), Paused (a usage limit: it reports and ends) and Ended.
- **Overlap.** At most two run, and the older must be Closing. The lead may then start the next batch from Ready tasks that share no files with the Closing batch's open PRs and don't depend on them. Otherwise the next starts when the current one reports.
- **Ownership comes only from the lead's messages,** never shared state: a `Not yours:` line names the other batch, a `Yours now:` message hands over a finished batch's open PRs, and the lead's status check owns any PR no running batch owns. The two delivery managers don't know about each other.

Considered and rejected: labels or a state file for ownership, two standing lanes, a separate builder and closer, and a stage that widens a delivery manager's scope once it is the only one, which would need a reliable "you're the only one" signal.

## Consequences

- Each delivery manager's context stays small, and the next batch's agents work during the last one's tail.
- A Closing delivery manager has no test authors or workers, so the parallel limit needs no shared count. A rare rework worker may briefly exceed it.
- The lead carries the coordination, through its messages and its status check.
