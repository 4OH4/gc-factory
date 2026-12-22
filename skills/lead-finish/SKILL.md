---
name: lead-finish
description: End a factory lead development session cleanly. Accounts for a running batch workflow, tidies worktrees and branches, reads the board, records a handoff note for the next session, and tells the user where the phase stands. Use when the user says they're stopping, wrapping up, switching to a new chat, or runs /gc-factory:lead-finish.
---

# Lead session: finish

## 1. Account for agents

A finish starts nothing new: no workflow run, one-off agent or architect, even for Ready tasks, an orphan PR that needs work, or a result that arrives now. Record it, and name what would have started as the handoff note's next step. Only a later, explicit request from the owner in this chat overrides this.

First stop the waiter (`gc-factory status --wait`) by stopping its background command, unless it has already exited, so that it can't wake you during the finish. Delete any usage-reset check too (`CronList`, then `CronDelete`), unless the handoff records a pause it serves.

List any batch workflow run or architect still running. For each one, either:
- wait for it to end or report, then record its result (Phase Log note, handoff note) and start nothing; or
- if the user is leaving now, note it as still running. A workflow run stops when this session ends, and its agents' worktrees are kept and listed next session. Record its batch, open PRs and pushed branches in the handoff note, so the next session starts a new run with them as carried items, each with its `branch`.

Never remove a worktree that a running agent is using.

## 2. Tidy

Run `gc-factory lead finish` from the repo root. It:
- updates the default branch;
- runs the project's setup command and checks the pre-commit hook;
- removes merged worktrees and branches, and clean leftovers a closed, unmerged PR holds;
- reads the board;
- prints the status.

Anything with other unmerged work, a lock or an operation in progress is **kept and listed**. Never force-delete those. Report them instead. `lead finish` removes merged worktrees itself, leftover files and all; when it prints an `Owner:` command for one whose removal failed, pass it to the owner unchanged in your report.

## 3. Reconcile the Phase Log

First read the comments on PRs merged since the last check (`/gc-factory:lead-start` step 1), because the owner may have merged one during this session. Turn any unactioned comment into a follow-up task.

Before you replace the handoff note, go through this session's reports to the human. Anything you said would be recorded, any decision or friction you raised, and any correction from the human must be in the Phase Log (`/gc-factory:lead-start` step 5, `gc-factory log note`). Add what's missing now, because the handoff note isn't a record and the next finish overwrites it.

## 4. Hand off

Update the `lead-handoff` memory file, replacing its contents. It is a statement of the work in flight now, in at most 250 words, with absolute dates and times in UTC. Record:
- the phase, its stage (`/gc-factory:lead-start` step 2) and where the Phase Log is (`gc-factory log where`);
- each running workflow run: its ID, the Workflow call's task ID and its batch's tasks; and any one-off agent you started;
- the waiter's arguments (`--batch`, `--run`, `--idle-after`) and `SINCE`, the time in its last `next:` line;
- any usage pause, which limit, when it resets, and the time of its scheduled check, if it has one;
- the PRs waiting on the owner, and what each merge unlocks;
- the questions open with the owner, and the constraints on the next batch (tasks that share files, an order to keep);
- the next step.

No history: what merged, what happened and why belong in the Phase Log, which is kept as things happen (`/gc-factory:lead-start` step 5). Don't copy what the board, git history or the Phase Log already holds.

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
