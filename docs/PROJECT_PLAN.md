# gc-factory: plan

Phases 0 to 3 follow the owner's extraction brief: extract faithfully first, then package, then evaluate. Phases 4 and 5 make the plugin simpler and more automatic: the owner wants it simple and opinionated, covering what most projects need rather than every case. Phase 4B, between them, applies what the first project built with the factory taught. Phase 6, the current phase, makes the factory simpler: fewer rules, each weighed against the cost of failure, and fewer steps for the owner when setting up a project. Each phase ends in a milestone the owner reviews. Tasks are GitHub issues in this repo, with a milestone for each phase.

## Requirements

### Functional

- FR-1: every rule of the source project's factory is generalised, made optional, or listed as product-specific in `docs/EXTRACTION_MAP.md`.
- FR-2: the scripts read every project value from `.factory/config.toml`, with strict defaults.
- FR-3: tasks are GitHub issues, and their status is worked out from GitHub (labels, branches and PRs) rather than stored on a Project board or in a file.
- FR-4: `factory-init` takes a fresh repository to a configured project, with one command plus the human's settings step. Its defaults are uv, Ruff and pytest, with a CI workflow whose jobs are the required checks.
- FR-5: `factory-doctor` checks the setup and offers an upgrade when the method's version is behind the plugin's.
- FR-6: `claude plugin eval` runs a suite against the plugin and a no-plugin baseline.

### Non-functional

