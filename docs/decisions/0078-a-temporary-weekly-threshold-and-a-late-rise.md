# 0078: A temporary weekly threshold on the owner's word, and a late rise before the reset

- **Status:** Accepted; [0085](0085-setup-asks-for-the-usage-thresholds.md) supersedes its late-rise figure of 98 and its having no setup question
- **Date:** 2026-12-22
- **Related:** task #504; records [0013](0013-pace-against-usage-limits.md), [0040](0040-resume-after-the-weekly-reset.md) and [0063](0063-a-batch-runs-as-a-workflow-script.md); [`scripts/gc_factory/usage.py`](../../scripts/gc_factory/usage.py); `CLAUDE.md` rule 5

## Context

Work pauses when 90% of the weekly usage allowance is spent (`[limits] pause_at`), which keeps a buffer for the owner's own use of Claude. Record 0013 says the owner can tell the lead to carry on past that point. Since batches became a workflow script (0063), that no longer worked: each task's first agent reads the threshold itself, from the config on the default branch, so the lead's word didn't reach it. The only route was a config PR, which is slow and changes the threshold for good. The owner also wanted a forgotten allowance to be mostly used rather than lost at the reset.

## Decision

- **A temporary threshold.** `gc-factory usage --threshold <percent>` saves a weekly threshold for the repository until the weekly reset, and `--threshold default` goes back to normal, late rise included. The lead runs it only on the owner's word in the conversation. On their word to stop, it saves the value of `pause_at` (or their number), because `default` would let the late rise start work again before the reset. The file is in the common git directory, so every worktree and later session reads it and nobody can commit it. It holds the percentage and the expiry, nothing else.
- **A late rise, on by default.** With nothing saved, the weekly threshold is `[limits] weekly_final_pause_at` (98) in the last five hours before the weekly reset. A value at or below `pause_at` turns it off. It is set only in the config file, with no setup question.
- **The lead checks again when the rise starts.** On an earlier weekly pause, `gc-factory usage` gives that time, and the lead schedules a check for it, unless weekly use is already too high for the check to help.
- **The 5-hour limit keeps `pause_at`.** That window refills within hours, so there is little to gain.

Work restarted in those last five hours carries on past the reset without waiting for the owner, even with `weekly_resume` off. Stopping it at the reset would need a new kind of pause, at the moment the allowance is fullest.

## Why

- **A threshold, not a "carry on" mode.** It reuses the rule that already exists, with one number to understand, and it can also lower the threshold.
- **It expires by itself.** The owner's word covers this week's allowance, not the next one's.
- **Five hours** is one 5-hour window: about as much work as can still be done before the reset. It is a constant because no project has needed another value.

## The cost

Nothing but the lead's instruction stops an agent setting a threshold unasked. We accept that: at worst it spends the rest of one week's allowance, every reading shows the threshold in force, and it expires at the reset. A check that the owner had spoken would need the owner to run a command or merge a PR, which is the friction this removes.

The late rise loosens a default: every project gets it when the plugin is updated, and the owner's buffer in the last five hours falls from 10% to 2% of the week. The threshold is where new tasks stop, not a ceiling, so tasks already running can use what is left.

To undo the rise in a project, set `weekly_final_pause_at` to `pause_at`'s value.
