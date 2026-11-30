# Phase 4 log

## What's new

## Decisions to confirm

## Friction

## Proposed process changes

## Follow-ups

## Notes

### 2026-11-30 23:14 UTC

Owner agreed in chat (2026-11-30): skip the architect's phase-4.md design step; PR #10's plan section and the backlog entries T22, T27-T34 serve as the design. Phase 4 is the working phase while Phase 3 stays paused.

### 2026-11-30 23:14 UTC

Owner agreed in chat (2026-11-30): set T25 (second eval fixture) from triage to on hold, so it stops appearing as a new request; small PR in batch 1.

### 2026-11-30 23:14 UTC

Friction (lead): gc-factory phase reports Phase 3 because it treats only 'done' as finished, not 'paused'; log commands default to Phase 3 and need --phase 4.

### 2026-11-30 23:14 UTC

Batch 1 plan: T28 and T35 in parallel; T30 after T28 merges (both touch config.py, templates/docs/AUTOMATION.md, templates/factory/config.toml, docs/CONFIGURATION.md, docs/DEFERRED_WORK.md); T25 status change. T27 (Ruff reformat of every Python file) waits for batch 2 so logic PRs don't rebase through a reformat.

### 2026-11-30 23:18 UTC

Friction (PR #12): in backlog mode the gate requires 'Closes T<n>' and the board then counts that task Done for good, so a PR can't change a task's status without closing it. T25 rework: PR #12 adds housekeeping task T36 and closes it instead; T25 set to blocked. Goes away with T28/T29 (status from issues).
