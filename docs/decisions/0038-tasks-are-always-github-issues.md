# 0038: Tasks are always GitHub issues

- **Status:** Accepted
- **Date:** 2026-12-01
- **Related:** supersedes [0031](0031-the-backlog-tracking-mode.md) (with [0035](0035-tasks-are-issues-with-status-worked-out.md)); [0033](0033-task-branch-names-in-both-modes.md); [`scripts/gc_factory/config.py`](../../scripts/gc_factory/config.py); task 27

## Context

Record 0031 gave the plugin two ways to track tasks: GitHub issues, or entries in `docs/BACKLOG.md` with the Phase Log on a `factory-log` branch. Every task, status, log and merge-gate command had a version for each, and the briefs, skills and method said which mode a step was for. In the simplicity review the owner chose issues as the only way. Record 0035 made status work from GitHub alone, so the backlog mode no longer had a reason to exist: the issue forms, milestones and Phase Log issue need no board or extra setup.

## Decision

The `backlog` mode is removed. `backlog.py`, the `factory-log` Phase Log, `[project] tracking`, `[docs] backlog`, `factory-init`'s mode question and `--mode` flag, the doctor's backlog check, `task next-id`, `board show --quiet` (it only silenced backlog warnings) and the `docs/BACKLOG.md` template are gone. A PR closes a task with `Closes #N` only, and the merge commit is no longer rewritten to name tasks. The briefs, skills, method and documents describe issues alone.

There is no migration. A config that still sets `[project] tracking` or `[docs] backlog` is refused, like any removed key, with a message that says to delete the line. No project uses the plugin yet, so a clean break costs nothing, and a silent fallback would hide a project's out-of-date setting.

## Consequences

- Fewer paths through the scripts (about 400 lines and 500 lines of tests) and no mode-specific text in the briefs.
- A project that wants no GitHub issues cannot use the plugin; a deeper "no GitHub" mode is no longer on the deferred list, because its starting point has gone.
- The eval suite's fixture project is in `backlog` mode, so the suite needs reworking before its next run (the owner has put evals on hold).
- This repo's own config, `CLAUDE.md` and method copy still describe the old modes until the next pin refresh brings the new templates.
