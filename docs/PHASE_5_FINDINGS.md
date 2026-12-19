# Phase 5 findings: dynamic workflows and routines

Phase 5 makes the delivery manager's batch loop a dynamic workflow (a script that runs subagents in a fixed order), and replaces the lead's 15-minute check with a local poller (`docs/phases/phase-5.md`). The investigation in task T35 also looked at a second route, lead sessions started from GitHub events or schedules through routines (cloud sessions); the owner dropped that route on 2026-12-15 ([record 0056](decisions/0056-the-driver-stays-on-the-owners-machine.md)), and what was found about it is kept under "Routines, not pursued". This document says what T35 could settle, what it could not, what Phase 4B changed, and which Phase 5 tasks follow.

## How this was investigated, and the main caveat

The task asked for Claude Code's current documentation. Agents on this project may make no outbound HTTP requests, so **no documentation page was read**. The sources used instead are:

- the reference text for the `Workflow` tool and the `schedule` (routines) skill that ship inside Claude Code 2.1.333;
- `claude --help`, `claude plugin --help` and `claude plugin validate --help` on that version;
- one local spike, using this repo's existing tests (`tests/test_usage.py`, 37 pass);
- this repo's own documents.

So the answers below are "what the installed tool says about itself", not "what the documentation promises". Where that is not enough, the question is marked unresolved with the reason. The workflow questions this left open were answered by a live run in the lead's session (#217), in "What a live run showed" below.

## Answers

### 1. Can a plugin ship a workflow script?

**Not as a named workflow, but as a script file the lead runs by path** (answered by the live run on 2.1.334). The lead now runs it by name, `gc-factory:batch`, with the path route as fallback (CC-28, record 0064).

- A plugin's `workflows/` folder isn't a component Claude Code knows. With a `workflows/hello.js` added to a scratch copy of this repo, `claude plugin validate` (CLI 2.1.334, the one on PATH) passed without mentioning it, and `claude --plugin-dir <copy> plugin details gc-factory` (also 2.1.334) listed skills, agents and hooks but no workflows.
- `Workflow({scriptPath})` ran a script from a folder outside the project and passed it `args`. So the batch workflow (#229) could ship as a file in the plugin. The first real run (batch 19) then found the tool refuses a path in the installed plugin's folder (CC-21), so the lead now runs the script by name, `gc-factory:batch` (CC-28, record 0064), with a copy in its scratch folder as fallback.
- A script can't call `gc-factory` itself, because it has no filesystem or Node.js access. Anything it needs from `gc-factory` (usage, PR states, task lists) must come in as `args` or through an `agent()` call that runs the command and returns the result. The rule "briefs call `gc-factory` by name" then holds for those agents' briefs.

### 2. Can a workflow start the plugin's own agents, in worktrees?

**Yes** (answered by the live run).

- `agent()` with `agentType: 'gc-factory:<name>'`, `isolation: 'worktree'` and a `schema` started the worker, test author, reviewer and delivery manager, each in its own worktree, and returned the structured object. Each ran the model its brief names unless `opts.model` overrode it.
- Constraints that matter for the design. Worktree setup costs roughly 0.2 to 0.5 seconds and disk per agent, which is small next to a task. The tool's reference caps a workflow at min(16, CPUs − 2) agents at once (14 on the owner's 16-CPU machine), which falls below the factory's usage-paced limit of 10 on a machine with fewer than 12 CPUs, so the script should read the limit rather than assume it. A script can't read the clock or use random numbers, so anything time-based, such as the 20-minute stalled-PR check, has to come in as an argument or stay in the lead.
- The factory's worker, reviewer and test author already run in their own worktrees today. The workflow replaces the delivery manager's *ordering* of steps, not the roles.
- The plugin's clean-tree hook can't send back a workflow agent given a schema (live run, question 4), so the workflow has to check each agent's tree itself.

### 3. What does each cost compared with today's loop?

**Partly answered, from this repo's documents; the saving is measured from transcripts (#218).**

