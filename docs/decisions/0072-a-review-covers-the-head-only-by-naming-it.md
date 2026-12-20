# 0072: A review covers the head only by naming it

- **Status:** Accepted. Supersedes the posted-after route of [0058](0058-the-gate-requires-a-review-of-the-head.md) and [0065](0065-every-rework-after-a-review-needs-a-review-of-the-head.md)
- **Date:** 2026-12-20
- **Related:** task #386; [`docs/RULES_REVIEW.md`](../RULES_REVIEW.md) "The gate", "Phase 5's three items" and group 2; `docs/REVIEW.md` (the unchanged-rebase edge cases); [`scripts/gc_factory/tier.py`](../../scripts/gc_factory/tier.py) (`review_covers`, `review_failure`, `queue_stage`)

## Context

The merge gate (`gc-factory tier merge`) refuses a PR unless the owner account's latest "Independent review" covers the head commit (record 0058), and any change after a review needs such a review (record 0065). `tier.review_covers` accepted a review as covering the head in three ways: it names the head; its `Checked at` line names an earlier head of which the head is a rebase with every commit unchanged; or it was posted at or after the head commit's committer date.

The third route lets through a review of an older commit. Whoever makes a commit sets its committer date, so a head can carry a date from before a review of an earlier commit. And a review of an older commit can be posted after a later push: the reviewer starts, a rework lands, the review posts. No case has been seen, because the batch workflow never reviews and reworks a PR at once. But every review the reviewer brief produces names its head on a `Checked at <sha>` line, so the route adds nothing for an honest review and only lets the wrong one through.

## Decision

A review covers the head only when:

- its body holds the head's first 7 characters (`SHA_LEN`); or
- its `Checked at` line names an earlier head, and the head is that head rebased with every commit unchanged (`rebase_unchanged`, record 0058).

A review with an unquoted line that starts `Checked at` covers only through that line's full 40-character SHA, naming the head or an unchanged earlier head; if no such line holds one (`Checked at abc1234`, `Checked at commit <sha>`), it covers nothing, and only a review with no such line covers the head by holding its first 7 characters (tasks #405 and #409). When the review was posted counts for nothing. The gate, `gc-factory tier queue` and `gc-factory deliver` share the check through `review_covers`, and the refusal is unchanged. `review_covers` keeps its `commits` parameter so its callers don't change; it no longer reads it. `queue_stage` still uses the last commit's committer date as the time a stage started, which decides nothing at the gate.

The rule that any change after a review needs a review of the head is stated once, in the method's §8 step 6. The delivery-manager brief keeps only the actions it takes, and the lead's skill only its choices after a failed second review and the limits that guard a failure that matters.

## Why

- The gate is tightened, not loosened: every review it accepted by naming the head it still accepts. Under `CLAUDE.md` "Cost of failure", a change that tightens control code is reviewed at the release, not asked as a question.
- The lead's "**Resolved** in <head>: accepted, <reason>" after a second review still passes, because it adds no commit and the second review's `Checked at` line names the head.

## Consequences

- A review written by hand, outside the reviewer brief, must name the head commit or the gate refuses the PR and the queue shows it at `needs-review`.
- The tests that relied on the route now name the head.

## Alternatives

- **Keep the route, and compare the review's time with the push time instead of the committer date.** GitHub's push time is not in the commit list the gate reads, and it would still let through a review that was started before a push and posted after it.
- **Keep it as is.** It covers no honest review the other routes miss.

## Confirm later

Tightens the merge gate's review-coverage check; the owner reviews it at the next release. To undo, revert the PR for task #386.
