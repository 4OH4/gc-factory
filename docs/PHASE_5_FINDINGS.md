# Phase 5 findings: dynamic workflows and routines

Phase 5 makes the delivery manager's batch loop a dynamic workflow (a script that runs subagents in a fixed order), and replaces the lead's 15-minute check with a local poller (`docs/phases/phase-5.md`). The investigation in task T35 also looked at a second route, lead sessions started from GitHub events or schedules through routines (cloud sessions); the owner dropped that route on 2026-12-15 ([record 0056](decisions/0056-the-driver-stays-on-the-owners-machine.md)), and what was found about it is kept under "Routines, not pursued". This document says what T35 could settle, what it could not, what Phase 4B changed, and which Phase 5 tasks follow.

## How this was investigated, and the main caveat

The task asked for Claude Code's current documentation. Agents on this project may make no outbound HTTP requests, so **no documentation page was read**. The sources used instead are:

- the reference text for the `Workflow` tool and the `schedule` (routines) skill that ship inside Claude Code 2.1.333;
- `claude --help`, `claude plugin --help` and `claude plugin validate --help` on that version;
- one local spike, using this repo's existing tests (`tests/test_usage.py`, 37 pass);
- this repo's own documents.

So the answers below are "what the installed tool says about itself", not "what the documentation promises". Where that is not enough, the question is marked unresolved with the reason. The workflow questions left open are settled by a live run in the lead's session (#217), which adds its results here.

## Answers

### 1. Can a plugin ship a workflow script?

**Unresolved; probably not today.**

- The Workflow tool reference says scripts are passed inline or run from a file path, and that "saved" workflows can be started by name ("same registry as `{name: ...}`"). It does not say where saved workflows are stored or whether a plugin can add to that registry.
- `claude --help` lists "workflows" as a customisation category (beside hooks, agents and skills) that safe mode switches off. So workflows are a loadable customisation, but nothing says a plugin can supply them.
- `claude plugin validate` is described as checking "the skills, agents, and commands in a directory". Workflows are not named.

How to settle it: add a trivial `workflows/` directory to a throwaway plugin, install it with `--plugin-dir`, and see whether `claude plugin details` lists it. This is a ten-minute local spike and needs no credentials. It was not run in this task: the result would only show up in a freshly started Claude session, and the choice was to leave it to the live run (#217) rather than stretch this one.

If a plugin cannot ship one, the fallback is cheap: a skill (for example `lead-start`) holds the script text and tells the lead to pass it to the Workflow tool inline. A script cannot call `gc-factory` itself, because it has no filesystem or Node.js access. Anything it needs from `gc-factory` (usage, PR states, task lists) must come in as `args` or through an `agent()` call that runs the command and returns the result. The rule "briefs call `gc-factory` by name" then holds for those agents' briefs.

### 2. Can a workflow start the plugin's own agents, in worktrees?

**Partly answered; the plugin-agent half is unresolved.**

- Answered: `agent()` takes `isolation: 'worktree'` (a fresh git worktree per agent, removed if unchanged) and `agentType`, which "resolves from the same registry as the Agent tool" and appends structured-output instructions to a custom agent's own prompt. So a workflow can start a named agent in a worktree.
- Unresolved: whether plugin agents appear in that registry under the name `gc-factory:worker`, or only after the plugin is loaded in that session. This is likely, since the Agent tool already starts them, but it is untested.
- Constraints that matter for the design. Worktree setup costs roughly 0.2 to 0.5 seconds and disk per agent, which is small next to a task. The workflow's agents are capped at 16 at once (or fewer, depending on CPU count), and the cap depends on CPU count (reported as min(16, CPUs - 2)), so it falls below the factory's usage-paced limit of 10 on a machine with fewer than 12 CPUs. It does not bind on a typical workstation, but the script should read the limit rather than assume it. A script cannot read the clock or use random numbers, so anything time-based, such as the 20-minute stalled-PR check, has to come in as an argument or stay in the lead.
- The factory's worker, reviewer and test author already run in their own worktrees today. The workflow replaces the delivery manager's *ordering* of steps, not the roles.
- Also unresolved: does the lead's session stay free to act while a workflow it started runs, and can a background subagent call the Workflow tool at all (the fallback if the lead isn't free)? And the installed reference says workflows run only once the user has opted in, so does an unattended run need that opt-in each time? An unattended batch loop depends on these answers, which #217 settles.