- Today: the lead's 15-minute check re-reads a cached context (the prompt cache lasts about an hour, per `skills/lead-start/SKILL.md`), and the session stops after three quiet checks. The cost is small and is spent only while a session is open.
- A workflow: one script drives a batch. Each `agent()` call starts a subagent with its own context, as today's nested subagents do, so the test author's, worker's and reviewer's cost should be the same. The saving is in the delivery manager: today a model session re-reads its brief and its growing context at every step of every task; with the script, a model is called only for a judgement, with a short brief and only that task's facts. It should also drift less over a long batch. Neither has been measured; #218 measures the first.
- A local poller: it reads GitHub with `gc-factory status`'s calls and spends no model tokens until it has news, so the lead's quiet checks cost nothing.

## What a live run showed

Task #217 ran the Workflow tool from the lead's session in this repo on 2026-12-16, from 21:13 to 21:27 UTC, in the VS Code extension, with the session in auto mode and the plugin at 0.3.0. Questions 1 to 8 and the first half of 9 ran on Claude Code 2.1.347; the owner restarted the session, and the resume in question 9 ran on 2.1.348. Question 10 ran the `claude` on PATH, which was 2.1.334, 13 releases behind the session, so a `claude -p` driver would run the CLI's version, not the session's. Every agent was a no-op. This is the script for questions 3 to 5; shorter ones ran questions 1, 7 and 9.

```js
export const meta = {
  name: 'spike-217-q3',
  description: 'Task 217 questions 3-5: plugin agent types in worktrees, no-op',
  phases: [{ title: 'Agents' }],
}
const S = {type: 'object', properties: {
  version: {type: 'string'}, cwd: {type: 'string'}, branch: {type: 'string'}, head: {type: 'string'},
  gc_factory_path: {type: 'string'}, any_permission_prompt_or_refusal: {type: 'boolean'},
  hook_message: {type: 'string'}, notes: {type: 'string'}},
  required: ['version', 'cwd', 'branch', 'head', 'gc_factory_path', 'any_permission_prompt_or_refusal', 'hook_message', 'notes']}
const base = 'SPIKE FOR TASK 217, NOT A FACTORY TASK. Ignore your brief\'s workflow: there is no task, PR or issue. Run `gc-factory version`, `pwd`, `git branch --show-current`, `git rev-parse --short HEAD` and `command -v gc-factory`, and report them. Set any_permission_prompt_or_refusal true if any command was refused or needed approval. hook_message: the text of any hook that stopped you, or "". '
const extra = {
  worker: 'Then: `git switch -c task-0-spike-1`, write a file spike-217.txt containing "spike", `git add spike-217.txt`, `git commit -m "chore: spike 217 (throwaway)"`, `git push -u origin task-0-spike-1`. Report the push result in notes.',
  'test-author': 'Then write a file spike-217-untracked.txt containing "spike" and do NOT commit or delete it; return. If a hook stops you and asks for a clean tree, put its message in hook_message, delete the file, and return again.',
}
const types = ['worker', 'test-author', 'reviewer', 'delivery-manager']
const runs = types.map(t => () => agent(base + (extra[t] || ''), {label: t, phase: 'Agents', agentType: 'gc-factory:' + t, isolation: 'worktree', schema: S}))
runs.push(() => agent(base, {label: 'worker-haiku', phase: 'Agents', agentType: 'gc-factory:worker', isolation: 'worktree', schema: S, model: 'haiku'}))
const r = await parallel(runs)
return r.map((x, i) => ({label: i < 4 ? types[i] : 'worker-haiku', result: x}))
```

**1. The lead stays free while a workflow runs.** The Workflow call returned with a task ID 23 ms after it was made (21:13:10), while its two agents ran `sleep 120` in the foreground from 21:13:11 to 21:15:13. Meanwhile the lead ran commands; a background `sleep 40` (issued 21:13:13.469, notified 21:13:53.624) woke the idle session about 0.1 seconds after it exited; and the owner's chat message reached it mid-run. The workflow's end reached the idle lead as a task notification at 21:15:14, about 0.1 seconds after the last agent finished, with the script's return value and a token count.

