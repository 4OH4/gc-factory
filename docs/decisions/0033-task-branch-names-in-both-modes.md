# 0033: Branches are named `task-<ID>-<slug>` in both modes

- **Status:** Proposed (taken on the owner's behalf during extraction; Accepted once the owner merges it)
- **Date:** 2026-11-29
- **Related:** [0031](0031-the-backlog-tracking-mode.md); [`agents/test-author.md`](../../agents/test-author.md), [`agents/worker.md`](../../agents/worker.md)

## Context

The source project named branches `issue-<number>-<slug>`, after the GitHub issue. The plugin has two tracking modes ([0031](0031-the-backlog-tracking-mode.md)), and task IDs differ between them: `12` for a GitHub issue, `T12` for a task in `docs/BACKLOG.md`. Briefs that named branches differently per mode would need a mode-specific section for something that doesn't need to differ. The owner was not available, so this was decided on the owner's behalf during extraction.

## Decision

Every task branch is named `task-<ID>-<slug>`, in both modes: for example `task-12-parse-dates` in `github` mode and `task-T12-parse-dates` in `backlog` mode. A chain of small dependent tasks done as one PR is named after the first task. A phase design's branch is `task-<ID>-phase-<n>-design`.

## Consequences

- One naming rule in every brief, with no mode-specific wording.
- The ID inside the name still shows which mode a branch belongs to.
- Branch names differ from the source project's `issue-<n>-<slug>`, which matters only to someone comparing the two.
