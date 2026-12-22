# 0040: Resume after the weekly reset, when the owner turns it on

- **Status:** Accepted; work restarted in the last five hours before the reset carries on past it whatever this setting says, by [0078](0078-a-temporary-weekly-threshold-and-a-late-rise.md)
- **Date:** 2026-12-01
- **Related:** [0013](0013-pace-against-usage-limits.md), [0024](0024-merge-gate-reads-rules-from-the-default-branch.md), [0039](0039-branch-protection-with-an-admin-bypass.md); task 83; the Phase 4 log (issue 36), the owner's notes of 2026-12-01; `CLAUDE.md` rule 5

## Context

Record 0013 says the weekly limit is the human's too: when it reaches the pause threshold (90% by default), the lead starts no new work and waits for the owner to say carry on, even after the allowance has reset. That protects the owner's own use of Claude. But a project the owner wants to run with no oversight then sits idle for days until the owner returns. The owner asked for a way to let the lead resume by itself after the weekly reset, as it already does after the 5-hour reset, for an alpha test on a new, low-risk project.

## Decision

We will add `[limits] weekly_resume`, a boolean, false by default.

- **Off (the default):** nothing changes. The lead flags the pause and waits for the owner.
- **On:** the lead starts no new batches and deletes the recurring status check, as before. It schedules a one-shot check for a few minutes after the weekly reset. When that fires and neither limit is at the threshold, it re-creates the status check and starts a new delivery manager with the paused batch's open PRs and branches as `Carried:` lines. If a limit is still high, it schedules another check.
- **The rule is in a tested script.** `gc-factory usage` prints a `weekly pause:` line saying `wait for the owner` or `resume after the reset`, so the lead follows the script rather than reading the config itself. It reads the setting only on a weekly pause, and any failure to read it leaves the setting off.
- **Agents can't turn it on.** The key is in `.factory/config.toml`, which is fixed Tier C: only the owner merges a change to it. `gc-factory usage` reads it as the merge gate does, from the default branch on GitHub, so neither a branch's copy nor an uncommitted edit in the lead's checkout has an effect. (Until the default branch has a config file, a new repository, the gate falls back to the working tree's copy, and so does this; the owner commits the first config.) The milestone report reads it the same way (`gc-factory config get --gate`). `doctor` lists the setting when it is on, and the milestone report carries a "Settings in force" line, so the owner sees it.

Alternatives considered:

- **Resume with no switch.** Simpler, but it takes the weekly allowance from every project's owner without asking, which 0013 chose to protect.
- **A time limit after which the lead resumes whatever the setting.** It still spends the owner's allowance without their say, and it needs a number every project must choose.

## Consequences

An unattended project keeps working across weekly resets, and the weekly allowance stays the owner's unless they say otherwise. A scheduled check still fires only while the lead's session is open, so a closed session still waits for the next `/gc-factory:lead-start`. The other autonomy settings of this epic are added alongside it.

**Confirm later:** the key name and section (`[limits] weekly_resume`, with the other usage keys); the weekly pause still deletes the status check during the wait. To undo, remove the key; the default restores the wait.
