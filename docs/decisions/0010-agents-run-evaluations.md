# 0010: Agents run and assess evaluations

- **Status:** Accepted
- **Date:** 2026-10-31
- **Related:** [0003](0003-risk-tiers-from-the-diff-and-the-merge-gate.md), [0006](0006-milestone-reviews-with-a-working-demo.md); [case study: the evaluation step](../case-studies/news-bot.md#the-evaluation-step)

## Context

Some projects measure quality with an evaluation: a score against a fixed set of expected answers, such as extraction accuracy on saved pages. Waiting for the human to run and judge each evaluation would stall work. But an agent could raise a score by changing the expected answer rather than the code, which is agents marking their own work.

## Decision

Agents run and assess evaluations themselves, under two rules. The plugin configures this in `[evaluation]` (the command, the paths that trigger it, the expectation paths and the score's name), and it is off by default.

- **For each PR that touches a trigger path,** the lead runs the evaluation command (subagents may not be able to run it), commits the generated results to the branch and posts the scores before and after on the PR. The merge gate refuses a drop in the overall score unless the lead gives a reason, which goes in the Phase Log.
- **A change to the expectations or the scorer** goes in its own PR, never with the code it scores. Every such change is a `Confirm later` entry, and the milestone report shows the score before and after it.

## Consequences

- Development keeps moving, and the milestone review guards against agents marking their own work.
- The role that can run the evaluation must own it, which here is the lead. A delivery manager asks the lead and waits.
- The evaluation step comes before the Delivery review, because it adds a commit.
