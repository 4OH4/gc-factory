# 0041: Milestone sign-off can be turned off, so agents merge the report and carry on

- **Status:** Accepted
- **Date:** 2026-12-01
- **Related:** supersedes in part [0006](0006-milestone-reviews-with-a-working-demo.md), [0016](0016-cost-of-failure.md) and [0029](0029-milestone-reports-are-tier-c.md); [0024](0024-merge-gate-reads-rules-from-the-default-branch.md), [0040](0040-resume-after-the-weekly-reset.md); task 84; the Phase 4 log (issue 36), the owner's notes of 2026-12-01; `CLAUDE.md` rule 5

## Context

Record 0006 makes the milestone review the one planned point where the owner looks at the work, and building waits until the owner signs off by merging the report. Record 0029 makes the reports Tier C for that reason, and record 0016 has the merge confirm the cost of failure for the next phase. That suits most projects. But the owner wants to alpha-test the plugin on a new, low-risk project (implementing an algorithm from a paper) with no oversight at all, and there each milestone leaves the project idle until the owner comes back.

## Decision

We will add `[milestones] sign_off`, a string, `"owner"` by default or `"none"`, matched exactly; any other value is refused.

- **`"owner"` (the default):** nothing changes. The reports are Tier C and the owner signs off by merging.
- **`"none"`:** the milestone reports folder (`[docs] milestones`) moves from Tier C to Tier B, and `gc-factory tier classify` names the setting in the reason. The lead still runs the demo and writes the report. The report PR carries a `Confirm later` entry saying sign-off is off, gets the normal independent review, and the lead posts the Delivery review and merges it through `gc-factory tier merge`, then starts the next phase. The lead judges an exit criterion that mentions elapsed time itself and says why.
- **The report's Tier C parts go to the owner separately.** The cost-of-failure change to `CLAUDE.md` and the "Project-specific" notes in `docs/AUTOMATION.md` go in a second PR, with its own task, that takes the normal Tier C route and waits for the owner without blocking anything. A higher cost of failure still applies from the moment the lead sees it (record 0016).

Why it is safe enough:

- **Agents can't turn it on.** The key is in `.factory/config.toml`, which is fixed Tier C, and the gate reads it from the default branch, so a branch's copy has no effect. The lead reads it the same way (`gc-factory config get --gate`), and acts as for `"owner"` if the read fails.
- **Only the reports move.** Every other Tier C path, `needs-human` and the stop-the-line list are unchanged. A report PR that also touches `CLAUDE.md` or `docs/AUTOMATION.md` is still Tier C.
- **The owner can catch up.** The report still lists every decision to confirm, and its first line, "Settings in force", says sign-off was off. `doctor` warns while the setting is on.

What the owner gives up: the planned check before the next phase is built on decisions nobody has confirmed. A wrong direction can run for a whole phase before the owner sees it.

Alternatives considered:

- **A time-out after which the phase moves on.** It needs a number every project must choose, and it still leaves the project idle for that long.
- **Agents merging all of Tier C.** It would also let agents merge `CLAUDE.md`, the method and the factory's own files, which are the limits on agents themselves. The lead advised against it, and the owner agreed.

## Consequences

An unattended project runs from phase to phase without waiting. The reports, the decisions in them and the cost of failure stay unconfirmed until the owner reads them; the second PR and the `Confirm later` entries collect what the owner needs to read. Turning sign-off back on is a config PR the owner merges, and takes effect at the next milestone.

**Confirm later:** the values are the strings `"owner"` and `"none"`, leaving room for another value later; the lead merges the report itself rather than handing it to a delivery manager; the report's Tier C parts go in a second PR so the report itself can be agent-merged; with `"none"` the lead judges elapsed-time exit criteria. To undo, remove the key; the default restores sign-off.
