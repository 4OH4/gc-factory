# 0068: The tidy step removes a merged worktree with its leftover files

- **Status:** Accepted
- **Date:** 2026-12-20
- **Related:** supersedes the owner's rule of 2026-12-05 that the tidy step never forces a removal ([PROJECT_NARRATIVE.md](../PROJECT_NARRATIVE.md), the entry on the clean-tree hook); task #314, after #312

## Context

Each agent works in its own worktree under `.claude/worktrees/`. `gc-factory lead start` and `lead finish` removed a worktree only when it was clean, merged and unlocked, and never with `--force`. A merged worktree that still held uncommitted files (a PR-body draft, an abandoned edit) could not be removed that way: `git worktree remove` refuses one with changes unless forced, and the settings deny `git worktree remove --force` to agents. So the script printed one command for the owner to paste, and worktrees piled up between pastes. Saving the files first, as a commit under `refs/gc-factory/leftover/`, was considered and rejected: it only builds up a different kind of junk.

## Decision

The owner decided on 2026-12-20: at the end of a task an agent must commit its work, so files left in a merged worktree are not needed. The tidy step removes each worktree under `.claude/worktrees/` that is:

- unlocked;
- merged by today's test (`is_merged` for a branch, or for a detached worktree a HEAD on the remote default branch or a copy of a merged PR's head);
- inspectable (`git status` works), with no rebase, merge or cherry-pick in progress.

A clean one is removed with `git worktree remove`; one holding uncommitted or untracked files with `git worktree remove --force`, one `--force` only, and is printed as `removed worktree <name> (merged; its leftover files were discarded)`. Nothing is saved first. Every other worktree is kept and listed, as before. The owner's paste command now names only worktrees whose removal failed.

## Why

- The clean-tree hook already sends an agent back once if it reports with uncommitted files, and the batch workflow's `release` step saves a cut-off agent's leftovers before the run moves on. What is left in a merged worktree after both is scratch.
- One `--force` overrides only uncommitted changes. Git still refuses a locked worktree unless `--force` is given twice, and Claude Code keeps an agent's worktree locked while its session lives, so a running agent's worktree is never taken, including one locked between listing and removal.
- The settings' deny rule on `--force` stays: it stops an agent removing a worktree by its own judgement. The script removes only what its "merged" test allows, and that test is unchanged.

## Consequences

- The owner no longer pastes a command after most sessions.
- A fault in the "merged" test would now discard uncommitted files from unmerged work, where before it only put a worktree in the owner's command. The tests pin each kept case: locked, mid-rebase, mid-merge, mid-cherry-pick, a merge or cherry-pick probe git refuses, a worktree `git status` can't inspect, unmerged, and a fresh task branch at the default branch that is no merged PR's head.
- A worktree on a placeholder branch (`worktree-agent-*`, `worktree-wf_*`) with no commits of its own, or detached at the default branch, counts as merged, as it did for the owner's command; its uncommitted files are discarded once its lock is gone.
- The residual risk the owner accepts: an agent the lead starts itself, cut off before its first commit while still on its `worktree-agent-*` placeholder branch or detached at the default branch, loses its uncommitted files at the next `lead start` or `lead finish` once its lock is gone. Nothing saves them; the batch workflow's `release` step covers only its own agents. A worker or test author cut off on a fresh task branch is kept, because that branch is not a merged PR's head.
- To undo: restore the `safe.append` for kept merged worktrees in `lead.tidy_worktrees` and drop the `--force`; the owner's command then covers them again.
