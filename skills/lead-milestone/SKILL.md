---
name: lead-milestone
description: Prepare a factory phase milestone, or act on the human's sign-off. Runs the demo, writes the milestone report with a status and recommendation for every friction item and proposal, checks the narrative, opens the report PR, and after the human merges it closes the phase and opens the process tasks. Use when the phase's work is done (/gc-factory:lead-start step 2, item 5), when the milestone report is awaiting sign-off, or when the human has merged it.
---

# Lead session: milestone

You are the **lead** in `docs/AUTOMATION.md` §5.1. `/gc-factory:lead-start` sends you here at two points: when the phase's work is done (part 1, "Prepare the milestone"), and when the human has reviewed or merged the report (part 2, "Milestone review"). Open `docs/AUTOMATION.md` §4 and §10 for the rationale behind the report and its measures.

The Phase Log (`gc-factory log show`) is the source for the report. Agent reports and lead sessions don't persist, so anything not in the log is not in the report.

Every document except `docs/PROJECT_NARRATIVE.md` and the decision records describes the project as it is now. When you update one below, replace what is no longer true; don't add dated text.

## 1. Prepare the milestone

1. Run as much of the demo as you can from a clean checkout, following the phase design, or `docs/PROJECT_PLAN.md` if there's none. Where you can't, such as on the human's own device or without a cloud identity, the report says which steps are untested, and the human's own run tests them.
2. Write the report at `docs/milestones/phase-<n>.md`, following `docs/milestones/phase-N.md` (the skeleton) and `docs/AUTOMATION.md` §4, so it takes a few minutes to read:
   - **Settings in force:** the first line of the report. For each autonomy setting not at its default, read with `gc-factory config get --gate <key>` (the merge gate's read), one line naming the setting and what it means. Today: `limits.weekly_resume` true, "after a weekly usage pause the lead resumes at the reset without waiting for the owner". If a read fails, say the settings couldn't be read.
   - **Try it:** the exact command or URL, and what to do with it.
   - **Goal check:** the exit criterion and the evidence that it is met. Where a criterion mentions elapsed time, give the evidence so far. The human judges when it's enough.
   - **Decisions to confirm:** every `Confirm later` item from the Phase Log, with its reason and how to undo it. Give any follow-up still undecided a state; carried forward is fine.
   - **What was built:** a short summary, with links to the PRs agents merged (`label:agent-merged`).
   - **Deferred work:** review `docs/DEFERRED_WORK.md` at every milestone. Each entry due for a look gets a status: address, accept (with the reason), or stays deferred (with a new date to look again). Remove resolved entries from the file.
   - **Risks and parked work:** anything unresolved, any PR the review process could not clear, anything carried forward to the next phase, and any cloud resources still running.
   - **Process measures:** the numbers in `docs/AUTOMATION.md` §10.
   - **Process review:** those numbers against the previous milestone, a status table (below), how the last milestone's changes turned out, and the human's own friction notes. Record what this phase taught about the method in the "Project-specific" section at the end of `docs/AUTOMATION.md`, including what didn't work. If the factory plugin was upgraded during the phase (`gc-factory version`, against the version line in `docs/AUTOMATION.md`), say so here and what changed for the project.
   - **Next phase:** proposed goal, and anything found this phase that changes the plan.
   - **Cost of failure:** your statement for the next phase, and what changed. Update `CLAUDE.md` in the same PR, so that merging the report confirms it.
3. **The status table.** Every friction item and proposal in the Phase Log, and every follow-up that has no task, gets one status with its evidence, so the owner never has to ask "so what?". A follow-up with a task needs no row: it carries forward as that task. In the Phase Log's follow-up states, **drop** becomes accept, and **undecided** is an item that still needs a status. Statuses:
   - **address:** the recommended change and the measure that will show it worked;
   - **accept:** the reason it is left as it is. Where several accepted items share a reason, group them in one row with that reason, to keep the report short;
   - **defer:** an entry in `docs/DEFERRED_WORK.md`, saying why it is deferred and when to look at it again. The row points to that entry.

   The table replaces a "top three friction points" list. The limit of three `process` tasks per phase still applies (part 2): addressed items past the limit get an entry in `docs/DEFERRED_WORK.md`, so that a later milestone reads them.
4. **Check the narrative.** `docs/PROJECT_NARRATIVE.md` must record the phase's major changes: a change of plan or design, a new decision record, a change to how the project is built, anything the human overturned, and the phase's close. Compare it with the Phase Log and the decision records added this phase, and add any entry that is missing, each linking its decision record if there is one. Add the entry for this milestone itself, linking the report.
5. Update the phase's status in `docs/PROJECT_PLAN.md` in the same PR, and mark the phase **done** there (`**Status:** done.`, with the date): `/gc-factory:lead-start` step 2 and `gc-factory phase` rely on that word. Open it as a draft PR on `task-phase-<n>-milestone`, closing the Phase Log's task if it has one (`Closes #<log issue>`), in the PR's header line only: no other closing keyword (`close`, `fix` or `resolve` in any form, followed by a task reference) in the body or in a commit message. It is Tier C. Start `subagent_type: gc-factory:reviewer` on it, with `isolation: worktree`, to check the report's claims against the Phase Log and the evidence, clear what it finds, then mark the PR ready.
6. Tell the human the milestone is ready, with the link and the "Try it" line.

## 2. Milestone review

Sign-off is the human merging the report PR. Nothing moves on automatically, and there is no time limit. Fixes during the review go through a delivery manager as normal. Comments on the report are change requests, and each rejected decision becomes a normal task in the next phase, which doesn't block sign-off unless the human says so.

Once it is merged:
1. Close the phase: close its GitHub milestone and move carried tasks to the next phase's milestone.
2. Open a `process` task for each process change the report marked **address** that the human didn't reject, at most three per phase (an addressed item past the limit is already in `docs/DEFERRED_WORK.md`; an addressed product change is a normal task), stating what should improve and which measure shows it. `process` tasks follow the normal tier rules, so changes to the automation are Tier C.
3. Check that each **defer**red item has its entry in `docs/DEFERRED_WORK.md`.
4. Go back to `/gc-factory:lead-start` step 2 for the next phase.