- NFR-1: the scripts use the Python standard library only.
- NFR-2: nothing from the source project's live data, eval snapshots or article text enters this repo.
- NFR-3: `usage` never prints or saves the login token, and fails open.
- NFR-4: anything agents must not change themselves stays owned by the human: Tier C project files and a settings snippet the human applies. The snippet denies the direct routes past `gc-factory tier merge` (`gh pr merge`, a `gh api` call that names a merge, a push to the default branch); an allowed command that runs another command can still reach the default branch. Branch protection would close the push routes once agents are on an account that isn't an admin, but not a merge through the API, which the ruleset allows with no approvals; an admin bypass doesn't hold agents at all, because they act as the owner's account ([0039](decisions/0039-branch-protection-with-an-admin-bypass.md), [0053](decisions/0053-what-protection-without-a-bypass-closes.md), `docs/DEFERRED_WORK.md`).
- NFR-5: one way to do each thing. A feature earns its place by what most projects need; rare cases go to `docs/DEFERRED_WORK.md`, not into options. A setup choice is kept only where common projects differ in what a fixed way would cost them or risk, such as where checks run (a private repository pays for GitHub's minutes) or how much work runs in parallel; each has one recommended default, which `factory-init` proposes and the owner can accept without reading further.

## Phases

### Phase 0: Survey

- Read the source project's factory and write the extraction map.
- **Exit:** the map sorts every file and section, lists every hard-coded value and the open questions.
- **Milestone demo:** read `docs/EXTRACTION_MAP.md`.
- **Status:** done (PR #1).

### Phase 1: Extract

- Epics: the scripts and their tests; the briefs and skills; the templates; this repo's documents and history.
- **Exit:** tests pass; a grep for the source project's names finds only the case study, decision records' evidence links, README credits and config examples; this repo's docs follow the convention.
- **Milestone demo:** run `uv run pytest -q`, then `bin/gc-factory help`.
- **Status:** done (PR #2).

### Phase 2: Package

- Epics: the manifest and layout; `factory-init`; `factory-doctor`; installing into a scratch repo; adopting the factory in this repo.
- **Exit:** a fresh empty repo goes from `factory-init` to a configured project in either mode, and `factory-doctor` reports green.
- **Milestone demo:** in an empty repo, run `claude --plugin-dir <this repo>`, then `/gc-factory:factory-init`, then `/gc-factory:factory-doctor`.
- **Status:** done (PR #3).

### Phase 3: Evaluate

- Epics: the fixture project; cases and graders; the first run against the baseline.
- **Exit:** `claude plugin eval` runs the suite against the plugin and the baseline, and `evals/RESULTS.md` records the first run.
- **Milestone demo:** read `evals/RESULTS.md`; run the smallest set with `claude plugin eval . --tag smoke --scaffold --allow-tools Write Edit --runs 1 --no-publish`.
- **Status:** stopped after the first run, which is recorded. The full suite and a second fixture without the convention are deferred work (`docs/DEFERRED_WORK.md`), with what each needs before it runs: the fixture still uses the `backlog` tracking mode and other setup Phase 4 removed, so the suite needs reworking first.

### Phase 4: Simplify and set defaults

- **Why:** the plugin carries the first project's full machinery: two tracking modes, a Project board, pattern rules for one cloud's Terraform, and an intricate overlap between batches. A review on 2026-11-30 measured each feature against what most projects need, and the owner decided what goes and what stays.
- **Epics and order:**
  1. Tasks as GitHub issues, with status worked out from GitHub and no Project board (PR #17). Then the owner refreshed the pinned plugin that then ran this repo, so the factory here could run without a board, and this repo moved to issues (#23), before the `backlog` mode it used was removed (#27).
  2. The merge gate: every infrastructure file is Tier C, and one list of CI checks (PR #15).
  3. The lead: no context counter (#28, on hold at the owner's request). Fewer labels, and a shorter method document (#29). Up to two delivery managers, overlapping at Closing, stay as they are; Phase 4B makes that a setup choice (#107).
  4. uv, Ruff and pytest as the plugin's defaults, with a CI workflow template (#30), after this repo adopts Ruff's current defaults (#26).
  5. Tighter permission rules, after the tracking change, because the lead's GitHub reads change shape with it (#31).
  6. Two hotfixes at the owner's request: the merge gate reads its rules only from the branch GitHub reports as the default, and stops when it can't read them (#79); agents push task branches without the owner, through plain push forms in the briefs and an auto-mode exception `factory-init` offers (#77).
  7. Autonomy settings for low-risk projects, at the owner's request for an alpha test on a new project with no oversight: owner-set switches in the Tier C config, off by default. The lead resumes after the weekly usage reset (`[limits] weekly_resume`, task 83, PR #86); agents merge the milestone report (`[milestones] sign_off`, task 84); and agents merge changes to check configuration, `.gitignore` and `Dockerfile`, with every CI workflow kept Tier C by the owner's decision (`[tiers] early_project`, task 85; tasks 84 and 85 in PR #87). Records 0040 to 0042. Built before Phase 4B's tasks and before the Phase 4 report merged.
- **Design for the remaining work:** `docs/phases/phase-4.md`.
- **Kept on purpose:** usage pacing (`gc-factory usage`), the merge gate's core, the Tier C rules, the test-change report, the PR queue, the size limit, the optional evaluation step, the five roles, and the overlap between batches (up to two delivery managers, overlapping at Closing).
- **Exit:** one tracking mode; `factory-init` takes a fresh repository to a green `factory-doctor` with the uv defaults and the CI template; the settings snippet has no broad `gh api` allow rule and denies the merge endpoint; the tests and CI pass.
- **Milestone demo:** in an empty repo, run `claude --plugin-dir <this repo>`, then `/gc-factory:factory-init` and `/gc-factory:factory-doctor`; in this repo, run `gc-factory board show` to see task status read from issues and PRs; in an agent session with the snippet applied, see `gh api` refused on a PR's merge endpoint.
- **Status:** done (2026-12-01; [milestone report](milestones/phase-4.md)). The hotfixes #77 (PR #81) and #79 (PR #82) and the autonomy settings (PRs #86 and #87) merged before the report. Carried forward: #28, on hold; GitHub settings (#70), moved to Phase 4B by the owner; its design stays in `docs/phases/phase-4.md`.

### Phase 4B: Lessons from the first project

- **Why:** the first alpha-test project ran the factory for several days with every autonomy setting on, and an analysis of that run (with `docs/FACTORY_ANALYSIS.md`) found frictions rooted in the plugin's own defaults. CI on GitHub Actions for every push used up a private account's included minutes and stopped every merge; agents' worktrees were left behind for the owner to clear; agents a delivery manager starts run in the foreground, so one long task stalls a batch; and parallel PRs collided on the narrative file. The owner decided each change on 2026-12-05. It comes before Phase 5, because Phase 5 would capture the delivery manager's loop as a script, and this phase changes that loop.
- **Design constraint:** no instruction bloat. A new option goes to a setup question stored in config, then a `gc-factory` command that reads it, and only as a last resort into a brief or `CLAUDE.md`. Each PR shows the change in each role's word count, computed against the default branch (#95, #167). The setup choices it adds (where checks run, how much work runs in parallel) follow NFR-5's rule for them.
- **Epics and order:**
  1. Phase names the scripts can read: `gc-factory phase`, the Phase Log, milestones and the design file accept a name such as `4B` (#114). First, and merged before the Phase 4 report (PR #80), so that the current phase is 4B once Phase 4 is done. Every other task waits for it.
  2. The design constraint (#95), then narrative entries as one file per PR, folded at each milestone (#106), straight after it, because most of this phase's PRs add a narrative entry.
  3. The merge gate's text parsing (#96), before the gate's other changes.
  4. GitHub settings: `factory-init` offers branch protection and automatic deletion of merged branches through `gc-factory protect` (#70; record 0039; design in `docs/phases/phase-4.md`), then `factory-init` on an existing Python project keeps its own CI workflow (#78). This repo turns protection on through a one-line Tier C config PR after #70 merges and the owner updates the installed plugin.
  5. Where checks run, as a setup choice with local checks and a nightly GitHub run as the recommended default: the decision and the settings rule (#97), the gate (#98), `gc-factory checks` (#99), the CI templates (#100, after #78), the setup question (#101, after #70 and #78) and the nightly result (#102). Local mode is offered only once the gate can trust a local result.
  6. Agents leave their worktrees clean, and the owner gets one command for leftovers (#103).
  7. Nested agents that block: an investigation (#104), then long work kept out of a delivery manager's rounds and a time limit on every test (#105).
  8. The degree of parallel work as a setup choice, with today's behaviour as the default (#107, after #28, which the owner holds).
  9. Watching long-running jobs with a script: an investigation (#108), then `gc-factory watch` (#109).
  10. A change to a setting the owner chose is a question in its own PR (#110).
  11. The analysis guide's sources (#111), then a register of the plugin's assumptions about Claude Code, GitHub and the Anthropic account, and how each is checked (#94).
  12. Commands run from config are read from the default branch: an investigation of how `lead start` runs `setup_command` from the main checkout's working copy, and its fix (#113).
  13. From the Phase 4 milestone: the 0.2.0 release, and this repo running the factory from the installed plugin, the same copy the alpha-test project uses (#127), at once, so the owner's update after batch 2 brings it; `tier classify` prints every PR's size (#128); and three process changes: the size limit counts what a reviewer reads (#129), one block on working under the harness in four briefs (#130), and no second review after a rework that applies the reviewer's own wording to a document that states no rule (#131); and the usage thresholds read from the default branch, so an uncommitted edit can't turn pacing off (#132, moved here from Phase 5 by the owner).
  14. The known-risks document, at the owner's request: this repo's `docs/RISKS.md` (#151), then shipping it to projects, with accepted risks noted in the Phase Log by `gc-factory log note --risk` and gathered into the document at each milestone (#161; record 0051).
- **Design:** `docs/phases/phase-4B.md`.
- **Exit:** the tasks above are merged or closed by an investigation's result, except #107 while the owner holds #28; `factory-init` on a fresh private repository offers local checks by default and reaches a green `factory-doctor`; this repo's default branch is protected; the tests and CI pass.
- **Milestone demo:** in this repo: `gc-factory phase` prints `4B`; `gc-factory init` in an empty scratch directory writes local checks by default, with the nightly CI template; `gc-factory checks <an open PR>` waits for its GitHub checks and reports them; `gc-factory doctor` shows the merge check and branch protection `ok`; `gc-factory tier classify` on this repo's branch-protection config PR marks it a settings question; `tests/word_counts.py` prints a larger count for a brief that has grown; the milestone PR folds the phase's narrative entry files with `gc-factory narrative fold`; `gc-factory version` prints `0.2.0` or later; `gc-factory tier classify` prints a PR's size; `gc-factory usage` reads its thresholds from the default branch. The steps and what each shows are in the design.
- **Status:** done (2026-12-14; [milestone report](milestones/phase-4B.md)). Carried forward: #107, waiting on #28; #28, on hold; #24, the owner's decision.

### Phase 5: Automate the loop

- **Why:** the delivery manager's batch loop is a 2,700-word brief a model follows through every step of every task, and the lead wakes every 15 minutes whether or not anything changed. Most of those tokens go on steps that need no judgement. A workflow script would take each task through the same steps in order and call a model only for the work and the judgement calls, which keep work moving and catch the edge cases; a local poller would wake the lead only when the owner acts.
- **Design constraint:** the driver stays on the owner's machine. No session is started by a GitHub event, a schedule, a routine or a GitHub Action, and only the owner's account's activity wakes a model ([0056](decisions/0056-the-driver-stays-on-the-owners-machine.md), the owner's direction of 2026-12-15). Phase 4B's constraint holds: no instruction bloat.
- **Epics and order:**
  1. The first batch, from the Phase 4B milestone report: the PR queue keeps its review stage after a rebase (#219); the size before a push (#220); `gc-factory watch` follow-ups (#221); the reviewers' failure patterns (#222); a launcher so the owner can run `gc-factory` in their own terminal (#224).
  2. Scripted delivery: a live run of the Workflow tool from the lead's session (#217), beside the first batch; `gc-factory deliver`, delivery as one command (#225); the `gc-factory workflow` commands (#256); the merge gate's check that the review covers the head (#252), with no exception for a rework of test commits (#332, which retired the one #257 and #272 added); the batch workflow script (#229); then the switch-over, where the lead runs each batch with it and the delivery manager's brief keeps only its judgement calls (#230); then batch 11's follow-ups, before the exit batch: the script's routing (#287), leftover refs (#286, #293) and the text that still describes the old flow (#289); then batch 15's notes on the gate's test-only rework route, before the 0.5.0 release (#300); then batch 19's follow-ups, before the milestone: worktrees of merged work removed and `release` working in its own agent's worktree (#312), the rework route's remaining alias, decorator and bracket forms (#318), and how the plugin hands the batch workflow to the Workflow tool: a named plugin workflow, `gc-factory:batch`, with a scratch-folder copy as fallback (#319, merged as PR #326).
  3. A local driver: `gc-factory status --wait` replaces the recurring status check (#226); before the exit batch, it wakes on a **Needs human:** item only, not a mention (#285), and reports a hung workflow agent (#288); then batch 15's notes on the workflow and the waiter, before the 0.5.0 release (#299).
  4. Measuring: orchestration tokens per merged PR from session transcripts (#218).
  5. Carried from earlier phases, as the owner decided on 2026-12-19: the lead rewrites its handoff note, a short statement of the work in flight, at every batch start and close, and the context counter goes (#28); the project's priority as a setup question, more parallel work (today's behaviour and the default) or more regular milestone check-ins, with one batch run at a time and smaller batches and phases, which `gc-factory pace` prints (#107). The marketplace listing (#24) is parked: it stays open, outside any phase's exit, until the owner takes it up. The setup review (#88) and goals and judgement (#89) moved to Phase 6.
  6. Fewer owner merges, without loosening a control (records 0059 and 0060): `gc-factory` refuses to merge from a checkout (#263), a release review summary (#264), the operating notes (#265), and the cost of failure moving control-code review to the release (#266, after #263 and #264).
- **Design:** `docs/phases/phase-5.md`. Findings: `docs/PHASE_5_FINDINGS.md`.
- **Exit:** the tasks above are merged or closed by an investigation's result, except the parked #24; on the owner's machine, with the plugin updated to the release that carries #230, one batch of at least three tasks runs end to end as the batch workflow the lead starts, each task merged through `gc-factory tier merge`, marked ready for the owner, or escalated with its reason; the lead runs no recurring status check during it and is woken only by the poller, the workflow's end or the owner; `tests/token_use.py` reports that batch's orchestration tokens per merged PR beside Phase 4B's batches 25 to 33, with a target of a third fewer; the tests and CI pass.
- **Milestone demo:** in this repo: `gc-factory version` prints the release; in the owner's terminal, `gc-factory status --since <an hour ago> --wait --every 1 --idle-after 3m` exits idle, and started again, exits within about a minute of the owner's comment on a PR; `gc-factory deliver <a reviewed PR> --dry-run` shows what it would do; `/gc-factory:lead-start` starts the batch workflow, `/workflows` shows its stages, and `CronList` shows no recurring check; the batch report comes from the workflow's result; `tests/token_use.py` prints the figures against the baseline; `wc -w agents/delivery-manager.md` is well under 2,739; `gc-factory pace` prints this repo's priority, parallel work, with up to two runs at once; `gc-factory lead context` is refused as an unknown command. The steps are in the design.
- **Status:** done (2026-12-20; [milestone report](milestones/phase-5.md)). Every task has merged, and release 0.6.0 (PR #364) carries all but PRs #365 (#314) and #368 (#366), which release 0.7.0 carries. The orchestration-token target was not met, and the owner kept the batch workflow at sign-off. Carried forward: #24, parked.

### Phase 6: A simpler factory

- **Why:** the owner found the factory very risk averse and slow (2026-12-20): rules were added after each defect and none was taken away, and Phase 5 missed its token target. The first-time setup still leaves the owner a checklist done by hand (#88). The phase weighs every rule against the cost of failure, cuts the ones that guard only against cheap failures, and cuts the owner's setup steps to the fewest the limits allow.
- **Design constraint:** the five core controls stay: merging only through `gc-factory tier merge`, the fixed Tier C list, trusting only the owner's login, the login token's handling, and no third-party content. A cut that loosens a limit agents work under goes to the owner as a question before it is built. Phase 4B's constraint holds: no instruction bloat.
- **Batches stay a workflow.** At Phase 5's sign-off (2026-12-20) the owner took the report's recommendation: batches keep running as the batch workflow rather than move to a Python driver, and orchestration tokens per merged PR (the lead's, the delivery manager's and the step agents' tokens, each weighted by its price relative to fresh input; lower is better) are measured again over Phase 6's batches, against about 394,600. Phase 5 gave 748,268 over batches 19 to 22 and 451,750 over batches 23 to 30 ([milestone report](milestones/phase-5.md)). The owner also accepted again Phase 5's rate of agent merges needing a later fix (at least 6 of 53, against a target of at most 1 in 10), because every fix merged before a project ran the code.
- **Epics and order:** (1) fewer rules and a cheaper batch: the rules review (#373), then its cuts in four PRs (#385 to #388), two more on the owner's answers (#391, #392), and one step agent fewer per task (#378); (2) the first-time setup: a first test written at setup (#375), the owner's answer on the settings file (#376), then the two-form setup and two-step handover (#377); (3) goals and judgement: the judgement principle and the lead's own waivers (#374, recommendations 2 and 7 of #89, agreed), then the owner's decisions on the review's loosenings and #89's other recommendations (#390), and a task for each one chosen; (4) Phase 5's addressed items: the lead files a task before any PR it opens (#413) and a finish starts no run or agent (#414), both process tasks the owner merges, and the batch workflow's `docs/REVIEW.md`-line step told what a line is, with "no new pattern" a note rather than an escalation (#412); (5) tagged releases: this repo's releases tagged and installed from the tag (#358), built before release 0.7.0, and, for projects, a release at each milestone as a setup choice, off by default (#359).
- **Design:** `docs/phases/phase-6.md`.
- **Exit:** every cut `docs/RULES_REVIEW.md` recommends is merged or declined by the owner (#390); #358, #359, #374, #375, #377, #378 and #412 to #414 are merged; the owner has decided #89's open recommendations and the chosen ones are merged; in an empty scratch repository created with a README, `/gc-factory:factory-init` with the default answers leaves the owner only "merge the setup PR, then run `/gc-factory:lead-start`" (and applying the settings, if the owner answers B on #376), and the setup PR passes its merge check; the tests and CI pass. Two figures are reported against their targets, not required: the words the roles read (`tests/word_counts.py`, all roles together) against a fifth below the design's 16,418, that is 13,134 or fewer; and `tests/token_use.py` over Phase 6's batches beside Phase 5's, against about 394,600. #24 stays parked.
- **Milestone demo:** read `docs/RULES_REVIEW.md` and its outcomes; `uv run python tests/word_counts.py --base <the design's first merge commit>`; `/gc-factory:factory-init` in an empty scratch repository created with a README, counting the questions and the steps left; `/gc-factory:lead-start` there, which reports the setup check and starts the architect; `gc-factory steps` listing the lead's case-by-case steps; `tests/token_use.py` over Phase 6's batches. The steps are in the design.
- **Status:** done (2026-12-21; [milestone report](milestones/phase-6.md)). Every task has merged but #490, and release 0.7.0 (PR #487, tag `v0.7.0`) carries the phase's plugin work; it is the first release installed from its tag. This repo's method upgrade to 0.7.0 (#490) waits for the owner's merge. The role words fell from 16,418 to 14,468, short of the 13,134 target, and orchestration tokens per agent-merged PR rose to about 557,331 (Phase 5: 451,750) against about 394,600: both were reported, not required. The setup demo in an empty scratch repository (demo steps 3 and 4) is untested: merging the report accepted the phase as done with it untested, and the owner's own run tests it. Carried forward: #24, parked.

## Risks and open questions

- Plugin features changed a lot during 2026; each one is checked against the current docs before it is relied on.
- The eval suite doesn't run until its fixture is reworked: it still uses the `backlog` mode (`docs/DEFERRED_WORK.md`).
- Phase 5 rests on the Workflow tool, which is new. The live run (#217) showed that it starts the plugin's agents in worktrees, that the lead stays free while it runs, and that an unattended start needs no permission rule in auto mode. Still open: whether a start needs a rule in the default permission mode, whether the plugin's `bin/` is on a workflow agent's PATH, and whether the clean-tree hook can send back a workflow agent that has no schema (`docs/PHASE_5_FINDINGS.md`, "What a live run showed"). A background delivery-manager session can't run a workflow, so there is no such fallback.
- Open questions for the owner are listed at the end of `docs/EXTRACTION_MAP.md`.
