# 0083: A delivery is a process of its own, and the workflow asks after it

- **Status:** Accepted
- **Date:** 2026-12-31
- **Related:** task #556; [0055](0055-watch-long-jobs-with-a-script.md), [0062](0062-the-batch-workflow-is-javascript-under-scripts.md), [0063](0063-a-batch-runs-as-a-workflow-script.md); `docs/DEPENDENCY_ASSUMPTIONS.md` (CC-26, CC-34)

## Context

A delivery runs the project's merge check and then merges the PR, all inside one command, `gc-factory workflow step --deliver <PR>`. The batch workflow gave that command to a step agent, a small model, which ran it in the background and waited. In a project whose check takes 10 to 15 minutes, some deliveries ended with no result: 14 of 774 on the machine that reported it. Claude Code cuts off each shell command the agent waits with at 10 minutes. After a few of those the agent gave up and answered, and Claude Code then stopped its background command, so the check was lost too.

`[checks] timeout_minutes` already allows each step of a check 60 minutes by default. What failed was the waiting.

## Decision

- **The delivery is a detached process.** `step --deliver` starts it in a session of its own, so it doesn't end with the agent. It runs the same delivery code, through the same gate and the same refusal to run from a checkout.
- **Code does the waiting.** The command waits up to 8 minutes, under Claude Code's 10-minute limit on a foreground command, then answers with the result or "still running". While it is still running, the workflow script starts another step agent with `--wait`, which never starts a delivery. After 60 of these, about 8 hours, the PR is escalated.
- **One delivery per PR.** The process holds a lock on a file until it ends, and the system drops the lock however it ends. A second step for the same PR waits for the first delivery. A lock was chosen over a recorded process ID because an ID can be reused by another process.
- **A delivery that dies says so.** With the lock free and no result written, the answer is `stopped`, with the process's last line of output.
- **No new setting.** `[checks] timeout_minutes` stays the only limit on a check.

## Alternatives

- **Tell the agent more firmly to wait.** It still depends on a small model's patience, and each of its waiting commands is still cut off at 10 minutes.
- **A larger model for the step.** It costs more for every step, and has the same 10-minute limit.
- **Have the lead run the merge check.** Decision 0055 moved such waiting out of model turns, and the lead would be needed for every PR.

## Consequences

- A check of any length the project allows ends in a merge or a stated reason, at the cost of one short Haiku agent for each further 8 minutes.
- A delivery outlives the run that started it. Stopping a run or closing the session doesn't stop it: it finishes through the merge gate, or stops by itself. `hold` still stops a merge that hasn't happened, because the gate reads it.
- That the process survives the end of its agent is not yet confirmed (CC-34). If it doesn't, the delivery is reported as cut off.
- The locks, results and outputs stay in the git directory, a few small files for each PR.
