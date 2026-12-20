# 0058: The merge gate requires the latest review to cover the head

- **Status:** Accepted; that `review_covers` accepts any later commits that aren't `feat`, and the wording-only exemption, superseded in part by [0061](0061-a-rework-skips-a-second-review-only-when-it-is-test-commits.md); its rework route superseded by [0065](0065-every-rework-after-a-review-needs-a-review-of-the-head.md); its posted-after route superseded by [0072](0072-a-review-covers-the-head-only-by-naming-it.md)
- **Date:** 2026-12-16
- **Related:** task #252; PR #251 (`gc-factory deliver`) and its reviews; PR #234 (a rebase that keeps the review); [0057](0057-the-lead-waits-on-a-local-poller.md) (the waiter and its agent headings); [`scripts/gc_factory/tier.py`](../../scripts/gc_factory/tier.py) (`review_failure`, `gate_failures`, `review_covers`); [`scripts/gc_factory/deliver.py`](../../scripts/gc_factory/deliver.py)

## Context

The merge gate (`gc-factory tier merge`) required an "Independent review" comment from the owner's account, but not one that covered the PR's current head commit. A PR reworked after its review could still pass the gate on the old review. `gc-factory tier queue` already told the two apart: it puts such a PR at `needs-review`, using `tier.review_covers`. Only the delivery manager's judgement kept the two in step.

PR #251 showed the gap on itself. After its first review's defects were fixed with a `fix:` commit, the queue said `needs-review`, but `gc-factory deliver 251 --dry-run` ended "would merge through the gate". A real run would have merged it before its second review. Once the batch workflow (task #229) calls `deliver` with no model in the loop, that judgement is gone.

## Decision

The gate refuses a PR whose latest owner "Independent review" doesn't cover the head, by the queue's own test. `tier.review_failure` takes the owner's latest review and calls `review_covers` with the PR's commits, its "For human review" section and `rebase_unchanged`. A review covers the head when it names the head, was posted after the head commit, names an earlier commit followed only by rework (no `feat` commit) marked **Resolved** at the head, or checked a head of which the current head is a rebase with every commit unchanged. The refusal reads `the latest 'Independent review' doesn't cover the head <first 7 of head>: the commits since need a second review`.

- **In the gate, not only in `deliver`.** Every agent merge passes the gate: the delivery manager running `gc-factory tier merge`, `deliver`, the lead's milestone merge and the batch workflow. A check only in `deliver` would leave the other routes open.
- **No new refusal the queue doesn't show.** `queue_stage` already requires a covering review before `ready-to-merge`, and calls the gate only for a PR it has found covered, so the queue's stages don't change.
- **Strict defaults.** `gate_failures` takes the commits and the rebase comparison as keyword arguments. With neither, a review covers the head only by naming it, so a caller that forgets them refuses more, never less.
- **`deliver` stops on the same check** before it posts a Delivery review, and its dry run reads the same commits, so a dry run and a real run stop at the same line.

The delivery manager's statement that a rework needs no second review goes under its own agent heading, `**No second review:**`, which the waiter skips and no gate check reads. It had borrowed `**Triage:**`, which is the architect's.

## Consequences

- The exemptions from a second review still pass, through `review_covers`' existing routes: a test-only or wording-only rework marked **Resolved** at the head, the lead's "**Resolved** in <head>: accepted, <reason>", a rebase that keeps the review, and a review posted after the head commit.
- Whether a rework changed behaviour stays the delivery manager's judgement: `review_covers` accepts any later commits that aren't `feat` once a **Resolved** line names the head.
- **Known refusal:** a rework followed by a rebase (the reviewed commits rewritten and new commits added) is not covered, so the gate refuses it until a second review. The queue already showed it at `needs-review`. Extending `review_covers` to it is left for a later task if it proves common.
- `tier merge` now reads each of the PR's commits (`fetch_commits`), and may run `git range-diff` in the checkout it runs from, as the queue does.

Alternatives considered:

- *Check coverage only in `deliver`.* Leaves `tier merge` by hand and the milestone merge open.
- *Rely on the delivery manager's judgement.* That is the gap: the batch workflow takes the model out of that step.
