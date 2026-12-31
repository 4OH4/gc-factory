# Automation: how this project is built

Method version: 0.8.3 (gc-factory plugin). Replace everything above "Project-specific" when upgrading; keep that section.

This document explains the workflow, the agents, the method and the reasons behind them. `docs/PROJECT_PLAN.md` says what is being built. `CLAUDE.md` holds the day-to-day rules and commands. The working briefs are the agents and skills that ship with the gc-factory plugin, and the project's settings live in `.factory/config.toml`.

**The goal is to deliver high-quality software at high velocity, with minimal unplanned human oversight. Human code review becomes the bottleneck once agents can write code faster than a person can read it. This method lets AI agents keep working where they safely can, using a risk-managed approach to decide when to make a decision themselves and when to ask for human input. The bar is the cost of failure, which varies by project and by stage: it is different during development than in production.**

This document describes what is expected to happen, and why. It is not the implementation: the plugin's briefs, skills and scripts are, and they are derived from it. No agent needs it in context to do its job, so each brief and skill is complete by itself. The method sections change with the plugin. A project that applies the method differently records the deviation and its reason in "Project-specific" at the end, and puts the working rule in `CLAUDE.md`, which every agent has in context, because a project doesn't edit the plugin's briefs.

**Tracking.** Tasks are GitHub issues, phases are GitHub milestones, the Phase Log is an issue, and the owner files rough requests with the "Idea or bug report" issue form. A task ID is an issue number, such as `12`. PRs, CI and the merge gate are on GitHub too.

A task's status is stored nowhere, and no agent moves a card: `gc-factory board show` works it out from GitHub on each call, first match wins. **Done:** the task is closed. **Human review:** an open PR closes it and waits only for the human (`gc-factory tier queue` stage `awaiting-owner` or `held`). **Agent review:** an open PR closes it, at any other stage. **In progress:** a branch `task-<ID>-*` is pushed, with no open PR. **Ready:** it is `agent-ready`, not `blocked`, and every dependency is Done. **Backlog:** anything else. Only the owner's account counts, because on a public repo anyone can open an issue, or a PR that names a task after a closing keyword: the tasks are the owner's issues, an open PR counts only when the owner's account opened it, and a dependency is done only when it is the owner's closed issue or a merged PR. A pushed branch and a merged PR count whoever made them, because both need write access. So a status needs no board, no commit and no per-machine state, and every session sees the same one.

## 1. The model in brief

The human sets the intent and reviews working software at the end of each phase. Agents do everything in between.

```
Human: agrees the phase goal
  │
  ▼
GEAR 1: are we building the right thing?
  Lead      owns delivery of the phase, its goals and fit with later phases
  Architect turns the phase into a design, tasks and acceptance examples
  │
  ▼
GEAR 2: is it built right? (one batch of tasks at a time)
  Batch workflow runs a batch of tasks, and for each one:
  Test author → Worker → CI → Reviewer → merge through gc-factory tier
  Delivery manager judges each stage that doesn't come back clean
  │                                 │
  │    design problems go back up to Gear 1
  ▼
Milestone review: the human uses a working demo and confirms the decisions
```

The aim is a phase that runs from start to finish with no human input. Agents make reversible decisions themselves and record them for the milestone review. Work waits for the human only in the cases listed in §6.

## 2. Why it works this way

- **Human review is the usual bottleneck.** When every PR waits for the human, finished work queues for days. Path rules that hold back routine changes are a common cause, more often than a lack of execution, so the rules decide how much can move without the human.
- **Most decisions are cheap to change.** During development, a wrong choice in a product rule, a list of inputs or a data model can usually be corrected later. Waiting for approval costs more than an occasional fix.
- **Passing tests aren't enough.** Independent reviewers routinely find defects in work that has already passed its tests. A feature can pass its tests while being broken on real data, because only the unit tests set the field it reads. Tests can also pass while being unable to fail.
- **Some mistakes can't be reverted.** Harm to third parties, a bill, a leaked secret or deleted data stays with the human, however good the automation becomes.

## 3. Principles

1. Milestones are the planned human touch point. Everything else is the exception. A project the owner runs with no oversight can turn the milestone sign-off off (`[milestones] sign_off`, below).
2. Decide and record instead of asking, when a decision is reversible.
3. Review is the acceptance gate. Test results are evidence for it, and do not replace it.
4. Tests come first, written by a different agent from the code.
5. The tier comes from the diff, so nobody's judgement decides their own level of scrutiny.
6. Agents can't loosen their own limits.
7. Agents do all the preparation. The human never edits files, ticks boxes or tidies PRs.
8. The steps in this process are defaults, not barriers. Where a step doesn't fit the case in hand, the lead skips or reorders it without waiting for the human, and records it in the Phase Log with `gc-factory log note "Waived: <step>: <reason>"`. The milestone report lists each waiver under "Decisions to confirm", for the human to reverse. Stop-the-line items, the tiers, the architecture rules, merging only through `gc-factory tier merge`, and any step that waits for the human's word can never be waived.

## 4. Phases, epics and milestones

**Phases** are the ones in `docs/PROJECT_PLAN.md`. A phase is a substantial piece of work holding several features. It must end with something runnable that the human can use. Each phase is a GitHub milestone.

**Epics.** Each phase holds one or more epics, and a phase with no named epic is one epic. The size rule is the project's (`[pace] priority`), as `gc-factory pace` prints it: by default the architect names epics when a phase has several distinct features, usually more than about ten tasks, and each epic should be demo-able by itself; a project that favours regular check-ins keeps a phase to about ten tasks and splits a larger one into consecutive phases. An epic is a parent issue with a checklist of its child issues. An epic adds no human touch point.

Each phase runs through these stages:

1. **Agree the goal.** The goal and exit criterion come from `docs/PROJECT_PLAN.md`, confirmed at the previous milestone review.
2. **Design.** The architect writes the phase design and tasks (§5.2). The lead checks them against the project goals and later phases.
3. **Build.** Tasks run through Gear 2 (§8) in dependency order.
4. **Prepare the milestone.** Once the phase's work is done, or the human has agreed what carries forward, the lead runs `/gc-factory:lead-milestone`: it runs as much of the demo as it can from a clean checkout, then writes the milestone report. The report says which demo steps are untested, and the human's own run tests them.
5. **Milestone review.** The human uses the demo, reviews the decisions, and comments. Agents make any requested changes.
6. **Sign-off.** By default, the human merges the milestone report PR. Declining or commenting asks for changes, as with any other PR. With sign-off off (below), the lead merges it after the independent review, and the next phase starts.

### The milestone report

The report lives at `docs/milestones/phase-<n>.md`, following the skeleton `docs/milestones/phase-N.md`, and it should take a few minutes to read:

- **Try it:** the exact command or URL, and what to do with it.
- **Goal check:** the exit criterion and the evidence that it is met.
- **Decisions to confirm:** every `Confirm later` item and every `Waived:` note, with its reason and how to undo it.
- **What was built:** a short summary, with links to the PRs that agents merged.
- **Deferred work:** each entry in `docs/DEFERRED_WORK.md` that is due for a look gets address, accept or stays deferred, and resolved entries are removed.
- **Risks and parked work:** anything unresolved, any PR the review process could not clear, anything carried forward to the next phase, and any cloud resources still running. The lead copies the phase's accepted-risk notes from the Phase Log into `docs/RISKS.md`, checks every entry there against the phase's merged PRs, removes one a merged change has closed (with a narrative entry), and lists the entries added and removed.
- **Process measures:** the numbers in §10.
- **Process review:** the §10 numbers against the previous milestone, a status table giving every friction item and proposal, and every follow-up with no task, a status with its evidence: address (the recommended change and the measure that shows it worked), accept (the reason; items sharing one are grouped) or defer (an entry in `docs/DEFERRED_WORK.md` saying why and when to look again). A follow-up with a task carries forward as that task, a dropped follow-up is accepted, and an undecided one needs a status. Addressed items past the three-task limit (§10) go to `docs/DEFERRED_WORK.md`. The review gives the `CLAUDE.md size` line from `gc-factory doctor` against the last milestone's, and a row for each project rule in `CLAUDE.md` that didn't come into play this phase (address means remove it). It also covers how the last milestone's changes turned out, the human's own friction notes, and any upgrade of the plugin during the phase.
- **Next phase:** proposed goal, and anything found this phase that changes the plan.
- **Cost of failure:** the lead's statement for the next phase, and what changed (§6). Merging the report confirms it.

**Releases.** Off by default: a project with no users of a version gains nothing from one, and a continuously deployed service ships every merge. With `[release] at_milestone = true` (owner-set, read from the default branch), each milestone is a release: the report PR raises the version where the project keeps it (a project with none only tags), and after it merges the lead tags the merge commit `v<version>` and publishes a GitHub release. When a project workflow runs on releases or tags, the owner publishes. With sign-off off (below), a release waiting for the owner doesn't hold up the next phase. Tags are never moved. `gc-factory steps release` prints the steps.

By default (`[milestones] sign_off = "owner"`), sign-off is always a positive confirmation from the human. Nothing moves on automatically, and no time limit or waiting period applies to a milestone review. Where an exit criterion mentions elapsed time, such as "runs hourly for a week", the report gives the evidence so far, and the human judges when it's enough. Fixes during the review go through Gear 2 as normal.

**Sign-off turned off.** For a low-risk project the owner runs with no oversight, the owner can set `[milestones] sign_off = "none"` in `.factory/config.toml`. That file is Tier C and the gate reads it from the default branch, so agents can't turn it on. The lead still runs the demo and writes the report, but:

