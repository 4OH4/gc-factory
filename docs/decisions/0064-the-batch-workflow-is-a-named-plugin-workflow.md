# 0064: The batch workflow is a named plugin workflow

- **Status:** Accepted
- **Date:** 2026-12-19
- **Related:** task #319; supersedes part of [0062](0062-the-batch-workflow-is-javascript-under-scripts.md) and of [0063](0063-a-batch-runs-as-a-workflow-script.md); register entries CC-18, CC-21 and CC-28 in `docs/DEPENDENCY_ASSUMPTIONS.md`

## Context

The lead starts each batch with Claude Code's Workflow tool. Record 0062 had it pass the script's path in the installed plugin as `scriptPath`, because task #217 found that "a plugin's `workflows/` folder registers nothing". In batch 19, the first real run (2026-12-18, Claude Code 2.1.352), the tool refused that path: a script path must be one the tool returned or a file the session may already read. The lead copied the file to the session's scratch folder and the copy was accepted.

Claude Code's page on workflows says a plugin can ship workflows, in a `workflows/` folder or where the manifest's `workflows` field points, run by name as `/<plugin>:<meta.name>`. Task #217's check ran on CLI 2.1.334, 13 releases behind the session, and never ran a named workflow.

## Decision

The manifest's `workflows` field points at `./scripts/workflows`, the script's `meta.name` is `batch`, and the lead calls `{"name": "gc-factory:batch", "args": <the batch>}`. If the tool finds no such workflow, the lead copies the file `gc-factory workflow path batch` prints to the session's scratch folder, passes the copy as `scriptPath`, and tells the owner.

Evidence: a live check on Claude Code 2.1.353 (2026-12-19) ran a throwaway plugin's named workflow headless in auto mode with no refusal (CC-28).

## Alternatives

- **Copy to the scratch folder each run:** proven, but rests on an undocumented readable folder and costs a copy every run. Kept as the fallback.
- **Copy to a git-ignored project folder:** documented, but adds a file and an ignore line to every project.
- **Pass the script inline:** robust, but adds about 5,500 tokens to the lead's context each batch.

## Consequences

- No path rule applies and nothing is copied; a project can pre-approve the run with `Workflow(gc-factory:batch)`.
- The part of 0062 that said a plugin's `workflows/` folder registers nothing, and that the script is passed inline or by path, no longer holds.
- Not yet seen: an interactive launch prompt. The owner watches the next batch's launch.

## Confirm later

The owner confirms at the next batch that the named run starts without a refusal in an interactive session. To undo, remove the manifest field and restore the path instruction in the skill.
