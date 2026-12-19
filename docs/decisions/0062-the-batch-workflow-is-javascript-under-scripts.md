# 0062: The batch workflow is JavaScript under `scripts/`

- **Status:** Accepted
- **Superseded in part by:** [0064](0064-the-batch-workflow-is-a-named-plugin-workflow.md) (a plugin's `workflows/` folder registers nothing; the script is passed by path or inline)
- **Date:** 2026-12-17
- **Related:** task #229; task #217 and [`docs/PHASE_5_FINDINGS.md`](../PHASE_5_FINDINGS.md) ("What a live run showed"); task #230 (the switch-over); [`docs/phases/phase-5.md`](../phases/phase-5.md); `CLAUDE.md` rule 1

## Context

Phase 5 replaces the delivery manager's model-driven batch loop with a script that runs each task's stages in a fixed order and calls a model only for the work and the judgement calls. Claude Code's Workflow tool runs such a script, but only JavaScript, inside Claude Code's own process: the script has no shell, files, clock or Node.js modules, and reaches the outside only through the agents it starts.

`CLAUDE.md` rule 1 said "Standard library only in `scripts/`", meaning Python's. Its purpose is that the plugin needs no install step. A JavaScript file under `scripts/` didn't fit its wording, and the owner asked that the rule not change for JavaScript until the live run (task #217) showed the route earns it.

Task #217 ran the plugin's agents inside a workflow, in worktrees, with structured answers, from a script passed by path. It also measured the alternative: a Python driver that starts headless `claude -p` runs. That works, but each run leaves its worktree locked by its ended process, and writes its transcript to a folder named after the worktree, not the lead's session, so the token measure would miss it.

## Decision

The batch workflow is `scripts/workflows/batch.js`, run by the Workflow tool from the path `gc-factory workflow path batch` prints. Rule 1 now says so: the workflow imports nothing, so it needs no install step either, and its tests need Node.js. The tests run the script under `node` with stub Workflow functions (`tests/workflow_harness.mjs`); they skip when `node` isn't on `PATH`, and fail when the `CI` environment variable is set, so CI never passes without running them.

The file stays under `scripts/` rather than in a new top-level folder, so the size rule counts it as source and rule 2 (no project values) covers it with no change to either.

Alternatives considered:

- *A Python driver starting headless `claude -p` runs.* Stays within rule 1 as written, but each run leaves a locked worktree the driver must unlock and remove, the transcripts land outside the lead's session folder, and the CLI on `PATH` can lag the session's own version (13 releases in the live run).
- *A new top-level `workflows/` folder.* A plugin's `workflows/` folder registers nothing in Claude Code (task #217), and the folder would need the size rule's source list and rule 2 changed as well.

## Consequences

- A contributor needs Node.js to run the workflow's tests locally; without it they skip, and CI runs them.
- The script can't call `gc-factory` itself: every command runs through an agent (`gc-factory workflow step` and `release`), and each such agent costs a start.
- If the Workflow tool refuses a script inside the installed plugin's folder (CC-21, not yet confirmed there), the lead passes the same file's content inline; the rule and the file's place don't change.
- Undo: move the file and revert rule 1's wording, with a record that supersedes this one.
