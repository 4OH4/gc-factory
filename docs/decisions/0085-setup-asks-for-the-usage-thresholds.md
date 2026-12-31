# 0085: Setup asks for the usage thresholds, and the late rise goes to 99%

- **Status:** Accepted
- **Date:** 2026-12-31
- **Related:** task #561; supersedes two parts of [0078](0078-a-temporary-weekly-threshold-and-a-late-rise.md); [0082](0082-a-missing-five-hour-limit-is-read-from-the-reply.md)

## Context

The threshold at which work pauses (90%) and the weekly one in the last five hours before the reset (98%) could be changed only by editing the config file, and setup never mentioned them. The owner wants to use nearly all of the weekly allowance as a matter of routine.

## Decision

- **The late rise goes to 99%** (`[limits] weekly_final_pause_at`). `pause_at` stays 90%. This replaces the 98 of record 0078.
- **Setup asks two questions**, one for each figure, the same on every package. This replaces "set only in the config file, with no setup question" in record 0078.
- **100% is allowed, after a warning.** Setup says what it means and asks the owner to confirm before writing it.

The rest of record 0078 stands.

## Why

- **The same questions on every package,** so the answers still hold if the owner changes package.
- **99, not 100, by default.** A threshold is where new tasks stop, so running tasks can use what is left. At 100 agents may be cut off mid-task, the lead included, and paid extra usage, if on, could cost money. That is the owner's choice to make knowingly.

## Consequences

This loosens a default: a project that hasn't set the figure moves from 98% to 99% when the plugin is updated, and the owner's buffer in the last five hours falls from 2% to 1% of the week. To keep 98, set `weekly_final_pause_at = 98`.
