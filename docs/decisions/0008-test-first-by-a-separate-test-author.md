# 0008: Test-first, by a separate test author

- **Status:** Accepted
- **Date:** 2026-10-31
- **Related:** [0002](0002-independent-review-is-the-acceptance-gate.md), [0003](0003-risk-tiers-from-the-diff-and-the-merge-gate.md); [case study: the test author's cost](../case-studies/news-bot.md#the-test-authors-cost), [defects that passed their tests](../case-studies/news-bot.md#defects-that-passed-their-tests); [`agents/test-author.md`](../../agents/test-author.md)

## Context

Tests written by the agent that wrote the code inherit the code's assumptions. A test that was never seen to fail may not be able to. Writing tests from the task alone, before any code exists, removes both problems, and is good practice at low extra cost.

When this was decided on 2026-10-31, the extra agent per task was unmeasured against the 5-hour usage limit, so its cost was put up for review at the first milestone. At the first milestone (2026-11-01) it couldn't be measured and its benefit was unproven, so it was kept for a phase with real feature work. At the next (2026-11-15) it was kept: later batches found no defects in review, and its cost showed as PR size rather than usage. That led to sizing tasks with their tests counted.

## Decision

Every `feat` and `fix` task is test-first, with the tests written by a different agent from the code.

- The test author works from the task and the existing code, before any implementation. It writes one test per acceptance example, keeps them lean (shared setup, parametrised rather than near-duplicate tests), confirms they fail, and commits them to the task branch with a `Test-Author:` trailer.
- A bug fix starts with a test that reproduces the bug. A feature that crosses stages gets one test through the real pipeline.
- The worker may change a test author's test only with a reason in the PR, which the reviewer judges.
- Docs, config-only changes, spikes, tooling chores, `refactor` and `perf` skip the test author; for the last two, the existing tests must pass unchanged.
- Red tests never reach the default branch, because they would fail required CI for every other PR. They live on the task branch, which has no PR and so runs no CI until the worker is done.
- Tasks are sized with their tests counted: under 400 source lines and about 1,200 in total, so rework fits under the 1,500-line limit.

## Consequences

- Tests describe behaviour from the task, not the implementation.
- One more agent per task, and larger PRs. If the measures show the test author adding cost without reducing defects, it can be limited to high-risk tasks.