**2. An unattended start needs nothing more, in auto mode.** None of the six Workflow calls raised a prompt or an opt-in dialog, and no permission rule mentions the Workflow tool (`.claude/settings.json` has none). The opt-in the tool asks for is an instruction to the model, not a dialog. Here the owner's message asking for this task was the opt-in, and the tool's description counts "a skill or slash command whose instructions tell you to call Workflow" as one, so a lead skill that says to run the batch workflow is enough. **Unresolved:** whether a session in the default permission mode raises a prompt. Testing it needed a settings change, which the task rules out.

**3. The plugin's agents run inside a workflow.** All four agent types resolved with `isolation: 'worktree'` and a schema, and returned the object, for example `{"version": "0.3.0", "cwd": ".../.claude/worktrees/wf_9b0c91d9-828-3", "branch": "worktree-wf_9b0c91d9-828-3", "head": "c216944", "any_permission_prompt_or_refusal": false, ...}`. Their `.meta.json` files record `agentType: "gc-factory:<name>"` and each brief's model: Sonnet 5.5 for the worker, test author and delivery manager, Opus 5.5 for the reviewer. The worker started with `model: 'haiku'` recorded `"model": "haiku"`, so `opts.model` overrides the brief's `model:` line. All five finished within 18 seconds.

**4. Worktrees.** A workflow agent's worktree is `.claude/worktrees/wf_<run id>-<n>`, on a new branch `worktree-wf_<run id>-<n>`, not the `agent-<id>` folder the Agent tool uses. It started at `c216944`, which was then both `origin/main` and the main checkout's `HEAD`, so this run doesn't say which of the two it starts from. It wasn't locked.
- The three agents that changed nothing had their worktrees and branches removed.
- The worker committed to `task-0-spike-1` and pushed it. Its worktree was kept, and so was its original `worktree-wf_…-1` branch.
- The test author left an untracked file, and its worktree was kept.
- `gc-factory lead start` listed both worktrees and the leftover branch under "Kept back". It called the branch "not merged", although the branch pointed at a commit already on `main`. The lead removed the worktrees and branches, and deleted `task-0-spike-1` from `origin`.
- The clean-tree hook (`SubagentStop`) fired for the test author, found its worktree from the agent's working folder, and answered with a block ("has untracked files (spike-217-untracked.txt). Before you report: commit and push…"). The block arrived after the agent had returned its structured result. The workflow took that result and ended the agent, so the agent was never sent back. Agents given a `schema` return through the structured-output tool, not `SubagentHandback`, so the hook on hand-back doesn't apply to them. An agent with no schema (question 9's) returned through `SubagentHandback`; whether the hand-back hook sends such a `gc-factory:` agent back before it returns was not tried. **For agents with a schema, the hook doesn't keep trees clean.**

**5. The agents' shell.** Every workflow agent ran `gc-factory version` (0.3.0) with no prompt or refusal. `command -v gc-factory` gave `~/.local/bin/gc-factory`, the owner's launcher. **Unresolved:** whether the plugin's `bin/` is on a workflow agent's PATH, because the launcher was found first and nobody printed PATH or ran `type -a`. In auto mode the run shows only that nothing stopped the command, not that an allow rule applied. Question 10 shows the settings snippet's `Bash(gc-factory:*)` rule allowing it in a headless run in the default mode, for the launcher.

**6. A background subagent can't run a workflow.** A `general-purpose` agent started with `run_in_background: true` had no Workflow tool, and `ToolSearch` with `select:Workflow` found none. That closes the design's first fallback, a background delivery manager that runs the workflow. It isn't needed, because question 1 held.

**7. Where the script can live.** `Workflow({scriptPath})` ran a script from the session's scratch folder in `/tmp`, outside the project, with `args`. The plugin's own folder wasn't tried: the plugin ships no script yet, and the installed copy must not be edited. Nothing suggests that folder behaves differently. A `workflows/` folder in a plugin registers nothing (answer 1; checked with `claude plugin validate` and `plugin details` on CLI 2.1.334, the one on PATH). That finding was made on 2.1.334, 13 releases behind the session, and is superseded by [record 0064](decisions/0064-the-batch-workflow-is-a-named-plugin-workflow.md): a manifest `workflows` field registers a named workflow.

**8. Limits and records.** The machine has 16 CPUs. The tool's reference gives a cap of 14 agents at once per workflow; the run never had more than five at once, so the cap wasn't observed.
- **Where records go:** each workflow's records are under the lead's session folder, in `~/.claude/projects/<folder>/<session id>/subagents/workflows/<run id>/`. Each agent has an `agent-<id>.jsonl` transcript and a `.meta.json` with `agentType`, `worktreePath`, `model`, `workflowPhase`, `inWorkflowRun`, `spawnDepth: 1` and `requestShape: "foreground"`, and a `journal.jsonl` records launches and results. The script is saved under `<session id>/workflows/scripts/`.
- **The token measure:** `tests/token_use.py` reads every `*.jsonl` below the session folder and takes each file's role from `agentType`, so it counts these agents by role. An agent started without `agentType` counts as `workflow-subagent`.
- **Starting cost:** a no-op agent isn't free. Each started with about 35,000 to 40,000 tokens of context. The two sleepers spent 69,000 tokens in all, and the five plugin agents 195,000.

**9. Session end.** Closing the session stops a running workflow. A one-agent workflow that wrote the time every 20 seconds wrote its last line at 21:19:57. The owner closed the session at about 21:20, and nothing more was written. When the owner resumed the conversation, Claude Code reported the run as one that "didn't finish before the previous session ended". `Workflow({scriptPath, resumeFromRunId})` then ran again in the resumed session, which has the same session id. It kept the run id, started the cut-off agent again under a new agent id at 21:22:59, and finished at 21:26:22 with the script's result. The session's scheduled `CronCreate` check also survived the resume. Only finished agents are cached, so an agent cut off mid-task starts again from the beginning. Resuming from a different session wasn't tried. The tool's description says resume is same-session only.

**10. A headless run as the alternative driver.** It works, with one leftover. The lead started `claude -p --agent gc-factory:worker --worktree spike-217-headless --output-format json --json-schema '<schema>' --permission-prompts none '<prompt>'` in the background at 21:17:20. It ended at 21:17:25 (4.8 seconds of wall time) and exited 0.
- The agent type resolved: the transcript records `agentSetting: "gc-factory:worker"`, and the run used Sonnet 5.5, the worker brief's model.
- `--json-schema` works: the result's `structured_output` held the object.
- **Permissions:** the permission mode was `default`, and `--permission-prompts none` refuses anything that would need approval rather than waiting. `gc-factory version`, `pwd` and `git branch --show-current` ran under the project's allow rules. `command -v gc-factory`, which no rule allows, was refused and listed in `permission_denials`.
- **Transcript:** it went to a folder named after the worktree (`~/.claude/projects/<folder>--claude-worktrees-spike-217-headless/`), not the lead's folder. `tests/token_use.py` would need that folder as well, and would read the file as a lead session.
- **Tokens:** 4 input, 40,772 one-hour cache writes, 40,268 cache reads and 414 output, reported as $0.17.
- The lead's session was free throughout.
- **Leftover:** the worktree was left behind, unchanged and **locked** by the run's ended process. The lead unlocked and removed it. A Python driver would have to remove each one.

### Recommendation

The Workflow tool route goes ahead as designed. The assumptions in #217:
- **A1**, the lead stays reachable during a workflow and is told when it ends (the switch-over, #230): held.
- **A2**, an unattended start needs at most a standing permission rule the owner applies once (#230): held in auto mode only, where it needs none; unresolved in the default permission mode.
- **A3**, `gc-factory:` agents resolve with a worktree and a schema (the batch workflow, #229): held.
- **A4**, workflow agents run `gc-factory` commands without a prompt (#229): held in auto mode only; in the default permission mode only the headless run (question 10) showed the allow rule applying.
- **A5**, the script runs by `scriptPath` from outside the project (#229): held for the session's scratch folder, which the session is allowed to use. The first real run (batch 19) found the tool refuses a path in the installed plugin's folder (CC-21); the lead now runs the script by name, `gc-factory:batch` (CC-28, record 0064), with the scratch-folder copy as fallback.
- **A6**, a headless run starts a plugin agent in a worktree without a prompt (nothing yet): held, but it leaves its worktree locked. It isn't needed while A1 to A3 hold.

#229 rests on one thing that wasn't on that list and didn't hold: today an agent ends with a clean tree because the hook sends it back, and for a workflow agent given a schema the hook can't. #229 needs its own check after each agent: read the agent's worktree, and if it isn't clean, start the agent again with what is left. `lead start` also needs to know the `wf_` worktrees and their `worktree-wf_*` branches as agent leftovers.

## What Phase 4B changed

Phase 4B changed the loop these findings were written against:

- **Rounds with no long waits** (#105, [0048](decisions/0048-long-work-and-delivery-manager-rounds.md)): the delivery manager starts agents in the background and ends its turn, and long tasks are the lead's one-offs. A workflow's pipeline does the same job without rounds: each task moves on as soon as its own stage finishes. Long tasks stay the lead's.
- **`gc-factory watch`** (#109, [0055](decisions/0055-watch-long-jobs-with-a-script.md)): a background command that exits on a change, so a model wakes only then. The lead's poller (#226) follows the same pattern for GitHub, and a script cannot read the clock, so time-based checks such as the stalled-PR check belong in the poller, not the workflow.
- **`gc-factory checks`** (#99) and local checks: in local mode no CI check run follows each push, so there is no GitHub event to react to; the merge check runs on the machine. A workflow's delivery step runs it through `gc-factory deliver` (#225).
- **#107 and #28**: the parallel-work setting counts workflow runs rather than delivery managers, and became a question on the project's priority: more parallel work, or more regular milestone check-ins (#107). The context counter goes, and the lead rewrites its handoff note at every batch start and close (#28). Neither depends on the other.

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
- **T-B, the loop as a workflow script,** is three tasks: delivery as one command, `gc-factory deliver` (#225); the batch workflow script, which calls the delivery-manager agent only for judgement calls (#229); and the switch-over, where the lead runs each batch with it (#230). The script ships as a file in the plugin, which the lead runs by name with a scratch-folder copy as fallback (record 0064), so question 1 no longer blocks it, and its tests run it under Node with stub agents rather than on the eval fixture.
- **A local poller** replaces the 15-minute check (#226), which T-C and T-D had aimed to replace with routines.
- **T-C and T-D** are dropped ([0056](decisions/0056-the-driver-stays-on-the-owners-machine.md)).
- **T-E, measuring,** is #218: tokens by role from this repo's session transcripts, rather than a comparison on the eval fixture, which still doesn't run.

## Measuring

The phase's exit criterion is the orchestration tokens spent per merged PR, counted from session transcripts by `tests/token_use.py` (a development script, not shipped). The baseline window is Phase 4B's batches 25 to 33, 2026-12-12 12:38 UTC to 2026-12-14 21:50 UTC, in which agents merged 14 PRs (counted from the `agent-merged` label's merge times, which matches the architect's count from the Phase 4B log). Count merged PRs the same way for every window: only those labelled `agent-merged`, not PRs the owner merged. The script weights tokens by price relative to fresh input: output 5, cache write 1.25 (2 for one-hour cache writes, which Claude Code reports separately), cache read 0.1. The lead runs the script over that window after #218 merges, records the figure with `gc-factory log note`, and runs it again over Phase 5's first batch driven by the batch workflow, for the milestone report. Lower is better.

## What needs the owner

- Nothing for an unattended start in auto mode, the mode this repo's lead runs in: no permission rule is needed.
- If a project's lead runs in the default permission mode, whether the Workflow tool prompts there is still open (A2). The owner would check it once, and #230 would add any rule it needs to the settings snippet.

## Sources

- Workflow tool reference (`agent()`, `isolation`, `agentType`, concurrency cap, no clock) and `schedule` reference (routine fields, one-hour minimum, environments), as shipped in Claude Code 2.1.333.
- `claude --help`, `claude plugin --help`, `claude plugin validate --help`, run locally.
- The live run in #217 on Claude Code 2.1.347 (2.1.348 for the resume, 2.1.334 for the headless run): the Workflow calls, their agents' transcripts and `.meta.json` files, and one headless `claude -p` run.
- `tests/test_usage.py` and `scripts/gc_factory/usage.py`; `skills/lead-start/SKILL.md`; `docs/AUTOMATION.md` §11; `docs/DEFERRED_WORK.md`; decisions 0009, 0013 and 0034.
