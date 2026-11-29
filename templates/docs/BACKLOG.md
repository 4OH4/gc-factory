# Backlog

The single tasks an agent can pick up. This project uses `backlog` tracking mode, so tasks live here rather than in GitHub issues. `gc-factory task` and `gc-factory board` read this file as merged on the default branch, and `gc-factory doctor` checks it.

## Format

Each task is a level-2 heading `## T<n>: <title>`, followed by its fields as a list, then its sections. IDs are never reused; `gc-factory task next-id` prints the next one. Any other level-2 heading, such as this one, is not a task.

- **Status:** one or more of `triage` (a rough request from the owner, not yet in this shape), `agent-ready`, `needs-human`, `blocked`, `done` or `dropped`, separated by commas. Ready, In progress and the review stages are worked out by `gc-factory board`; don't write them here. A task is also done once a merge commit on the default branch says `Closes T<n>`, which `gc-factory tier merge` writes.
- **Phase:** the phase in `docs/PROJECT_PLAN.md`, for example `Phase 1`.
- **Depends on:** task IDs, for example `T3, T5`, or `none`.
- **Area** and **Size** (S, M or L; split L before it is `agent-ready`).
- **Risk:** `high` and the reason, only where a task needs the stronger model or sits above the cost-of-failure statement.

The sections follow the agent-task issue template: Context (opening with a plain paragraph), Task (opening with **Summary:**, then **Details:**), Acceptance examples (given/when/then), Acceptance criteria (checkboxes), Scope (in and out), Interfaces, How to verify and Notes. A rough request from the owner keeps its original text under `### Original request` when the architect rewrites it.

## T1: <!-- title -->

- **Status:** triage
- **Phase:** Phase 0
- **Depends on:** none
- **Area:** <!-- area -->
- **Size:** S

### Original request

<!-- The owner's words. The architect rewrites this entry in the shape above. -->