- the milestone reports folder is Tier B rather than Tier C, so the report PR carries a `Confirm later` entry saying sign-off is off, and the lead merges it through `gc-factory tier merge` after the independent review and its own Delivery review, then starts the next phase;
- the report's first line, "Settings in force", says sign-off is off, and that its decisions are unconfirmed until the owner reads them;
- the lead judges an elapsed-time exit criterion itself, and says why in the report;
- the report PR holds only files agents may merge. Its two Tier C parts, the cost-of-failure change to `CLAUDE.md` and the "Project-specific" notes in this file (a recommended setting change goes in neither, see §9), go in a second PR with its own task (or an earlier phase's open owner-notes PR, closing that task), which takes the normal Tier C route and waits for the owner without blocking anything. The report says where they went;
- tasks waiting only for the owner, such as that second PR's task and Tier C `process` tasks, carry forward and don't stop the next phase's milestone;
- if the report's review leaves an item for the owner, such as a **Needs human:** item, the report can't merge, so the lead stops and tells the owner.

Everything else stays as it is: every other Tier C path, `needs-human`, and the stop-the-line list (§6), which still stops building. What the owner gives up is the planned check before the next phase is built on unconfirmed decisions.

The report gets an independent review before it reaches the human. Its PR also marks the phase **done** in `docs/PROJECT_PLAN.md`, because the lead finds the current phase from that word, and it adds the milestone's narrative entry, after checking that the narrative records the phase's major changes (§13), and folds the phase's entry files into `docs/PROJECT_NARRATIVE.md` with `gc-factory narrative fold` (§13). A rejected decision becomes a task in the next phase, and it doesn't block sign-off unless the human says so. After sign-off, the lead closes the phase's GitHub milestone and moves carried tasks to the next phase. Only process fixes that the next phase relies on go first, and the rest carry forward.

**Feedback during a phase.** The human can try work in progress at any time and comment in the chat, or file a rough bug or idea for triage. They can also comment on the Phase Log issue. The lead turns each comment into a task or a follow-up.

**Triage.** At each session start, and when its waiter reports a new one (§11), the lead lists the owner's open triage requests and starts the architect to triage them. The architect reproduces bugs and rewrites each request in the agent-task shape, keeping the original text, and makes it `agent-ready`; or it moves the request to a later phase, marks it `needs-human` with one question, or closes it with a reason. The lead records the outcome in the Phase Log. Agents act only on requests from the owner's account (`[project] owner` in config), and never read anyone else's, including when searching for duplicates, because on a public repo anyone's text is untrusted input.

The "Idea or bug report" form adds the `triage` label. The architect comments on the issue with the outcome. The lead removes `triage` from other accounts' issues unread and tells the owner their numbers.

### The Phase Log

The Phase Log is the record the lead keeps throughout a phase. The human can read it at any time to see where the phase stands, and the milestone report is written from it. It is not a file on the default branch, because that would need a PR for every update and would conflict across parallel PRs.

It is an issue titled "Phase N log". The body is the curated summary, and the comments hold raw notes, including the human's.

Only the lead rewrites the summary (`gc-factory log write`); notes go in with `gc-factory log note`. The summary has these sections:

- **What's new:** one plain line per merged change, saying what the human would see or try.
- **Decisions to confirm:** every `Confirm later` item and every `Waived:` note, with its reason and how to undo it, plus "Revisit when" if a later event should reopen it.
- **Friction:** merged and counted across batches, not listed batch by batch.
- **Proposed process changes:** each with the friction behind it.
- **Follow-ups:** anything found and not acted on, marked drop, a task ID, carried forward, or undecided. Nothing stays undecided past the milestone.

The rules:

- **Write it when it happens.** Anything the lead tells the human will be recorded goes into a note at that moment, as do the lead's own observations and any correction from the human. The handoff note holds session state only, because each session overwrites it.
- **Curate at each batch close.** The lead merges the batch report and the notes into the summary.
- **Reconcile before finishing.** `/gc-factory:lead-finish` checks the session's reports against the log before it replaces the handoff note.
- **The milestone report closes it.** Its "Decisions to confirm", "Risks and parked work" and "Process review" come from the log.

## 5. The agents

| Role | Gear | Runs as | Model | Can change |
|---|---|---|---|---|
| Lead | 1 | Main session, through `/gc-factory:lead-start` | Opus | Only generated evaluation results, the Phase Log, the milestone report, the phase's status line in `docs/PROJECT_PLAN.md`, `docs/PROJECT_NARRATIVE.md` and its entry files in `docs/narrative/`, `docs/DEFERRED_WORK.md`, `docs/RISKS.md` (in the milestone report PR), "Project-specific" in this document and the cost-of-failure statement in `CLAUDE.md` |
| Architect | 1 | `gc-factory:architect`, fresh per phase or epic | Opus | The phase design and tasks, and the documents above them when a design change needs it |
| Batch workflow | 2 | A Workflow script the lead starts, one run per batch; its step agents (`gc-factory:step`, the shell only) only run `gc-factory` commands | Haiku for step agents | No, except merging through `gc-factory deliver`, which uses `gc-factory tier merge` |
| Delivery manager | 2 | `gc-factory:delivery-manager`, one judgement call at a time, started by the batch workflow | Sonnet | Only a PR's "For human review" section and draft state, and a task for new `docs/REVIEW.md` lines |
| Test author | 2 | `gc-factory:test-author`, one per task | Sonnet, Opus for high-risk tasks | Tests only |
| Worker | 2 | `gc-factory:worker`, one per task | Sonnet, Opus for design-heavy tasks | Yes, on its own branch |
| Reviewer | 2 | `gc-factory:reviewer`, fresh per PR | Opus | No, read-only |

The lead starts the architect and the batch workflow. The workflow starts the test authors, workers, reviewers and the delivery manager's judgement calls, with the scripts doing the routine mechanics. No other agent starts agents of its own.

### 5.1 Lead

The lead is accountable for delivering the phase. It:

- keeps the work aligned with the project's goals and intent;
- checks that what is built will suit later phases;
- makes the decisions that reach it from Gear 2 or calls in the architect;
- groups Ready tasks into batches and runs each as one run of the batch workflow (§5.3);
- reviews each batch report, the run's result, and handles what it escalated;
- handles usage pauses (§11);
- waits on `gc-factory status --wait` while its session is open, so that merges and comments are noticed (§11);
- starts the agents of a task marked `**Long-running:**` itself, outside any batch, in the background, so a long step never holds up a run; the PR then goes into a run as an orphan (§5.3);
- runs the evaluation when a run escalates a PR for one, because subagents may not be able to run it (§6);
- opens a PR itself only for a task it filed first (or an open one it names), closes that task in the header and puts the PR into a run from `needs-review`, because the batch workflow takes only items tied to a task (§5.3); `/gc-factory:lead-milestone` reviews the milestone report PR instead;
- keeps the Phase Log (§4) and the cost-of-failure statement (§6), and writes the milestone report.

To protect its context, the lead reads batch reports, not diffs or per-agent results. It sends agents task IDs instead of restating tasks. It restarts between sessions with `/gc-factory:lead-start`, `/gc-factory:lead-finish` and a handoff note.

### 5.2 Architect

The architect is a fresh subagent, which keeps long planning work out of the lead's context. It reads the concept, the architecture, the plan, the decision records, the code and the last milestone report, or that phase's log if the report isn't merged yet, then produces:

- **a phase design** at `docs/phases/phase-<n>.md`: the approach, the demo, the epics, the task graph, expected contract changes and decision records, a check against later phases, what the human must do and what agents need first, the first point the human can use something, and where the phase differs from the cost-of-failure statement;
- **tasks** in the agent-task shape, with acceptance examples, scope, interfaces and dependencies: issues following `.github/ISSUE_TEMPLATE/agent-task.yml`;
- **a risk flag** (`**Risk:** high`) on any task that needs Opus or sits above the cost-of-failure statement.

When a higher-level document changes, the architect revises the levels below it that no longer fit (§13), and records the change as a narrative entry file in `docs/narrative/`. It also triages the owner's rough requests (§4) into tasks of the same shape, reading only text the owner's account wrote.

An acceptance example is a concrete given/when/then case in plain language. For example: "Given a report with one failed item, when the report command runs, then that item appears under failures." Examples describe behaviour. Interfaces are named in the task, so the test author and worker can work independently.

The phase design goes in as the phase's first PR, closing a "Phase <n> design" task, because the merge gate needs a `Closes` line. The lead checks it, then it takes the normal route without a test author: an independent reviewer, then the batch workflow delivers it. It can merge before the previous phase's sign-off, because only building waits for that. The architect updates the file through the same route when the design changes mid-phase, and the lead can call it back whenever a design problem emerges.

### 5.3 Delivery manager: the batch workflow and its judgement calls

Gear 2 runs as the plugin's named workflow `gc-factory:batch`, shipped at `scripts/workflows/batch.js`, which the lead starts by name with Claude Code's Workflow tool: one run per batch of the size `gc-factory pace` prints (by default about 5 to 8 tasks and about 2 hours of work). A large epic takes several batches. A batch is fixed when it starts: tasks that become Ready mid-batch wait for the next batch, because a batch that grows loses track of its reviewed PRs. The run's `args` are the tasks in dependency order, each with the lead's test-first and high-risk flags; carried PRs and branches, as items with the stage they start `from`; the consuming tasks; and the `parallel:` limit.

Each task moves through its stages on its own, in code: the test author (for test-first work), the worker, the reviewer, and a step agent that settles the task's worktrees and delivers the PR (`gc-factory workflow step`). At most `parallel` tasks are building at once. A task's first build agent takes its usage reading as its first command, and stops without other work when the reading says to pause; a task carried in with a branch has a usage step agent of its own, which also frees the branch. Step agents are the `gc-factory:step` type, with the shell only: they run on Haiku and only run a `gc-factory` command. A step call that fails or returns nothing is tried once more as a general agent, and the run's friction says so. Each build agent ends by running `gc-factory workflow release`, which saves anything it left as a commit and frees its branch for the next agent; one that leaves work is started once more.

A model judges only where a stage doesn't come back clean. That is the **delivery manager**: one short call to `gc-factory:delivery-manager`, whose brief holds only the judgement rules: which review defects matter (§6), what a failed merge check or a PR at a stage not ready for delivery means, how each "For human review" item is settled, whether the owner's comments have been acted on, and when a PR goes to the lead. Its answer is one action (rework, rework with a second review, a review with no rework, deliver, mark ready, or escalate to the lead), and the script holds the limits: at most two reviews, a third only by the lead, and a bounded number of judgement calls per task.

Delivery is `gc-factory deliver <P>`, run only when `gc-factory tier queue` puts the PR at a stage ready for it. It runs the merge check (`gc-factory checks <P>`), sets the tier label, posts the "Delivery review" and merges Tier A or B through the gate's own path (`gc-factory tier merge`), or stops and says why; its run of the merge check is the one the gate counts, not a further run of the tests the worker and reviewer ran in their own checkouts. New `docs/REVIEW.md` lines from the batch's reviews become a task of the same run (§7.4).

The run's result is the batch report: what merged, the Tier C PRs marked ready, what was escalated with its question, what a usage pause held back, every `Confirm later` entry, the reviewers' plain notes and the friction. Escalations reach the lead in that result, when the run ends. An escalated or held-back PR is then the lead's, and goes into a later run as an item that starts `from` its stage.

**Two at most.** A run holds only its own items, so two never collide and need no messages or shared state between them. The lead may start a second run when its waiter reports `closing:` for the first (every task of the batch has a PR, as GitHub shows), from Ready tasks that share no files with the first batch's open PRs and don't depend on them, so the next batch's agents work during the last one's tail; never a third. A project with `[pace] priority = "check-ins"` runs one at a time: the waiter then prints no `closing:`, and the next run starts when the last one ends. The lead owns any open PR that no running run holds.

**Sessions.** Only the lead's own session can start a workflow (a background subagent has no Workflow tool), and a run stops when that session ends, so the lead doesn't end its session while a run is going. After a session that ended mid-run, the next one starts a new run with the open PRs and pushed branches as carried items, each with its branch, which the run frees first. It never resumes the old run, which would start a cut-off agent again from the beginning while that agent's worktree may still hold the branch. The owner can stop a run that misbehaves in `/workflows`; its PRs are then orphans for the next run. The waiter reports a workflow agent that has shown no activity for 30 minutes, and the lead stops and restarts a run whose agent stays quiet for 60, carrying its unfinished items.

**Why a script.** A delivery manager run as one model session reads its whole brief at every step of every task, and the agents it starts run in the foreground, so it works in rounds and the slowest agent in a round holds up every other task. In the workflow each task moves on its own, the routine ordering costs no model turns, and each judgement call reads a brief of about 1,200 words.

### 5.4 Test author

The test author works from the task and the existing code, before any fix or implementation exists. It creates `task-<ID>-<slug>` from the up-to-date remote default branch and pushes it at once, before writing any test; the pushed branch is what shows the task as In progress. If it stops before its first commit, it deletes that remote branch (`git push origin --delete task-<ID>-<slug>`) and says so in its report, so the task shows Ready again; if the harness refuses, it names the branch in its report, and the lead deletes it. A stop after a commit leaves the branch as it is: that work is paused, not abandoned. It writes tests for the acceptance examples, including one test through the real path the data takes for any feature that crosses components. It confirms the tests fail, and fail for the right reason, then commits them to the task branch as `test:` with a `Test-Author: yes` trailer, which is how the test change report tells its commits from a worker's. It pushes and reports its branch, SHA and worktree path. CI doesn't run on a branch without a PR, so red commits don't affect it.

### 5.5 Worker

In a batch run, the workflow has the test author end by running `gc-factory workflow release`, which checks its work is pushed, saves anything left as a commit and detaches its worktree from the branch, because a branch can only be checked out in one worktree; the worker then takes the same branch. Where a task has no test author (§7.2), the worker creates the branch and pushes it at once, which is what shows the task as In progress, and it deletes that branch as the test author does if it stops before its first commit. The worker implements the task until the tests pass, and rebases on the default branch before opening the PR. It can add tests of its own. If it believes a test author's test is wrong, it may change it only with a reason in the PR, and the reviewer judges that change. If the change alters what a document describes, the worker updates that document in the same PR, and adds a narrative entry file in `docs/narrative/` for a design change (§13). It then opens the PR, with any `Confirm later` items in the header.

### 5.6 Reviewer

The reviewer works in a fresh context and sees only the PR, its task, the tasks that consume it and the parts of the project's documents the change touches. Everything it reads is read again on each later turn, so it reads documents by section and sends calls that don't depend on each other together. It checks the PR's claims against its own runs of the lint and test commands, and looks for ways the change falls short of the task's goal. It also carries out the checks in §7.3, checks that the documents describe the project as it now is (§13), and reserves **Defect:** for what the cost of failure justifies. It can write only the "For human review" section of the PR body. A PR body reads in this order: the header (which holds the task's closing line, `Closes <ref>`), any `Confirm later` entries, Context and Task (copied from the task by the worker, and checked by the reviewer as a note), Summary, then "For human review", then a `## Evidence` heading (it ends the section the merge gate reads) with the evidence collapsed below it. The header's closing line is the only place for a closing keyword (`close`, `fix` or `resolve` in any form, followed by a task reference), in the body and in commit messages. GitHub closes any issue named after one anywhere in a body, or in a commit message that reaches the default branch. A task mentioned elsewhere is named without one ("task 25 stays open", "see #12").

## 6. Who decides what

Agents decide, unless the change falls into one of the groups below.

| Class | Examples | What happens |
|---|---|---|
| **Decide and record** | Product rules and tuning, contract changes on current data, decision records, dependencies, UI and design choices, evaluation expectations and scorer | The agent chooses sensibly and adds a `Confirm later` entry. Development continues. |
| **Human merges** | Tier C in §9, including every infrastructure file | A PR waits for the human. Work that doesn't depend on it continues. |
| **Stop the line** | See below | The affected task pauses and is flagged for the human. Everything else continues. |

**Stop the line** applies when work needs:

- credentials, secrets, or a GitHub setting or app install;
- a cloud change that an agent can't apply itself (see "Cloud resources");
- a new paid service, or a dependency with an incompatible licence;
- a migration or deletion of stored data that can't be recreated, or a live retention rule that deletes content;
- taking on a user who is not also a developer (see "Cloud resources");
- anything that could publish third-party or personal data the project must not publish;
- a change of project goal, or a design choice that can't be reversed and that the plan doesn't settle.

In local mode (`[checks] where = "local"`), a nightly GitHub run that fails on the default branch is also stop-the-line. Every commit there passed the local merge check, so the clean machine and the local check disagree, and the owner decides what to trust before anyone relies on that check for the failing part. The lead files a `needs-human` task with the run's link, and other work continues. In Actions mode a nightly failure is a broken default branch: a normal fix task. A nightly run that didn't happen, or didn't finish, is for the owner. `gc-factory lead start` and `gc-factory status` print the result with the instruction that applies.

A project adds its own items in `CLAUDE.md`, for example limits a third party sets on how its service may be used.

In these cases the lead records the shortest exact question or steps on the task (a comment on the issue, headed `**Agent note:**`), and marks it `needs-human`. Other work continues. The human sees these in the lead chat or on GitHub.

**Where the line sits.** The test, what an action does and not what it resembles, is in `CLAUDE.md` "Who decides what". Deciding by what an action does, with the undo recorded, is what `Confirm later` is for.

### Cost of failure

An agent can only judge how much a problem matters if it knows what failure costs. Each project therefore keeps a short statement of its stage, the failures that are cheap and the failures that matter. Review depth, rework and warnings follow that statement, not how interesting a problem is.

- **Who owns it.** The human owns it, and the lead keeps it up to date. Agents never settle it alone.
- **Where it lives.** In `CLAUDE.md`, because every agent has that file in context, so no brief has to carry it. That file is Tier C, so agents can't lower their own scrutiny (principle 6).
- **When it is set.** At each milestone, which is the planned conversation. The report states the lead's understanding for the next phase and what changed, and merging the report confirms it. There's no separate meeting. With milestone sign-off off (§4), the `CLAUDE.md` change waits in its own Tier C PR for the owner, and merging that confirms it.
- **How it stays current.** The lead re-reads it at the start of each session, and names the line it relied on when it refers something to the owner, so the human can see its understanding in use and correct it. It proposes a change at once, as a Tier C PR, when the human corrects it or when the project gains a user who is not also a developer, data that can't be recreated, new spending, or anything newly public. A higher cost applies from the moment the lead sees it. A lower one waits for the merge.
- **How it reaches the work.** The phase design says where the phase differs from the statement, and tasks that sit above it get `**Risk:** high`. The reviewer uses it to separate defects from notes (§7.3). The delivery manager's judgement calls and the lead use it at the review limit (§8). The lead uses it to size what it raises with the human: in development, a data problem that can be repaired or recreated is a note with its recovery step, not a warning.
- **What it can't do.** It never relaxes the stop-the-line list, the tiers, the architecture rules or a task's acceptance examples.

### Recording a decision

The agent that made the decision adds this to the PR header. Decisions made outside a PR go straight to the Phase Log:

```
**Confirm later:** Retry failed uploads three times, 2 seconds apart. Reason: covers brief
network drops without slowing a run much. To undo: change `upload_retries` in the settings file.
```

Chosen dependencies also state the licence and why that package was picked. The batch workflow lists these in its result, and the lead copies them to the Phase Log (§4). The milestone report then lists them all. Anything the human rejects becomes a normal task.

### Cloud resources (optional)

This applies when the project's agents create, change or destroy cloud resources during development. It is a pattern: `CLAUDE.md` names the scope, the identity and the commands.

- The human sets up a limited development scope once, with an identity limited to it and short-lived credentials. No long-lived keys are stored on disk.
- The human does the first apply of the infrastructure, because it creates the access rules, budgets and secrets, which the agents' identity can't. Those stay the human's after that.
- Inside that scope, agents can apply, destroy and change resources.
- Infrastructure files are Tier C (§9), so the human merges every change to them. Agents apply a change only after it is merged, from the up-to-date default branch, so nothing reaches the cloud before the human has seen it.
- Agents can't change access, billing or budgets, or delete the scope itself. The identity's roles enforce this, so it doesn't rely on instructions. Permission deny rules are prefixes that a reordered command can get past, so they are only a second line of defence behind the roles.
- The agents' identity has no access to secret values. Where the tooling must read the resources it can't change, it gets read-only roles that show names and metadata, never values.
- Budget alerts don't stop spending, so the scope also needs quotas and resource limits.
- Resources are labelled so that leftovers are easy to find, and the milestone report lists anything still running.

**Production.** Production starts when at least one user is not also a developer. Until then, every environment is a development environment. How to handle production is decided when the project gets there, and agents stop and ask before that point.

### Evaluations (optional)

This applies when `[evaluation] command` is set in config; it is off by default. An evaluation scores the product on a fixed set of inputs, and agents run and assess it themselves. For each PR that touches the evaluation's trigger paths (`[evaluation] triggers`), the lead runs the command, commits the generated results to the branch if the project keeps them, and posts an "Evaluation scores" comment with the score named in `[evaluation] score_name` before and after, where higher is better. A fall needs a `Reason:` line, which also goes in the Phase Log. Because an agent could improve a score by changing the expected answer, two rules apply to the expectations and the scorer (`[evaluation] expectations`, Tier B):

- A change to them goes in its own PR, never with the code they score. The merge gate blocks a PR that changes both.
- Every such change is a `Confirm later` item showing the score before and after it, and the milestone report lists it.

## 7. Test-first development and review

### 7.1 Why both

Tests catch the cases somebody thought of, and review looks for the ones nobody did. A test that goes red then green shows it can fail, but it can still miss real behaviour. Writing tests from the task without seeing the code removes the assumptions the code would otherwise pass on to its tests. The reviewer then tests whether the tests and the code hold up together.

### 7.2 The rules

- Every `feat` and `fix` follows the test-first flow in §8.
- A bug fix starts with a regression test that reproduces the bug.
- A feature that crosses components has a test that runs through the real path the data takes.
- Docs, config-only changes, spikes and tooling chores skip the test author. A `refactor` or `perf` change also skips it, because the existing tests must pass unchanged.
- Fixtures stay synthetic, and tests stay offline, as `CLAUDE.md` requires. Tests check what code does, never the wording of a document, brief or skill, which the reviewer checks. Checks that enforce a rule in `CLAUDE.md` stay.
- Every test runs under a time limit, so a hung test fails instead of blocking a batch. For the Python default that is `--timeout=300` with `pytest-timeout`.
- Red tests never go on the default branch, because they would fail required CI for every other PR.
- Tasks are sized with their tests counted, under the size limit set in `[size]` in config (by default 400 source lines and 1,500 lines in total). The count follows what a reviewer has to read: a removed line counts towards the total but not the source limit, because checking that nothing still uses it takes a search and the tests, not a reading. A reformat goes in a commit of its own as the PR's first commit. Once the reviewer confirms it, by re-running the formatter on its parent and getting exactly that commit, and names it on a `Formatting only:` line in its "Independent review" comment, the PR's size is counted from what changed after it (GitHub's compare of that commit with the head), so later edits to the reformatted lines still count. A reformat anywhere else in the PR counts. In a test-first task the reformat goes in a reformat-only PR of its own, merged first, so the test change report still reads the test author's commits at the start of the branch. A task aims at the source limit and about four-fifths of the total, so rework still fits. The test author keeps tests lean: one per acceptance example, shared setup in fixtures, parametrised rather than near-duplicate tests.
- **A split made mid-flight** (rare once sizing is right) is reported by the worker, and the lead or architect opens one sub-task per part. Each part's PR closes its own sub-task, and only the last PR also closes the parent, because `gc-factory tier merge` requires a `Closes` line and an early close would mark the parent done.

### 7.3 What the reviewer checks

In addition to reading the change against its task, the reviewer:

- **confirms the red:** new tests must fail against the code from before the change. Tests for a new module fail on import, which proves little, so the next check matters more there;
- **runs a mutation spot-check:** breaks the key changed lines in a scratch copy and confirms that a test fails. No run may use code compiled before the latest edit (Python's cached bytecode, for example), because it can make an untested break look caught, or a tested one look missed. A PR that changes code but no tests still gets this check;
- **reads the test change report:** `gc-factory tier tests` lists deleted or changed assertions, added lines that switch a test off (skips, `xfail`, `live` markers, exits), and any edits to the test author's tests. Each needs a good reason;
- **checks against `docs/REVIEW.md`:** a list of failure patterns taken from real defects in this repo. It reads the sections that fit what the PR changes, those not about one kind of change, and any it is unsure of, and its comment names them, so a section left out can be seen. It searches the whole file before reporting that a kind of defect is missing from it.

It records them in its "Independent review" comment on a `Checks done:` line, which the merge gate reads. The line is required when the PR changes code or tests: a file that `[size]` in config counts as source or as a test, by its new or old path, leaving out generated files. For a PR that changes neither, such as one of documents or briefs alone, the red and mutation checks can't apply, so the line is optional and the reviewer skips their set-up; a line that is present is still read, and a check it says was not done still stops the merge.

**What counts as a defect.** The reviewer does every check that applies, gives the reason for any that doesn't, and lists everything it finds, but marks an item **Defect:** only if it states the concrete failure and its cost, and at least one of these holds: it breaks an acceptance example or a hard rule in `CLAUDE.md`, it matches a failure that matters in the cost-of-failure statement (§6), or it would be seen routinely. Any estimated cost above the budget, even under unusual load, is a defect, with its figures. A rare case with a cheap outcome is a plain note. Without this rule, reviewers treat every gap as a defect, and rare, cheap cases take four or five review rounds. Plain notes don't send a PR back, except a note that matters (§8 step 6). The batch workflow lists them in its result, and the lead adds them to the Phase Log as follow-ups.

**Needs human:** is for the stop-the-line list (§6), and also for a residual risk that matters that rework can only reduce.

### 7.4 `docs/REVIEW.md`

`docs/REVIEW.md` records what failure looks like in this project, and workers and test authors read it before starting. It grows when a review finds a new kind of defect. The batch workflow gets new lines merged before it ends, so the next batch has them, instead of leaving them for the milestone: a judgement call opens a task for them (or, when none is a new kind of defect, says so in the batch report's notes), and the run takes it through a worker, a reviewer and delivery. Examples:

- A field a feature reads must be set by the real code path, shown by a test that runs it.
- Code that promises never to raise must handle malformed input, including non-ASCII digits and malformed URLs.
- Every hop of a redirect must pass the same checks as the first request.
- A destructive operation must be limited to files the code created.
- A test must fail when the behaviour it covers is broken.

## 8. The life of a task (Gear 2)

1. **Ready.** The task is Ready once it is `agent-ready`, not `blocked`, and its dependencies are done; `gc-factory board show` lists it.
2. **Red.** The test author creates `task-<ID>-<slug>`, pushes it at once (the pushed branch is what shows the task as In progress, so a test author that stops before its first commit deletes it, §5.4), and commits failing tests to it. A chain's tasks each get their own branch and PR, started once the one before has merged.
3. **Green.** The worker implements the task, verifies it and opens the PR.
4. **CI.** The merge check is `gc-factory checks <P>`, with the lint and test commands from `[checks]` in `.factory/config.toml` on the default branch. `[checks] where` says where it runs: `"actions"` (GitHub Actions runs the checks on each PR, and the command waits for them) or `"local"` (the command merges the PR with the default branch on the agents' machine, runs the commands there and posts the `gc-factory/checks` commit status). The checks named in `[checks] required` must have run and passed, and every other check reported on the head commit must have passed too. With none named, there must be at least one, unless the checks run locally. `gc-factory status` and `gc-factory lead start` report the last nightly GitHub run, including when it didn't run (a spending limit reached, or a schedule GitHub disabled after 60 days without activity in a public repository). Hosted runners have no GPU, so for a project with GPU tests the nightly run checks only the CPU part.
5. **Review.** A fresh reviewer writes its findings. A later rebase that leaves every one of the PR's commits unchanged (`git range-diff` pairs each with `=`, and none changes a file whose content or mode `range-diff` can't compare: a file git shows as binary, a file with a named `diff` driver, or a new file whose mode isn't 100644) keeps that review, as `gc-factory tier queue` shows and the merge gate accepts; a rebase that changes any commit needs a review of the change.
6. **Rework.** Defects return to a fresh worker, and a new review follows. A review note that matters (not one dropped as cheap) is fixed before merge, not left to a follow-up task. **The rule:** any change after a review, a test-only one included, needs a review that covers the head. A review covers the head only by naming it: its `Checked at` line names the head commit, or an earlier head of which the head is a rebase with every commit unchanged (step 5); a review with no `Checked at` line names the head in its text. A review checked at another commit doesn't cover the head by mentioning it elsewhere. What it checked is read from its first `Checked at` line with a full 40-character SHA straight after it, so a malformed line beside a valid one doesn't matter; a review whose `Checked at` lines hold no such SHA (only a short SHA, or a word before the SHA) covers nothing. When the review was posted counts for nothing, because a commit's date is whatever its maker set. The merge gate refuses a PR whose head no review covers (§9), so the batch workflow sends every rework after a review to a second review. A run has at most two reviews, and the limit is firm, because a limit nothing enforces gets passed: a third is the lead's, only for a failure that matters, on the rework only, with its reason in the Phase Log. A defect that matters is never merged on an unreviewed fix and never accepted as cheap; only cheap defects can be accepted without a review. If the third review finds another defect that matters, the lead decides, with the reason in the Phase Log, between one more narrow review of that fix and referring it to the human.
7. **Evaluation.** If the project has an evaluation and the PR touches its trigger paths (`gc-factory tier classify` says so), the delivery step stops and the run escalates the PR to the lead, which runs it (§6) and then puts the PR into a run from `ready-for-delivery-review`. This comes before the next step because it adds a commit.
8. **Delivery review.** The workflow's delivery step runs `gc-factory deliver <P>` once `gc-factory tier queue` puts the PR at a stage ready for it. The delivery is a process of its own, one per PR at a time: a step agent waits up to 8 minutes for it, and while it is still running the workflow starts another to ask again, up to 60 times before it escalates. So the merge check's own limit is `[checks] timeout_minutes`, and stopping a run doesn't stop a delivery that has begun, which finishes through the gate or stops by itself. The command runs the merge check, `gc-factory checks <P>`, on the final commit: this is the gate run, not a further run of the tests the worker and reviewer ran. It reads the PR again, stops if a push moved it, if a "For human review" item is open or if the independent review is missing or doesn't cover the head (on Tier C too, before `--mark-ready`; a judgement call then sends the PR to a second review), and only then posts a "Delivery review" comment with its verdict, the merge check's result, the tier and the head SHA it checked, unless one already names that head. Any later push invalidates it.
9. **Merge.** For Tier A and B, `gc-factory deliver` then merges through the gate's own path, `gc-factory tier merge`, and prints the PR's `Confirm later` entries. A Tier C PR is opened as a draft and stays one until the Delivery review; the command never merges one, and stops at a `hold` label. Before the PR is marked ready, a judgement call reads the PR's owner comments (`gc-factory pr comments`, which covers issue comments, review comments and reviews), escalates any unactioned one to the lead, which turns it into rework or a follow-up, and settles each "For human review" item. Only then does the delivery step run `gc-factory deliver <P> --mark-ready`, which marks the PR ready (`gh pr ready`) and refreshes `merge-now` for it as `gc-factory tier queue --label` does. A ready PR shows the task as Human review, so a ready PR tells the owner that agents are done. A push or rework puts the PR back to draft (`gh pr ready --undo`) so the task shows as Agent review again. **`merge-now`.** The label marks every Tier C PR the owner can merge right now: agents are done with it (`gc-factory tier queue` stage `awaiting-owner`) and every PR named after "Merge after" in its header line is merged. One GitHub filter on the label lists them, and the owner can merge them in any order. Only `gc-factory tier queue --label` sets or removes it (and `gc-factory deliver --mark-ready`, the same way, for the PR it marks ready), never an agent by hand: the lead runs it each time its waiter wakes it and after adding `hold`, and a judgement call after `--undo`. It updates only while a lead session runs, so after a merge it may lag by up to one poll of the lead's waiter (5 minutes), in appearing (a "Merge after" PR has just merged) and in going (another merge has left the PR conflicting). It never appears on a PR that wasn't `awaiting-owner` when the script ran. A "Merge after" number that isn't a merged PR keeps the label off, and `gc-factory tier queue` prints a `!` line under the PR saying why, which the lead then acts on. A draft shows the state of a review, but the owner can still merge it or comment, so the lead also reads the comments on PRs merged since the last check at the start of a session, each time its waiter wakes it, at each batch close and in `/gc-factory:lead-finish`.

If the second review still finds defects, the workflow doesn't loop: a judgement call escalates the PR to the lead, which decides whether the task is wrong, in which case the architect revises it, accepts what remains as cheap and marks it resolved with its reason, parks the PR, or refers it to the human. Repeated defects on one path usually mean the task names a symptom, not the rule, so the lead settles the design before any more rework. Parked PRs appear in the milestone report, and they stop the line only if other work depends on them.

A reviewer's **Needs human:** item also goes to the lead. For the stop-the-line list (§6), the lead treats it as stop-the-line, or decides it, records a `Confirm later` entry and marks the item resolved. A residual risk that matters, at any review, always goes to the human by the referral below, and the lead can't settle it.

**The referral.** The lead adds the `hold` label (so `gc-factory tier merge` refuses), asks the human in the chat with what remains, a recommended answer and which figures are estimates, records the answer in the Phase Log and marks the item resolved. An accepted risk is noted with `gc-factory log note --risk <title>`, which refuses a note that lacks any of the six parts of an entry in `docs/RISKS.md` and prints them; the milestone report copies the note into that document (§4). On a Tier C PR it stays a draft until the answer. The lead removes `hold` after the human answers. After adding or removing `hold` the lead runs `gc-factory tier queue --label`, so the `merge-now` label follows (§8 step 9).

The batch workflow takes no chain yet, so a chain's tasks go into batches as separate items, in order, each once it is Ready.

## 9. Risk tiers and the merge gate

`gc-factory tier classify` classifies each PR from its diff. The path lists come from `.factory/config.toml`; `docs/CONFIGURATION.md` in the plugin gives every key and its default.

| Tier | Contents | Who merges |
|---|---|---|
| **A** | Everything not in B or C, including source code, tests, `docs/DEFERRED_WORK.md`, `docs/PROJECT_NARRATIVE.md`, `docs/narrative/`, `docs/phases/` and the rest of `docs/` | The batch workflow's delivery step |
| **B** | Decide-and-record changes: `docs/PROJECT_PLAN.md`, `docs/ARCHITECTURE.md`, `docs/REVIEW.md`, `docs/RISKS.md`, `docs/decisions/`; the operating notes, `docs/OPERATING.md`, in every project, though a change that adds an import to them, renames or deletes them, or makes them anything but a regular file is Tier C; dependency manifests and lockfiles, and contracts the project lists (`[tiers] tier_b`); test infrastructure (`[tiers] test_infrastructure`); evaluation expectations and scorer (`[evaluation] expectations`) | The batch workflow's delivery step, with a `Confirm later` entry |
| **C** | `CLAUDE.md` and `CLAUDE.local.md` (in any folder), `.mcp.json`, `docs/AUTOMATION.md`, `docs/PROJECT_CONCEPT.md`, `docs/milestones/` (Tier B when `[milestones] sign_off` is `"none"`), `.factory/`, `.claude/`, `.github/`, `.gitignore`; anything in `[tiers] tier_c` (by default `Dockerfile` and `.dockerignore`); the files that define the checks (below); every infrastructure file (below); and any `needs-human` PR or task. An early project releases some of these to Tier B (below) | Human |

The documents follow their owners. The concept, this method and the milestone reports are the human's: a milestone report is the human's sign-off and confirms the cost of failure, so agents never merge one, unless the owner has turned sign-off off (§4). Then a report is Tier B, and the cost of failure goes to the owner in its own Tier C PR. The plan, the architecture, the review patterns and the decision records are decided and recorded. The narrative and the phase designs are working records.

**Files that define the checks.** Each tool takes the nearest configuration it finds, so the names in `[tiers] check_config_names` (such as `Makefile`, `.pre-commit-config.yaml`, `conftest.py`, `pytest.ini`, `tox.ini`, `ruff.toml`, `tsconfig*.json` and the ESLint, Prettier, Jest, Vitest and Playwright configurations) are Tier C by name in any folder, except a `[tiers] test_infrastructure` match. A file in `[tiers] split_toml` (by default `pyproject.toml`) is split: any change inside a `[tool.*]` table, or to a table header, is Tier C, and the rest, such as dependencies, is Tier B. The gate reads the file at the head to tell, because a patch's context lines don't show which table a line is in. Renaming the file away from that path is Tier C, as is renaming a file onto it with no readable diff. In an early project (below), these are Tier B unless another Tier C rule matches the file.

**Early projects** (`[tiers] early_project`, off by default). Early in a new project the check configuration, `.gitignore` and `Dockerfile` change often and matter little, and each change waiting for the owner holds up the work. When the owner turns this on, these are Tier B, so agents merge them after the independent review, with a `Confirm later` entry, and each reason from `gc-factory tier classify` names the setting:

- the files that define the checks (above), including a `[tool.*]` change or a rename of a `[tiers] split_toml` file;
- `.gitignore` in any folder;
- the entries of the project's `[tiers] tier_c` that are in the plugin's default list (`Dockerfile`, `.dockerignore`), recognised by value.

Everything else stays Tier C: `.factory/`, `.claude/`, everything under `.github/` (the CI workflows, issue forms, the PR template, `dependabot.yml`, `.github/actions/`), `CLAUDE.md`, `CLAUDE.local.md`, `.mcp.json`, this method, the concept, the milestone reports (unless sign-off is off, §4), every infrastructure file, every other `[tiers] tier_c` entry (including one naming the same file in a folder, such as `backend/Dockerfile`), and any `needs-human` PR or task. A file any of those matches stays Tier C, and a rename counts both paths. The CI workflows stay Tier C because a workflow does more than run checks. GitHub runs it with the repository's credentials: it can read every repository secret and ask for write access to contents and pull requests. So a workflow an agent merged could push to the default branch, or merge a Tier C PR through the API, without going through the merge gate. Branch protection with no required approvals would block the push but not the merge, and the gate doesn't read workflow contents, so only the reviewer would stand in the way. The owner accepts that an agent could weaken a check's configuration with only the independent reviewer to catch it, and the reviewer checks every released change for that. With the workflows Tier C, an agent can't remove or skip a CI job, though a released configuration file can change what a job runs (a `Makefile` target, a `[tool.pytest]` table). Every milestone report says the setting is on and recommends turning it off once the checks have settled.

**A setting change is a question.** The values in `.factory/config.toml` are the owner's choices, and merging a PR agrees to everything in it, so a change to one goes in a PR of its own, titled as the question ("Stop agents merging test and build settings?"), with its reason and effect in the header. Beside the config it may carry only its history: the narrative, a narrative entry file, and decision records. Anything else (`CLAUDE.md`, this method, the milestone reports, workflows, code) is unrelated. Work that needs both, such as renaming a CI job that `[checks] required` names, goes as two PRs, the question first. `gc-factory tier classify` blocks a PR that mixes them, naming the unrelated files, and `gc-factory tier queue` gives it the stage `rework`, so it never reaches the owner or gets `merge-now` until split. A PR with only the setting change is marked `question` in the queue. The current setting holds until the owner merges it (agreeing) or closes it (declining), and nothing waits on it. The PR that adds the config (setup) is exempt, and upgrades never change it.

**Infrastructure** (`[tiers.infra] paths`). By default an `infra/` folder and Terraform's files; `gc-factory config get tiers.infra.paths` prints the list in force, which is the default until the project sets its own. Every change to one of these files is Tier C, including a file moved out of `infra/`. A one-line change can open access to the public, change who pays or destroy stored data, and the lines that show it are often not the ones that changed, so the gate doesn't try to tell a safe change from the diff.

**Where the rules come from.** The merge gate reads `.factory/config.toml` from the default branch on the remote, not from the PR's branch, because a branch could carry a looser copy. It asks GitHub which branch is the default, for the repository of the `origin` remote, rather than taking the name from the working tree's config, which a branch can change. It then fetches that branch, and the fetch must succeed. It reads the branch with the checkout's replace refs (`git replace`) ignored, whatever the checkout's `core.useReplaceRefs` says, because they change what a commit reads as in that checkout only. It falls back to the working tree only when the branch has no config at all, as for a new repository's first PRs, and says so. In every other case where it can't read the branch (GitHub unreachable, the fetch failing or timing out, no such branch on `origin`, an invalid config there, or a working tree that names another repository), the gate's commands stop with a one-line error and judge nothing. The config is Tier C, so agents can't relax the rules without the human merging that. The gate's own code is in the plugin, outside the repo, so a project pins the plugin version to control when it changes, and the milestone report notes any upgrade. Tier rules are a safety net against mistakes, not a security boundary. Merging only through the gate is a rule in `CLAUDE.md`, and the settings back it up: they allow no raw `gh api` call, and deny `gh pr merge`, any `gh api` call that names a merge, any `gh api` call that names commit statuses, and any push to the default branch. Those deny rules match a command's text, so two kinds of command get past them: one that hides the endpoint in a file or a variable, and an allowed command that runs another command (`git rebase -x`, `git fetch --upload-pack=`, or a test or script an agent writes and runs under the test command). Behind the deny rules is a layer on GitHub: `gc-factory protect`, run by the owner, sets up a repository ruleset named `gc-factory` that requires a pull request for every change to the default branch (0 approvals) and refuses force pushes and its deletion, and turns on deleting merged branches. `gc-factory tier merge` merges through the pull request, so the ruleset doesn't stop it. Whether admins may bypass it is the owner's choice, `[branch_protection] admin_bypass` in the config. Agents act as the owner's account, so an admin bypass covers them too: the ruleset then holds every other account, and the deny rules stay the control on agents. Protection closes the push routes for agents as well, while the ruleset stands, once agents are on an account that isn't an admin: the bypass then covers only the owner. It doesn't stop a merge through the API, which it allows with no approvals, so for merges the rule and the deny rules are the only controls.

`gc-factory tier merge` refuses unless all of these hold:

- the owner's login is set in config, the PR is open, not a draft, from a branch in this repo, based on the default branch, mergeable, and CI is green: each required check passed as a check run (or as a commit status the config names), every other reported check passed, and, where checks run locally, the `gc-factory/checks` status passed against the default branch's current tip;
- it is Tier A or B and within the size limit (§7.2), counting removed lines towards the total only, and counting from after the PR's first commit when the latest Independent review confirms that commit is formatting only;
- the body has a `Closes` line for its task, and one "For human review" section, filled in, with no **Needs human:** item and no unresolved **Defect:** item;
- it has no `hold` label;
- it has an "Independent review" comment from the owner's account, and the latest one covers the head: it names the head, or checked a head of which the current head is a rebase with every commit unchanged (§8 steps 5 and 6). What a review checked is read from its first `Checked at` line that holds a full SHA, so a malformed line beside a valid one doesn't matter, and a review whose `Checked at` lines hold no full SHA between them covers nothing; for a PR that changes code or tests, it has a `Checks done:` line, and any `Checks done:` line it has states that the §7.3 checks were done;
- the "Delivery review" says "Verdict: merge" and names the head SHA;
- a Tier B PR has a `Confirm later` entry;
- a PR that touches the evaluation's trigger paths has an "Evaluation scores" comment naming the head SHA, with no fall in the score unless it gives a `Reason:`, and it doesn't also change the evaluation's expectations.

The gate pins the merge to the head SHA it checked and labels the PR `agent-merged`. A feature with resolved defects can merge after a clean second review, or after the lead accepts what remains of a second review with no new commit (§8), when the delivery step posts the Delivery review. The human can still revert any merge, or add `hold` to stop one. An oversized PR is split by the procedure in §7.2.

## 10. Measuring it

The lead reports these at each milestone. Thresholds are starting proposals, and they get adjusted after the first milestone.

| Measure | Target |
|---|---|
| PRs merged by agents (product code only) | At least 80% |
| Stop-the-line events per phase | As few as possible, each with a reason |
| Agent-merged PRs later reverted or needing a behaviour fix | No more than 1 in 10 |
| Decisions the human overturns at review | No more than 1 in 5 |
| Rework rounds per PR | Falling over time |
| Defects found by review that the tests should have caught | Falling over time |
| Tasks reworked because the plan was wrong | Reported |
| Usage pauses per phase, and usage per task | Reported |

The share of agent merges counts product code only, because changes to the automation and the infrastructure are Tier C by rule (except what an early project releases, §9) and say nothing about trust. If a failure rate is exceeded, the tier rules tighten through a normal Tier C PR. The test author's value is judged from these numbers too. If the extra agent adds cost without reducing defects, it can be limited to high-risk tasks.

### The improvement loop

Friction is recorded as it happens and reviewed once per milestone:

- Each batch report has a "Friction" section: rework rounds and defects found, permission prompts (those the agents report), usage pauses and cut-offs, failed gates and escalations.
- Workers, test authors and reviewers may add one line, `**Friction:** <what wasted effort>`, to their report. The batch workflow collects these into its result's `friction`.
- The milestone report's "Process review" (§4) gives every friction item and proposal, and every follow-up with no task, a status with its evidence and a recommendation: address, accept or defer. The human may add notes of their own.
- Once the milestone report is merged, the lead opens a `process` task for each process change marked address that the human didn't reject, stating what should improve and which measure shows it, at most three per phase. `process` tasks follow the normal tier rules, so changes to the automation are Tier C.
- At each milestone the lead records what the phase taught about the method in "Project-specific" below, including what didn't work.
- Friction data is kept in the Phase Log (§4): the lead merges each batch's "Friction" section into it, records its own friction there as it happens, and adds the human's notes.

| Signal | Suggests |
|---|---|
| Repeated rework on the same kind of defect | A missing test, check or `docs/REVIEW.md` line |
| Permission prompts for the same command | An allow list entry, proposed as a human step |
| Usage pauses or cut-offs mid-batch | Batches too large, or a model choice too costly |
| Gates failing for non-substantive reasons | A rule that is too strict or badly worded |
| Escalations to the lead for the same reason | A task template or architect gap |
| Parked PRs | Tasks that are too big or unclear |

Permission prompts are counted only when an agent reports them. Usage per task, overturned decisions and tasks reworked because the plan was wrong have no automatic source, and wait for automated metrics, which are worth building only once one or two milestones show which numbers matter.

## 11. Operating limits

The numbers below are defaults. Those the scripts read are set in `[limits]` in config; the rest are in the lead's skills, and the lead may change them.

- **Parallelism:** the number of tasks in progress depends on 5-hour usage, and `gc-factory usage` prints it as `parallel: <n>`: by default 10 while use is 50% or less or there is no 5-hour limit, 5 above that, 0 once a limit reaches the pause threshold (90%), and 3 if usage can't be read. Each task uses one test author and then one worker. A workflow run counts a task from its first build agent until its worker answers, rework included, against the `parallel` the lead passed it, and lowers that limit to the reading each task takes with its first agent; its reviewers, step agents and judgement calls, and the architect, don't count. One-off workers and reviewers the lead starts do count: the lead passes the next run a `parallel` less those still running, including its own starts for long-running tasks (§5.1). If the number drops, running tasks carry on and no more start until fewer are in progress. No two in-progress tasks touch the same files. At most two runs go at once (one, with `[pace] priority = "check-ins"`), the second started at the first's `closing:` (§5.3); by then the first has no test authors and only rework workers, so the limit needs no shared count, and a rare rework worker may briefly exceed it.
- **Sessions:** while its session is open the lead waits on `gc-factory status --wait`, a background command that reads GitHub every 5 minutes without a model turn and exits, waking the lead, for something the owner's account did, a `closing:` line (every task of a `--batch` has a PR), a workflow agent gone quiet, or a PR carrying an unresolved **Needs human:** item. The owner's account's activity is a merge of its PR, its comment or review (not an agent's review or report, nor a Phase Log note, which `gc-factory log note` marks with a hidden line, nor any other comment an agent heads `**Agent note:**`; every comment an agent posts that has no other agent heading starts with `**Agent note:**`), its PR turning conflicting or waiting too long, its triage request, or a change in the nightly run; a quiet agent is one with no activity for 30 minutes (the default of `--hung-minutes`), and at twice the `--hung-minutes` limit the lead stops its run and starts another that carries the unfinished items. On a public repository anyone can comment or open a PR, so another account's activity never wakes the lead; the report at the next wake only counts it. A merge is noticed within 5 minutes without the human prompting, and no model runs while nothing changes. When idle, the lead runs the waiter with `--idle-after 45m` and finishes when it exits that way, because restarting is cheaper than reloading a cold session. Each wake also runs `gc-factory tier queue --label`, which keeps the `merge-now` label right (§8 step 9), and when the waiter reports a PR that has been `ready-for-delivery-review` or `ready-to-merge` for more than 20 minutes, its workflow item has stopped, so a finished PR doesn't sit unnoticed: the run's result will list it, and once no running run holds it, the lead handles it as an orphan and puts it into a run. While a workflow run is going the lead doesn't end its session, because the run stops with it (§5.3). A usage pause doesn't count as idle: a 5-hour pause keeps the waiter but starts no new work, and a weekly pause stops it, leaving the allowance to the owner. With `[limits] weekly_resume` on, the lead instead schedules a one-shot check for after the weekly reset, which starts the waiter again and resumes the paused batch.
- **Long jobs:** a job of hours that runs outside any agent, such as a detached training run, is watched by a script, not by model turns or a watching agent. The lead runs `gc-factory watch plan <job> --expect <duration>` and follows what it prints: two one-shot looks (a health check at the job's first validation, and one a little after the expected finish, in case the watcher has not reported) and `gc-factory watch run <job>` as a background command. The command polls the project's status command (`[watch]` in the config) every few minutes, prints nothing while the job is healthy, and exits when it finishes, fails, goes stale or can't be reached, which wakes the lead. A running watcher counts as work in flight for idle shutdown. Limits: the watcher wakes only an open session and dies with it, and `lead start` lists recorded jobs with no watcher so a new session picks them up; an open session keeps finished agents' worktrees locked, so for jobs much longer than a day, end the session and start a new one, which costs only the start-up checks.
- **Context checkpoint (not fully resolved; the plugin's `docs/LEAD_CONTEXT.md` has the open question):** the lead can't clear or compact its own context, and stopping would end unattended work, so it lets automatic compaction happen and makes sure little depends on the summary. At every batch start and every batch close (after curating the Phase Log) it rewrites the handoff note: a short statement of the work in flight now, with no history, which needs no command or threshold. A batch can add tens of thousands of tokens, so compaction may come mid-batch. Agents keep running through it, the compaction hooks guide the summary to keep the lead's open work, and then send the lead back to its handoff note, the Phase Log and its open work. Agents don't depend on the lead's memory: a workflow run keeps going through compaction, and its end notification carries every escalation.
- **GitHub API:** GraphQL points (5,000 an hour) are shared across every agent, so read PRs and issues in loops through `gc-factory` (`gc-factory status --since <time>`), whose scripts use REST only, and the `gh` commands the settings allow. The settings allow no raw `gh api` call.
- **Worktrees:** each agent works in its own, under `.claude/worktrees/`, and leaves it clean: a plugin hook sends an agent back once if its worktree has uncommitted or untracked files or an operation in progress when it reports. `lead start` and `finish` remove each unlocked worktree whose committed work has merged and that has no operation in progress, with whatever uncommitted files it still holds: an agent commits what it keeps, so those files are not needed. They also remove a clean worktree or a branch whose commit GitHub holds for a PR closed without merging, and name the PR. They never remove a locked worktree or any other unmerged work, and print a command for the owner only for a removal that fails. The lead works in the main checkout, which nothing merges into, so `gc-factory lead sync` fast-forwards it whenever the lead sees a merge and before it works out where the phase stands; agents' worktrees start from the remote default branch, and agents fetch before they branch.
- **Permissions:** agents work within the allow list in `.claude/settings.json`. A plugin can't ship permission rules, so `/gc-factory:factory-init` shows a settings snippet. When `.claude/settings.json` doesn't exist, it writes the snippet into the setup PR on the human's yes, and the human approves it by merging; otherwise the human applies it. Agents never edit that file after setup. A permission prompt would wait for the human, so the list must cover every routine step, and no agent uses `--dangerously-skip-permissions`. Agents push their task branches only in the forms the snippet allows, each as a command by itself with nothing before `git`: `git push -u origin task-<ID>-<slug>`, `git push origin task-<ID>-<slug>`, `git push --force-with-lease origin task-<ID>-<slug>` and `git push origin --delete task-<ID>-<slug>`. Auto mode's classifier has refused agents' task-branch pushes in a form the snippet's allow rules were expected to match; Claude Code's documentation says such rules resolve before the classifier, so the cause is unknown. The plain push forms cover the allow rules' side, and an auto-mode exception covers the classifier's side. The classifier's exceptions are read only from the human's own `~/.claude/settings.json`, so `factory-init` offers the human an exception for task-branch pushes (`gc-factory automode` prints it) and adds it there only on the human's yes; it leaves out the default branch, pushes that don't name their task branch, other force pushes, and settings, rulesets and protection. No `gc-factory` command writes that file. A refused push is never retried another way: the agent reports the branch and the command.
- **Credentials:** agents use only the short-lived, limited identity the human sets up (see "Cloud resources"). They never handle keys or secrets directly.

### The compaction hooks

The plugin ships two hooks for compaction, in its `hooks/hooks.json`. The plugin's `docs/LEAD_CONTEXT.md` explains them and `hooks/hooks.json` has the code. Each prints one block of plain text.

A `PreCompact` hook (no matcher, so it covers automatic compaction and `/compact`) runs just before compaction. Claude Code passes what it prints to the model that writes the summary, as instructions, and doesn't add it to the conversation. It says that if the conversation ran `/gc-factory:lead-start`, the summary must keep the phase and batch in progress, each running workflow run (its run ID and items), questions from agents not yet answered, scheduled checks (the waiter and its `--since` time, and any usage check), and any usage pause with its reset time, PRs waiting on the lead, and decisions made since the handoff note was last written. Otherwise the summary is written as usual.

A `SessionStart` hook with the `compact` matcher runs when the session restarts from compaction. It prints one line, which is added to the new context:

> Context was just compacted. If this session ran /gc-factory:lead-start, follow its After compaction section before anything else. Subagents and any other session: ignore this.

That section of `/gc-factory:lead-start` has the lead read its handoff note and the Phase Log, then check running agents, scheduled checks and open PRs waiting on it. The summary is guided, not trusted: the handoff note, the board and GitHub still decide. Neither hook compacts, clears, starts or stops anything.

- **The `PreCompact` hook never blocks.** A hook can stop compaction (exit code 2 or a block decision), but Claude Code doesn't retry a blocked compaction. A routine one is skipped and the context keeps growing, and one recovering from the context limit makes the current request fail. Either would stop unattended work. The hook always exits 0 and prints plain text.
- **Why `SessionStart` for the second:** `PostCompact` can't add to the context. Its documented use is side effects, such as logging the summary.
- **Why plain text:** every session sees the text, and the test is a fact a session can check about itself, so the lead always gets it. Limiting a hook to the lead would need a marker file keyed by session ID, because a variable set by a Bash command never reaches the hook. A broken marker would silently hide the message from the one session that needs it, while a wrongly read message costs a few harmless reads.
- **Who changes them:** they change with the plugin version. A project that needs a different hook asks the human to add it to `.claude/settings.json`, because agents don't edit that file.

### Usage limits

Two limits can apply: a weekly one, and on some packages a 5-hour window. Agents are cut off when either reaches 100%. That costs no money and does no damage, because agents only repeat some work, so the aim for the 5-hour window is to use it fully and recover cheaply, and a hard stop would be out of proportion. The weekly limit needs more care, because reaching it can stop development and the human's own use for days.

`gc-factory usage` reads the limits and their reset times from the endpoint behind Claude Code's own usage view. It works out from each reply whether a 5-hour limit applies, so changing package needs no setting: with none, it prints `5-hour: no limit in force` and paces against the weekly limit alone. The endpoint is undocumented, so a failed lookup prints `usage unavailable` and work continues.

The weekly threshold is `pause_at`, with two exceptions. The human can have the lead set another until the weekly reset (`gc-factory usage --threshold <percent>`). With none set, it rises to `[limits] weekly_final_pause_at` (by default 99%) in the last five hours before the weekly reset, so that allowance about to expire is mostly used. The 5-hour threshold, where there is that limit, is always `pause_at`. Setup asks for both figures, `pause_at` (by default 90%) and `weekly_final_pause_at`, on every package.

- **Batch workflow:** takes `gc-factory usage` with each task's first build agent (a carried task's usage step does). When either limit reaches the pause threshold (by default 90%, `[limits] pause_at`, read from the default branch; the weekly one can differ, above), it starts no new task. Tasks already running carry on, then the run ends with the rest as `open` or `notStarted` and the pause line, with its limit and reset time, in its `friction`. If it reads `usage unavailable`, it carries on at the fallback and says so in its `friction`, so that pacing can't turn off unnoticed.
- **Lead:** for a 5-hour pause, schedules a one-shot check for shortly after the reset, then starts a new run with the paused batch's open PRs and branches as carried items and its tasks not started. For a weekly pause, it starts no new batches and stops its waiter, then follows the `weekly pause:` line from `gc-factory usage`. While the late rise is still ahead and would let work carry on (`check again at <time>`), it tells the human the pause and that time, schedules a one-shot check for just after it, and resumes the paused batch if usage no longer pauses; that work carries on past the reset. Otherwise, by default (`wait for the owner`), it flags the pause and reset time for the human, leaving the remaining allowance for the human's use. With `[limits] weekly_resume` on (`resume after the reset`, set by the owner in the Tier C config and read from the default branch), it schedules a one-shot check for just after the reset and resumes the paused batch as it does after a 5-hour pause.
- **Workers and test authors:** commit and push regularly, so a cut-off loses little.
- **Human:** shares both limits, and can tell the lead to pause, or to carry on past the weekly threshold. The lead sets a threshold only on the human's word in the conversation, then deletes any check scheduled for the weekly pause. To stop, it saves the value of `pause_at` (or the human's number), which also holds back the late rise until the reset. `--threshold default` goes back to normal, late rise included.

If an agent is cut off, its branch and worktree remain, and a new worker carries on from there. A scheduled check only fires while the lead's session is open. Otherwise, the next `/gc-factory:lead-start` picks the work up, and no timer outside the session restarts it, because that needs a safe unattended setup (the open question in the plugin's `docs/LEAD_CONTEXT.md`).

## 12. (Reserved)

Section numbers stay the same across projects and plugin versions, so the briefs can refer to them.

## 13. Where things live

Each kind of information has one home, and other documents link to it instead of repeating it. The paths are the defaults in `[docs]` in config.

| To find | Look in |
|---|---|
| What the project is and how to run it | `README.md` |
| Day-to-day rules and commands for agents | `CLAUDE.md` |
| How work runs here, as agents have learned it | `docs/OPERATING.md`, imported into `CLAUDE.md` |
| What the project is for | `docs/PROJECT_CONCEPT.md` |
| How the software is divided into blocks | `docs/ARCHITECTURE.md` |
| What the product should do, and in what order | `docs/PROJECT_PLAN.md` |
| How a phase will be built | `docs/phases/phase-<n>.md` |
| What failure looks like here | `docs/REVIEW.md` |
| Why a lasting choice was made | `docs/decisions/` |
| How the project came to be as it is | `docs/PROJECT_NARRATIVE.md`, with entries not yet folded in `docs/narrative/` |
| What a phase delivered, and what the human confirmed | `docs/milestones/phase-<n>.md` |
| Rules for how agents work | This document, then the plugin's agents and skills, then `CLAUDE.md` |
| Current work and its status | issues. Status: `gc-factory board show` |
| Decisions, friction and follow-ups for the current phase | The Phase Log (`gc-factory log where`), until the milestone report records them |
| Work put off on purpose, across phases | `docs/DEFERRED_WORK.md` |
| The risks the owner has knowingly accepted, and what would close each | `docs/RISKS.md` |
| What failure costs right now | `CLAUDE.md`, "Cost of failure" |
| The factory's settings | `.factory/config.toml` (`gc-factory config show`) |
| Permissions, applied by the human | `.claude/settings.json` |
| CI, task templates and the PR template | `.github/` |

`/gc-factory:factory-init` sets up this layout from the plugin's templates, and `/gc-factory:factory-doctor` checks that a project's setup still matches what the method needs.

### The document hierarchy

The project's documents form a hierarchy, and each level is written from the one above it:

1. **Concept** (`docs/PROJECT_CONCEPT.md`): what the project is about, its purpose and motivations. The human owns it.
2. **Architecture** (`docs/ARCHITECTURE.md`): the functional blocks that make up the software, or will. The architecture rules themselves are in `CLAUDE.md`, because every agent has it in context.
3. **Plan** (`docs/PROJECT_PLAN.md`): the phases, each with one or more epics and ending in a milestone, with its goal, exit criterion, demo and status.
4. **Phase design** (`docs/phases/phase-<n>.md`): turns one phase into its epics and tasks.
5. **Tasks:** issues.

A change at a higher level flows down. When the concept, architecture or plan changes, the architect revises the levels below it that no longer fit, and a narrative entry records the change. A change of project goal is stop-the-line (§6): agents report it, and don't make it.

### The current-state rule

Every document except `docs/PROJECT_NARRATIVE.md`, `docs/narrative/` and `docs/decisions/` describes the project as it is now. When something changes, the agent making the change updates those documents to the new state, and adds a narrative entry saying what changed and why, linking its decision record if there is one. The entry is a new file, `docs/narrative/<date>-<slug>.md`, not an edit to the narrative: PRs that run in parallel all add their entries, and a shared file conflicted on every rebase. The lead folds the files into `docs/PROJECT_NARRATIVE.md` at each milestone, so between milestones the narrative is in pieces. Dated "we used to do X" text doesn't belong in a current-state document: a reader who meets it can't tell which version is true. The history lives in one place instead.

- **Architect:** changes to the design, the plan and the tasks.
- **Worker:** documents its PR makes untrue, in the same PR, and a narrative entry when the change alters the design (a component, an interface between components, a rule or a lasting choice).
- **Lead:** the phase's status, the cost of failure, and the narrative entries (files) for a phase closing, a change of plan or a change to how the project is built.

The reviewer checks it on every PR: a missing update is a defect when it would mislead the next agent, and otherwise a note. `/gc-factory:lead-milestone` checks that the narrative records the phase's major changes before the report goes to the human, then folds the entry files into it. A decision record is never edited to change its decision: a new record supersedes it, and the narrative links both.

Some things are deliberately kept out of the default branch:

- **Worktrees:** `.claude/worktrees/` is git-ignored.
- **Local settings and secrets:** `.env` and `.claude/settings.local.json` are git-ignored.
- **The lead's handoff note:** kept in Claude Code's memory folder, because it describes one session's state.

### What goes in `CLAUDE.md`

Every agent reads `CLAUDE.md` on every dispatch, so a long one makes each rule less likely to be followed. A line stays there if removing it would let an agent cause a failure that matters, skip a check, or decide what the human decides. Other know-how about how work runs here (resuming a stopped run, sharing a scarce resource) goes in the operating notes, `docs/OPERATING.md`, which `CLAUDE.md` imports, so agents still read it, and which agents keep current as Tier B work. Agents read both files as instructions and only `CLAUDE.md` is Tier C, so a note can't override or relax `CLAUDE.md`, or send agents to another file to follow; the reviewer checks each change to the notes against `CLAUDE.md`. Other lessons go to "Project-specific" below, the Phase Log or a decision record. `gc-factory doctor` reports `CLAUDE.md`'s size, the operating notes included, and the milestone review prunes it.

## 14. (Reserved)

Decisions about the method itself are recorded with the plugin. The project's own lasting decisions go in `docs/decisions/`, and its story in `docs/PROJECT_NARRATIVE.md`, fed by entry files in `docs/narrative/`.

## 15. Learnings

What building this way has taught, written as guidance. A project's own learnings go in "Project-specific" below.

### Conceptual

- **Measure the bottleneck before designing a fix.** Data on which PRs wait, and why, shows whether rules or execution hold work back. Adding supply to a stuck queue only makes it longer.
- **Reversibility decides human involvement.** Cheap-to-change decisions shouldn't wait. Harm to third parties, money, secrets and lost data should.
- **Spend human time on working software and decisions.** A milestone with a demo gives the human more than reading diffs does.
- **Tests and review do different jobs.** Tests check the cases somebody thought of, and independent review looks for the rest, including in work that has passed its tests.
- **Separate authors help.** Tests written from the task don't inherit the code's assumptions.
- **Keep orchestration out of the accountable agent's context.** Run each batch as a workflow script, so the lead's context stays on the phase, and call a model only for the work and for the judgement calls.
- **A hard stop can be out of proportion.** Reaching the 5-hour limit costs only repeated work, so pacing and resume beat a blocking hook. The weekly limit needs more care.
- **The rules that govern agents need the closest scrutiny.** They fail quietly, and agents shouldn't be able to loosen them.
- **Review has diminishing returns on rule code.** Each further review of a rule change finds narrower gaps. Agree a stopping rule, and treat tier rules as a safety net against mistakes, not a security boundary.
- **A single large process PR is expensive to review.** Split rule changes from document changes where possible.
- **Tell agents what failure costs.** Reviewers given no sense of stakes treat every gap as a defect. State the stakes once, where every agent sees them, and have the human confirm them at each milestone.
- **Settle the rule before reworking.** A task that names a symptom can take four or five review rounds; with its design settled first, a similar task takes two.
- **Measure agent merges on product code.** Early in a project most PRs change the automation or infrastructure, which is Tier C by rule, so the share of agent merges says nothing about trust.
- **A human's merge can overtake agents.** A PR can merge during its review, or with a comment unactioned. A draft shows the status of a review, but it doesn't stop a comment being missed, so the lead checks for comments too.
- **What doesn't work: a rule with no enforcement.** A review limit that nothing enforces gets passed. A brief saying "one report" is missed often, though at no real cost.
- **Don't shape a design around process friction.** When a document's PR has no owner, the fix is to assign one, not to move the document somewhere worse.
- **A batch fixed at its start beats a growing one.** A delivery manager given more and more tasks runs for hours and loses track of reviewed PRs. Fixed batches of a few tasks, with the next batch started straight away, end the queue waits.
- **Rank designs by what they cost to run, not by how much process they need.** A contract change is a one-off; a recurring read is paid on every run.
- **Ask what already handles the failure before adding a guard.** A guard against a failure a later step already handles can cost a read per item on every run.
- **On a public repo, trust only the owner's login.** A check on the account type lets any GitHub user's comment through, because every account's type is `User`; filter by login.
- **Write interim habits down at the milestone.** A lesson that lives only in the lead's handoff note has to be taught again to every new agent. Put it in `CLAUDE.md`, or propose it for the plugin's briefs.
- **What doesn't work:** a status check that reads only comment headings, which misses a **Needs human:** item; and sizing a task without its tests, which splits a fully tested feature after review.

### Practical

- **Test a tool's capability before designing around it.** An assumed limit, such as "subagents can't start subagents", can be wrong, and one small test settles it.
- **Write check rules against real data shapes.** A rule can pass a test whose input never appears in the real file, and a feature can pass its tests while being broken on real data, because only the unit tests set the field it reads.
- **Match the whole class of change, not one example.** Read the whole patch when context decides meaning: a one-line `member` or `default` change shows its risk only through the lines around it.
- **Keep line-based gate regexes on their line.** `\W` and `\s` cross newlines, so an empty `Reason:` can pass by matching the next line. Placeholders like `n/a` must not satisfy a gate either.
- **Check briefs under the isolation the agent runs with.** Isolated agents are refused git against sibling worktrees and in compound commands.
- **Stubs must copy real side effects.** A stub that leaves out a side effect, such as a tool writing its lock file, hides a defect that stops the first real run.
- **A mutation spot-check is cheap.** It finds tests that can't fail, including tests of the gate's own patterns.
- **A "Resolved" marker is a claim to verify, not evidence.** Later reviews find markers that overclaim.
- **Agents don't edit their own permission settings.** Plan that change as a human step, and never route round a refusal.
- **Agents post as the owner's account.** GitHub doesn't notify the owner of those comments, so status must be visible in the lead chat or in the task's status.
- **Check the token after a `gh` re-login.** An invalid token falls back silently to 60 anonymous calls an hour.
- **Reversing a recorded decision needs a new decision record.** Reviewers should catch a decision being overturned without one.
- **A `Closes` line marks a task done on merge, even if human steps remain.** Put steps the human must take after the merge in a task of their own.
- **Rebases rewrite SHAs.** Remap "Resolved in" markers afterwards, and use each merge order to limit conflicts on shared files.
- **The role that can run a check must own it.** Subagents may not be able to run the evaluation, so the lead owns it.
- **A promise to record something is not a record.** A slip reported to the human as recorded, but kept only in the handoff note, is lost when the next session overwrites it. Write it down in the same step, and reconcile before finishing.
- **Measure agent context from the transcript.** Claude Code records token counts per turn. The lead's context grows by tens of thousands of tokens a batch, and most of that is its own work, not file reads.
- **The git stash list is shared across worktrees.** Never use bare stash commands in a shared repo.

## Project-specific

How this repo, the plugin itself, applies the method. Everything above is the method as the plugin ships it; an upgrade replaces it and keeps this section.

- **The product is the plugin, and the factory runs from the installed copy.** That is the copy installed in the owner's user scope from this repository's marketplace, shared with the alpha-test project. Merging to `main` changes what the next update brings, not what agents here run, so the plugin's code is protected by where it runs (decision records 0025, 0034 and 0045), and most PRs are Tier A or B. The delivery manager merges them after the independent review. Agents run only the installed copy for a factory step, and `gc-factory` refuses to merge or post a status from a checkout of this repo, so every merge goes through released code (decision record 0059).
- **Updating the installed plugin is the owner's control point.** An update installs a new copy only when the manifest's version has risen (`docs/DEPENDENCY_ASSUMPTIONS.md` CC-13), and it installs the commit the marketplace entry's `ref` names, the release's tag `v<version>` (CC-31), so a merged change reaches a project only through a release and then an update, and what merges after a release waits for the next one. The code that enforces the limits is reviewed at each release, not PR by PR (decision records 0059 and 0075):
  - **When the version rises.** By default at the end of each phase: the milestone report PR raises the minor number, carries the release review, the manifest check and the change list, and the owner's merge of it is the release. A release in the middle of a phase raises the patch number (0.7.1, 0.7.2), as long as it is backwards compatible. It needs a reason, which the lead states to the owner before opening a release PR of its own, such as something the owner has to test, something agents here need from the installed copy, or a phase of gate work whose review would otherwise grow long. Without one, the release waits for the milestone, and a phase isn't organised around a release. Not while `[tiers] early_project` is on, unless there is a clear need (this repo's is off).
  - **The version raise.** The PR carrying a release raises the version in the five places `tests/test_version.py` checks, the fifth being the marketplace entry's `ref`, and regenerates `uv.lock`.
  - **The release review.** The release PR's "For human review" carries the output of `uv run python tests/release_review.py`, run after `git fetch origin --tags` so that it covers `main` as it is, from the newest `v*` tag, with any removed or changed rule test as its own item, and two commands for the owner: the code's full diff (`uv run python tests/release_review.py --diff <file>`) and the test files' diff (`git diff <since> origin/main -- tests/`, where `<since>` is the first SHA in the summary's header).
  - **When it runs.** The lead runs it last, just before the release PR goes to the owner, and runs it again and replaces the section if anything merges to `main` before the owner merges the release, so the summary's closing SHA is `main`'s. The update installs the release tag, not `main` as it stands (the register's pin entry, CC-31), so what merges after the release doesn't reach it. The owner reviews every listed change before merging; the Phase Log records the release.
  - **The manifest check.** Before the release PR goes to the owner, the lead runs `claude plugin validate .`, because the plugin's layout reaches projects only through a release, and puts its result in the release PR. It runs again with the release review, so a change merged after it is covered (decision record 0074).
  - **The change list.** The release PR's plain-words list of what the release brings is written from each PR's diff (`gh pr diff <n>`), not from commit or PR titles, which can be wrong or out of date. It is also the GitHub release's notes, ending with the PR's link.
  - **The release task** carries `needs-human`: a version change alone is Tier B by its files, and the release is the owner's control point.
  - **An unconfirmed register entry.** Before a release that relies on a `docs/DEPENDENCY_ASSUMPTIONS.md` entry not yet confirmed, run the entry's check on the setup the projects will use, or write the fallback into the instruction that relies on it.
  - **Tag and publish.** Once the owner merges the release, the lead runs `gh release create v<version> --target <the merge commit's full SHA> --title v<version> --notes-file <the change list>`, which creates the tag and the release together, then `git fetch origin --tags`, checks that `git rev-parse v<version>^{commit}` is the merge commit, records the release in the Phase Log, and only then tells the owner to update: before the tag exists, the marketplace names a tag GitHub doesn't have. Tags are never moved or deleted, and the `release tags` ruleset refuses both (GH-20): a release published wrong is followed by a patch release.

  Once the lead has tagged the release, the owner runs `claude plugin marketplace update gc-factory` and `claude plugin update gc-factory@gc-factory`, then, in each open session of both projects (this repo and the alpha-test project, decision record 0045), once no workflow run is going, runs `/clear`, `/reload-plugins` and `! type -a gc-factory | tail -1`, whose path must name the new version, before restarting the lead with `/gc-factory:lead-start`. `/clear` alone keeps the copy already loaded (`docs/DEPENDENCY_ASSUMPTIONS.md` CC-14). If the path names the old version, or the release changes `hooks/`, which the reload is not known to pick up, the owner quits Claude Code fully and starts it again instead; the lead says which when it tells the owner to update. The update reaches the alpha-test project at the same time. When the method version rose, `doctor` then shows this file behind, and the lead files a task for the upgrade, then opens its PR (`gc-factory upgrade`), so that a batch run reviews it against the installed plugin's template; the owner merges it (Tier C). Between updates this file may lag `templates/docs/AUTOMATION.md`.
- **The dependency register is sampled at each review point.** `docs/DEPENDENCY_ASSUMPTIONS.md` lists what the plugin assumes about Claude Code, GitHub and the Anthropic account. At each factory analysis, each milestone, and before every plugin release or update, the lead confirms a sample: the `silent` entries that the release notes of the current Claude Code or `gh` touch, plus the three `silent` entries confirmed longest ago or never, so every entry is reached in turn. The lead records each result in the register's "Last confirmed" and the versions in the milestone report (decision records 0049 and 0074).
- **Tracking.** Tasks are issues and phases are milestones. Issue numbers replaced the old `T<n>` IDs from `docs/BACKLOG.md`; each issue ends with a line naming its old ID.
- **Checks.** CI (`.github/workflows/ci.yml`) runs two checks on every PR, `lint` and `test`, and `[checks] required` names both. Before each PR, also run the name check in `CLAUDE.md`, which CI doesn't.
- **What Phase 4 taught** ([milestone report](milestones/phase-4.md)):
  - **A copy outside the repo works, and adding or removing a config key is where it costs.** Agents merged 26 of 33 plugin PRs. But a PR that removes or adds a config key makes the worktrees' own `gc-factory` refuse this repo's config, so reviewers use the copy outside the repo, and a new key for this repo's own config goes in its own PR after the owner updates the installed plugin.
  - **Cut a large change by rule, never by file type, and keep a removal whole.** Splitting old T28 (PR #17) by file type broke `main` three ways (briefs calling removed commands, then no route to Ready), and every part was Tier C anyway, so the split saved the owner no merges. A removal and a reformat each went as one PR over the size limit, by the owner's waiver.
  - **An allow rule didn't stop the classifier refusing a push.** Auto mode refused ten task-branch pushes in Phase 4, some in forms the allow rules were expected to match; why is unknown, since Claude Code's documentation says allow rules resolve first. Auto mode reads its own `autoMode` settings only from the user's or managed settings or a `--settings` file, never from a project's `.claude/settings.json`, and a plugin can't contribute them, so the exception for task-branch pushes lives in the owner's own settings (#77, PR #81). A push wrapped in `timeout 120` was refused where the plain form went through: write each push in exactly the form the allow rules name, as a command by itself. When a push is refused, an agent reports the exact command at once and doesn't retry.
  - **Deny rules match a command's text only.** They stop the direct routes to `main`, but not a command that runs another command, which the owner accepted at this stage (PR #49). Read each rule as the installed Claude Code reads it: the task-branch push rules ending `:*` never matched, and their tests had passed.
  - **Review still catches what tests pass.** Six defects this phase passed their tests. One was a parser tested on the template's forms of a field rather than the forms agents had written in past PRs, so test a parser of agent-written text against real examples. Another, in the fix for the gate's fallback to the working tree's rules (#79, PR #82), let replace refs in the agent's checkout decide the rules: a test read 9999 where 400 was expected, and the suite passed. The fallback itself was older than the phase.
  - **A switch that loosens a limit is judged like the limit.** The autonomy settings (PRs #86 and #87) live in the fixed Tier C config, and each is read from the default branch where it takes effect, not only where it is reported: the first version of `weekly_resume` was reported from the default branch but acted on from the working tree. And a released path is judged by what it can do, not by its name: a CI workflow released as "check configuration" could read every secret and merge around the gate, so workflows stay Tier C.
  - **Most friction came from the harness, not the method.** Compound commands, heredocs and interactive commands were refused or hung in every batch, and untracked files kept worktrees from being removed.
  - **A label beats the chat for telling the owner what to do.** The owner couldn't see which PR was ready from GitHub until a script-owned `merge-now` label marked it.
- **What Phase 4B taught** ([milestone report](milestones/phase-4B.md)):
  - **A phase of gate and method changes goes mostly to the owner.** Agents merged 39 of 58 plugin PRs (67%), down from 79%. That was not because reviews failed: the PRs changed the gate, the tier rules or the method, which go to the owner by rule. Plan a phase like this with the owner's merges in mind, and batch the Tier A and B work alongside them.
  - **Each control we added needed a second look at what it really stops.** Branch protection with an admin bypass doesn't stop agents acting as an admin (record 0053). A local status can be posted by any process with the login, and so can a check run from a workflow an agent pushes (`docs/RISKS.md` entries 3 and 7). An agent's comment can lower the size count (entry 8). Write down each control's real reach before relying on it, and record the remainder as an accepted risk.
  - **An investigation before a design saved work.** #104 showed that agents a delivery manager starts run in the foreground, and #108 that a background command's exit wakes an idle session. Each settled its design (#105, #109) before anyone built it.
  - **Cheap review notes bred tasks, and each round was smaller.** Batches 24 to 31 each filed tasks from the previous batch's cheap notes. Since 13 December, cheap notes carry to the milestone, and this report gives each a status.
  - **A tight size limit can cost correctness.** PR #213 was trimmed to 399 of 400 source lines, and the trim dropped a guard and a test that the PR text still claimed. Diff a trim commit against the one before it.
  - **A local commit on `main` stops the lead's sync.** The owner's unpushed settings commit kept `lead start` from fast-forwarding for a session. Push a settings change as soon as it is made.
- **What Phase 5 taught** ([milestone report](milestones/phase-5.md)):
  - **Scripting the loop cut the delivery manager, not the lead.** The batch workflow brought the delivery manager's tokens per merged PR from about 187,000 to under 64,000, but the step agents added about as much, and the lead's share depends on how long its sessions run between batches. Measure a saving over several batches, not one.
  - **A live check of one setup isn't a check of another.** The Workflow tool ran a script from the session's scratch folder (#217), and refused the same script in the plugin's folder at the first real run (CC-21). Check an assumption on the setup that will run it.
  - **Hardening a pattern list by rounds is a sign to remove it.** The test-only rework route needed five rounds and still had gaps; retiring it (record 0065) cost one review per rework.
  - **Brief the architect with the outcome, not a task per step.** The release work came back as six tasks for what the owner saw as two.
  - **A PR with no task gets no review.** The batch workflow takes only items tied to a task, so the lead files one before opening any PR.
- **What Phase 6 taught** ([milestone report](milestones/phase-6.md)):
  - **Cutting rules saves less than the estimate.** The rules review estimated a fifth fewer role words; the cuts gave 12%, because reviews restore words that carry limits and the owner's chosen additions add some back. Estimate a cut with slack, and report the figure rather than require it.
  - **A gate rule hardened by rounds settles when the task states the rule.** Review coverage took three fixes (PRs #402, #406, #410). The third settled it by stating the rule meant to hold (a review that tries to name its commit and fails covers nothing) and asking the worker to check every comment format that reaches the code.
  - **A hold the scripts don't know about isn't held.** The batch workflow merged a `docs/REVIEW.md` PR during the release hold, because the hold lived only in documents. A wait that matters belongs in the tool that would break it, or in a change that removes the need for it, as tagged releases did.
  - **The lead's own task text needs the same checks as a PR.** Two false claims came from task text (#454, #358) and reached review. Check a task's claims about what the gate or the settings allow against the code before filing.
  - **Measure where the tokens go, not only orchestration.** The reviewer spent about 970,535 tokens per agent merge, about 43% of all agents' tokens, and no target covered it. Compare a per-PR figure with an earlier phase's only over the same count of PRs.
- **What Phase 7 taught** ([milestone report](milestones/phase-7.md)):
  - **Take a baseline that matches the work.** Tokens per review fell from about 527,000 to 281,000 before the change meant to lower them was installed, probably because the tasks were smaller and the models newer. A target set from one phase's average can be met with no saving: compare PRs of similar size, on the same models.
  - **A second reviewer asked after the first has cleared the work shows little.** Codex found nothing on five merged PRs, and nothing was known to be there. Test a reviewer on first drafts, before any rework.
  - **Gathering small corrections into one task keeps them cheap.** The first batch's review notes went into one documents task (#519) instead of one each, and it merged in one review.
