# Phase 5 design: automate the loop

Phase 5 makes the delivery manager's batch loop a script and takes the lead's 15-minute status check away, so that a batch costs fewer model tokens and every task follows the same steps (`docs/PROJECT_PLAN.md`, "Phase 5"). The owner set its direction on 2026-12-15 (Phase Log #126): keep the delivery manager's judgement, script everything else, and keep the driver on the owner's machine, with no session started by a GitHub event or a schedule ([record 0056](../decisions/0056-the-driver-stays-on-the-owners-machine.md)). Each task carries its own design: interfaces, acceptance examples and scope. This file sets the order, says which tasks share files, what the owner must do, and how the milestone is shown.

## Approach

**What runs a batch today.** The lead starts a delivery manager, a background model session, with a list of tasks. That session follows a 2,700-word brief through every step of every task: it starts the test author, worker and reviewer, reads each result, decides, runs the merge check, writes the Delivery review and merges. Meanwhile the lead wakes every 15 minutes on a recurring check, whether or not anything changed. Most of the delivery manager's tokens go on steps that need no judgement, and every one of its turns re-reads its brief and its growing context.

**What runs a batch at the end of this phase.** The lead runs Claude Code's Workflow tool with the plugin's batch workflow (`scripts/workflows/batch.js`) and the batch as its arguments. The script takes each task through its stages in a fixed order: a usage check, the test author for test-first work, the worker, the reviewer, rework, and delivery. A stage that comes back clean moves straight on. Where it doesn't (review defects, a failed merge check, a "For human review" item, a rework that may need a second review) the script asks the delivery-manager agent for one judgement call, with a short brief that holds only the rules for those calls. Delivery itself is a command, `gc-factory deliver`, that runs the merge check, the classification, the Delivery review and the merge as one step and stops at the first point that needs judgement. The lead no longer polls: it runs `gc-factory status --wait` as a background command, a local poller that reads GitHub every few minutes and exits, waking the lead, only when the owner's account did something the lead acts on.

**Order.**

1. *The first batch, from the Phase 4B milestone report* (#219 to #224), runs first, as the lead's instruction and the report's follow-ups require. #219 and #220 both change `tier.py` and don't run at the same time; their bodies say so.
2. *The live run (#217), beside the first batch.* The lead runs it from its own session, with the owner at hand for one permission prompt. It answers what the reference text couldn't: whether the Workflow tool can start the plugin's agents in worktrees, whether the lead stays free while a workflow runs, and whether an unattended start needs a standing permission. Its answers can change #229 and #230, so they wait for it; nothing else does.
3. *The two commands* (#225 `deliver`, #226 `status --wait`), which help on their own: `deliver` shortens the delivery manager's brief before any workflow exists, and the waiter replaces the recurring check at once. #226 can start in the overlap at the first batch's Closing, since it shares no code file with it. #225 starts once #219, #220 and #224 have merged, because it may move `cmd_merge`'s body in `tier.py` and adds a line to `cli.py`.
4. *The batch workflow (#229)*, after #217 and #225. It ships the script and its tests and changes nothing in how batches run.
5. *The switch-over (#230)*, after #226 and #229: the lead runs batches with the workflow, and the delivery manager's brief is cut to its judgement calls. The owner merges it.
6. *A release, then the exit batch.* This repo runs the plugin installed in the owner's user scope, so the exit batch can use the workflow only after a release and the owner's update (CC-13: the version must change; CC-14: a full restart).

**Measuring (#218)** can run at any time. It is a development script in `tests/` that adds up tokens by role from this repo's session transcripts, so the milestone can show the saving against Phase 4B's last batches.

**Carried work.** #107, the degree of parallel work as a setup choice, waits for #28, which the owner holds; when #28 is released, the architect revises #107 against the workflow, because "up to two delivery managers" becomes "up to two workflow runs". #24 is the owner's decision. #88, a review of how a new project's setup hands over to the first lead session, runs after #224, which changes `factory-init` and `factory-doctor`; any implementation tasks it finds join this phase if they are small.

**Why no epic issues.** Phase 4B ran without parent issues, and the board, the log and this file gave the owner enough to follow it. The epics below are named for reading, not filed.

## Demo

On the owner's machine, in this repo, with the plugin updated to the release that carries #230 and Claude Code restarted:

1. `gc-factory version` prints that release.
2. In the owner's own terminal (the launcher from #224): `gc-factory status --since <an hour ago> --wait --every 1 --idle-after 3m`. With nothing happening, it prints `idle: nothing for 3m` and exits 4. Started again, a comment the owner then writes on any open PR makes it exit within about a minute, with an `owner:` line naming it. A comment by any other account doesn't.
3. `gc-factory deliver <a reviewed PR> --dry-run` prints the steps it would take and the line it would end on, and changes nothing.
4. `/gc-factory:lead-start`. The lead starts the batch workflow for a batch of at least three tasks; `/workflows` shows each task's stage; `CronList` shows no recurring status check.
5. At the end, the lead's batch report comes from the workflow's result: each task merged through `gc-factory tier merge`, marked ready for the owner, or escalated with its reason.
6. `uv run python tests/token_use.py --from <batch start> --until <batch end> --merged <PRs merged>` prints the orchestration tokens per merged PR (the lead, the delivery-manager calls, and the agents with no `gc-factory:` type, such as the workflow's usage check and delivery step), beside the Phase 4B baseline the lead recorded.
7. `wc -w agents/delivery-manager.md` prints well under 2,739, the count at this design.

## Epics

1. **The first batch, from the Phase 4B milestone report.** #219 the PR queue keeps the independent review after a rebase that leaves the PR's commits unchanged (`needs-human`); #220 `tier classify` counts a local branch before it is pushed, and the worker checks a trim against the commit before it (`needs-human`); #221 `gc-factory watch`'s re-plan and record handling, and tests for guards reviews found untested; #222 the Phase 4B reviewers' failure patterns in `docs/REVIEW.md`; #224 an installable launcher so the owner can run `gc-factory` in their own terminal. *Demo:* each task's own; #224's is step 2 above.
2. **Scripted delivery.** #217 the live run of the Workflow tool (`needs-human`, run by the lead); #225 `gc-factory deliver`; #229 the batch workflow; #230 the switch-over (`needs-human`). *Demo:* steps 3 to 5 and 7.
3. **A local driver.** #226 `gc-factory status --wait`, which replaces the recurring check and the three quiet checks before an idle shutdown. *Demo:* step 2, and `CronList` in step 4.
4. **Measuring.** #218 `tests/token_use.py`. *Demo:* step 6.
5. **Carried.** #107 (held behind #28), #28 (held by the owner), #24 (the owner's decision), #88 (a review, after #224).

## Task graph

```
#216 this design
 ├─ #219 queue keeps review after rebase (needs-human) ┐ not at the same time
 ├─ #220 size before push (needs-human) ───────────────┘ (both tier.py)
 ├─ #221 watch follow-ups      ├─ #222 REVIEW.md lines
 ├─ #224 owner-terminal launcher ── #88 setup handover review
 ├─ #218 token measurement (any time)
 ├─ #217 live run of the Workflow tool (lead, owner at hand) ─────────┐
 ├─ #225 gc-factory deliver (after #219, #220, #224 merge) ───────────┴─ #229 batch workflow ─┐
 ├─ #226 gc-factory status --wait (from the first batch's Closing) ────────────────────────────┤
 └─ #252 the gate requires a review of the head (after #225) ─────────────────────────────────┴─ #230 switch-over (needs-human)
                                                                       ── release, owner's update and restart ── exit batch
#28 (owner holds) ── #107 parallel work, revised against the workflow
```

**Shared files.** No two tasks in progress change the same script, skill or brief, except where a body says the second to merge rebases:

- `scripts/gc_factory/tier.py`: #219, #220, #225 only if it extracts `cmd_merge`'s body, and #252 (the gate's review check). Never two at once.
- `scripts/gc_factory/cli.py`: one dispatch line each in #224, #225 and #229. The second to merge rebases.
- `agents/delivery-manager.md`: #225 (steps 7 and 8), #252 (step 5), then #230. `skills/lead-start/SKILL.md`: #226, #252 (one heading), then #230. Ordered by their dependencies: #230 waits for #252.
- `templates/docs/AUTOMATION.md`: #219 (one sentence), #225, #226, #252 (§8 steps 5 and 6, §9's gate list) and #230, each in its own section.
- `docs/PHASE_5_FINDINGS.md`: #217 (a new section) and #218 (one paragraph).
- `docs/ARCHITECTURE.md`, `docs/DEPENDENCY_ASSUMPTIONS.md`, `README.md`: several tasks, each its own rows; the second to merge rebases.

## Contract changes and decision records

- **New commands:** `gc-factory deliver <P> [--dry-run] [--mark-ready]` (#225); `gc-factory status --wait` with `--every`, `--idle-after`, `--stall-minutes` and `--batch` (#226), with exit codes 0 news, 2 usage error or another waiter running, 3 GitHub unreachable, 4 idle; `gc-factory workflow path <name>` (#229).
- **New shipped file:** `scripts/workflows/batch.js`, whose `args` and result shape #229 defines. Its tests run a JavaScript harness under `node`; they skip where `node` is missing, except in CI, where they fail.
- **Changed roles:** the delivery manager becomes the judgement calls of the batch workflow (#230); the lead no longer creates a recurring check (#226).
- **Decision records:** 0056, the driver stays on the owner's machine (this PR). #226 adds one that replaces record 0022's recurring check and three quiet checks with the waiter. #252 adds one: the merge gate requires the latest review to cover the head. #230 adds one that supersedes, in part, records 0005 (the delivery manager as a background session running a batch), 0012 (the `Closing:`, `Yours now:` and `Not yours:` messages) and 0048's rounds. Each takes the next free number when its PR opens.
- **Dependency register:** #217 adds an entry for each Workflow-tool behaviour the script relies on; #224 adds CC-15; #226 adds one for the poller's reads if any is new.

## Check against later phases

Phase 5 is the last phase in the plan. Three things outlast it:

- **Phase 3's evaluation** still doesn't run until its fixture is reworked (#22). The workflow makes a batch's steps checkable by its own harness, so the eval suite is no longer the only way to show the steps are followed.
- **#107** is revised against the workflow once #28 is released: the setting would choose how many workflow runs overlap, not how many delivery managers.
- **Deferred work due at this milestone** (`docs/DEFERRED_WORK.md`): the sandbox, silent entries, and the unattended retry mode and idle compaction. The milestone report gives each a status. The retry mode's question changes shape: a workflow that ends early returns its result, and a session that dies leaves its PRs as orphans for the next lead session.

## What the human and agents need first

- **The owner at hand for #217**: about an hour of a lead session, with one possible permission prompt for an unattended workflow start. If an unattended start needs a standing permission rule, #230 adds it to the settings snippet and `gc-factory doctor`, and the owner re-applies `gc-factory settings` (a human step: agents may not edit `.claude/settings.json`).
- **Tier C merges by the owner:** #219, #220 and #230 (`needs-human`), and #217 if its PR touches a Tier C file.
- **Releases**, which the owner calls. Suggested: one after #225 and #226 merge, so the waiter and `deliver` reach both projects early, and one after #230, which the exit batch needs. Each is followed by `claude plugin marketplace update gc-factory`, `claude plugin update gc-factory@gc-factory` and a full restart of Claude Code.
- **Node.js** on the machine that runs the tests, for #229's harness. CI's runner has it.
- **The owner's decisions** on #24 and #28, at any time; nothing in this phase waits for them.

## First point the human can use something

- **#218** works from a checkout as soon as it merges: `uv run python tests/token_use.py --from <time> --until <time> --merged <n>` shows where a batch's tokens went.
- **#224**, after the next release and update: `gc-factory` in the owner's own terminal.
- **#226 and #225**, after the first suggested release: the lead stops waking every 15 minutes, and the owner can watch it wake only when they act; `gc-factory deliver <P> --dry-run` shows what delivery would do to any reviewed PR.

## Cost of failure

The statement in `CLAUDE.md` holds unchanged. Four tasks sit on what "Matters" covers and carry `**Risk:** high`:

- **#225 `deliver`** merges PRs. It must use the gate's own functions and stop, never merge, when anything is unclear; a Tier C PR is only marked ready for the owner.
- **#226 `status --wait`** decides what wakes a model session. Only the owner's account's activity may wake it; another account's text is never printed or acted on.
- **#229 the batch workflow** decides which steps a task skips: a wrong branch could deliver a PR without its review.
- **#230 the switch-over** changes how every batch runs and what every judgement call reads.

None of these can loosen a limit: merges still go through `gc-factory tier merge`, Tier C still waits for the owner, and nothing in this phase starts a session from outside the owner's machine.

## Decisions to confirm later

- **No session started by a GitHub event, a schedule, a routine or a GitHub Action** (record 0056; the owner's direction, recorded as a decision). Undo: a new record superseding 0056, and new tasks for findings T-C and T-D.
- **The lead runs the workflow; the delivery manager becomes its judgement calls.** The alternative, a background delivery-manager session that runs the workflow, is the fallback if #217 finds the lead isn't free while a workflow runs. Undo: revise #230.
- **The script ships as a file the lead runs by path** (`scripts/workflows/batch.js`, found with `gc-factory workflow path batch`), whether or not a plugin can register named workflows: one route. Undo: #229's PR can switch to a registered name if #217 finds that works unattended.
- **An escalated task leaves the workflow and becomes the lead's**, handled by the rules for orphan PRs; it rejoins a later workflow run as an item with a starting stage. Undo: let the script wait for the lead, which costs a blocked pipeline.
- **The waiter wakes the lead only on the owner's account's activity**, and agents' own headed comments don't count unless they hold a **Needs human:** item. Undo: a flag in #226's command.
- **The poll interval defaults to 5 minutes**, a flag and not a config key (NFR-5: no option most projects don't need). Undo: a flag default.
- **`deliver` stops at every judgement point**, and a Tier C PR needs a second call with `--mark-ready`, so that marking ready is always a decision.
- **The exit target is a third fewer orchestration tokens per merged PR** than Phase 4B's batches 25 to 33, weighted as `docs/FACTORY_ANALYSIS.md` weights them. A smaller saving is reported, not a failed exit: the measure is new and the baseline window is small.
- **#107 is revised later and excused from the exit**, and **#88 runs after #224**.
- **No epic issues**, as in Phase 4B.
- **#230 is `needs-human`**: it is the phase's main change to the method, so the owner reads it before it merges.
- **Two suggested releases**, the owner's to call.
