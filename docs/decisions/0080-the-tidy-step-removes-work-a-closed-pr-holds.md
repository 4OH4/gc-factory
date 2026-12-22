# 0080: The tidy step removes work that a closed pull request holds

- **Status:** Accepted
- **Date:** 2026-12-22
- **Related:** adds to [0068](0068-the-tidy-step-removes-merged-worktrees-with-their-leftover-files.md), which covers merged work and still stands; task #539

## Context

`gc-factory lead start` deleted an agent's worktree or branch only when it could show the work had merged. Work from a pull request the owner closed without merging never passes that test, so it was kept for good and listed at every session start, though GitHub still holds every pushed commit, under `refs/pull/<n>/head`, after the branch is deleted. The list of merged PRs also stopped at the newest 200, so an older PR's branch was never recognised. The owner asked on 2026-12-22 why old worktrees were not deleted, and agreed task #539.

## Decision

We read every merged PR, and every PR closed without merging from a branch of this repository (never a fork's). A branch or worktree counts as closed work, and is removed, only when all of these hold:

- its commit is the closed PR's head commit, or an ancestor of it that is not on the default branch (when the head commit is not in the local repository, only an exact match counts);
- a named branch has the PR's head branch name; a detached worktree is judged by the commit alone;
- no open PR has that head branch;
- a worktree has no uncommitted or untracked files, is not locked, and has no rebase, merge, cherry-pick, revert or bisect in progress.

A closed-work worktree is removed without `--force`. Its git-ignored files, such as a local `.env`, go with it, as they do with a merged one: git doesn't count them as changes. The line printed names the PR and the commit, so the work can be fetched back. When the closed or open PRs can't be read, no closed work is removed, a warning says so, and `lead start` carries on. They are read only when there is a local branch besides the default, or an agent worktree.

Unlike a merged worktree, a closed one with uncommitted files is kept: a closed PR says nothing about edits made after its last commit, so they may be the only copy. Treating a closed PR as merged, and deleting by branch name alone, were rejected, because a branch can carry commits that were never pushed.

## Consequences

- Leftovers from abandoned PRs no longer need inspecting by hand.
- Closing a PR without merging now means that its local copies are removed at the next `lead start` or `lead finish`. To carry the work on, check out the named commit, or fetch `refs/pull/<n>/head`.
- It relies on GitHub keeping a closed PR's commits (register entry GH-08).
- Reading every closed PR takes one request per 100 of them, twice (merged, then closed).
- To undo: stop passing `closed` to `tidy_worktrees` and `tidy_branches` in `lead.cmd`.
