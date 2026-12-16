# Phase 5 design: automate the loop

Phase 5 makes the delivery manager's batch loop a script and takes the lead's 15-minute status check away, so that a batch costs fewer model tokens and every task follows the same steps (`docs/PROJECT_PLAN.md`, "Phase 5"). The owner set its direction on 2026-12-15 (Phase Log #126): keep the delivery manager's judgement, script everything else, and keep the driver on the owner's machine, with no session started by a GitHub event or a schedule ([record 0056](../decisions/0056-the-driver-stays-on-the-owners-machine.md)). Each task carries its own design: interfaces, acceptance examples and scope. This file sets the order, says which tasks share files, what the owner must do, and how the milestone is shown.

## Approach

**What runs a batch today.** The lead starts a delivery manager, a background model session, with a list of tasks. That session follows a 2,700-word brief through every step of every task: it starts the test author, worker and reviewer, reads each result, decides, runs the merge check, writes the Delivery review and merges. Meanwhile the lead wakes every 15 minutes on a recurring check, whether or not anything changed. Most of the delivery manager's tokens go on steps that need no judgement, and every one of its turns re-reads its brief and its growing context.

**What runs a batch at the end of this phase.** The lead runs Claude Code's Workflow tool with the plugin's batch workflow (`scripts/workflows/batch.js`) and the batch as its arguments. The script takes each task through its stages in a fixed order: a usage check, the test author for test-first work, the worker, the reviewer, rework, and delivery. A script has no shell, so a cheap agent runs the commands between stages (`gc-factory workflow step`), the usage check and delivery, two step agents per task when nothing needs rework, and one more for a rework or a `mark-ready`. Each test author and worker ends by running `gc-factory workflow release`, which reports whether it left anything in its worktree and frees its branch for the next agent; the script restarts one that left work behind, because in a workflow the plugin's clean-tree hook can't send an agent given a schema back (#217). A stage that comes back clean moves straight on. Where it doesn't (review defects, a failed merge check, a "For human review" item, a rework that may need a second review) the script asks the delivery-manager agent for one judgement call, with a short brief that holds only the rules for those calls. Delivery itself is a command, `gc-factory deliver`, that runs the merge check, the classification, the Delivery review and the merge as one step and stops at the first point that needs judgement. The lead no longer polls: it runs `gc-factory status --wait` as a background command, a local poller that reads GitHub every few minutes and exits, waking the lead, only when the owner's account did something the lead acts on.

**Order.**

1. *The first batch, from the Phase 4B milestone report* (#219 to #224), runs first, as the lead's instruction and the report's follow-ups require. #219 and #220 both change `tier.py` and don't run at the same time; their bodies say so.
2. *The live run (#217), beside the first batch.* The lead ran it from its own session with the owner at hand. The route holds: the plugin's agents run in a workflow, in worktrees, with structured answers; the lead stays free and is woken at the end; a start in auto mode needs no prompt or rule (`docs/PHASE_5_FINDINGS.md`, "What a live run showed", added by PR #255). Three results changed #229 and #230 and added #256: the clean-tree hook can't send an agent given a schema back; a workflow agent's worktree is kept, holding its branch, when the agent commits or leaves files; and each agent start costs about 35,000 to 40,000 tokens of context. A workflow also stops when its session ends, and a background subagent has no Workflow tool.
3. *The two commands* (#225 `deliver`, #226 `status --wait`), which help on their own: `deliver` shortens the delivery manager's brief before any workflow exists, and the waiter replaces the recurring check at once. Both have merged.
4. *The workflow commands (#256)*, after #217: `gc-factory workflow release`, `step` and `path`, and `lead start` treating `worktree-wf_*` branches as the agent tooling's placeholders. They help at once: `lead start` stops calling a merged workflow branch "not merged".
5. *The gate's rework route (#257)*, at any time: the owner's decision of 2026-12-16 that a rework skips a second review only when every commit since the review is a `test:` commit. The owner merges it.
6. *The batch workflow (#229)*, after #217, #225 and #256. It ships the script and its tests, and extends `CLAUDE.md` rule 1 to a JavaScript file under `scripts/`, so the owner merges it. It changes nothing in how batches run.
7. *The switch-over (#230)*, after #226, #229, #256 and #257: the lead runs batches with the workflow, and the delivery manager's brief is cut to its judgement calls. The owner merges it.
8. *Fewer owner merges (#263 to #266)*, at any time beside the scripted-delivery work. #264 can start at once. #263 waits for no task, but shares `tier.py` with #265 and #272, so it runs when neither is in progress. #266 follows #263 and #264. #263 stops `bin/gc-factory deliver` from the checkout, so a release that carries #225 and #226 comes first (0.4.0 does).
9. *A release, then the exit batch.* This repo runs the plugin installed in the owner's user scope, so the exit batch can use the workflow only after a release and the owner's update (CC-13: the version must change; CC-14: a full restart).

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
6. `uv run python tests/token_use.py --from <batch start> --until <batch end> --merged <PRs merged>` prints the orchestration tokens per merged PR (the lead, the delivery-manager calls, and the agents with no `gc-factory:` type, such as the workflow's step agents), beside the Phase 4B baseline the lead recorded.
7. `wc -w agents/delivery-manager.md` prints well under 2,739, the count at this design.

## Epics

1. **The first batch, from the Phase 4B milestone report.** #219 the PR queue keeps the independent review after a rebase that leaves the PR's commits unchanged (`needs-human`); #220 `tier classify` counts a local branch before it is pushed, and the worker checks a trim against the commit before it (`needs-human`); #221 `gc-factory watch`'s re-plan and record handling, and tests for guards reviews found untested; #222 the Phase 4B reviewers' failure patterns in `docs/REVIEW.md`; #224 an installable launcher so the owner can run `gc-factory` in their own terminal. *Demo:* each task's own; #224's is step 2 above.
2. **Scripted delivery.** #217 the live run of the Workflow tool (`needs-human`, run by the lead); #225 `gc-factory deliver`; #256 the `gc-factory workflow` commands and workflow worktrees in `lead start`; #257 the gate's rework route narrowed to `test:` commits (`needs-human`); #229 the batch workflow; #230 the switch-over (`needs-human`). *Demo:* steps 3 to 5 and 7.
3. **A local driver.** #226 `gc-factory status --wait`, which replaces the recurring check and the three quiet checks before an idle shutdown. *Demo:* step 2, and `CronList` in step 4.
4. **Measuring.** #218 `tests/token_use.py`. *Demo:* step 6.
5. **Carried.** #107 (held behind #28), #28 (held by the owner), #24 (the owner's decision), #88 (a review, after #224).
6. **Fewer owner merges.** #263 `gc-factory` refuses to merge or post a status from a checkout of the repo it acts on (`needs-human`); #264 `tests/release_review.py`, a summary of every change to control code since the last release; #265 the operating notes at the fixed path `docs/OPERATING.md`, Tier B and imported by `CLAUDE.md`, with `CLAUDE.local.md` and `.mcp.json` on the fixed Tier C list (Tier C by its files); #266 this repo's cost of failure moves the review of control code to the release (Tier C). *Demo:* `bin/gc-factory tier merge 999999` from the main checkout refuses; `uv run python tests/release_review.py` prints the changes since the last release; after the release that carries #265 and the owner's update, `gc-factory upgrade --dry-run` says it would add `docs/OPERATING.md`.

## Task graph

```
#216 this design
 ├─ #219 queue keeps review after rebase (needs-human) ┐ not at the same time
 ├─ #220 size before push (needs-human) ───────────────┘ (both tier.py)
 ├─ #221 watch follow-ups      ├─ #222 REVIEW.md lines
 ├─ #224 owner-terminal launcher ── #88 setup handover review
 ├─ #218 token measurement (any time)
 ├─ #217 live run of the Workflow tool ── #256 workflow commands ─┐
 ├─ #225 gc-factory deliver (after #219, #220, #224) ──────────────┴─ #229 batch workflow ─┐
 ├─ #226 gc-factory status --wait ─────────────────────────────────────────────────────────┤
 ├─ #252 the gate requires a review of the head (after #225)                              │
 └─ #257 rework route: test commits only (needs-human, any time) ──────────────────────────┴─ #230 switch-over (needs-human, also after #256)
                                                     ── release, owner's update and restart ── exit batch
#263 refuse merge from a checkout (needs-human, not with #265 or #272) ┐
#264 release review summary (any time) ─────────────────────────────────────────┴─ #266 cost of failure: review at release (Tier C)
#265 operating notes (Tier C by its files)
#28 (owner holds) ── #107 parallel work, revised against the workflow
```

**Shared files.** No two tasks in progress change the same script, skill or brief, except where a body says the second to merge rebases:

- `scripts/gc_factory/tier.py`: #219, #220, #225 only if it extracts `cmd_merge`'s body, #252 (the gate's review check), #257 (`review_covers`), #263 (`cmd_merge`), #265 (`_classify`, `classify_pr`, `local_changed_files`) and #272 (the rework route). Never two at once.
- `scripts/gc_factory/cli.py`: one dispatch line each in #224, #225 and #256. The second to merge rebases.
- `scripts/gc_factory/lead.py`: #256 only.
- `agents/delivery-manager.md`: #225 (steps 7 and 8), #252 (step 5), #257 (step 5's exemptions), #277, then #230. `skills/lead-start/SKILL.md`: #226, #252 (one heading), #257 (one sentence), then #230. `agents/worker.md`: #257 (one rework line). Ordered by their dependencies: #230 waits for #257.
- `templates/docs/AUTOMATION.md`: #219 (one sentence), #225, #226, #252 (§8 steps 5 and 6, §9's gate list), #257 (§8 step 6, §9), #265 (§9, §13) and #230, each in its own section.
- `CLAUDE.md`: #229 (rule 1 and "Commands") and #266 (the cost of failure).
- `docs/decisions/`: #229, #257 and #230 each add a record and take the next free number, checked against open PRs.
- `docs/PHASE_5_FINDINGS.md`: #217 (a new section) and #218 (one paragraph).
- `docs/ARCHITECTURE.md` (#263 and #265 among them), `docs/DEPENDENCY_ASSUMPTIONS.md` (#265 and #277, each with the next free CC number), `README.md`: several tasks, each its own rows; the second to merge rebases.

## Contract changes and decision records

- **New commands:** `gc-factory deliver <P> [--dry-run] [--mark-ready]` (#225); `gc-factory status --wait` with `--every`, `--idle-after`, `--stall-minutes` and `--batch` (#226), with exit codes 0 news, 2 usage error or another waiter running, 3 GitHub unreachable, 4 idle; `gc-factory workflow path <name>`, `gc-factory workflow release` and `gc-factory workflow step [--usage] [--settle <path>]... [--free <branch>]... [--deliver <P> [--mark-ready]]`, each printing one JSON object (#256), and the ref namespace `refs/gc-factory/leftover/` for what an agent left in its worktree (#256).
- **New shipped file:** `scripts/workflows/batch.js`, whose `args` and result shape #229 defines. Its tests run a JavaScript harness under `node`; they skip where `node` is missing, except in CI, where they fail.
- **No new setting:** the operating notes have the fixed path `docs/OPERATING.md` (`config.OPERATING_NOTES_PATH`), never Tier A, and a change that imports, renames, deletes or symlinks it is Tier C. `CLAUDE.local.md` and `.mcp.json` join the fixed Tier C list (#265). `gc-factory upgrade` adds the file and the import (#265).
- **New refusal:** `tier merge`, `deliver` and the merge check's status post exit 2 from a checkout of the repo they act on; dry runs and read-only commands still run (#263).
- **Changed classification:** `docs/OPERATING.md` is Tier B, and a change that imports it elsewhere with an `@` line is Tier C (#265).
- **Changed roles:** the delivery manager becomes the judgement calls of the batch workflow (#230); the lead no longer creates a recurring check (#226).
- **Changed gate condition:** a rework skips a second review only when every commit since the review is a `test:` commit, and the wording-only exemption goes (#257, the owner's decision of 2026-12-16).
- **Decision records:** 0056, the driver stays on the owner's machine (this PR). 0057 replaces record 0022's recurring check and three quiet checks with the waiter (#226), and 0058 has the merge gate require the latest review to cover the head (#252). #257 adds one that supersedes record 0058 in part: the rework route holds only for test commits. #229 adds one: the batch workflow is JavaScript under `scripts/`, and rule 1 says so. #230 adds one that supersedes, in part, records 0005 (the delivery manager as a background session running a batch), 0012 (the `Closing:`, `Yours now:` and `Not yours:` messages) and 0048's rounds. Records 0059 and 0060 (task #262) cover the fewer-owner-merges epic. Each takes the next free number when its PR opens.
- **Dependency register:** #217 adds CC-17 to CC-21 for the Workflow-tool behaviours the script relies on, and #256 names its commands under CC-19; #224 adds CC-15; #226 adds one for the poller's reads if any is new; #265 adds an entry for the operating notes' import.

## Check against later phases

Phase 5 is the last phase in the plan. Three things outlast it:

- **Phase 3's evaluation** still doesn't run until its fixture is reworked (#22). The workflow makes a batch's steps checkable by its own harness, so the eval suite is no longer the only way to show the steps are followed.
- **#107** is revised against the workflow once #28 is released: the setting would choose how many workflow runs overlap, not how many delivery managers.
- **Deferred work due at this milestone** (`docs/DEFERRED_WORK.md`): the sandbox, silent entries, and the unattended retry mode and idle compaction. The milestone report gives each a status. The retry mode's question changes shape: a workflow that ends early returns its result, and a session that dies leaves its PRs as orphans for the next lead session.

## What the human and agents need first

- **`type -a gc-factory` in a workflow agent**, at the first live run of #256's commands: whether the plugin's `bin/` is on a workflow agent's PATH is still open (the owner's own launcher was found first), and every build and step agent runs `gc-factory workflow`.
- **No permission rule for the Workflow tool:** a start in auto mode, the mode this repo's lead runs in, raises no prompt (#217, CC-18). Whether a lead in the default permission mode is prompted is still open; #230's PR says so for projects that run that way.
- **Tier C merges by the owner:** #217 (PR #255), #219, #220, #257 and #230 (`needs-human`), #263 (`needs-human`), #265 and #266 (Tier C by their files), and #229, whose change to `CLAUDE.md` rule 1 is on the fixed Tier C list.
- **After #265, a release and this repo's upgrade:** a release so the gate classifies `docs/OPERATING.md` as Tier B, then this repo's upgrade PR, which adds the file and the import. In the owner's alpha-test project, that project's lead proposes moving its know-how into the operating notes after the same update.
- **Releases**, which the owner calls. Suggested: one after #225 and #226 merge, so the waiter and `deliver` reach both projects early, and one after #230, which the exit batch needs. Each is followed by `claude plugin marketplace update gc-factory`, `claude plugin update gc-factory@gc-factory` and a full restart of Claude Code.
- **Node.js** on the machine that runs the tests, for #229's harness. CI's runner has it.
- **The owner's decisions** on #24 and #28, at any time; nothing in this phase waits for them.

## First point the human can use something

- **#218** works from a checkout as soon as it merges: `uv run python tests/token_use.py --from <time> --until <time> --merged <n>` shows where a batch's tokens went.
- **#224**, after the next release and update: `gc-factory` in the owner's own terminal.
- **#256**, after its release: `gc-factory lead start` removes merged workflow branches instead of listing them as "not merged".
- **#226 and #225**, after the first suggested release: the lead stops waking every 15 minutes, and the owner can watch it wake only when they act; `gc-factory deliver <P> --dry-run` shows what delivery would do to any reviewed PR.

## Cost of failure

The statement in `CLAUDE.md` holds until #266 changes it (record 0059). Eight tasks sit on what "Matters" covers and carry `**Risk:** high`:

- **#225 `deliver`** merges PRs. It must use the gate's own functions and stop, never merge, when anything is unclear; a Tier C PR is only marked ready for the owner.
- **#226 `status --wait`** decides what wakes a model session. Only the owner's account's activity may wake it; another account's text is never printed or acted on.
- **#229 the batch workflow** decides which steps a task skips: a wrong branch could deliver a PR without its review.
- **#257 the gate's rework route** changes a merge gate condition: a pattern that matches too much would let an unreviewed rework merge.
- **#230 the switch-over** changes how every batch runs and what every judgement call reads.
- **#263 the checkout check** is the control the release review rests on: one that fires on the installed plugin stops every merge (loud), one that never fires lets checkout code merge again unseen (silent).
- **#265 the operating notes** change the gate's classification and what every agent reads; a gap that left the file Tier A, or let it pull in another file unseen (an import, a symlink, a rename), would put unreviewed instructions in every agent's context.
- **#266 the cost of failure** lowers how closely the owner reviews the code that enforces the limits; a statement that let a widening change through would loosen a limit.

#256 is not high risk: its `step --deliver` runs `deliver` only at a stage the queue says is ready, and the gate still checks the head's review after it; its worktree commands never remove a dirty or locked worktree and never force.

Once #266 merges, gate tasks are `needs-human` only when they widen what agents may merge or decide, or change code that does its harm when it runs from a checkout, before any release: the checkout check itself, how `gc-factory usage` handles the login token, and what `gc-factory protect` writes to GitHub without `--dry-run` (record 0059). Other control code is reviewed at the release. The `**Risk:** high` lines above stay on the tasks.

None of these tasks loosens a limit on its own: merges still go through `gc-factory tier merge`, Tier C still waits for the owner, and nothing in this phase starts a session from outside the owner's machine. #266 moves where control code is reviewed, which the owner confirms by merging it, and #263 and #265 are Tier C or `needs-human` for the same reason.

## Decisions to confirm later

- **No session started by a GitHub event, a schedule, a routine or a GitHub Action** (record 0056; the owner's direction, recorded as a decision). Undo: a new record superseding 0056, and new tasks for findings T-C and T-D.
- **The lead runs the workflow; the delivery manager becomes its judgement calls.** #217 showed the lead stays free while a workflow runs. A background delivery manager that runs the workflow is no longer a fallback, because a background subagent has no Workflow tool. Undo: revise #230.
- **The script ships as a file the lead runs by path** (`scripts/workflows/batch.js`, found with `gc-factory workflow path batch`): a plugin's `workflows/` folder registers nothing (#217). The plugin's own folder as a `scriptPath` is confirmed at the first live run (CC-21); if it is refused, the lead passes the script inline. Undo: a registered name, if Claude Code adds one.
- **Each test author and worker checks and releases its own worktree** (`gc-factory workflow release`, #256), and the delivery step settles the task's worktrees, rather than a checking agent after every agent. An agent start costs about 35,000 to 40,000 tokens of context, so a checker after each build agent would add two or three starts per task, a large share of the exit target. The script restarts an agent whose release reports work left, once. Undo: add a step agent after each build agent in #229.
- **What an agent left is saved as a commit** under `refs/gc-factory/leftover/`, because a restarted agent in a new worktree can't run git in, and may not be able to read, its predecessor's worktree. Undo: #256's `release` and `settle`.
- **The step agent runs on Haiku at low effort**, since it only runs a command and returns its JSON; with no `model`, a workflow agent with no type runs the lead's own model. Undo: one option in #229.
- **A workflow cut off by the end of its session is not resumed**: the next session starts a new run with the open PRs and branches as carried items, and the workflow frees each branch first (`step --free`). `resumeFromRunId` restarts a cut-off agent from the beginning while its worktree may still hold the branch. Undo: #230's lead rule.
- **The workflow commands are a task of their own (#256)**, not part of #229, so `lead start` stops misreporting workflow branches before the script exists, and #229 stays one reviewable PR.
- **The batch workflow stays under `scripts/`**, with rule 1 extended to it in #229, rather than a new top-level folder, which would also need the size rule's source list (in `.factory/config.toml`) and rule 2 changed. The owner asked that rule 1 not change for JavaScript until the live run showed it earns it; #217 showed the route works, and the owner merges #229. Undo: move the file and revert the rule's wording.
- **An escalated task leaves the workflow and becomes the lead's**, handled by the rules for orphan PRs; it rejoins a later workflow run as an item with a starting stage. Undo: let the script wait for the lead, which costs a blocked pipeline.
- **The waiter wakes the lead only on the owner's account's activity**, and agents' own headed comments don't count unless they hold a **Needs human:** item. Undo: a flag in #226's command.
- **The poll interval defaults to 5 minutes**, a flag and not a config key (NFR-5: no option most projects don't need). Undo: a flag default.
- **`deliver` stops at every judgement point**, and a Tier C PR needs a second call with `--mark-ready`, so that marking ready is always a decision.
- **The exit target is a third fewer orchestration tokens per merged PR** than Phase 4B's batches 25 to 33, weighted as `docs/FACTORY_ANALYSIS.md` weights them. A smaller saving is reported, not a failed exit: the measure is new and the baseline window is small.
- **#107 is revised later and excused from the exit**, and **#88 runs after #224**.
- **Fewer owner merges** (the entries in records 0059 and 0060), and that the epic is in Phase 5 rather than a new phase.
- **No epic issues**, as in Phase 4B.
- **#230 is `needs-human`**: it is the phase's main change to the method, so the owner reads it before it merges.
- **Two suggested releases**, the owner's to call. The owner called the first, 0.4.0, on 2026-12-16, before #263, so that the installed copy carries `gc-factory deliver` before `gc-factory` refuses to merge from a checkout. After it merges the owner runs `claude plugin marketplace update gc-factory` and `claude plugin update gc-factory@gc-factory`, quits Claude Code fully and starts it again in both projects, and checks that `gc-factory version` prints `0.4.0`; the lead then opens this repo's method upgrade PR (`gc-factory upgrade`, Tier C), which the owner merges.
