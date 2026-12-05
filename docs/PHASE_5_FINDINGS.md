# Phase 5 findings: dynamic workflows and routines

Phase 5 proposes two changes. The delivery manager's batch loop would become a dynamic workflow (a script that runs subagents in a fixed order). Lead sessions would start from GitHub events through routines (cloud sessions started on a schedule), instead of the lead polling every 15 minutes. This document says what task T35 could settle, what it could not, and which Phase 5 tasks follow.

## How this was investigated, and the main caveat

The task asked for Claude Code's current documentation. Agents on this project may make no outbound HTTP requests, so **no documentation page was read**. The sources used instead are:

- the reference text for the `Workflow` tool and the `schedule` (routines) skill that ship inside Claude Code 2.1.333;
- `claude --help`, `claude plugin --help` and `claude plugin validate --help` on that version;
- one local spike, using this repo's existing tests (`tests/test_usage.py`, 37 pass);
- this repo's own documents.

So the answers below are "what the installed tool says about itself", not "what the documentation promises". Where that is not enough, the question is marked unresolved with the reason. The owner's input is needed on the one thing that would settle most of them: running a routine in a cloud environment (see "What needs the owner").

## Answers

### 1. Can a plugin ship a workflow script?

**Unresolved; probably not today.**

- The Workflow tool reference says scripts are passed inline or run from a file path, and that "saved" workflows can be started by name ("same registry as `{name: ...}`"). It does not say where saved workflows are stored or whether a plugin can add to that registry.
- `claude --help` lists "workflows" as a customisation category (beside hooks, agents and skills) that safe mode switches off. So workflows are a loadable customisation, but nothing says a plugin can supply them.
- `claude plugin validate` is described as checking "the skills, agents, and commands in a directory". Workflows are not named.

How to settle it: add a trivial `workflows/` directory to a throwaway plugin, install it with `--plugin-dir`, and see whether `claude plugin details` lists it. This is a ten-minute local spike and needs no credentials. It was not run in this task: the result would only show up in a freshly started Claude session, and the choice was to leave it to the first Phase 5 task below rather than stretch this one.

If a plugin cannot ship one, the fallback is cheap: a skill (for example `lead-start`) holds the script text and tells the lead to pass it to the Workflow tool inline. A script cannot call `gc-factory` itself, because it has no filesystem or Node.js access. Anything it needs from `gc-factory` (usage, PR states, task lists) must come in as `args` or through an `agent()` call that runs the command and returns the result. The rule "briefs call `gc-factory` by name" then holds for those agents' briefs.

### 2. Can a workflow start the plugin's own agents, in worktrees?

**Partly answered; the plugin-agent half is unresolved.**

- Answered: `agent()` takes `isolation: 'worktree'` (a fresh git worktree per agent, removed if unchanged) and `agentType`, which "resolves from the same registry as the Agent tool" and appends structured-output instructions to a custom agent's own prompt. So a workflow can start a named agent in a worktree.
- Unresolved: whether plugin agents appear in that registry under the name `gc-factory:worker`, or only after the plugin is loaded in that session. This is likely, since the Agent tool already starts them, but it is untested.
- Constraints that matter for the design. Worktree setup costs roughly 0.2 to 0.5 seconds and disk per agent, which is small next to a task. The workflow's agents are capped at 16 at once (or fewer, depending on CPU count), and the cap depends on CPU count (reported as min(16, CPUs - 2)), so it falls below the factory's usage-paced limit of 10 on a machine with fewer than 12 CPUs. It does not bind on a typical workstation, but the script should read the limit rather than assume it. A script cannot read the clock or use random numbers, so anything time-based, such as the 20-minute stalled-PR check, has to come in as an argument or stay in the lead.
- The factory's worker, reviewer and test author already run in their own worktrees today. The workflow replaces the delivery manager's *ordering* of steps, not the roles.
- Also unresolved: the delivery manager runs as a background subagent. Can a background subagent call the Workflow tool at all? And the installed reference says workflows run only once the user has opted in, so does an unattended run need that opt-in each time? An unattended batch loop depends on both answers.

### 3. Which GitHub events can start a routine? Does the plugin load there?

**Unresolved.**

