# 0056: The factory's driver stays on the owner's machine

- **Status:** Accepted
- **Date:** 2026-12-15
- **Related:** [0004](0004-reject-the-two-gear-factory-daemon.md), [0009](0009-cloud-resources-in-a-limited-scope.md), [0013](0013-pace-against-usage-limits.md), [0022](0022-status-checks-and-the-pr-queue.md), [0055](0055-watch-long-jobs-with-a-script.md); Phase Log #126 (the owner's comment of 2026-12-15); `docs/PHASE_5_FINDINGS.md` (findings T-C and T-D); `docs/phases/phase-5.md`

## Context

The plan for Phase 5 had two halves. The delivery manager's batch loop would become a workflow script, and lead sessions would start from GitHub events or schedules through Claude Code's routines (cloud sessions started on a schedule or by a "run now" call), so the factory would react to a merge or a comment at once instead of a lead session polling every 15 minutes.

The Phase 5 investigation (PR #13) found the second half resting on premises nobody could confirm from the installed reference text: routines start only on a schedule, at most hourly, with no GitHub event trigger; nothing says the plugin loads in a cloud session; usage pacing can't read limits there; an evaluation that needs local data can't run there; and a cloud lead would need a GitHub credential able to merge. It proposed a trial routine (T-C) as the gate for the work (T-D).

On 2026-12-15 the owner decided against the whole route. This repository is public, so anyone can open an issue or a PR or write a comment. A session started by such an event would run on the owner's behalf with the owner's GitHub access, and an outside account could start it at will. The owner won't let outside accounts drive sessions on this machine, or in a cloud session holding a credential to it.

## Decision

The factory is driven only from the owner's machine:

- **No session is started by a GitHub event, a schedule, a routine, a GitHub Actions job or the Claude GitHub Action.** A lead session starts when the owner starts it, or when a session the owner started schedules its own one-shot check (a usage reset, the late look at a watched job).
- **Waiting is done by local commands that wake a model only when something changed:** `gc-factory watch` for long jobs ([0055](0055-watch-long-jobs-with-a-script.md)) and a local poller of GitHub for the lead (Phase 5, #226). Both are background commands the lead's session starts, not services.
- **Only the owner's account's activity is a reason to wake a model.** Activity by any other account is counted in the lead's status report and never wakes a session or reaches one as text.
- **The batch loop becomes a local workflow script** that the lead runs with Claude Code's Workflow tool, calling a model only for the work and the judgement calls (Phase 5, #229 and #230).

Alternatives considered:

- *Routines started by "run now" from a GitHub Actions job on PR events.* Rejected: any account that can open a PR on a public repository could start a session, and the Actions job would hold a credential that can start one.
- *Hourly scheduled routines.* Rejected: slower than the 15-minute check they would replace, each a cold start with no prompt cache, no usage pacing, and a credential able to merge held in the cloud.
- *The Claude GitHub Action.* Rejected for the same reason as the first: its trigger is another account's text.

## Consequences

- Work happens only while the owner's machine is on and a lead session is open. That was already true ([0004](0004-reject-the-two-gear-factory-daemon.md), [0013](0013-pace-against-usage-limits.md)); this record keeps it, rather than leaving it to be revisited by routines. The revisit routes those records named for scheduled and event-started routines are closed by this one.
- No credential leaves the machine, usage pacing keeps reading the local login, and evaluations that need local data run as they do today.
- Reacting to the owner depends on the poller's interval (a few minutes) rather than an event. The owner accepts that delay.
- Findings T-C and T-D are dropped. `docs/PHASE_5_FINDINGS.md` keeps what they found, so a future record that revisits this starts from it.
- Revisit if the owner wants the factory to work while their machine is off, or if a trigger exists that only the owner's account can fire and that needs no credential held outside the machine.
