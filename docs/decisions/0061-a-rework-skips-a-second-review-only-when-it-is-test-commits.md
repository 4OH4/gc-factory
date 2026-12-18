# 0061: A rework skips a second review only when it is test commits

- **Status:** Accepted. Supersedes in part [0058](0058-the-gate-requires-a-review-of-the-head.md) (that the gate's review check accepts any later commits that aren't `feat`)
- **Date:** 2026-12-16
- **Related:** task #257; [0058](0058-the-gate-requires-a-review-of-the-head.md); task #229 (the batch workflow) and task #230 (the delivery manager's brief rewrite, which builds on this); task #272 (the check of the diff); [`scripts/gc_factory/tier.py`](../../scripts/gc_factory/tier.py) (`review_gap`, `rework_failure`)

## Context

Since record 0058 the merge gate refuses a PR unless the latest "Independent review" covers its head commit. One way a review covers the head is the rework route: the review names an earlier commit, a **Resolved** line in "For human review" names the head, and no commit since is a `feat` commit. A `fix:`, `refactor:` or `docs:` rework could then merge without a second review, on the delivery manager's word that it changed no behaviour or only applied the reviewer's wording to a document that states no rule.

Once the batch workflow (task #229) runs delivery with no model in the loop, that word comes from a short judgement call, and the gate is the only fixed check left. A one-commit `fix:` with a **Resolved** line would pass it.

The lead put three options to the owner on 2026-12-16 (Phase Log, issue 215):

- (a) leave the route as it is;
- (b) allow it only for reworks whose commits are all test commits, judged by commit type;
- (c) also require a `**No second review:**` comment naming the head.

## Decision

The owner chose (b). `review_gap` accepts the rework route only when every commit after the reviewed one has a message that starts with a `test` type, with an optional scope or `!`: the pattern `^test(\([^)\n]*\))?!?:`, matched at the start of the whole message. A merge commit, a revert, a `tests:` or `testing:` prefix, a `fix:`, `docs:` or `refactor:` commit, or a message with text before the type, fails it. Any other commit needs a review that covers the head.

A commit type can be wrong, so the route also reads the diff, in one compare of the last reviewed commit the review names with the head (`rework_failure`; agreed by the owner on 2026-12-16 after PR #261's review). It holds only when every changed file matches the `[size] tests` patterns and the change only adds lines. A removed or changed line, a rename, or a file with no patch fails it. So does an added skip, `xfail`, `live` or exit marker (`self.skipTest(...)`, `raise SkipTest` and `pytest.exit(...)` among them), an added `return` unless the `def` that encloses it in the same hunk is itself an added line, and a patch whose added lines don't match GitHub's count of them, as a patch cut short would not. A compare that can't be read, lists no files, or lists 300 or more (GitHub's cap) fails it too. The refusal, and a `!` note in `gc-factory tier queue`, name the file or the reason.

The other routes are unchanged: a review that names the head, one posted after the head commit, and a rebase with every commit unchanged. With no commits after the review, the review names the head, so the lead's "**Resolved** in <head>: accepted, <reason>" after a failed second review, which adds no commit, still passes.

The exemption from a second review for wording-only rework goes, because a `docs:` commit no longer passes the gate. The test-only exemption stays: the worker commits a rework that only adds tests as `test:` commits, apart from any other change.

Alternatives the owner weighed:

- *(a) Leave it.* Keeps reworks cheap, but leaves the gate taking a model's word for "no behaviour change" once the workflow runs delivery.
- *(c) Also require a `**No second review:**` comment naming the head.* Adds a statement the gate reads, but the statement is the same model's judgement written down; it narrows nothing on its own, and the comment has so far been an agent heading that no gate check reads.

## Consequences

- `gc-factory tier queue` shows a non-test rework at `needs-review`, and `gc-factory tier merge` and `gc-factory deliver` refuse it with `doesn't cover the head`, because both call `review_gap`.
- More reworks get a second review: every `fix:`, `refactor:` or `docs:` rework, including a reviewer's wording applied word for word. That costs a review per such rework, which the owner accepted for a gate that no longer rests on judgement.
- A rework that mixes tests with other changes in one commit needs a second review even if the other change is small, so workers keep test commits separate.
- A `test:` commit that changes source, or rewrites or removes a line of an existing test, needs a second review. Some harmless reworks do too, such as a corrected typo in a test, or a new JavaScript test that contains a `return`, because the check finds the enclosing function only in Python.
- **What the gate still can't tell:** an added line in test infrastructure that matches the patterns (`conftest.py`, shared fixtures and fakes), whether a new test proves anything, and an added line that weakens an existing test by other means (an `if False:`, a patched function, or a new `def` line above an existing body), and a new test that reuses an existing test's name, which replaces the existing one. The batch workflow sends every rework after a review to a second review for that reason, so this route passes only a rework that something else sends to delivery.
