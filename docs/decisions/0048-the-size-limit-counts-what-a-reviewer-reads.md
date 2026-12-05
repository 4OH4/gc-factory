# 0048: The size limit counts what a reviewer reads

- **Status:** Accepted
- **Date:** 2026-12-05
- **Related:** changes the count behind [0003](0003-risk-tiers-from-the-diff-and-the-merge-gate.md)'s size condition and [0008](0008-test-first-by-a-separate-test-author.md)'s task sizing; task 129; [`docs/milestones/phase-4.md`](../milestones/phase-4.md), the row "Size limit on removals and reformats"; `scripts/gc_factory/tier.py` (`size_counts`, `formatting_commits`)

## Context

Every PR must stay within a size limit (by default 400 source lines and 1,500 lines in total) so that one review can read it properly. The gate counted every changed line the same, whether it was added or removed, and whether a person or a formatter wrote it.

In Phase 4 the owner waived the limit three times. PR #17 (815 source lines) and PR #51 (519) removed features and couldn't be split without breaking `main`: splitting old T28 (PR #17) by file type broke `main` three ways before the owner chose one PR. PR #67 (907) was nearly all formatting, and the owner had its reviewer check it by re-running the formatter. None of the three needed the reading the limit protects. A removed line is checked by a search and the tests (does anything still use it?), and a formatter's output is checked by running the formatter again.

## Decision

The count follows what a reviewer has to read. There is one way to count, for every project, and no new config key.

- **Removed lines** count towards the total limit but not the source limit. A source file adds its added lines to the source count and all its changed lines to the total. A file whose split is unknown counts every line as added, so an unknown split never lowers the count.
- **Formatting-only commits** count towards neither, once the independent reviewer confirms one. The reviewer unpacks the commit and its parent into scratch copies, runs the project's format command in the parent's copy, and compares the two. If they are identical, it writes `Formatting only: <sha>` in its "Independent review" comment. `tier classify`, `tier merge` and `tier queue` then subtract that commit's lines from each file it changes, never below 0. Lines a later commit changes in the same file still count.
- Only the latest "Independent review" comment from the owner's account counts, the one the gate already reads. A SHA must start exactly one of the PR's commits; one that matches none is counted, and `tier classify` says so.
- The commits are read only when a PR is over a limit and that review names one, so a PR within the limit costs no extra API calls.

## What this loosens

A PR that edits 300 source lines (300 added, 300 removed) now counts 300 source lines, not 600. A PR that removes 1,000 lines counts 0 source lines, though the total limit still applies. A reviewer's comment can now lower the count.

The reviewer reviews the whole diff whatever the count; the count only decides whether one PR is small enough. So the worst case of a wrongly confirmed formatting commit is an oversized PR, not an unreviewed one. The gate still requires the review comment to come from the owner's account, as it does for `Checks done:`.

## Options weighed

- **Removed lines at half weight (rejected).** Harder to explain, and a removal of 1,000 lines still needed a waiver.
- **No limit on removed lines at all (rejected).** The total limit still bounds a PR's size, which keeps the diff readable as a whole.
- **Running the formatter in the gate (rejected).** The gate would run project code, and the format command isn't in config.
- **Trusting `.git-blame-ignore-revs` (rejected).** The PR itself can edit that file, so it could name any of its own commits.
- **A config key to choose the counting method (rejected).** Two ways to count means two sets of rules to explain and test; the task asked for one.

## Consequences

- Workers put a reformat in a commit of its own, holding nothing else, and name it in the PR's verification (`agents/worker.md`, step 7). A reformat mixed with other changes still counts.
- The measure is the size waivers the owner grants per phase: 3 in Phase 4, target 0, with no PR merged that the reviewer said was too large to review properly.

**Confirm later:** the owner approves this record by merging its PR. To undo it, revert the PR: `size_counts` goes back to counting `changes` for every file, and the briefs, the method and `docs/CONFIGURATION.md` lose their paragraphs on what counts.