### 3. What does each cost compared with today's loop?

**Partly answered, from this repo's documents; the saving is measured from transcripts (#218).**

- Today: the lead's 15-minute check re-reads a cached context (the prompt cache lasts about an hour, per `skills/lead-start/SKILL.md`), and the session stops after three quiet checks. The cost is small and is spent only while a session is open.
- A workflow: one script drives a batch. Each `agent()` call starts a subagent with its own context, as today's nested subagents do, so the test author's, worker's and reviewer's cost should be the same. The saving is in the delivery manager: today a model session re-reads its brief and its growing context at every step of every task; with the script, a model is called only for a judgement, with a short brief and only that task's facts. It should also drift less over a long batch. Neither has been measured; #218 measures the first.
- A local poller: it reads GitHub with `gc-factory status`'s calls and spends no model tokens until it has news, so the lead's quiet checks cost nothing.

## What Phase 4B changed

Phase 4B changed the loop these findings were written against:

- **Rounds with no long waits** (#105, [0048](decisions/0048-long-work-and-delivery-manager-rounds.md)): the delivery manager starts agents in the background and ends its turn, and long tasks are the lead's one-offs. A workflow's pipeline does the same job without rounds: each task moves on as soon as its own stage finishes. Long tasks stay the lead's.
- **`gc-factory watch`** (#109, [0055](decisions/0055-watch-long-jobs-with-a-script.md)): a background command that exits on a change, so a model wakes only then. The lead's poller (#226) follows the same pattern for GitHub, and a script cannot read the clock, so time-based checks such as the stalled-PR check belong in the poller, not the workflow.
- **`gc-factory checks`** (#99) and local checks: in local mode no CI check run follows each push, so there is no GitHub event to react to; the merge check runs on the machine. A workflow's delivery step runs it through `gc-factory deliver` (#225).
- **#107 and #28**: the parallel-work setting waits for #28, which the owner holds. Once released, it is revised to count workflow runs rather than delivery managers.

## Routines, not pursued

The owner dropped this route on 2026-12-15 ([0056](decisions/0056-the-driver-stays-on-the-owners-machine.md)): a session started by an event on a public repository could be started by any account. What the investigation found is kept for any record that revisits it.

### Which GitHub events can start a routine? Does the plugin load there?

**Unresolved.**

- The `schedule` reference describes routines only as cloud sessions started by a cron expression (minimum interval one hour) or once at a set time. It lists create, update, run-now and list actions and nothing about GitHub event triggers. The task's premise (starting on events) is therefore **not confirmed** by anything installed. If routines support only schedules, they give hourly polling at best, which is slower than today's 15 minutes and so no improvement.
- A routine's session gets a fresh git checkout of the repository, an environment, an allowed-tools list and optional MCP connectors. Nothing says plugins are installed. `claude plugin` has project-scope install, which writes to `.claude/settings.json` in the repo. That file is human-owned here (CLAUDE.md forbids agents editing it), and this repo runs the plugin installed in the owner's user scope, outside the repo (decision 0034, as #127's record amends it), so a cloud checkout would not see the plugin.
- Two things are tied to the cloud session regardless: the routine has no local files or environment variables, and agents there would need a GitHub credential to merge through `gc-factory tier merge`. That is a credentials question and the task says to stop and ask.

How to settle it: create one scheduled routine in the default cloud environment that only runs `claude plugin list` and `gc-factory help`, and read its run log. This needs a cloud environment and the owner's consent, so it was not done.

### What happens to `gc-factory usage` in a cloud session?

**Answered for the "no token file" case by an existing test; what a cloud session provides is assumed.**

`usage` reads `~/.claude/.credentials.json`. A cloud session is assumed to be a fresh machine with no such file; that is not confirmed. `tests/test_usage.py::test_missing_credentials_mean_unavailable` shows what happens when the file is missing: the output is `usage unavailable (FileNotFoundError)` followed by `parallel: 3`, exit status 0. So it fails open on a missing token file, as rule 6 in CLAUDE.md requires, and the delivery manager carries on with three tasks at once.

Two consequences:

- Usage pacing would not work in the cloud. A cloud agent would run at the fixed unreadable figure (3) and could not pause at 90% of the 5-hour limit.
- Whether a cloud session's usage is billed to the same allowance as local sessions is unresolved; the installed text does not say. If it is, pacing matters more there, not less.

Not tried: setting a token in the cloud environment, because that is a credential and a decision for the owner.

### How would an evaluation that needs local data run in a cloud session?

**Unresolved.** A routine's session has a fresh checkout and no local files, so any evaluation that reads data kept outside the repository cannot run there as it does today. Whether the data could be supplied (a connector, an environment setting) only a cloud trial could show, and it may involve credentials. Evaluations stay in local sessions.

## Phase 5 tasks

The investigation proposed five tasks, T-A to T-E. The workflow half went ahead, rewritten against Phase 4B's loop and the owner's direction of 2026-12-15 to keep the delivery manager's judgement and script the rest; the routine half was dropped.

- **T-A, the spike,** is #217: a live run of the Workflow tool from the lead's session, answering questions 1 and 2 and the opt-in question, with the owner at hand. It adds a section, "What a live run showed", to this document.
- **T-B, the loop as a workflow script,** is three tasks: delivery as one command, `gc-factory deliver` (#225); the batch workflow script, which calls the delivery-manager agent only for judgement calls (#229); and the switch-over, where the lead runs each batch with it (#230). The script ships as a file the lead runs by path, so question 1 no longer blocks it, and its tests run it under Node with stub agents rather than on the eval fixture.
- **A local poller** replaces the 15-minute check (#226), which T-C and T-D had aimed to replace with routines.
- **T-C and T-D** are dropped ([0056](decisions/0056-the-driver-stays-on-the-owners-machine.md)).
- **T-E, measuring,** is #218: tokens by role from this repo's session transcripts, rather than a comparison on the eval fixture, which still doesn't run.

## Measuring

The phase's exit criterion is the orchestration tokens spent per merged PR, counted from session transcripts by `tests/token_use.py` (a development script, not shipped). The baseline window is Phase 4B's batches 25 to 33, 2026-12-12 12:38 UTC to 2026-12-14 21:50 UTC, in which agents merged 14 PRs (counted from the `agent-merged` label's merge times, which matches the architect's count from the Phase 4B log). Count merged PRs the same way for every window: only those labelled `agent-merged`, not PRs the owner merged. The script weights tokens by price relative to fresh input: output 5, cache write 1.25 (2 for one-hour cache writes, which Claude Code reports separately), cache read 0.1. The lead runs the script over that window after #218 merges, records the figure with `gc-factory log note`, and runs it again over Phase 5's first batch driven by the batch workflow, for the milestone report. Lower is better.

## What needs the owner

- Being at hand for #217's live run, in case an unattended workflow start raises a prompt.
- Applying `gc-factory settings` again if #217 finds that an unattended start needs a standing permission rule, which #230 would add to the snippet.

## Sources

- Workflow tool reference (`agent()`, `isolation`, `agentType`, concurrency cap, no clock) and `schedule` reference (routine fields, one-hour minimum, environments), as shipped in Claude Code 2.1.333.
- `claude --help`, `claude plugin --help`, `claude plugin validate --help`, run locally.
- `tests/test_usage.py` and `scripts/gc_factory/usage.py`; `skills/lead-start/SKILL.md`; `docs/AUTOMATION.md` §11; `docs/DEFERRED_WORK.md`; decisions 0009, 0013 and 0034.
