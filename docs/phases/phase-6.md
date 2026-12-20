# Phase 6 design: a simpler factory

Phase 6 makes the factory simpler in two places: the rules agents follow, and the steps the owner takes to set up a new project. On 2026-12-20 the owner found the factory had become very risk averse and slow. Rules have been added after each real defect and none has been taken away, and Phase 5 missed its target for orchestration tokens per merged PR (the tokens the lead, the delivery manager and the workflow's step agents spend for each merged PR, weighted by price; lower is better): 703,325 and then 451,750, against about 394,600. The owner decided the same day to design and build this phase before Phase 5's milestone report is signed off, with anything that depends on the open driver question held until the owner answers it at that sign-off (Phase Log #370).

## Proposed plan entry

Draft PR #371 (Phase 5's report) rewrites the plan's Phase 6 entry, so this design's PR leaves `docs/PROJECT_PLAN.md` alone. Once #371 merges, the lead carries the text below into the plan, replacing that entry's heading, Why, First items and Status, and keeping its Open question until the owner answers it.

> ### Phase 6: A simpler factory
>
> - **Why:** the owner found the factory very risk averse and slow (2026-12-20): rules were added after each defect and none was taken away, and Phase 5 missed its token target. The first-time setup still leaves the owner a checklist done by hand (#88). The phase weighs every rule against the cost of failure, cuts the ones that guard only against cheap failures, and cuts the owner's setup steps to the fewest the limits allow.
> - **Design constraint:** the five core controls stay: merging only through `gc-factory tier merge`, the fixed Tier C list, trusting only the owner's login, the login token's handling, and no third-party content. A cut that loosens a limit agents work under goes to the owner as a question before it is built. Phase 4B's constraint holds: no instruction bloat.
> - **Epics and order:** (1) fewer rules and a cheaper batch: the rules review (#373), then the cut PRs it proposes, filed by the architect once it merges, and one step agent fewer per task (#378, blocked on the driver question); (2) the first-time setup: a first test written at setup (#375), the owner's answer on the settings file (#376), then the two-form setup and two-step handover (#377), after the review; (3) goals and judgement: the judgement principle and the lead's own waivers (#374, recommendations 2 and 7 of #89, agreed), then the owner's decisions on #89's other recommendations, with the review's evidence; (4) tagged releases (#358, #359), filed only until the owner says build.
> - **Design:** `docs/phases/phase-6.md`.
> - **Exit:** #373 is merged, and every cut it recommends is merged or declined by the owner; #374, #375 and #377 are merged; the owner has decided #89's open recommendations and the chosen ones are merged; #378 is merged, or closed by the owner's answer to the driver question; the words the roles read (`tests/word_counts.py`, all roles together) are at least a fifth below this design's 16,418; in an empty scratch repository, `/gc-factory:factory-init` with the default answers leaves the owner only "merge the setup PR, then run `/gc-factory:lead-start`" (and applying the settings, if the owner answers B on #376), and the setup PR passes its merge check; `tests/token_use.py` reports Phase 6's batches beside Phase 5's, against the target of about 394,600; the tests and CI pass. #358 and #359 are outside the exit until the owner says build; #24 stays parked.
> - **Milestone demo:** read `docs/RULES_REVIEW.md` and its outcomes; `uv run python tests/word_counts.py --base <this design's merge commit>`; `/gc-factory:factory-init` in an empty scratch repository, counting the questions and the steps left; `/gc-factory:lead-start` there, which reports the setup check and starts the architect; `tests/token_use.py` over Phase 6's batches. The steps are in the design.
> - **Status:** designed (2026-12-20).

## Approach

**The review comes first, and decides most of the phase.** The owner widened #88 on 2026-12-20: part 1 reviews every rule agents follow, and part 2 the owner's first-time setup, with part 1 first because its cuts may change part 2. The cuts can't be specified until the review has weighed each rule, so this design files the review (#373) as one task and leaves the cut PRs to be filed from it. #373 writes `docs/RULES_REVIEW.md`: one row per rule (the same rule in several homes is one row), with the failure it prevents, whether "Cost of failure" calls that failure cheap or one that matters, whether it has ever caught a defect, and what it costs, then the cuts grouped into the fewest PRs that fit the size limit, the owner's questions, and the evidence for #89's open recommendations. It runs on Opus. When it merges, the lead starts the architect again, which files the cut PRs as tasks (grouped by rule, because a rule changes in one PR across all its homes) and puts the owner's questions in one `needs-human` issue: every loosening of a limit agents work under, and #89's open recommendations. The owner answers them together.

**What runs beside the review.** Three tasks don't wait for it, because no likely cut changes them:

- *#374, the judgement principle and the lead's own waivers.* The owner agreed #89's recommendations 2 and 7 on 2026-12-05. Recommendation 2 is the yardstick the review applies ("a rule earns its place when the failure it prevents is one the cost-of-failure statement says matters, or can't be undone"), so its decision record should exist when the review's cuts are filed. Recommendation 7 lets the lead skip a process step that doesn't fit without waiting for the owner, which is part of the slowness the owner reported. It lets the lead decide what today needs the owner, so it goes to the owner as its own PR (`needs-human`).
- *#375, a first test at setup.* With no tests, pytest exits with code 5 and the merge check fails, so agents can merge nothing in a new project until a task adds a test. `gc-factory init` writes one small, real test instead. Treating exit code 5 as a pass was the other option in #88; it would let a project whose tests stop being collected pass silently, a looser default for the owner to decide, so this design doesn't take it.
- *#376, the owner's answer on the settings file.* Whether `factory-init` may write `.claude/settings.json` into the setup PR, after asking the owner in the chat. #88 requires this to be the owner's question before anything is built. The recommendation is yes.

**Then the setup handover (#377),** after the review, #375 and the owner's answer: the setting questions in one form and the offers in another, `gc-factory lead start` printing the doctor's offline failures as `setup:` lines so the owner runs one command after the merge, and a handover that names only the steps the owner must take and warns of Claude Code's "expensive workflow" notice at the first batch. It has no `agent-ready` label yet: the architect revises its Details from the review and adds the label when it does.

**The driver question.** Whether batches stay a workflow script or move to a Python driver is the owner's, at Phase 5's sign-off; the report recommends keeping the workflow and measuring again. One task depends on it: #378 makes a task's first build agent take the usage reading, so a task that needs no rework starts one step agent instead of two. It is option A's first cut, labelled `blocked`; on answer A the label comes off, on answer B it closes. The review's rows for `batch.js` judge rules that carry over to any driver, so the review itself doesn't wait.

**Tagged releases (#358, #359)** stay filed only, on the owner's word of 2026-12-20, outside the exit until the owner says build.

**Releases in this phase.** This repo runs the plugin installed in the owner's user scope, so a cut reaches no agent until a release and the owner's update. The lead proposes a release once the first cut PRs and #374 have merged, so the next batches run on the simpler rules and the milestone's token measure reflects them.

## Demo

On the owner's machine, with the plugin updated to the release that carries the phase's work:

1. Open `docs/RULES_REVIEW.md`. Each rule has its failure, class, record and cost; each cut names the PR that made it or the owner's "no"; the five core controls are marked kept.
2. `uv run python tests/word_counts.py --base <this design's merge commit>` prints each role's count against this design's, and the total at least a fifth below 16,418.
3. In an empty scratch GitHub repository the owner has created, run `/gc-factory:factory-init` and accept the defaults. The setting questions come as one form and the offers as another; the handover lists "merge the setup PR, then run `/gc-factory:lead-start`" (plus applying the settings on answer B). The setup PR holds `tests/test_project.py` (and `.claude/settings.json` on answer A), and its merge check passes.
4. After the merge, `/gc-factory:lead-start` in the scratch repository prints no `setup:` line and starts the architect. Remove a deny rule from `.claude/settings.json` and run `gc-factory lead start` again: it prints a `setup: settings snippet: ...` line.
5. In this repo, `gc-factory log show` has a `Waived:` note if the lead waived a step, and the milestone report lists it.
6. `uv run python tests/token_use.py --from <first batch start> --until <last batch end> --merged <PRs>` prints Phase 6's orchestration tokens per merged PR beside Phase 5's 451,750, against about 394,600.

## Epics

1. **Fewer rules and a cheaper batch.** #373 the rules review (Opus); the cut PRs it proposes, filed after it merges; #378 the first build agent takes the usage reading (`blocked` on the driver question). Parent issue: #88 (part 1). *Demo:* steps 1, 2 and 6.
2. **The first-time setup.** #375 `init` writes a first test; #376 the owner's answer on the settings file (`needs-human`); #377 two forms, the setup check in `lead start`, and a two-step handover (after #373, #375 and #376). Parent issue: #88 (part 2). *Demo:* steps 3 and 4.
3. **Goals and judgement.** #374 the judgement principle and the lead's own waivers (`needs-human`, the owner merges it); then the owner's decisions on #89's recommendations 1, 3, 4, 5, 6 and 8, asked with the review's questions, and a task for each one chosen. Parent issue: #89. *Demo:* step 5.
4. **Tagged releases.** #358 and #359, on hold until the owner says build. No parent issue while they are on hold.

## Task graph

```
#372 this design
 ├─ #373 rules review (Opus) ──┬─ cut PRs (filed from #373) ── release
 │                             ├─ owner's questions issue (loosenings + #89's open ones)
 │                             └─────────────┐
 ├─ #374 principle + waivers (needs-human)   │
 ├─ #375 first test at setup ────────────────┼─ #377 setup forms, lead start check, handover
 ├─ #376 settings file? (owner) ─────────────┘
 ├─ #378 usage from the first build agent (blocked: driver question)
 └─ #358, #359 tagged releases (on hold)
```

**First batch:** #373, #374 and #375. They share no file: #373 writes only `docs/RULES_REVIEW.md` and a narrative entry; #374 changes `templates/docs/AUTOMATION.md` §3, `skills/lead-start` and `skills/lead-milestone`; #375 changes `scripts/gc_factory/setup.py`, a new template, and one bullet each in `skills/factory-init` and `docs/ADOPTION.md`.

**Shared files later.** #377 changes `skills/factory-init/SKILL.md` after #375 and `skills/lead-start/SKILL.md` after #374, by its dependencies or by merge order. #378 and #374 both touch `templates/docs/AUTOMATION.md`, in different sections (§5.3 and §3); the second to merge rebases. The cut PRs will touch most briefs, skills and the method: the architect orders them after #374 where they share its files, and marks which can run together.

## Contract changes and decision records

- **Records.** 0069 (a rule earns its place by the cost of failure) and 0070 (the lead waives a process step itself, superseding 0021), both in #374; 0071 (`factory-init` writes the settings file at setup, amending 0027), in #377 only on answer A. These numbers are reserved here, so parallel PRs don't take the same one (`docs/REVIEW.md`). The cut PRs may supersede other records; the architect names each when filing them.
- **Interfaces.** `setup.has_tests(root) -> bool` and a `first_test` parameter on `setup.file_map` (#375); `lead.setup_failures(root) -> list[str]` and the `setup:` lines `gc-factory lead start` prints (#377); the batch workflow's `TEST_AUTHOR` and `WORKER` answers gain an optional `usage` and the status `paused` (#378).
- **Register.** #377 adds an entry for `AskUserQuestion` taking several questions in one call, with `multiSelect`.
- **New document.** `docs/RULES_REVIEW.md` (#373), a review like `docs/PHASE_5_FINDINGS.md`.

## Check against later phases

No phase after 6 is planned. Three things this phase should not close off:

- **Tagged releases (#358, #359).** They change how a release reaches projects and one line of "Cost of failure". A cut must not drop the release review of control code (`tests/release_review.py`, record 0059), which they rely on, without the owner's answer.
- **The evaluation suite** (deferred, `docs/DEFERRED_WORK.md`). Its cases grade refusing unsafe merges and leaving the owner's decisions to the owner. A cut that removes a behaviour a case grades names the case in its PR, so the rework the suite already needs covers it.
- **A Python driver**, if the owner chooses it. The review's rows for `batch.js` judge rules any driver would carry, and #378 is the only task tied to the workflow's step agents.

## What the human and agents need first

- **The owner:** answer #376 (A or B) at any time; answer the driver question at Phase 5's sign-off, which unblocks or closes #378; after #373 merges, answer one issue holding the review's loosenings and #89's open recommendations; call a release once the first cut PRs and #374 have merged, then update the installed plugin and restart Claude Code; for the demo, create one empty scratch repository on GitHub (agents don't create repositories).
- **Agents:** nothing new. No credentials, cloud set-up, CI job or allow-list entry. #378's tests need `node`, as the batch workflow's tests do.

## First point the human can use something

`docs/RULES_REVIEW.md`, from the first batch: the owner reads it and answers its questions, which sets the rest of the phase. After the first release, the lead's waivers show in the Phase Log, and `factory-init` in a scratch repository writes a first test.

## Cost of failure

No difference from the statement in `CLAUDE.md`, which Phase 5's report confirms for this phase. High-risk tasks: #373 (Opus: the owner's loosenings and every cut come from it) and #374 (it lets the lead decide what needs the owner today, so the owner merges it). The owner merges #374 (`needs-human`), #377 if the answer on #376 is A (it changes who writes the permission settings), and any cut PR that loosens a limit agents work under, lets agents merge or decide what they can't today, or touches a fixed Tier C name (`CLAUDE.md` in any folder, `docs/AUTOMATION.md`, `.claude/`, `.github/`, `.factory/`). The other tasks here are Tier B by their files.

## Decisions to confirm later

- **The goal, exit criterion and demo above,** proposed for the plan once #371 merges. The exit's word-count target (a fifth fewer) is this design's estimate of what the review should find; the token figure is reported against its target, not required, because the driver answer decides most of it. Undo: the owner rewrites the plan entry.
- **The review is an agent task that writes a document,** and the architect files the cuts from it, rather than this design doing the review. It keeps the design short and puts the reading on one Opus agent. Undo: the architect does it in a revision of this design.
- **#88 and #89 are the parent issues** for epics 1 and 2 and epic 3, with a checklist appended to each; the releases epic has none while on hold. Undo: file separate epic issues.
- **#374 builds #89's recommendations 2 and 7 ahead of the rest,** where the proposal said they would be built together, because the review applies recommendation 2 and the waivers cut waiting now. Undo: hold #374 until #89 is decided.
- **A first test at setup, not exit code 5 accepted (#375),** because it loosens nothing. Undo: delete the template, and the owner decides the exit-code option.
- **#377 waits for the review,** as the owner asked for part 1 first, and has no `agent-ready` label until the architect revises it; #375 doesn't wait, because no cut changes it. Undo: label #377 now.
- **#378's mechanism** (the first build agent takes the usage reading; a lowered limit holds later starts but not the agent that read it), from PR #259's follow-up. Undo: a step agent per task, as today.
- **Record numbers 0069 to 0071 reserved** for #374 and #377. Undo: renumber.