- The `schedule` reference describes routines only as cloud sessions started by a cron expression (minimum interval one hour) or once at a set time. It lists create, update, run-now and list actions and nothing about GitHub event triggers. The task's premise (starting on events) is therefore **not confirmed** by anything installed. If routines support only schedules, they give hourly polling at best, which is slower than today's 15 minutes and so no improvement.
- A routine's session gets a fresh git checkout of the repository, an environment, an allowed-tools list and optional MCP connectors. Nothing says plugins are installed. `claude plugin` has project-scope install, which writes to `.claude/settings.json` in the repo. That file is human-owned here (CLAUDE.md forbids agents editing it), and this repo runs the plugin installed in the owner's user scope, outside the repo (decision 0034, as #127's record amends it), so a cloud checkout would not see the plugin.
- Two things are tied to the cloud session regardless: the routine has no local files or environment variables, and agents there would need a GitHub credential to merge through `gc-factory tier merge`. That is a credentials question and the task says to stop and ask.

How to settle it: create one scheduled routine in the default cloud environment that only runs `claude plugin list` and `gc-factory help`, and read its run log. This needs a cloud environment, so it was not done (see below).

### 4. What happens to `gc-factory usage` in a cloud session?

**Answered for the "no token file" case by an existing test; what a cloud session provides is assumed.**

`usage` reads `~/.claude/.credentials.json`. A cloud session is assumed to be a fresh machine with no such file; that is not confirmed. `tests/test_usage.py::test_missing_credentials_mean_unavailable` shows what happens when the file is missing: the output is `usage unavailable (FileNotFoundError)` followed by `parallel: 3`, exit status 0. So it fails open on a missing token file, as rule 6 in CLAUDE.md requires, and the delivery manager carries on with three tasks at once.

Two consequences:

- Usage pacing would not work in the cloud. A cloud agent would run at the fixed unreadable figure (3) and could not pause at 90% of the 5-hour limit.
- Whether a cloud session's usage is billed to the same allowance as local sessions is unresolved; the installed text does not say. If it is, pacing matters more there, not less.

Not tried: setting a token in the cloud environment, because that is a credential and a decision for the owner.

### 5. What does each cost compared with today's loop?

**Partly answered, from this repo's documents; the cloud figures are unresolved.**

- Today: the lead's 15-minute check re-reads a cached context (the prompt cache lasts about an hour, per `skills/lead-start/SKILL.md`), and the session stops after three quiet checks. The cost is small and is spent only while a session is open.
- A workflow: one script drives a batch. Each `agent()` call starts a subagent with its own context, as today's nested subagents do, so per-task cost should be the same. The saving is in the delivery manager's own context: it no longer follows a long brief by judgement, and so should drift less over a long batch. That is a reliability gain, not a cost gain, and nobody has measured it.
- A routine: each firing starts a cold session that must load the repo, plugin and brief, with no warm cache. At hourly firing that is up to 24 cold starts a day, against today's cheap cached checks, unless the routine exits early when nothing has changed. No price was found in the installed text.

### 6. How would an evaluation that needs local data run in a cloud session?

**Unresolved.** A routine's session has a fresh checkout and no local files, so any evaluation that reads data kept outside the repository cannot run there as it does today. Whether the data could be supplied (a connector, an environment setting) is something only the cloud trial in T-C can show, and it may involve credentials. Until then, evaluations stay in local sessions.

## Recommendation and proposed Phase 5 tasks

The workflow half looks worth doing and can be proved locally. The routine half rests on two unconfirmed premises (event triggers, plugin loading) and on credentials, so it should wait for the owner's go-ahead. Proposed tasks, in order:

1. **T-A (spike, Size S): can a plugin ship a workflow, and does `agentType: 'gc-factory:worker'` resolve?** Throwaway plugin, `--plugin-dir`, `claude plugin details`, one workflow that starts the worker with `isolation: 'worktree'` on a no-op task. Also asks: can the delivery manager, a background subagent, call the Workflow tool, and does an unattended run need the user's opt-in? Output: a short addition to this document. Local only.
2. **T-B (Size M): the delivery manager's batch loop as a workflow script.** Depends on T-A. One script that, for each ready task, runs test author, worker and reviewer in order and reports the PR states; the delivery manager keeps merging (`gc-factory tier merge`), usage pacing and judgement calls. If T-A says a plugin cannot ship scripts, the script lives in a skill. The script is JavaScript with no filesystem or Node access, so it never calls `gc-factory`: usage figures and PR states reach it through `agent()` calls or `args`. Tests are therefore not pytest against the script. They check the script's ordering with stubbed `agent()` results, and check the brief and skills that run `gc-factory` as today. The eval fixture, which will not run until reworked (plan, from T29), is a dependency for showing it follows the same steps. Its tier comes from `gc-factory tier classify`; plugin code here is Tier A or B (record 0034).
3. **T-C (decision for the owner, no size): do you want to try one cloud routine?** One scheduled routine in the default environment, running only read-only commands, to answer questions 3 and 4 for real. Needs the owner's consent as it uses a cloud environment, and possibly a GitHub credential. It should also test the "run now" action as a route to event triggers: an outside caller, such as a GitHub Actions job on a PR event, could start a routine, at the cost of a credential for that call.
4. **T-D (Size M, only if T-C finds the plugin loads and events or short schedules exist): lead sessions started by routines.** Includes a way for `usage` to say "cloud, pacing off" rather than "unavailable", and a rule for how a cloud lead merges without holding the owner's login.
5. **T-E (Size S, optional): measure.** Compare a delivery manager following the brief with one using the workflow, on the eval fixture (once reworked), for steps skipped and tokens used. This is what would justify the reliability claim in the Phase 5 plan.

T-A and T-B need nothing from the owner. T-C is the gate for T-D.

## What needs the owner

Nothing was done that required it. These steps would, and were left:

- Creating a routine in the cloud environment (T-C), which may bill and may need a GitHub credential.
- Installing a GitHub App, if events turn out to need one.
- Setting a token in a cloud environment so `usage` could read limits.

## Sources

- Workflow tool reference (`agent()`, `isolation`, `agentType`, concurrency cap, no clock) and `schedule` reference (routine fields, one-hour minimum, environments), as shipped in Claude Code 2.1.333.
- `claude --help`, `claude plugin --help`, `claude plugin validate --help`, run locally.
- `tests/test_usage.py` and `scripts/gc_factory/usage.py`; `skills/lead-start/SKILL.md`; `docs/AUTOMATION.md` §11; `docs/DEFERRED_WORK.md`; decisions 0009, 0013 and 0034.
