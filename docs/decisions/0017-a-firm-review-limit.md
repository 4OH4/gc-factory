# 0017: A firm limit of two reviews

- **Status:** Accepted
- **Date:** 2026-11-01
- **Related:** [0002](0002-independent-review-is-the-acceptance-gate.md), [0016](0016-cost-of-failure.md), [0018](0018-tier-c-drafts-and-owner-comment-checks.md); case study: [settling the rule before rework](../case-studies/news-bot.md#settling-the-rule-before-rework), [four reviews of the rules PR](../case-studies/news-bot.md#four-reviews-of-the-rules-pr)

## Context

Review has diminishing returns: later rounds find narrower gaps. A limit of two reviews existed from the start, but it was passed twice in the pilot with no decision recorded, because nothing enforced it, and one rules PR had four reviews. Repeated defects on one path usually meant the task named a symptom, not the rule. On 2026-11-01 the limit became firm, and the same day settled what happens to a defect that matters but can only be reduced. At the milestone of 2026-11-15, two refinements were added: a review note that matters is fixed before merge, not in a follow-up; and, at the owner's choice, a rework that changes only tests needs no second review.

## Decision

- **Two reviews at most.** Defects go back to a worker, and a new review follows if behaviour changed. Only the lead can allow a third, for a failure that matters, with its reason in the Phase Log.
- **A defect that matters always gets a reviewed fix.** It is never merged on an unreviewed fix and never accepted as cheap: its fix gets a third review, on the rework only. If that finds another, the lead chooses between one more narrow review and referring it to the human. Only cheap defects can be accepted without review.
- **A note that matters is fixed before merge,** not left to a follow-up task.
- **Test-only rework.** A rework that only adds test lines, with no change to reviewed source or test infrastructure and no skip or early return, needs no second review. The delivery manager checks the diff since the reviewed commit and says so in the Delivery review.
- **After a second review with defects,** the delivery manager doesn't loop. The lead decides: the task is wrong (the architect revises it), the remainder is cheap (accepted with a reason), the PR is parked, or the human decides.
- **The referral.** The lead adds `hold` so the gate refuses, asks the human with a recommended answer, records the answer and removes `hold`.

## Consequences

- Review cost is bounded, and the hard cases reach someone who can settle them.
- Settle the rule before more rework: a task with its design settled first took two rounds where symptom-named ones took four and five.
