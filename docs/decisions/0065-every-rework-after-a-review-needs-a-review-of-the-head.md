# 0065: Every rework after a review needs a review of the head

- **Status:** Accepted. Supersedes [0061](0061-a-rework-skips-a-second-review-only-when-it-is-test-commits.md), and the rework route of [0058](0058-the-gate-requires-a-review-of-the-head.md). Its posted-after route superseded by [0072](0072-a-review-covers-the-head-only-by-naming-it.md)
- **Date:** 2026-12-19
- **Related:** task #332; task #333 (deletes the line checker this record leaves unused); tasks #272, #300, #304, #311 and #318 (the hardening of the route); the owner's decision in the Phase Log (issue 215) of 2026-12-19; [`scripts/gc_factory/tier.py`](../../scripts/gc_factory/tier.py) (`review_covers`, `review_failure`, `gate_failures`, `queue_stage`)

## Context

The merge gate (`gc-factory tier merge`) refuses a PR unless the latest "Independent review" covers its head commit (record 0058). Record 0061 kept one exception, the test-only rework route: a review of an earlier commit covered the head when every commit since was a `test:` commit, a **Resolved** line in "For human review" named the head, and the diff from the reviewed commit only added lines to test files, none of them a line on a list of forms that can switch a test off or change what the existing lines below it mean.

The gate reads lines, not code, so the list only ever grew. It was hardened five times in four days (tasks #272, #300, #304, #311 and #318): skip markers, aliases of the test modules, early returns, decorators and brackets over existing lines. The lead then found a shape it seems to miss: a `test:` commit that adds, to an existing test file, an `@pytest.fixture(autouse=True)` function that monkeypatches the code under test. It adds only lines and matches none of the forms, so the existing tests would still run, and pass, against a stub. No test had confirmed it when the owner decided. Task #332's work checked it since: the route's line checker (`more_than_added_tests`) passes that diff, so with `test:` commits and a **Resolved** line the route would have let it merge. The gate now refuses it.

The batch workflow already sends every rework after a review to a second review, so the route only ever saved a review for a rework made outside a workflow run.

## Decision

The owner decided on 2026-12-19 to retire the route. A review covers the head, by `tier.review_covers`, only when:

- it was posted at or after the head commit's committer date;
- it names the head (its first 7 characters); or
- its `Checked at` line names an earlier head, and the current head is that head rebased with every commit unchanged (`rebase_unchanged`, record 0058).

Any other change after a review, a test-only one included, needs a review that covers the head. The gate, `gc-factory tier queue` and `gc-factory deliver` share the check, and the refusal is the one 0058 set: `the latest 'Independent review' doesn't cover the head <first 7 of head>: the commits since need a second review`. The check reads no commit message, no "For human review" section and no compare.

## Alternatives

- **Harden the list again.** It would catch the autouse fixture, but each hardening so far found another shape, and the list is the most-patched code in the gate.
- **Compare the tests that pass before and after a rework.** Rejected by the owner: it would not catch the stub, since every test still passes, and it needs plumbing for each test runner.
- **Keep the route only for reworks inside a workflow run.** Moot: the workflow already sends every rework after a review to a second review.

## Consequences

- A test-only rework made outside a workflow run costs one more review. Inside a run nothing changes.
- The lead's "**Resolved** in <head>: accepted, <reason>" after a second review still passes, because it adds no commit and the second review names the head.
- No brief posts the `**No second review:**` agent heading any more, but it stays in the waiter's skip list, so an old comment with it wakes nobody.
- The line checker the route used (`more_than_added_tests`, `changes_lines_below` and their patterns) is unused; task #333 deletes it with its tests.
- The test change report (`gc-factory tier tests`) and its pattern of lines that switch a test off (`SKIP_RE`) stay, so the reviewer still sees an added skip.

## Confirm later

Approved by the owner's merge of the PR for task #332. To undo, revert that PR.
