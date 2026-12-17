---
name: lead-finish
description: End a factory lead development session cleanly. Accounts for a running batch workflow, tidies worktrees and branches, reads the board, records a handoff note for the next session, and tells the user where the phase stands. Use when the user says they're stopping, wrapping up, switching to a new chat, or runs /gc-factory:lead-finish.
---

# Lead session: finish

## 1. Account for agents

First stop the waiter (`gc-factory status --wait`) by stopping its background command, unless it has already exited, so that it can't wake you during the finish. Delete any usage-reset check too (`CronList`, then `CronDelete`), unless the handoff records a pause it serves.

List any batch workflow run or architect still running. For each one, either:
- wait for it to end or report, then handle its result as in `/gc-factory:lead-start`; or
- if the user is leaving now, note it as still running. A workflow run stops when this session ends, and its agents' worktrees are kept and listed next session. Record its batch, open PRs and pushed branches in the handoff note, so the next session starts a new run with them as carried items, each with its `branch`.

Never remove a worktree that a running agent is using.

## 2. Tidy

Run `gc-factory lead finish` from the repo root. It:
- updates the default branch;
- runs the project's setup command and checks the pre-commit hook;
- removes merged worktrees and branches;
- reads the board;
- prints the status.

Anything with uncommitted or unmerged work is **kept and listed**. Never force-delete those. Report them instead. When `lead finish` prints an `Owner:` command, pass it to the owner unchanged in your report.

## 3. Reconcile the Phase Log

First read the comments on PRs merged since the last check (`/gc-factory:lead-start` step 1), because the owner may have merged one during this session. Turn any unactioned comment into a follow-up task, and record the last PR checked in the handoff note.

Before you replace the handoff note, go through this session's reports to the human. Anything you said would be recorded, any decision or friction you raised, and any correction from the human must be in the Phase Log (`/gc-factory:lead-start` step 5, `gc-factory log note`). Add what's missing now, because the handoff note isn't a record and the next finish overwrites it.

## 4. Hand off

Update the `lead-handoff` memory file, replacing its contents. Use absolute dates. Record:
- the phase, its stage (`/gc-factory:lead-start` step 2) and where the Phase Log is (`gc-factory log where`);
- what the last batch merged and what is parked, and the merge queue (tasks in "Human review") with what each merge unlocks;
- what is In progress, in Agent review or kept back, and why;
- any usage pause: which limit and when it resets. A scheduled check dies with the session, so the next `/gc-factory:lead-start` picks the work up;
- the time in the waiter's last `next:` line, in UTC, which the next session uses as `SINCE`;
- the next steps, including the next batch and any decision waiting on the user.

Don't copy information the board, git history or the Phase Log already holds. Record only what the next session needs to act.

## 5. Report

Tell the user, briefly:
- where the phase stands, and the report sections from `/gc-factory:lead-start` that have anything in them (at a milestone, also the milestone report's "Process review", which is part 1 of `/gc-factory:lead-milestone`, not a report section);
- anything only they can do;
- how to resume: start a new conversation in this folder with `/gc-factory:lead-start`.

If the waiter's idle exit in `/gc-factory:lead-start` started this finish, no agents are running and the human isn't watching. Don't wait for or ask them anything. Open the report with a banner that can't be missed when they come back:

```
## ✅ Lead session finished at <HH:MM, date> (idle since <HH:MM>)
Nothing more can be done until you review. Start a new conversation in this folder with /gc-factory:lead-start to resume.
```
