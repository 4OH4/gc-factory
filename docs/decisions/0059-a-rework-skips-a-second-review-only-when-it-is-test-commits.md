# 0059: A rework skips a second review only when it is test commits

- **Status:** Accepted. Supersedes in part [0058](0058-the-gate-requires-a-review-of-the-head.md) (that `review_covers` accepts any later commits that aren't `feat`)
- **Date:** 2026-12-16
- **Related:** task #257; [0058](0058-the-gate-requires-a-review-of-the-head.md); task #229 (the batch workflow) and task #230 (the delivery manager's brief rewrite, which builds on this); [`scripts/gc_factory/tier.py`](../../scripts/gc_factory/tier.py) (`review_covers`)

## Context

Since record 0058 the merge gate refuses a PR unless the latest "Independent review" covers its head commit. One way a review covers the head is the rework route: the review names an earlier commit, a **Resolved** line in "For human review" names the head, and no commit since is a `feat` commit. A `fix:`, `refactor:` or `docs:` rework could then merge without a second review, on the delivery manager's word that it changed no behaviour or only applied the reviewer's wording to a document that states no rule.

Once the batch workflow (task #229) runs delivery with no model in the loop, that word comes from a short judgement call, and the gate is the only fixed check left. A one-commit `fix:` with a **Resolved** line would pass it.

The lead put three options to the owner on 2026-12-16 (Phase Log, issue 215):

- (a) leave the route as it is;
- (b) allow it only for reworks whose commits are all test commits, judged by commit type;
- (c) also require a `**No second review:**` comment naming the head.

## Decision

The owner chose (b). `review_covers` accepts the rework route only when every commit after the reviewed one has a message that starts with a `test` type, with an optional scope or `!`: the pattern `^test(\([^)\n]*\))?!?:`, matched at the start of the whole message. A merge commit, a revert, a `tests:` or `testing:` prefix, a `fix:`, `docs:` or `refactor:` commit, or a message with text before the type, fails it. Any other commit needs a review that covers the head.

The other routes are unchanged: a review that names the head, one posted after the head commit, and a rebase with every commit unchanged. With no commits after the review, the route holds as before, so the lead's "**Resolved** in <head>: accepted, <reason>" after a failed second review, which adds no commit, still passes.

The exemption from a second review for wording-only rework goes, because a `docs:` commit no longer passes the gate. The test-only exemption stays: the worker commits a rework that only adds tests as `test:` commits, apart from any other change, and the delivery manager still reads the diff for the content checks (only test modules, only added tests, no skip, `xfail` or `live` marker or early `return`), because a commit type can be wrong.

Alternatives the owner weighed:

- *(a) Leave it.* Keeps reworks cheap, but leaves the gate taking a model's word for "no behaviour change" once the workflow runs delivery.
- *(c) Also require a `**No second review:**` comment naming the head.* Adds a statement the gate reads, but the statement is the same model's judgement written down; it narrows nothing on its own, and the comment has so far been an agent heading that no gate check reads.

## Consequences

- `gc-factory tier queue` shows a non-test rework at `needs-review`, and `gc-factory tier merge` and `gc-factory deliver` refuse it with `doesn't cover the head`, because both call `review_covers`.
- More reworks get a second review: every `fix:`, `refactor:` or `docs:` rework, including a reviewer's wording applied word for word. That costs a review per such rework, which the owner accepted for a gate that no longer rests on judgement.
- A rework that mixes tests with other changes in one commit needs a second review even if the other change is small, so workers keep test commits separate.
- The gate trusts the commit type. A `test:` commit that changes source still passes the gate; the delivery manager's diff read is the check on that, as before. Task #230 builds the delivery manager's rewritten brief on this narrower route.
