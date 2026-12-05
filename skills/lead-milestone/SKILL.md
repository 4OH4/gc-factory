---
name: lead-milestone
description: Prepare a factory phase milestone, or act on the human's sign-off. Runs the demo, writes the milestone report with a status and recommendation for every friction item and proposal, checks the narrative and folds its entry files into it, opens the report PR (and merges it itself when the owner has turned sign-off off), and after it merges closes the phase and opens the process tasks. Use when the phase's work is done (/gc-factory:lead-start step 2, item 5), when the milestone report is awaiting sign-off, or when it has merged.
---

# Lead session: milestone

You are the **lead** in `docs/AUTOMATION.md` §5.1. `/gc-factory:lead-start` sends you here at two points: when the phase's work is done (part 1, "Prepare the milestone"), and when the human has reviewed the report or it has merged (part 2, "Milestone review"). Open `docs/AUTOMATION.md` §4 and §10 for the rationale behind the report and its measures.

**Sign-off.** Before part 1, read `gc-factory config get --gate milestones.sign_off` (the merge gate's read, from the default branch). `owner`, the default, means the human signs off by merging the report (Tier C). `none` means the owner has turned sign-off off: the report is Tier B, you merge it yourself, and the next phase starts straight away. If the read fails, act as for `owner`. The steps marked **With `none`** apply only then.

The Phase Log (`gc-factory log show`) is the source for the report. Agent reports and lead sessions don't persist, so anything not in the log is not in the report.

Every document except the narrative (`docs/PROJECT_NARRATIVE.md` and the entry files in `docs/narrative/`) and the decision records describes the project as it is now. When you update one below, replace what is no longer true; don't add dated text.

## 1. Prepare the milestone

1. Run as much of the demo as you can from a clean checkout, following the phase design, or `docs/PROJECT_PLAN.md` if there's none. Where you can't, such as on the human's own device or without a cloud identity, the report says which steps are untested, and the human's own run tests them.
2. Write the report at `docs/milestones/phase-<n>.md`, following `docs/milestones/phase-N.md` (the skeleton) and `docs/AUTOMATION.md` §4, so it takes a few minutes to read:
   - **Settings in force:** the first line of the report. For each autonomy setting not at its default, read with `gc-factory config get --gate <key>` (the merge gate's read), one line naming the setting and what it means. Today: `limits.weekly_resume` true, "after a weekly usage pause the lead resumes at the reset without waiting for the owner"; `milestones.sign_off` `none`, "sign-off is off: agents merged this report, and the decisions in it are unconfirmed until the owner reads them"; `tiers.early_project` true, "early-project tiers are on: agents merged changes to check configuration, `.gitignore` and `Dockerfile`", listing the PRs merged under it this phase (those whose `gc-factory tier classify` reasons name `[tiers] early_project`), and recommending it be turned off once the project's checks have settled, with the one-line change (delete `early_project = true` from `[tiers]` in `.factory/config.toml`, a Tier C PR). If a read fails, say the settings couldn't be read.
   - **Try it:** the exact command or URL, and what to do with it.
   - **Goal check:** the exit criterion and the evidence that it is met. Where a criterion mentions elapsed time, give the evidence so far. The human judges when it's enough. **With `none`:** you judge whether the evidence is enough, and say why in the report.
   - **Decisions to confirm:** every `Confirm later` item from the Phase Log, with its reason and how to undo it. Give any follow-up still undecided a state; carried forward is fine.
   - **What was built:** a short summary, with links to the PRs agents merged (`label:agent-merged`).
   - **Deferred work:** review `docs/DEFERRED_WORK.md` at every milestone. Each entry due for a look gets a status: address, accept (with the reason), or stays deferred (with a new date to look again). Remove resolved entries from the file.
   - **Risks and parked work:** anything unresolved, any PR the review process could not clear, anything carried forward to the next phase, and any cloud resources still running.
   - **Process measures:** the numbers in `docs/AUTOMATION.md` §10.
   - **Process review:** those numbers against the previous milestone, a status table (below), how the last milestone's changes turned out, and the human's own friction notes. Record what this phase taught about the method in the "Project-specific" section at the end of `docs/AUTOMATION.md`, including what didn't work (**with `none`**, in the second PR: step 5). Give the `CLAUDE.md size` line from `gc-factory doctor` against the last milestone's, and give each project rule in `CLAUDE.md` that didn't come into play this phase a row in the status table (address means remove it). If the factory plugin was upgraded during the phase (`gc-factory version`, against the version line in `docs/AUTOMATION.md`), say so here and what changed for the project.
   - **Next phase:** proposed goal, and anything found this phase that changes the plan.
   - **Cost of failure:** your statement for the next phase, and what changed. Update `CLAUDE.md` in the same PR, so that merging the report confirms it. **With `none`:** the `CLAUDE.md` change goes in the second PR (step 5), and the report says so. A higher cost of failure applies from the moment you see it (`docs/AUTOMATION.md` §6), not from that PR's merge.
3. **The status table.** Every friction item and proposal in the Phase Log, and every follow-up that has no task, gets one status with its evidence, so the owner never has to ask "so what?". A follow-up with a task needs no row: it carries forward as that task. In the Phase Log's follow-up states, **drop** becomes accept, and **undecided** is an item that still needs a status. Statuses:
   - **address:** the recommended change and the measure that will show it worked;
   - **accept:** the reason it is left as it is. Where several accepted items share a reason, group them in one row with that reason, to keep the report short;
   - **defer:** an entry in `docs/DEFERRED_WORK.md`, saying why it is deferred and when to look at it again. The row points to that entry.

   The table replaces a "top three friction points" list. The limit of three `process` tasks per phase still applies (part 2): addressed items past the limit get an entry in `docs/DEFERRED_WORK.md`, so that a later milestone reads them.
4. **Check the narrative.** The narrative must record the phase's major changes. Until this step the phase's entries are files in `docs/narrative/`, so read them together with `docs/PROJECT_NARRATIVE.md`. It must show: a change of plan or design, a new decision record, a change to how the project is built, anything the human overturned, and the phase's close. Compare it with the Phase Log and the decision records added this phase, and add any entry that is missing as a file, each linking its decision record if there is one. Add the entry for this milestone itself, linking the report. Then run `gc-factory narrative fold` and commit the result in the report PR. An entry merged after the report's branch was made stays a file and is folded at the next milestone.
5. Update the phase's status in `docs/PROJECT_PLAN.md` in the same PR, and mark the phase **done** there (`**Status:** done.`, with the date): `/gc-factory:lead-start` step 2 and `gc-factory phase` rely on that word. Open it as a draft PR on `task-phase-<n>-milestone`, closing the Phase Log's task if it has one (`Closes #<log issue>`), in the PR's header line only: no other closing keyword (`close`, `fix` or `resolve` in any form, followed by a task reference) in the body or in a commit message. It is Tier C. Start `subagent_type: gc-factory:reviewer` on it, with `isolation: worktree`, to check the report's claims against the Phase Log and the evidence, clear what it finds, then mark the PR ready.

   **With `none`**, the report PR holds only files agents may merge, and is Tier B:
   - The report's two Tier C parts, the cost-of-failure change to `CLAUDE.md` and the "Project-specific" notes in `docs/AUTOMATION.md`, go in a second PR. Open a task for it first ("Phase <n>: cost of failure and method notes for the owner", milestone the next phase), and open the PR as a draft on `task-<ID>-owner-notes`, closing that task. It takes the normal Tier C route: reviewed, marked ready, then it waits for the owner without blocking anything. The report says where the two parts went.
   - The report PR's header carries `**Confirm later:** sign-off is off ([milestones] sign_off is "none"), so agents merged this report; to undo, revert the merge.`, on the entry's line.
   - Run `gc-factory tier classify <P> --label` and check it prints Tier B; if it prints Tier C, move the file that makes it so into the second PR.
   - If the review leaves an item for the owner (a **Needs human:** item, or a stop-the-line item), the report can't merge: stop, and tell the owner what it needs, with the link. The phase stays open until they settle it.
   - Once the reviewer's items are cleared and CI is green, mark the PR ready (`gh pr ready <P>`). Run the lint and test commands in `CLAUDE.md` in a detached checkout of the head, and post a comment in the delivery manager's form: `## Delivery review`, `Verdict: merge`, the lint and test results with "CI green", and `Checked at <first 7 characters of the head SHA>`. Run `gc-factory tier merge <P> --dry-run`, then `gc-factory tier merge <P>`; fix what it names. Then go straight to part 2.
6. Tell the human the milestone is ready, with the link and the "Try it" line. **With `none`:** tell them it merged, with the link, the second PR's link, and that the next phase has started.

## 2. Milestone review

Sign-off is the human merging the report PR. Nothing moves on automatically, and there is no time limit. Fixes during the review go through a delivery manager as normal. Comments on the report are change requests, and each rejected decision becomes a normal task in the next phase, which doesn't block sign-off unless the human says so. **With `none`**, you merged it in part 1, and nothing waits for the human; their later comments on the report or the second PR are change requests in the same way.

Once it is merged:
1. Close the phase: close its GitHub milestone and move carried tasks to the next phase's milestone.
2. Open a `process` task for each process change the report marked **address** that the human didn't reject, at most three per phase (an addressed item past the limit is already in `docs/DEFERRED_WORK.md`; an addressed product change is a normal task), stating what should improve and which measure shows it. `process` tasks follow the normal tier rules, so changes to the automation are Tier C. **With `none`**, those wait for the owner and don't block building.
3. Check that each **defer**red item has its entry in `docs/DEFERRED_WORK.md`.
4. Go back to `/gc-factory:lead-start` step 2 for the next phase.
