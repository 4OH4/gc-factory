# 0001: Parallel work, limited by usage

- **Status:** Accepted
- **Date:** 2026-10-11
- **Related:** [0012](0012-fixed-batches-with-overlap-at-closing.md), [0013](0013-pace-against-usage-limits.md); [case study: usage and parallelism](../case-studies/news-bot.md#usage-and-parallelism); [`scripts/gc_factory/usage.py`](../../scripts/gc_factory/usage.py)

## Context

Agents can work on several tasks at once, each on its own branch and in its own worktree. More at once delivers faster, but it spends the shared 5-hour and weekly usage allowances faster, and two tasks that touch the same files conflict.

The factory began on 2026-10-11 with a lead running up to three workers at a time, a fixed limit. On 2026-11-07 that limit was replaced by one that follows usage, because a fixed three left most of the 5-hour allowance unused. The owner made that change. The rest of the 2026-10-11 setup, a lead running workers directly, was replaced by the two-gear model ([0005](0005-the-two-gear-model.md)).

## Decision

The number of tasks in progress follows 5-hour usage. `gc-factory usage` prints it as `parallel: <n>`:

- 10 while use is 50% or less;
- 5 above that;
- 0 once either the 5-hour or the weekly limit reaches 90%;
- 3 if usage can't be read.

The thresholds are in `[limits]` in `.factory/config.toml`. Each task counts once: it uses one test author, then one worker. The delivery manager's reviewers, the architect and the delivery manager itself don't count; one-off workers and reviewers the lead starts during a batch do. If the number drops, running tasks carry on and no more start until fewer are in progress. No two tasks in progress touch the same files.

Alternatives considered: a fixed limit, which is simple but wastes allowance when use is low; and no limit, which would reach the usage cap quickly and cut agents off mid-task.

## Consequences

- The allowance is used rather than left idle, and the limit backs off as it fills.
- If usage can't be read, work continues at the old limit of 3 rather than stopping, so a broken reading never halts delivery. The reading relies on an undocumented endpoint.
- More parallel work means more rebasing on shared files.
- Revisit if cut-offs mid-batch become common, or if the usage endpoint changes.
