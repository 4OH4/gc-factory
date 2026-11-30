# 0018: Human-merged PRs stay drafts until agents are done, and the lead reads the owner's comments

- **Status:** Accepted
- **Date:** 2026-11-01
- **Related:** [0003](0003-risk-tiers-from-the-diff-and-the-merge-gate.md), [0017](0017-a-firm-review-limit.md), [0022](0022-status-checks-and-the-pr-queue.md), [0032](0032-trust-the-configured-owner-login.md); [case study: merges that overtook agents](../case-studies/news-bot.md#merges-that-overtook-agents)

## Context

The human can merge a Tier C PR at any time, so a merge can overtake agents. On the first project one PR was merged while its review was still running, and its late review then found a defect. Another was merged with an owner comment nobody had actioned. A ready PR gave no sign that agents were still working on it, and nothing read the owner's comments on PRs that had already merged.

## Decision

- **Draft until done.** A Tier C PR is opened as a draft and stays one until the Delivery review. Before marking it ready, the delivery manager reads the PR's comments (issue comments, review comments and reviews) and passes any unactioned owner comment to the lead, which turns it into rework or a follow-up. Only then does the PR go ready and move to Human review, so a ready PR tells the owner that agents are done. A push or rework puts it back to draft.
- **Comments on merged PRs.** The lead reads the owner's comments on PRs merged since its last check: at session start, at each status check, at each batch close and in `/lead-finish`.

## Consequences

- A merge no longer overtakes a review in progress, and the owner's comments are acted on even after the owner merges.
- A draft shows a review's status but doesn't stop a comment being missed, which is why the comment reads are a separate rule.
- Only the owner's comments count ([0032](0032-trust-the-configured-owner-login.md)).
