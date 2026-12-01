# 0035: Tasks are GitHub issues, with status worked out rather than stored

- **Status:** Accepted
- **Date:** 2026-12-01
- **Related:** supersedes [0031](0031-the-backlog-tracking-mode.md); [0033](0033-task-branch-names-in-both-modes.md); [`scripts/gc_factory/board.py`](../../scripts/gc_factory/board.py), [`scripts/gc_factory/tier.py`](../../scripts/gc_factory/tier.py) (`queue_records`); the simplicity review in `docs/PROJECT_NARRATIVE.md`

## Context

A task's status (Backlog, Ready, In progress, Agent review, Human review, Done) was stored. In `github` mode it was a field on a GitHub Project board; in `backlog` mode a file in the git directory on one machine. Agents moved cards with `gc-factory board set` at each step, and `board promote` moved closed tasks to Done and unblocked ones to Ready.

Storing it cost a board to create (with an owner's agreement and a `gh` token scope, `project`), a config key for the board's number, GitHub's GraphQL allowance (5,000 points an hour, shared by every agent), eleven steps in the briefs and skills, and per-machine state that a session started by a GitHub event can't see. A step an agent forgot left the card wrong. Yet everything the status says is already on GitHub: whether the issue is closed, its labels and dependencies, whether a task branch is pushed, and the stage of the PR that closes it.

In the simplicity review the owner chose GitHub issues as the only way to track tasks, with no board.

## Decision

Nothing stores a task's status. `gc-factory board show` works it out on every call, over REST only, first match wins:

- **Done:** the issue is closed (in `backlog` mode, its Status is `done` or `dropped`, or a merge on the default branch closes it).
- **Human review:** an open PR closes it, and its `gc-factory tier queue` stage is `awaiting-owner` or `held`.
- **Agent review:** an open PR closes it, at any other stage.
- **In progress:** a branch `task-<ID>-*` exists on the remote, with no open PR.
- **Ready:** it is `agent-ready`, not `blocked`, and every dependency is Done.
- **Backlog:** anything else.

The PR stage comes from the same function `tier queue` uses, so the board and the queue can't disagree. `board set`, `board promote`, the GraphQL board code, `bootstrap --create-board`, the `[github]` config section, the doctor's `project` scope and board checks, and the local status file are removed, with every brief and skill step that moved a card. A config that still has `[github]` is refused, like any removed key, with a message that says to delete the section, so a project learns its config is out of date.

This replaces record 0031, the `backlog` tracking mode, whose status design (a local file for the in-progress stages) is gone. The rest of that mode (tasks in `docs/BACKLOG.md`, the Phase Log on the `factory-log` branch, triage entries) keeps working, with status worked out as above, until task T29 removes the mode; this repo uses it until task T22 moves its tasks to issues.

Alternatives: keeping the board but syncing it automatically still needs the board, the token scope and GraphQL; keeping only `promote` keeps a stored Ready that can go stale.

## Consequences

- No board, no `project` scope and no GraphQL calls from the scripts. Every session, on any machine, sees the same status.
- A status can't be wrong because an agent skipped a step; it is only as right as the inputs. A branch pushed for a task that was then abandoned keeps it In progress until the remote branch is deleted.
- `board show` reads every open PR as `tier queue` does, about six REST calls each, so the briefs say not to call it in a loop.
- There is no stored Ready list to promote into, in either mode: closing the issue (or, in `backlog` mode, the merge that closes the task) makes it Done and its dependants Ready on the next `board show`, with nothing run after the merge. The lead takes the Ready tasks from `board show` when it plans a batch.
