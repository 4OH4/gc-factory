# 0031: The `backlog` tracking mode

- **Status:** Superseded by [0035](0035-tasks-are-issues-with-status-worked-out.md) and [0038](0038-tasks-are-always-github-issues.md)
- **Date:** 2026-11-29
- **Related:** [0015](0015-a-curated-phase-log.md), [0033](0033-task-branch-names-in-both-modes.md); [extraction map: the `backlog` tracking mode](../EXTRACTION_MAP.md#the-backlog-tracking-mode); [`scripts/gc_factory/tasks.py`](../../scripts/gc_factory/tasks.py), [`scripts/gc_factory/board.py`](../../scripts/gc_factory/board.py), [`scripts/gc_factory/phaselog.py`](../../scripts/gc_factory/phaselog.py)

## Context

The source project tracked work entirely on GitHub: tasks as issues, status on a Project board, phases as GitHub milestones, the Phase Log as an issue, rough requests through an issue form. The brief asked for a second mode that keeps tasks in the repo, for projects that want less GitHub setup, behind the same commands. Each part needed a design. The owner was not available, so this was decided on the owner's behalf during extraction.

## Decision

`[project] tracking` is `github` (the default, unchanged from the source) or `backlog`. In `backlog` mode:

- **Tasks** are sections `## T12: Title` in `docs/BACKLOG.md`, in the same shape as the agent-task issue template. IDs are never reused.
- **Status.** Done comes from git: a merge commit on the default branch with `Closes T12`, which `gc-factory tier merge` writes, or `Status: done` in the file. Ready is computed from dependencies. In progress, Agent review and Human review are kept in a local file in the git directory, shared by every worktree on the machine and never committed. So no status change needs a commit to the default branch, and parallel PRs don't conflict on it.
- **The Phase Log** is a file `phase-N.md` on a `factory-log` branch, which only the lead writes, pushed straight to that branch. Updates need no PR and can't conflict with work branches.
- **Triage:** the owner adds a task with `Status: triage`, and the architect rewrites it in the task shape, keeping the original text.
- **Phases** are the `Phase:` field on each task. `bootstrap` creates labels only, because PRs still use them.
- **PRs, CI and the merge gate are still GitHub.** A deeper mode with local branches and a local merge gate is recorded in `docs/DEFERRED_WORK.md`, not built.

Both modes sit behind one set of commands (`task`, `board`, `log`), so briefs say "the task" and "the task's status" either way.

## Consequences

- A project can start with tasks in the repo and no board, and evaluation runs can use a fixture project without a live board.
- The in-progress stages are per machine: two machines working on one repo don't see each other's stages.
- The default branch's `docs/BACKLOG.md` changes only for new tasks and closed ones, through normal PRs.
