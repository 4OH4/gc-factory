# 0054: The size limit counts what a reviewer reads

- **Status:** Accepted
- **Date:** 2026-12-13
- **Related:** changes the count behind [0003](0003-risk-tiers-from-the-diff-and-the-merge-gate.md)'s size condition and [0008](0008-test-first-by-a-separate-test-author.md)'s task sizing; task 129; [`docs/milestones/phase-4.md`](../milestones/phase-4.md), the row "Size limit on removals and reformats"; `scripts/gc_factory/tier.py` (`size_counts`, `first_commit_reformat`, `fetch_compare_files`). It replaces the draft record 0048 on PR #150's branch, whose number another record took.

## Context

Every PR must stay within a size limit (by default 400 source lines and 1,500 lines in total) so that one review can read it properly. The gate counted every changed line the same, whether it was added or removed, and whether a person or a formatter wrote it.

In Phase 4 the owner waived the limit three times. PR #17 (815 source lines) and PR #51 (519) removed features and couldn't be split without breaking `main`: splitting old T28 (PR #17) by file type broke `main` three ways before the owner chose one PR. PR #67 (907) was nearly all formatting, and the owner had its reviewer check it by re-running the formatter. None of the three needed the reading the limit protects. A removed line is checked by a search and the tests (does anything still use it?), and a formatter's output is checked by running the formatter again.

## Decision

The count follows what a reviewer has to read. There is one way to count, for every project, and no new config key.

- **Removed lines** count towards the total limit but not the source limit. A source file adds its added lines to the source count and all its changed lines to the total. A file whose split is unknown counts every line as added, so an unknown split never lowers the count.
- **A reformat that is the PR's first commit** is left out once the independent reviewer confirms it. The reviewer unpacks the commit and its parent into scratch copies, runs the project's format command in apply mode in the parent's copy, and compares the two; if they differ only by the folders the command created, it writes `Formatting only: <sha>` on a line of its own in its "Independent review" comment. `tier classify`, `tier merge` and `tier queue` then count the PR's size from `compare/<reformat>...<head>`: every line changed after the reformat, including later edits to the lines it touched. The tier still comes from the PR's own files.
- The reformat counts as first only when the PR's commits form one line of single-parent commits ending at the head. No commit may carry the `Test-Author:` trailer: in a test-first task the reformat goes in a reformat-only PR of its own, merged before the task's work.
- Only the latest "Independent review" comment from the owner's account counts, the one the gate already reads. Its `Formatting only:` field must hold only SHAs; `n/a (abc1234 differs)` or a sentence confirms nothing, and a quoted line is ignored. Any other named SHA counts, and the command says why.
- The commits and the compare are read only when a PR is over a limit and that review names a SHA, so a PR within the limit costs no extra API calls. A compare that lists 300 or more files, GitHub's cap (GH-18), leaves nothing out.

## Why the reformat must be the first commit

A count from the reformat to the head includes every later edit, by construction, and costs one extra read. PR #150's first version instead subtracted the reformat's lines from the PR's diff, file by file. Its review found that this hides later edits to the reformatted lines: reformat 450 lines, then rewrite 300 of them, and the PR's diff for that file is one change from base to head the same size as the reformat, so it counted 0. On 2026-12-13 the owner chose the first-commit rule as the fix.

The test-first exclusion came after PR #211's review. With the reformat first and the test author's commits rebased onto it, `gc-factory tier tests` (`test_author_commits`, which reads the test author's commits from the start of the branch) no longer lists edits to the test author's tests. Keeping the reformat out of test-first branches leaves that check unchanged and spares the rebase of the test author's commits.

## What this loosens

A PR that edits 300 source lines (300 added, 300 removed) now counts 300 source lines, not 600. A PR that removes 1,000 lines counts 0 source lines, though the total limit still applies. A reviewer's comment can now lower the count.

It adds one trust: an "Independent review" comment from the owner's account, which every agent posts as, can lower the count, as the `Checks done:` line already relies on. The reviewer reviews the whole diff whatever the count; the count only decides whether one PR is small enough. So the worst case of a wrongly confirmed formatting commit is an oversized PR, still reviewed whole, not an unreviewed one.

## Options weighed

- **Removed lines at half weight (rejected).** Harder to explain, and a removal of 1,000 lines still needed a waiver.
- **No limit on removed lines at all (rejected).** The total limit still bounds a PR's size, which keeps the diff readable as a whole.
- **Subtracting the commit's lines from the PR's diff (rejected).** It hides later edits to the same lines (PR #150's review).
- **Two compares around a reformat anywhere in the PR (rejected).** More reads and harder to check, and overlapping reformats overcount.
- **A reformat as a PR of its own (allowed).** It is then that PR's first and only commit, so the rule covers it, but it costs a second task. It is the route for test-first tasks.
- **Teaching `test_author_commits` to skip a leading confirmed reformat (not chosen).** It would let a test-first PR keep its reformat first, at the cost of a change to the test change report and a rebase of the test author's commits.
- **Running the formatter in the gate (rejected).** The gate would run project code, and the format command isn't in config.
- **Trusting `.git-blame-ignore-revs` (rejected).** The PR itself can edit that file, so it could name any of its own commits.
- **A config key to choose the counting method (rejected).** Two ways to count means two sets of rules to explain and test.

## Consequences

- Workers put a reformat in a commit of its own, holding nothing else, as the PR's first commit, and name it in the PR's verification; in a test-first task they report it back for a PR of its own (`agents/worker.md`, step 7). A reformat mixed with other changes, or not first, still counts.
- The measure is the size waivers the owner grants per phase: 3 in Phase 4, target 0, with no PR merged that the reviewer said was too large to review properly.

**Confirm later:** the owner approves this record by merging its PR. To undo it, revert the PR: `size_counts` goes back to counting `changes` for every file, `classify_pr` stops reading the review's `Formatting only:` line, and the briefs, the method and `docs/CONFIGURATION.md` lose their sentences on what counts.
