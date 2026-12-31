# What the plugin assumes about Claude Code, GitHub and the Anthropic account

The plugin relies on how three things behave: Claude Code, GitHub (including the `gh` command and GitHub Actions) and the Anthropic account (usage limits, the subscription, the usage endpoint). Much of that reliance is written down nowhere else. A factory analysis of a project the factory had built found that three of its four costliest frictions came from one of these behaving differently from what the plugin assumed, and each failed without any message. This register lists the assumptions, so that the owner has one place to check after an upgrade or a surprise, and so that new reliance is visible when it is added. Local tools (uv, git, Python) are out of scope: the install requirements cover them.

The reasoning for the rules below is in [decision record 0049](decisions/0049-dependency-assumptions-register.md).

## How to use it

- **Each entry is one behaviour, stated so it can be tested.** "An agent started by a subagent runs in the foreground" is an entry; "background agents work" is not.
- **Rank by how quietly it fails, not by how likely it is to change.** The "If wrong" field says which kind an entry is:
  - `fails loud`: the factory refuses or errors, and stays safe. Cheap, because someone notices.
  - `hard stop`: work halts, obviously. Costly, so the remedy is a warning before it happens.
  - `silent`: wrong behaviour that nothing reports. These are the dangerous ones and are checked first.
  - `harmless`: if the behaviour changed, nothing would break. The entry records the reliance so it can be retired, and is not part of the milestone check.
- **When to review.** Not on a calendar: Claude Code releases too often to check every version. Review at each factory analysis (`docs/FACTORY_ANALYSIS.md`), at each milestone of this repo (`docs/AUTOMATION.md`, "Project-specific"), and before a plugin release or an update of the installed plugin that runs this repo. At each, confirm a sample: the `silent` entries whose area the release notes of the current Claude Code or `gh` version touch, plus the three `silent` entries confirmed longest ago or never, so that every entry is reached in turn. Record each result and its versions in "Last confirmed" (decision record 0074).
- **Where the code depends on an entry,** a script comment names it (`# relies on CC-06`), so searching for `relies on` shows what a change would hit. Briefs and skills carry no markers, because agents read them on every dispatch; the "Relied on by" field lists them instead. The one exception is `factory-init`, which runs once per project and names its entries at the steps that rely on them.
- **A change that adds reliance on a dependency's behaviour adds or updates an entry** in the same PR (`docs/REVIEW.md`).
- **The register describes the current state.** When an entry breaks or is retired, update the entry and put the story in a new entry file in `docs/narrative/` (decision record 0047).
- **Where you can, design so that either behaviour works.** Then the entry can be retired instead of watched.
- **Nothing here is installed in a project, and no automated check runs against it yet.** `factory-doctor` checks and a changelog-scanning task were considered and left until the register shows which entries matter and how often they change.

"How solid" is `documented` (with the page), `undocumented`, or `differs from documentation` (observed behaviour contradicts the documented one). "Last confirmed" is a tool version and date, `not yet confirmed`, or `broken on <version> (<date>)`. Confirming an entry needs a real run on the current version; an entry nobody has run stays `not yet confirmed`.

## Claude Code

**CC-01. An agent started by a subagent runs in the foreground: the start call returns only when that agent has finished.**
- How solid: differs from documentation. The Agent tool's parameters as the first-level agent saw them (`description`, `prompt`, `subagent_type`, `model`, `effort`, `isolation`) had no `run_in_background`, and the call was not rejected when it was passed.
- Relied on by: `skills/lead-start/SKILL.md` (the lead runs each batch as a workflow from its own session, and starts long tasks itself, in the background, outside any batch), `scripts/gc_factory/steps.py` (`long-task`: how the lead starts one), `templates/docs/AUTOMATION.md` (§5.1, §5.3), `docs/ARCHITECTURE.md` ("What the design relies on in Claude Code"). The design follows decision records 0048 and 0063, and no brief relies on a subagent's background starts.
- If wrong: harmless. No subagent starts agents in the factory's design any more, so nested background starts would change nothing; the entry records why a batch runs as a workflow and not as a subagent.
- How to check: have a first-level agent start a second-level one with `run_in_background: true` and a command that sleeps for 60 seconds, noting the time before and after the start call; then read `requestShape` and `spawnDepth` in the second-level agent's `.meta.json` in the session transcript folder (`docs/ARCHITECTURE.md` gives the full steps).
- Last confirmed: foreground on 2.1.334 (2026-12-05). Whether the plugin's own `gc-factory:delivery-manager` agent type behaves differently as the first-level agent was not tested; no difference is expected.

**CC-02. `isolation: worktree` creates the agent's worktree under `.claude/worktrees/`, at the remote default branch (`origin/<default>`) rather than at the main checkout's `HEAD`, removes it when the agent finishes with no changes, and keeps it locked while the agent working in it runs.**
- How solid: the creation and removal are documented (the sub-agents page of the Claude Code documentation, not re-read for this entry); the lock is undocumented. The start point at `origin/<default>` is undocumented as far as this entry knows, and observed (see "Last confirmed").
- Relied on by: `scripts/workflows/batch.js` (the test author's, the worker's and the reviewer's worktrees), `agents/worker.md`, `agents/architect.md` (it reads the plan and design in its worktree before it branches), every agent that reads the documents its brief names from its worktree (the `CLAUDE.md` in its context is the main checkout's, CC-22), `skills/lead-start/SKILL.md` (the "Kept back" list; `gc-factory lead sync` is for the lead's checkout only), `scripts/gc_factory/steps.py` (`kept-back`: picking up the work in a leftover worktree), `scripts/gc_factory/lead.py` (what `lead start` removes and keeps), `scripts/gc_factory/hook.py` (the worktree folder).
- If wrong: silent. If a running agent's worktree had no lock, `lead start` or `lead finish` would remove it with `--force` once it counts as merged, as it does before the agent's first commit (on a placeholder branch, or detached at the default branch), and the agent's uncommitted files would be deleted (decision record 0068); if the folder moved, `lead start` would stop recognising agent worktrees and leave them; if the worktree started at the main checkout's `HEAD`, an agent would silently read documents as they were when that checkout was last updated.
- How to check: start an agent with `isolation: worktree` that makes no changes and one that edits a file, then run `git worktree list --porcelain` while the session is open and after the agents finish. Look for the folder, the `locked` line and what was removed. For the start point, start one while the main checkout's default branch is behind `origin`, and compare its `git rev-parse HEAD` with `origin/<default>`.
- Last confirmed: the lock on Claude Code 2.1.355 (2026-12-22), during a batch workflow run: the running agent's worktree carried `locked claude agent <name> (pid ... start ...)`, and the worktree of the run's finished agent had no lock while the run continued. The removal of an unchanged worktree on 2.1.355 (2026-12-22), for an architect started with the Agent tool: its `.meta.json` had `worktreeCleanlyRemoved: true` and no `worktreePath`, and its folder and branch were gone. The start point on 2026-12-12, during the triage of task 184 (the worktree started at `origin/main` while the main checkout was 20 commits behind); not re-tested since.

**CC-03. When a background shell command exits, it wakes an idle session, and such a command may run for hours.**
- How solid: undocumented, and confirmed by a real run (task 108).
- Relied on by: `gc-factory watch run`, which the lead starts as a background command so that a finished or failed job wakes it (decision record 0055); `gc-factory status --wait`, the lead's waiter, which `skills/lead-start/SKILL.md` and `skills/lead-finish/SKILL.md` start and stop, and whose exit is the only thing that wakes an idle lead for GitHub activity (decision record 0057).
- If wrong: silent. A session that waits for a wake-up never gets one, and nothing says so. For a long job, the scheduled late look after the expected finish is the backstop; for the waiter there is none, and the lead sleeps until the owner prompts it.
- How to check: in a session, start a background command that sleeps for ten minutes then writes a line, go idle, and see whether the session resumes when it exits; repeat after `/compact`, and with a command that runs for hours.
- Last confirmed: the wake-up on Claude Code 2.1.358 (2026-12-31), from the transcripts of two lead sessions: the waiter's exit woke each after about 46 minutes with nothing else happening. The runs of hours, and the wake after `/compact`, on Claude Code 2.1.345 and 2.1.346, VS Code extension (2026-12-12 to 2026-12-14). An idle session woke about 1 second after a command exited; one woke about 5 seconds after an exit that came after `/compact`; and a command that ran 8 h 20 min (30,000 s) ran to the end, with the session idle for most of it and nothing else scheduled, and woke it about 4 seconds after it exited.

**CC-04. `CronCreate` schedules use the session's local time, and last only as long as the session; a recurring job expires after 30 days.**
- How solid: documented in the tool's own description; not checked against a documentation page.
- Relied on by: `skills/lead-start/SKILL.md` (the one-shot usage-reset checks), `skills/lead-finish/SKILL.md` (deleting them), `gc-factory watch plan` (the two looks it prints), `scripts/gc_factory/steps.py` (the one-shot check's cron time). No recurring job is used.
- If wrong: silent. A usage-reset check fires at the wrong hour or not at all, so a paused batch is not resumed.
- How to check: create a one-shot job a few minutes ahead from `date` output in local time and see when it fires; read the tool description for the expiry.
- Last confirmed: holds in part on Claude Code 2.1.353 (2026-12-21). A one-shot job scheduled at 09:39 for 09:42 local time fired at 09:42:01. Local time was GMT, equal to UTC, so the run cannot tell local time from UTC; that part rests on the tool's description. The description also says a recurring job expires after 30 days and fires once more, with a note that it is the last run, and that jobs last only as long as the session. On 2.1.355 (2026-12-22) two one-shot jobs were accepted, with the reply "Session-only (not written to disk, dies when Claude exits)", and cancelled before they were due, so firing was not seen on that version.

**CC-05. Auto mode reads `autoMode.allow` only from the user's own settings, managed settings or a `--settings` file, never from a project or a plugin, and `$defaults` must come first to keep Claude Code's built-in exceptions.**
- How solid: documented (the auto mode page of the Claude Code documentation, as read in Phase 4; not re-read for this entry).
- Relied on by: `scripts/gc_factory/automode.py`, `scripts/gc_factory/doctor.py` (reads `~/.claude/settings.json` for the exception), `agents/worker.md` (what to do when a push is refused), `docs/AUTOMATION.md` ("Project-specific").
- If wrong: hard stop. Task-branch pushes are refused by the classifier and agents report and wait. Why the classifier refused some pushes that the allow rules matched is still unknown (`docs/AUTOMATION.md`).
- How to check: with the exception in the user's settings, push a task branch in the exact allowed form from a worktree, and again with the entry moved into the project's `.claude/settings.json`; the second must be refused.
- Last confirmed: not yet confirmed.

**CC-06. The login token Claude Code keeps in `~/.claude/.credentials.json`, under `claudeAiOauth.accessToken`, is a bearer token the usage endpoint accepts.**
- How solid: undocumented.
- Relied on by: `scripts/gc_factory/usage.py`.
- If wrong: fails loud, and open. `gc-factory usage` prints "usage unavailable" and the lower parallel limit, and work continues without pacing, so a limit can be hit unannounced.
- How to check: run `gc-factory usage` on a logged-in machine and see that it prints two percentages, not "usage unavailable".
- Last confirmed: holds on Claude Code 2.1.355 (2026-12-22): `gc-factory usage` printed both windows.

**CC-07. The `SessionStart` hook with matcher `compact` runs after a session's context is compacted, and its output reaches the session.**
- How solid: documented (the hooks page of the Claude Code documentation, not re-read for this entry).
- Relied on by: `hooks/hooks.json`, `skills/lead-start/SKILL.md` ("After compaction"), `docs/LEAD_CONTEXT.md`.
- If wrong: silent. The lead loses its state after compaction without the reminder to recover it.
- How to check: run `/compact` in a lead session and see the reminder arrive.
- Last confirmed: holds on Claude Code 2.1.353 (2026-12-21). The `SessionStart` hook with matcher `compact` ran after this repository's lead session was compacted, and its text reached the session.

**CC-08. Agents a plugin ships are addressed as `gc-factory:<name>` in `subagent_type`.**
- How solid: documented (the plugins page); not re-read for this entry.
- Relied on by: `skills/lead-start/SKILL.md`, `scripts/workflows/batch.js` (each agent's `agentType`), `scripts/gc_factory/hook.py` (the name prefix), `scripts/gc_factory/steps.py` (`triage`: the architect's type), and every skill that starts an agent.
- If wrong: fails loud. Starting an agent errors with an unknown type.
- How to check: start a `gc-factory:reviewer` agent with a one-line task.
- Last confirmed: holds on 2.1.347 (2026-12-16), as the Agent tool's `subagent_type` (in daily use) and as a workflow's `agentType` (task #217).

**CC-09. A permission deny pattern matches the text of a command, and cannot stop a command that runs other commands.**
- How solid: undocumented in detail; known from the Phase 4 review of the rules (PR #49) and from the push rules ending `:*`, which never matched although their tests passed.
- Relied on by: `templates/settings/settings.json`, `scripts/gc_factory/doctor.py` (checks every deny rule is applied), `scripts/gc_factory/tier.py` (its description of the rules), `docs/DEFERRED_WORK.md`.
- If wrong: silent. A route to the default branch or a merge that the rules are meant to close stays open, or one the owner accepted at this stage opens wider than accepted.
- How to check: run each denied command form with a harmless target and see it refused; run an allowed command that runs a denied one (`git rebase -x`) and see what passes.
- Last confirmed: not yet confirmed.

**CC-10. Session transcripts are `<session-id>.jsonl` files under `~/.claude/projects/<folder>/`; each subagent has an `agent-*.jsonl` and a `.meta.json` beside it, with `agentType`, a description, `requestShape`, `spawnDepth`, `model` and `worktreePath`; a workflow's agents are in `<session-id>/subagents/workflows/<run id>/`, beside a `journal.jsonl`.**
- How solid: undocumented (Claude Code's internal format).
- Relied on by: `docs/FACTORY_ANALYSIS.md`; the CC-01 check in `docs/ARCHITECTURE.md`, which reads `requestShape` and `spawnDepth` in the `.meta.json` files; and the development script `tests/token_use.py`, which reads the folder layout, `agentType` in `.meta.json` and the `message.usage` token counts.
- If wrong: silent. An analysis could mislabel how agents ran or what they cost.
- How to check: list a recent session's `subagents/` folder and read a few `.meta.json` files and transcript lines before relying on the field names.
- Last confirmed: `requestShape` and `spawnDepth` on 2.1.334 (2026-12-05); all the fields, and the workflow folder, on 2.1.347 (2026-12-16, task #217). A headless `claude -p` run with `--worktree` writes its transcript to a different folder, named after the worktree (`docs/PHASE_5_FINDINGS.md`, question 10).

**CC-11. The `SubagentStop` and `PreToolUse` (matcher `SubagentHandback`) hooks fire for the plugin's agents, with the event fields `hook_event_name`, `agent_type`, `agent_id`, `stop_hook_active` and `cwd`; a hook may answer `{"decision": "block"}` (stop event) or `hookSpecificOutput.permissionDecision: "deny"` (tool event) to send the agent back; the agent's worktree is `.claude/worktrees/agent-<id>`; and `CLAUDE_PROJECT_DIR` and `CLAUDE_PLUGIN_DATA` are set.**
- How solid: documented (the hooks page of the Claude Code documentation, not re-read for this entry); the `agent-<id>` folder name is undocumented.
- Relied on by: `hooks/hooks.json`, `scripts/gc_factory/hook.py` (`find_worktree` and the decision functions), `agents/worker.md` and the other briefs that end with a clean tree.
- If wrong: silent. The hook fails open and swallows every error, so agents would simply stop being sent back for uncommitted work, and leftover changes would go unnoticed.
- How to check: end a worker agent in a worktree with an uncommitted file and see it sent back; end one with a clean tree and see it finish.
- Last confirmed: for the Agent tool, the hand-back half on 2.1.346 (2026-12-14, read from transcripts on 2026-12-22): `PreToolUse` with matcher `SubagentHandback` refused a `gc-factory:worker` and a `gc-factory:delivery-manager` with the hook's text, and each handed back again afterwards. `SubagentStop` for the Agent tool is not yet confirmed, and neither half has been seen on 2.1.353 to 2.1.355. For a workflow's agents, part of it fails on 2.1.347 (2026-12-16, task #217). `SubagentStop` fired with a block for a `gc-factory:test-author` that left an untracked file, and `find_worktree` found its `wf_` worktree from `cwd`. But the block didn't send back an agent that had already returned its structured result (CC-19).

**CC-12. The `PreCompact` hook's output is added to the instructions Claude Code uses when it compacts a conversation.**
- How solid: documented (the hooks page of the Claude Code documentation, not re-read for this entry).
- Relied on by: `hooks/hooks.json`, `docs/LEAD_CONTEXT.md`, decision record 0046.
- If wrong: silent. The compaction summary drops the lead's state (running batch workflows, pauses, pending questions), and the "After compaction" steps have nothing to recover from.
- How to check: run `/compact` in a lead session mid-batch and read the summary for the items the hook names.
- Last confirmed: holds in part on Claude Code 2.1.353 (compactions of 2026-12-20 and 2026-12-21, read on 2026-12-22). Two automatic compactions of a lead session gave summaries holding items the hook names: the phase, the waiter and its `--since` time, and, where they applied, running workflow runs with their items, the owner's unanswered question, and "No pause and no scheduled checks". The transcript doesn't record the hook's run and there was no comparison without it, so this doesn't show that the hook caused it.

**CC-13. `claude plugin update` installs a plugin's new commits only when the `version` in its `.claude-plugin/plugin.json` has risen; with the version unchanged it keeps the cached copy, however many commits the marketplace's source has.**
- How solid: documented (the plugins reference, "Versions and updates"), and observed to match. Task #127 had read Claude Code 2.1.334's code as saying the opposite; the observation below settles it.
- Relied on by: `docs/AUTOMATION.md` "Project-specific" (release, then update), decision record 0045, `CLAUDE.md` "Cost of failure" (a merged change reaches no project until the owner updates), and `gc-factory doctor`'s method version check.
- If wrong: silent. If an update brought new commits without a version raise, unreleased work would reach both projects at the owner's next update and `doctor` would not say the method changed. If the behaviour holds and a release is forgotten, the update installs nothing and says so only as "already up to date".
- How to check: after the release merges, run `claude plugin marketplace update gc-factory` and `claude plugin update gc-factory@gc-factory`, then `gc-factory version` prints the version the release raised to (this only shows the update works). The deciding check: after a later commit merges with the version unchanged, run the same two commands and compare `gitCommitSha` for `gc-factory@gc-factory` in `~/.claude/plugins/installed_plugins.json` before and after. If it is unchanged, the behaviour holds. Record "Last confirmed" only after this check.
- Last confirmed: holds on Claude Code 2.1.358 (2026-12-31), with a throwaway plugin in a git repository, its own marketplace and a separate `CLAUDE_CONFIG_DIR`: after a new commit with the version unchanged, `claude plugin update` said "already at the latest version" and `gitCommitSha` stayed the same; after a commit that raised the version, it installed that commit. With this plugin, on 2.1.334 (2026-12-12): with the manifest at 0.2.0 and `main` ahead, `claude plugin update` installed nothing; after the 0.3.0 release, the owner's update at 11:33 UTC installed 0.3.0 at commit `7766e81`, and `gc-factory version` printed 0.3.0.

**CC-14. After a plugin update, `/clear` keeps the old copy in an open session; `/reload-plugins` loads the new one without a restart, and so does quitting Claude Code and starting it again.**
- How solid: observed, not documented as far as this entry knows. Claude Code describes `/reload-plugins` as "Activate pending plugin changes in the current session". Whether it also reloads a changed hook is not known, so the update steps keep the full restart for a release that changes `hooks/`.
- Relied on by: `docs/AUTOMATION.md` "Project-specific" (the update steps) and `docs/ADOPTION.md` (upgrading), and decision record 0045.
- If wrong: silent if `/reload-plugins` stopped loading the new copy: the session would run the old briefs, skills and scripts. The version check in the update steps is there to catch it for the scripts. Harmless if `/clear` came to load it: the reload is then merely unneeded.
- How to check: after an update, run `type -a gc-factory | tail -1` in the open session, again after `/clear`, again after `/reload-plugins`, and once more after quitting Claude Code and starting it. The first two name the old version's folder and the last two the new one's. Don't use `gc-factory version` where the owner's launcher is installed: the launcher follows the install record (CC-15), so it prints the new version whatever the session has loaded. After the reload, also check that a skill prints the new version's base directory when it loads, and that a newly started agent quotes wording only the new brief has. At the first release that changes `hooks/`, check before restarting whether the changed hook runs after the reload.
- Last confirmed: holds on Claude Code 2.1.356 (2026-12-22), for the update from 0.8.0 to 0.8.1. `type -a gc-factory | tail -1` named the 0.8.0 folder after the update and after `/clear`, and the 0.8.1 folder after `/reload-plugins` and after a restart. The reload printed "Reloaded: 1 plugin · 5 skills · 13 agents · 5 hooks · 1 plugin MCP server · 0 plugin LSP servers". After it, `/gc-factory:lead-start` printed the 0.8.1 base directory, and a newly started reviewer quoted its brief in the 0.8.1 wording. Hooks are not confirmed: `hooks/` is the same in both versions.

**CC-15. Claude Code records each installed plugin in `<config folder>/plugins/installed_plugins.json`, under `plugins["<name>@<marketplace>"]`, as a list of entries with `scope` and `installPath`, where the install path holds the plugin's files at that version, outside any git work tree; and it adds a plugin's `bin/` to PATH only in its own shell.**
- How solid: observed on Claude Code 2.1.334; not documented as a stable interface. CC-13 already reads the same file.
- Relied on by: `scripts/gc_factory/launcher.py` (the owner's launcher and its status check), `gc-factory doctor`'s `owner's terminal` line, and `scripts/gc_factory/provenance.py` (the checkout check: the installed copy is not in a git work tree, so it never refuses to merge).
- If wrong: loud, except one case. If the file is missing, has no entry for the plugin, or points at a folder that is gone, the launcher prints one line naming the problem and `claude plugin install`, and exits 1; doctor's line warns. If the record points at an older install folder that still exists, the launcher runs that old copy without a word. If an install folder were a git clone of this repo, every merge and status post here would stop with the checkout refusal (loud).
- How to check: after `claude plugin update`, run `gc-factory version` in a terminal outside Claude Code and compare it with the version `/plugin` shows, and `git -C <install path> rev-parse --show-toplevel`, which should fail.
- Last confirmed: holds on Claude Code 2.1.334 (2026-12-15): the record had the shape described, and a launcher installed into a scratch folder ran `gc-factory version` (0.3.0) with only `/usr/bin:/bin` on PATH. On 2026-12-17 no install folder from 0.1.0 to 0.4.0 was in a git work tree.

**CC-16. Claude Code sets `CLAUDE_PID` in the environment of the shell commands it runs, to the process id of the Claude Code process that runs the session, and that process ends when the session does.**
- How solid: undocumented; observed.
- Relied on by: `scripts/gc_factory/status.py` (`gc-factory status --wait` records the session's process, ends itself once that process has gone, and lets a new waiter take over from one whose session has ended, so a waiter left behind by a closed session neither holds the record nor reports news to nobody).
- If wrong: silent, in one case. If the variable is missing, the guard is off and a waiter left running by a closed session keeps the record until it exits, so the next session's lead is told another waiter is running and waits for a wake-up that never comes; if Claude Code stops background commands when a session ends, nothing is left behind and the guard is never needed. If the variable named another process, a waiter could end early (exit 5) and the lead would not be woken.
- How to check: in a session, run `echo $CLAUDE_PID $PPID` and `ps -o pid,comm -p $CLAUDE_PID`; the first should be the `claude` process. Then start `gc-factory status --since <now> --wait` in the background, quit Claude Code, and check with `ps` whether the waiter is still running a few minutes later.
- Last confirmed: the variable holds on Claude Code 2.1.358 (2026-12-31): `CLAUDE_PID` equalled the shell's parent process, named `claude`, in the main session's shell; and in a subagent's shell on 2.1.334 (2026-12-15). Whether background commands outlive a session is not yet confirmed.

**CC-17. A Workflow call returns at once, with a task ID, and the session that made it stays free while the workflow runs: it can run commands, a background command's exit and the owner's messages still wake it, and the workflow's end wakes it as a task notification.**
- How solid: the immediate return and the end notification are in the tool's description; the rest is undocumented and observed.
- Relied on by: `skills/lead-start/SKILL.md` (step 4: the lead starts a run, then waits on the waiter and the run's end notification), `scripts/workflows/batch.js`, `templates/docs/AUTOMATION.md` §5.3, and `docs/phases/phase-5.md`.
- If wrong: silent. A lead waiting for a batch that never wakes it sleeps until the owner prompts it.
- How to check: run a workflow of two agents that each run `sleep 120`; note when the call returns, run a command, start a background `sleep 40` and go idle; note when its exit and the workflow's end each wake the session.
- Last confirmed: holds on 2.1.347, VS Code extension (2026-12-16, task #217). The call returned 23 ms after it was made, and its agents ran for another 2 minutes. The background exit woke the session under 1 second after it ended, and the workflow's end woke it about 0.1 seconds after its last agent finished.

**CC-18. In a session in auto mode, with no permission rule for the Workflow tool, no permission dialog appeared in six interactive starts of a workflow in the VS Code extension and one in the terminal (Claude Code CLI); the opt-in the tool asks for is an instruction to the model, which a skill's instruction to call it satisfies.**
- How solid: the opt-in rule is in the tool's description; that no dialog appears is observed.
- Relied on by: `skills/lead-start/SKILL.md` (step 4, "Start it": the skill's instruction is the opt-in, and an unattended lead starts each run with no prompt), `templates/docs/AUTOMATION.md` §5.3, `skills/factory-init/SKILL.md` (step 8: the handover tells the owner the first batch may show a warning that the workflow is expensive).
- If wrong: hard stop. An unattended lead waits on a prompt nobody answers, and no batch runs.
- How to check: from a lead session in auto mode, with no rule naming the Workflow tool, start a workflow and watch for a prompt; repeat in the default permission mode.
- Last confirmed: holds in the lead's interactive session in auto mode (VS Code extension) on 2.1.347 (2026-12-16, task #217), across six starts; the only headless workflow run, CC-28's probe, shows nothing about dialogs. The docs say auto mode asks on a session's first workflow launch and records the consent in user settings, and a `Workflow(<name>)` permission rule can pre-approve a named workflow; the owner has not yet seen the interactive launch of a named run (a headless run cannot show a prompt). At batch 19's first launch (2026-12-18, Claude Code 2.1.352), the owner saw a launch warning calling the dynamic workflow very expensive (Phase Log, #215); its exact text, and whether it asked for an answer, were not recorded. At batch 22's launch (2026-12-19, 21:11 UTC), from a lead session in the terminal (Claude Code CLI 2.1.353) in auto mode, started by `scriptPath` from a copy of the script in the session's scratch folder, the owner saw no launch warning and was asked for no approval (the owner, in chat; Phase Log #215); the owner does not remember whether earlier launches that day showed a warning. The default permission mode is not yet confirmed.

**CC-19. In a workflow, `agent()` with `agentType: 'gc-factory:<name>'`, `isolation: 'worktree'` and a `schema` starts the plugin's agent in a new worktree `.claude/worktrees/wf_<run id>-<n>` on a branch `worktree-wf_<run id>-<n>`, and returns the validated object. The agent runs its brief's `model:` unless `opts.model` is given. The worktree is locked while its agent runs, with the reason `claude agent <folder name> (pid <pid> start <n>)`, the pid being the lead session's Claude Code process, and unlocked once the agent ends; it is removed with its branch if the agent changed nothing, and kept with that branch otherwise. A `SubagentStop` block doesn't send back an agent that has returned its result.**
- How solid: `agentType`, `isolation` and `schema` are in the tool's description; the folder and branch names, the model rule and the hook behaviour are undocumented and observed.
- Relied on by: `scripts/workflows/batch.js` (every agent it starts); `scripts/gc_factory/workflow.py` (the `wf_` folder names and the `worktree-<folder>` branch, in `release`, `settle` and `drop_placeholder`; and the lock's reason, which `release` accepts as its own agent's lock through `own_agent_lock` while `settle` and `free` leave every locked worktree alone); `scripts/gc_factory/lead.py` (`is_merged`'s `worktree-wf_` rule, the `.claude/worktrees/` folder and the leftover-ref tidy) lists the kept worktrees under "Kept back".
- If wrong: fails loud if the type doesn't resolve or no object comes back, or if the lock's reason changes: `release` then refuses again inside the agent, and the script's settle fallback runs at the cost of an agent start. Silent if the model differs (only the cost changes), or if kept worktrees pile up unnoticed.
- How to check: run the script quoted in `docs/PHASE_5_FINDINGS.md` ("What a live run showed"). Read each agent's `.meta.json` for `agentType`, `model` and `worktreePath`; run `git worktree list --porcelain` while an agent runs and afterwards; and search the test author's transcript for `hook_blocking_error` after its structured result.
- Last confirmed: holds on 2.1.347 (2026-12-16, task #217) for all four agent types, and for `model: 'haiku'` overriding the worker's `sonnet`. The clean-tree part was seen for agents given a schema; an agent with no schema returned through `SubagentHandback`, and whether the hand-back hook sends such an agent back was not tried. The lock was seen on Claude Code 2.1.352 (2026-12-18, run `wf_f0084d37-e2f`): every build agent's `release` was refused with `<worktree> is locked`, the reason being `claude agent <folder name> (pid <pid> start <n>)`, and the settle step afterwards removed every worktree it was given, so each lock had gone once its agent ended. On 2.1.355 (2026-12-22, 44 workflow agents of one lead session) the agent types, the `wf_<run id>-<n>` folders and the model rule held, with `sonnet` and `opus` now resolving to `claude-sonnet-5-6` and `claude-opus-5-6`, and `model: 'opus'` overriding a worker's `sonnet`. The lock had the same reason text while the agent ran, and a finished agent's worktree had none. The stop block and the branch name were not re-tested.

**CC-20. A workflow's agents run `gc-factory` commands without a prompt, in auto mode.**
- How solid: undocumented. The project's `Bash(gc-factory:*)` allow rule covers the command, and a headless run in the default permission mode applied it.
- Relied on by: `scripts/workflows/batch.js`, whose agents run `gc-factory` commands at every step, and `agents/delivery-manager.md`, whose judgement calls read PRs with them.
- If wrong: hard stop. Each agent stops at its first `gc-factory` command.
- How to check: in the default permission mode, have a workflow agent run `gc-factory version` and `type -a gc-factory` (which lists every match on PATH, not only the first), and report whether either needed approval and whether the plugin's `bin/` appears.
- Last confirmed: `gc-factory version` ran with no prompt in auto mode on 2.1.347 (2026-12-16, task #217) for all five agents. `gc-factory` resolved to the owner's launcher in `~/.local/bin`; whether the plugin's `bin/` is on a workflow agent's PATH, and whether the allow rule applies in the default mode to a workflow agent, are unresolved.

**CC-21. `Workflow({scriptPath})` runs a script file outside the project folder, and passes `args` to it.**
- How solid: `scriptPath` is in the tool's description; a path outside the project is observed.
- Relied on by: only the fallback in `skills/lead-start/SKILL.md` (step 4: if the named workflow isn't found, the lead copies the file `gc-factory workflow path batch` prints to the scratch folder and passes the copy).
- If wrong: fails loud. The call errors, and the script can be passed inline instead.
- How to check: run `Workflow({scriptPath: <a file in the installed plugin's folder>, args: {...}})` with a script that only returns `args`.
- Last confirmed: holds for a file in the session's scratch folder under `/tmp` on 2.1.347 (2026-12-16, task #217). A `scriptPath` in the installed plugin's folder is refused on 2.1.352 (batch 19, 2026-12-18: "must be a script path this tool returned, or a file you can already read"); the copy in the session's scratch folder was accepted, and was accepted again on 2.1.353, from the terminal (batch 22, 2026-12-19).

**CC-22. Claude Code loads `CLAUDE.md`, and `CLAUDE.local.md` beside it when present, into every session and every subagent it starts except the built-in `Explore` type, the plugin's agents and workflow agents included (an agent in its own worktree is given the main checkout's copy), and expands an `@path` import of a file inside the working directory into that context with no prompt; an import of a file outside the working directory asks once ("Allow external CLAUDE.md file imports?", in Claude Code 2.1.334's own text). It doesn't expand an `@path` inside an inline code span.**
- How solid: documented (Claude Code's memory page, https://code.claude.com/docs/en/memory). Its section "Import additional files", read word for word on 2026-12-22, says of code spans: "Import parsing skips Markdown code spans and fenced code blocks. To mention a path in your CLAUDE.md without importing it, wrap it in backticks". Later parts of the page were not re-read for this entry. Two parts are undocumented as far as this entry knows, and observed: `Explore` agents get no `CLAUDE.md`, and an agent in its own worktree gets the main checkout's copy (see "Last confirmed").
- Relied on by: the operating notes, `docs/OPERATING.md`, which `templates/CLAUDE.md` imports in its `workflow` section; `CLAUDE.local.md` on the fixed Tier C list and the gate's Tier C reason for an `@` import added to the notes (`scripts/gc_factory/config.py`, `scripts/gc_factory/tier.py`); `agents/reviewer.md` step 9; decision records 0060 and 0079.
- If wrong: silent. The notes don't reach agents, so know-how moved out of `CLAUDE.md` is lost to them; no limit loosens, because the limits stay in `CLAUDE.md`. If an `@path` inside a code span is expanded, a limit does loosen: a Tier B change to the notes could bring another file into every agent's context (decision record 0079).
- How to check: in a scratch repository after `gc-factory init`, write "The codeword is heron." in `docs/OPERATING.md`, start Claude Code there, and ask the session, a `gc-factory:worker` agent started with `isolation: worktree`, and an agent inside a workflow for the codeword. Each should answer without reading the file. For code spans, read the memory page's text on imports; then put a second codeword in `docs/other.md`, write `` `@docs/other.md` `` in the notes, code span included, and ask a new session for it: it should not know. Then record the version and result here.
- Last confirmed: holds in part on Claude Code 2.1.355 (2026-12-22), from transcripts, not this entry's own check. The text of `docs/OPERATING.md` was in the recorded instructions of the lead's session, 44 workflow agents (the plugin's worker, reviewer, test author and delivery manager, and general step agents), two `gc-factory:architect` agents and a `general-purpose` agent. Two built-in `Explore` agents had no instruction files. Agents in their own worktrees were given the main checkout's copy (the recorded paths are the main checkout's). The prompt for an import from outside the working directory was not tried. The code-span part only: confirmed from the documentation on 2026-12-22 (https://code.claude.com/docs/en/memory, section "Import additional files": "Import parsing skips Markdown code spans and fenced code blocks. To mention a path in your CLAUDE.md without importing it, wrap it in backticks"), not by a live run.

**CC-23. A running workflow stops when the session that started it ends, and `Workflow({scriptPath, resumeFromRunId})` in the same session, resumed, continues the run: finished agents are cached, and an agent that was cut off starts again from the beginning.**
- How solid: that resume is same-session only is in the tool's description; the stop at session end and the restart of a cut-off agent are observed.
- Relied on by: `skills/lead-start/SKILL.md` ("A run ends with your session": the lead doesn't end its session while a run is going, and a new session starts a new run with carried items rather than resuming), `skills/lead-finish/SKILL.md` (step 1: a running batch is recorded as carried items), `templates/docs/AUTOMATION.md` §5.3 ("Sessions").
- If wrong: harmless if runs outlive their session: the next lead finds the PRs still moving and leaves them to the run. Silent if a stopped run left work that nothing records: the carried items in the handoff note and the orphan check in `skills/lead-start/SKILL.md` (waiter step 5) cover it.
- How to check: start a one-agent workflow that writes the time to a file every 20 seconds, close the session, and see whether the writes stop; then resume the conversation and run `Workflow({scriptPath, resumeFromRunId})`, and note whether the cut-off agent starts again under a new agent id.
- Last confirmed: holds on 2.1.347, with the resume on 2.1.348 (2026-12-16, task #217). Resuming from a different session was not tried.

**CC-24. A subagent started in the background has no Workflow tool, so only the lead's own session can start a workflow.**
- How solid: undocumented; observed.
- Relied on by: `skills/lead-start/SKILL.md` (step 4: the lead calls the Workflow tool itself, and starts no delivery-manager session for a batch), `templates/docs/AUTOMATION.md` §5.3 ("Sessions"), decision record 0063.
- If wrong: harmless. A subagent that could start workflows would change nothing, because the lead starts them.
- How to check: start a `general-purpose` agent with `run_in_background: true` and have it run `ToolSearch` with `select:Workflow`; it reports whether the tool was found.
- Last confirmed: holds on 2.1.347 (2026-12-16, task #217).

**CC-25. A workflow run's records are in `<config>/projects/<folder>/<session id>/subagents/workflows/wf_<run id>/`, with `journal.jsonl` recording each agent's `started` and its ending, `result` or `failed`, by `agentId`, and `agent-<id>.jsonl` written as the agent works.**
- How solid: undocumented; observed on 2.1.347 (task 217's run and its folder on this machine).
- Relied on by: `scripts/gc_factory/runs.py`, and `gc-factory status --wait --run` through it; `scripts/gc_factory/status.py` (`hung_lines`: what each `hung:` line tells the lead to do); `scripts/gc_factory/steps.py` (the `hung` topic: what a `hung:` line is, how long a healthy agent can be quiet and when to raise `--hung-minutes`; it reads no records).
- If wrong: loud if the folder moves, through the `has no records` line. Silent if the transcript stops being written as an agent works: every agent then looks hung, and the lead restarts runs for nothing. Silent too if an ending record other than `result` and `failed` exists: that agent is reported as hung.
- Retries: one `agent()` call can write several `started` records with the same `key` and a new `agentId` each (a retry after a stall); only the last is ended. `runs.py` drops an earlier agent whose `key` and `label` match a later one. If retries stop carrying the same `key`, a finished call is reported as hung.
- Every record type (read in the installed code of 2.1.334; the journals on this machine hold `launched`, `started` and `result`): `launched` (no agent; ignored), `started` (opens an agent), `result` and `failed` (each closes its `agentId`; one with an empty `agentId` is for a call that never started an agent and closes nothing). The cases covered: a result saved (`result`), a null or unsavable result (`failed`), a retry (a new `started` under the same `key`, dropped by the rule above, which is what keeps an earlier attempt from looking hung; a call's `failed` record names only its last attempt, and the `failed` records written late, once a later agent returns, belong to calls that ended on a usage limit), and a replay on resume (served from cache, no new `started`). Not known: a run that is killed or aborted writes no ending record for its open agents, so they look hung until the lead stops reading the run; a call with no `key` is not journalled at all, so it is never reported; two identical calls in one script share a `key` and `label`, so the earlier is dropped while the later is open; an agent held on a usage limit until it resets writes no ending record and its transcript doesn't grow, so the waiter prints `hung:` lines for it, and the likely cost is a restarted run (read in 2.1.334's code, not seen in a journal).
- Limit: a healthy agent can be quiet for as long as one command it runs takes. A delivery step is quiet for about 8 minutes at most, however long the merge check runs (decision record 0083), but a build agent that waits on one long command can pass 30 minutes. A project with commands that long passes a higher `--hung-minutes`.
- How to check: start a workflow, find its folder with `gc-factory status --since <now> --wait --run <run id> --hung-minutes 1`, and compare the journal's records with the agents that ran.
- Last confirmed: holds on 2.1.347 (2026-12-16, task #217); `failed` read in the installed code of 2.1.334, not seen in a local journal.

**CC-26. A background command's exit reaches a workflow agent only while that agent is still working, and the command is stopped when the agent answers. Nothing wakes an agent that has answered, unlike the main session (CC-17).**
- How solid: the second half is in the message Claude Code gives on starting such a command ("it is terminated when you give your final response"); the first is undocumented and observed.
- Relied on by: the judgement call's `gh pr checks --watch` (`agents/delivery-manager.md`), which must finish before the agent answers. The step agents run nothing in the background (decision record 0083).
- If wrong: loud for the first half: if an exit didn't reach a working agent, a judgement call waiting on CI would hang, which the waiter's `hung:` line reports. Harmless for the rest: an agent woken after it answered, or a command that outlived it, would change nothing in the design.
- How to check: a workflow agent starts `sleep 60` in the background and answers at once; see whether the process is still there, and whether the agent runs again when it would have ended.
- Last confirmed: 2026-12-31, from the transcripts of 774 delivery steps on the machine that reported task #556. None shows an agent woken by its command ending; 14 ended with no usable result, after 10 to 50 minutes. The versions were not recorded.

**CC-27. `TaskStop` with a Workflow call's task ID stops the run and its agents.**
- How solid: undocumented; not yet confirmed.
- Relied on by: `scripts/gc_factory/status.py` (`HUNG_SECOND`: the `hung:` line at twice `--hung-minutes` tells the lead to stop the run with `TaskStop`).
- If wrong: loud. The call fails, and the owner stops the run in `/workflows`.
- How to check: start a workflow of one agent that sleeps, call `TaskStop` with the call's task ID, and see whether the agent's transcript stops growing.
- Last confirmed: not yet confirmed.

**CC-28. A plugin whose manifest has `"workflows": "<folder>"` registers each script there under its `meta.name`, and `Workflow({name: "<plugin>:<name>", args})` runs it with no `script` or `scriptPath`.**
- How solid: documented (Claude Code's page on workflows); observed on 2.1.353.
- Relied on by: `.claude-plugin/plugin.json`, `scripts/workflows/batch.js` (`meta.name: 'batch'`), `skills/lead-start/SKILL.md` (step 4).
- If wrong: fails loud. The tool finds no such workflow, and the skill falls back to the copy route (CC-21).
- How to check: `claude plugin validate .` lists `workflows: gc-factory:batch`; in a session with the plugin, call `Workflow({name: "gc-factory:batch", args: ...})` and watch it start with no refusal. To pre-approve it in the default permission mode, add the rule `Workflow(gc-factory:batch)`.
- Last confirmed: holds on Claude Code 2.1.353 (2026-12-19, lead). A throwaway plugin with `{"name": "probe", "version": "0.0.1", "workflows": "./wf"}` and `wf/echo.js` with `meta.name: 'echo'`: `claude plugin validate` passed and listed `workflows: probe:echo`; a headless session (`claude -p --plugin-dir <probe> --permission-mode auto`) called the tool with exactly `{"name": "probe:echo", "args": {"tasks": [12, 9], "note": "hello"}}`, launched at once with no refusal or permission denial, and returned `{"echoed":{"tasks":[12,9],"note":"hello"}}`. Not shown: an interactive launch prompt, and `resumeFromRunId` by name.

**CC-29. `AskUserQuestion` takes up to four questions in one call, each with two to four options, and a question with `multiSelect: true` lets the owner choose any number of its options.**
- How solid: undocumented outside the tool's own description and parameters, which is where these limits are stated; not observed for this entry.
- Relied on by: `skills/factory-init/SKILL.md` (step 3: the testing stage's two questions, each in a form of its own; three setting questions in one form, the optional settings as a `multiSelect` question; and the two usage thresholds in another form; step 7: the offers as one `multiSelect` question of up to four options, or a yes-or-no question when only one applies, beside the settings and formatting questions).
- If wrong: fails loud. A call over the limit is refused, and the skill asks the questions in more than one call; a form without `multiSelect` shows the owner single choices, which the owner sees.
- How to check: in a session with the plugin, run `/gc-factory:factory-init` in a scratch repository created with a README, and count the forms and the questions in each, the testing stage's included; or ask the model to call `AskUserQuestion` with four questions, one of them `multiSelect` with four options, and see the form.
- Last confirmed: not yet confirmed.

**CC-30. In the owner's own session, with no `.claude/settings.json` yet, Claude Code runs `gc-factory settings > .claude/settings.json`, asking the owner first or not, and doesn't refuse it outright; auto mode may refuse a change to Claude Code's own settings.**
- How solid: assumed; not observed. Claude Code treats its settings files as sensitive, and auto mode's classifier may block a session changing its own permissions.
- Relied on by: `skills/factory-init/SKILL.md` (step 7: the permission settings written into the setup PR on the owner's yes, with step 8's step 2 as the fallback).
- If wrong: fails loud. The write is refused or asked about, the owner sees it, and the handover's step 2 gives the owner `mkdir -p .claude`, then `gc-factory settings > .claude/settings.json`: the setup takes the owner one more step.
- How to check: in a session with the plugin, run `/gc-factory:factory-init` in a scratch repository created with a README, answer yes to the settings question, and watch for a prompt or a refusal; repeat in auto mode and in the default permission mode. Then, in an agent session in a project with the snippet applied, ask the agent to run `gc-factory settings > .claude/settings.json`, and confirm Claude Code refuses it or asks first (record 0071: the snippet allows `Bash(gc-factory:*)`, and whether its `Edit(./.claude/settings.json)` deny rule covers a shell redirect is unrecorded).
- Last confirmed: not yet confirmed, for both checks.

**CC-31. A marketplace entry whose source is `{"source": "github", "repo": ..., "ref": "<tag>"}` makes `claude plugin update` install the plugin's files at that tag once the manifest's version has risen; an installed plugin whose entry changes from `"./"` to that form updates to the tag with no reinstall; `claude plugin marketplace update` reads the marketplace file from the marketplace's default branch; and the install folder is not a git work tree.**
- How solid: `ref` on `github` sources is documented (the plugin marketplaces reference); the switch from `"./"`, where the marketplace file is read from, and the folder's form are not.
- Relied on by: `.claude-plugin/marketplace.json`, `.factory/config.toml` (its Tier C entry), `tests/test_version.py`, `docs/AUTOMATION.md` "Project-specific", `CLAUDE.md` "Cost of failure", and `scripts/gc_factory/provenance.py` and `scripts/gc_factory/launcher.py` through CC-15. The reasoning is in decision record 0075.
- If wrong: silent if the update installs something other than the tag: the owner's release review would no longer cover what runs, which the check below catches. Loud if the install folder is a git clone: every merge and status post here would stop with the checkout refusal.
- How to check: after an update and a restart, `gc-factory version` prints the new version, `gitCommitSha` for `gc-factory@gc-factory` in `~/.claude/plugins/installed_plugins.json` is the tag's commit (`git rev-parse v<version>^{commit}`), and `git -C <its installPath> rev-parse --show-toplevel` fails.
- Last confirmed: 2026-12-21, on Claude Code 2.1.353, at the update to release 0.7.0 (the first from a tag). `gc-factory version` printed `0.7.0`; `gitCommitSha` for `gc-factory@gc-factory` in `~/.claude/plugins/installed_plugins.json` was `da515bbecd88777b4238c93c9e555476b6b39c84`, which is `git rev-parse v0.7.0^{commit}`; and `git -C ~/.claude/plugins/cache/gc-factory/gc-factory/0.7.0 rev-parse --show-toplevel` failed ("not a git repository").

**CC-32. A workflow agent started with a plugin agent type whose frontmatter lists only `Bash` loads a smaller starting context than a general agent, and `agentType` and `model` can be given together.**
- How solid: undocumented as far as this entry knows; observed.
- Relied on by: `scripts/workflows/batch.js` `step()`, with `agents/step.md`.
- If wrong: no saving, or, if the type is refused or its agent can't answer, one retry as a general agent at each step, which the run's friction names. Never a stop.
- How to check: after an update that carries the type, compare the first-turn context of a `gc-factory:step` transcript with the general step agents' about 33,800 tokens (measured in Phase 6).
- Last confirmed: holds, on plugin 0.8.0 (2026-12-22, run `wf_9c68fd62-eca`). Six `gc-factory:step` agents started with about 14,100 tokens of context, against about 33,800 for a general step agent, with `agentType` and `model` given together.

**CC-33. A `UserPromptSubmit` hook gets the submitted text in its `prompt` field, as typed (it runs before a typed skill command is expanded), and its answer's `hookSpecificOutput.sessionTitle` sets the session's title.**
- How solid: documented (Claude Code's changelog, not re-read for this entry).
- Relied on by: `hooks/hooks.json`, `scripts/gc_factory/hook.py` (`session_title`).
- If wrong: silent. The session keeps its automatic title.
- How to check: after an update that carries the hook, type `/gc-factory:lead-start` in a project and read the session's title. Type it also in a session named with `/rename`, to see whether the hook replaces that name.
- Last confirmed: holds for a typed `/gc-factory:lead-start`, which titled the session `gc-factory lead`, on plugin 0.8.0 (2026-12-22). Not tried in a session already named with `/rename`.

**CC-34. The Bash tool runs a foreground command for up to 10 minutes when its `timeout` is 600000, and a process that such a command starts in a session of its own (`setsid`) outlives the call, and the agent that made it.**
- How solid: the 10-minute maximum is in the tool's description; that the process survives is undocumented and observed.
- Relied on by: `scripts/gc_factory/workflow.py` (`start_delivery`, and `WAIT_SECONDS`, which is under the 10 minutes), `scripts/workflows/batch.js` `step()` and `agents/step.md` (decision record 0083).
- If wrong: fails loud. A delivery stopped with its agent is reported as cut off (`outcome: "stopped"`), and a judgement call or the lead takes it from there. If the maximum fell below 8 minutes, a step whose delivery is still running would give no result, and the item would be escalated.
- How to check: a workflow agent runs `setsid sleep 900 > /dev/null 2>&1 &` in a foreground command and answers; look for the process with `ps` after that call, and again after the agent has ended.
- Last confirmed: holds on 2.1.358 (2026-12-31). Between calls; and after the agent ends, for an agent started with the Agent tool: `setsid sleep 907`, started by a `gc-factory:step` agent in a foreground command, was still running, with process 1 as its parent, after that agent had reported and finished. Not yet tried with an agent of a batch workflow run.

## GitHub

**GH-01. A required status check is satisfied by a commit status posted with any token that has write access. GitHub does not check what produced it.**
- How solid: documented (the commit statuses API), but the consequence for this design is the plugin's own reading.
- Relied on by: `scripts/gc_factory/tier.py` (`fetch_statuses` reads commit statuses apart from check runs, and a status meets a required check only where `[checks] statuses` names it), `templates/settings/settings.json` (the deny rule on `gh api` calls that name commit statuses), `docs/decisions/0044-where-checks-run.md`.
- If wrong: harmless. If GitHub began to check who posted a status, the deny rule on `gh api` calls that name commit statuses would be redundant and nothing would break. The exposure while it holds (an agent could post a passing status) is why the rule exists; see decision record 0044.
- How to check: with a test repository and a required check name, post a status with `gh api` from a write-access token and see the PR's mergeability change.
- Last confirmed: not yet confirmed.

**GH-02. Merge drivers in `.gitattributes`, such as `merge=union`, are ignored by GitHub's merges and by rebases on GitHub.**
- How solid: undocumented; observed on the first project the factory built, where it was tried as a fix for conflicts in the narrative file.
- Relied on by: `scripts/gc_factory/narrative.py` and decision record 0047, which chose one file per entry instead.
- If wrong: harmless. If GitHub began honouring the driver, the per-entry files would be redundant, not broken.
- How to check: in a test repository, give a text file `merge=union` and make two PRs that append to it; merge both on GitHub and see whether the second conflicts.
- Last confirmed: not yet confirmed.

**GH-03. When a spending limit is reached, every Actions job is refused. A private repository on the free plan has a fixed monthly allowance of minutes, and each job is billed rounded up to the minute.**
- How solid: documented (GitHub's billing pages for Actions, not re-read for this entry); the stop was seen on a project the factory built.
- Relied on by: `.github/workflows/ci.yml`, `templates/github/workflows/ci.yml`, `templates/github/workflows/ci-local.yml`, `templates/github/workflows/claude.yml`, `scripts/gc_factory/doctor.py` (`estimate_minutes`, each job billed rounded up to the minute), `docs/FACTORY_ANALYSIS.md` (how minutes are counted).
- If wrong: hard stop. Every check stays pending, and no merge passes the gate.
- How to check: read the account's billing page for the plan and minutes used; count the jobs' billed minutes as `docs/FACTORY_ANALYSIS.md` describes.
- Last confirmed: not yet confirmed.

**GH-04. Agents act through the owner's GitHub login, so GitHub cannot tell an agent's merge from the owner's. The `agent-merged` label that `gc-factory tier merge` adds is the only record.**
- How solid: undocumented; it follows from how `gh` is logged in.
- Relied on by: `scripts/gc_factory/tier.py` (`MERGED_LABEL`), `scripts/gc_factory/bootstrap.py` (creates the label), `docs/FACTORY_ANALYSIS.md`.
- If wrong: harmless. If GitHub began to tell agent merges from the owner's, the label would be redundant and nothing would break. While it holds, a label dropped or added by hand makes the measures of agent merges wrong.
- How to check: compare `gh pr list --state merged --label agent-merged` with `mergedBy` for a few merges; every merge shows the owner.
- Last confirmed: not yet confirmed.

**GH-05. Issues and PRs share one number sequence, and the issues listing includes PRs with a `pull_request` key.**
- How solid: documented (the issues API).
- Relied on by: `scripts/gc_factory/board.py`, `scripts/gc_factory/tasks.py`, `scripts/gc_factory/tier.py` (a number can name either).
- If wrong: silent. A task could be confused with a PR of the same number.
- How to check: `gh api repos/<repo>/issues?state=all` and see that PRs carry `pull_request` and no number repeats.
- Last confirmed: holds on gh 2.102.0 (2026-12-22), on this repository: `issues?state=all` gave 524 items numbered 1 to 525 with no number repeated (5 is absent), and the 264 carrying `pull_request` were exactly the PRs `gh pr list --state all` lists.

**GH-06. The repository ruleset's admin bypass covers the owner's account, and so agents (decision record 0039).**
- How solid: undocumented for the agents' case; it follows from GH-04.
- Relied on by: `docs/decisions/0039-branch-protection-with-an-admin-bypass.md`, `docs/DEFERRED_WORK.md`, `docs/RISKS.md` (entry 5), `docs/decisions/0053-what-protection-without-a-bypass-closes.md`. No script reads it yet.
- If wrong: silent. Protection would be looser or tighter than the owner chose.
- How to check: in the repository's settings, read the ruleset's bypass list; with it on, a push to the default branch by the owner's login is accepted.
- Last confirmed: partly, 2026-12-13. The owner's `gc-factory protect` run showed the live ruleset: rules `pull_request`, `non_fast_forward` and `deletion`; one bypass actor, repository role 5 (admin), mode `always`; target `~DEFAULT_BRANCH`. That covers reading the bypass list. The same read, made with the login agents use, returned `current_user_can_bypass: "always"` (PR #206's review), which shows that GitHub counts that login, and so agents, in the bypass, without a test push. Not yet observed: the push itself. No push to the default branch has been made to check it.

**GH-07. The `gh pr list --json` fields and the REST API fields the scripts read exist and mean what they did, and the default branch's files are read as `gc-factory tier` expects (decision record 0024).**
- How solid: documented (the `gh` manual and the REST API). The fields in use include `number`, `title`, `isDraft`, `headRefName` and `author` from `gh pr list`; `number`, `merged_at` and `head` (`ref`, `sha`, `repo.full_name`) from the REST pull request list, which `lead.py` reads in full to decide what to delete; and `check_runs`, `statuses` and `default_branch` from the REST API.
- Relied on by: `scripts/gc_factory/tier.py`, `scripts/gc_factory/lead.py`, `scripts/gc_factory/config.py` (`github_default_branch`).
- If wrong: fails loud. A missing field raises an error and the command stops, or the gate refuses.
- How to check: run `gh pr list --json <fields>` for each field the scripts name, and `gc-factory tier classify` on a real PR.
- Last confirmed: the REST pull request list on gh 2.102.0 (2026-12-22), on this repository: `lead.merged_pr_heads` returned 270 branch names, as many as `gh pr list --state merged` gave with the limit raised, one of a PR older than the newest 200 among them, and `lead.closed_prs` returned the two PRs closed unmerged (#14 and #228) with the branches and commits `gh pr list` gave. The rest is not yet confirmed.

**GH-08. Head branches are not deleted after a merge unless the repository setting "Automatically delete head branches" is on, and GitHub keeps a closed PR's commits, under `refs/pull/<n>/head`, after its branch is gone.**
- How solid: documented (the repository settings page; GitHub's guide to checking out pull requests locally names the `refs/pull/<n>/head` ref).
- Relied on by: `scripts/gc_factory/board.py` (a pushed `task-<ID>-*` branch shows a task as In progress), `scripts/gc_factory/lead.py` (removes local branches whose PR was merged, which does not touch the remote, and local copies of work from a PR closed unmerged, which GitHub still holds).
- If wrong: silent for a closed PR's commits, harmless for head branches. If GitHub began deleting head branches at merge, `lead start` would find fewer branches to tidy, and nothing would break: a closed task shows Done whatever branches remain (`board.status_of` checks closed first), and `lead.py` finds merged branches from the PR list, not the remote. If GitHub stopped keeping a closed PR's commits, nothing would report it, and a tidied copy of closed work could be the last one.
- How to check: read the setting; merge a test PR and list the remote branches; fetch `refs/pull/<n>/head` of an old closed PR whose branch was deleted.
- Last confirmed: for a closed PR's commits, on gh 2.102.0 (2026-12-22), on the public repository `cli/cli`: for all 34 of the closed, unmerged PRs checked, each from a branch of that repository since deleted, `refs/pull/<n>/head` gave the PR's head commit, and the commit of one closed on 2022-05-11 (PR 5613) was fetched. That head branches stay after a merge is not yet confirmed.

**GH-09. Only a GitHub App can post a check run. The owner's login, through `gh` or the REST API, cannot, so agents acting as the owner can't post one directly.**
- How solid: documented (the check runs page of the REST API documentation says creating a check run needs a GitHub App; not re-read for this entry). A GitHub Actions workflow's job token belongs to the GitHub Actions app, so a workflow can post one: a workflow an agent pushes on a task branch runs on that branch and could post a passing run on any commit. Changes to `.github/` are Tier C, but the workflow runs before anyone merges it; this exposure is the same one GH-01 describes for commit statuses. [`docs/RISKS.md` entry 7](RISKS.md#7-a-workflow-an-agent-pushes-can-post-a-passing-check-run) is where the owner accepted it.
- Relied on by: `scripts/gc_factory/tier.py` (`fetch_checks`, and `check_failures`, which meets a required check only from a check run unless `[checks] statuses` names it), `docs/CONFIGURATION.md` ("only a GitHub App can post one"), `docs/decisions/0044-where-checks-run.md` (safeguards 1 and 3).
- If wrong: silent. If the owner's login could post a check run, an agent could post a passing run under a required name and the gate would accept it, with no message.
- How to check: with the owner's `gh` login, try to create a check run on a commit of a test repository (`gh api repos/<owner>/<repo>/check-runs -f name=probe -f head_sha=<sha>`); it must be refused with a 403 saying a GitHub App is needed. The owner runs it, not an agent.
- Last confirmed: not yet confirmed.

**GH-10. A PR's head can be fetched from `origin` as `refs/pull/<N>/head`, and that ref names the commit the API gives as the PR's head.**
- How solid: documented (GitHub's page on checking out pull requests locally; not re-read for this entry); that the ref moves with each push to the PR's branch is undocumented but long observed.
- Relied on by: `scripts/gc_factory/checks.py` (`_fetch`, which fetches the ref for the local merge check and compares it with the API's head).
- If wrong: fails loud. A fetch that fails stops the check with git's message, and a ref that names another commit stops it with "moved during the check"; nothing is posted either way.
- How to check: on an open PR, `git fetch origin refs/pull/<N>/head` then `git rev-parse FETCH_HEAD`, and compare with `gh pr view <N> --json headRefOid`.
- Last confirmed: not yet confirmed.

**GH-11. A GitHub-hosted `ubuntu-latest` runner has `python3` 3.11 or later on its path before any setup step, so the CI templates' inline script can import `tomllib`.**
- How solid: documented (the runner image's published software list; not re-read for this entry).
- Relied on by: `templates/github/workflows/ci.yml` and `templates/github/workflows/ci-local.yml`.
- If wrong: fails loud. Every run fails on the import, and in local mode `gc-factory status` reports the failed nightly run.
- How to check: the runner image's published software list, or `python3 --version` in a run.
- Last confirmed: not yet confirmed.

**GH-12. How GitHub ends a run it stops. (a) In a workflow with a `concurrency` group and `cancel-in-progress: true`, a new run in the group cancels the one in progress, and the cancelled run's checks stay on its own, older commit, not on the PR's new head. (b) A job that exceeds `timeout-minutes` is stopped; which conclusion the job and the run then report is not settled here.**
- How solid: (a) documented (GitHub's concurrency pages; not re-read for this entry). (b) The conclusion a timed-out job and run report (`timed_out` or `cancelled`) is undocumented as far as this entry knows.
- Relied on by: `templates/github/workflows/ci.yml` (a PR's newer push cancels its older run), `templates/github/workflows/ci-local.yml` (a nightly run stopped by its time limit), and `scripts/gc_factory/nightly.py` (`_read`, which reports a `cancelled` or `timed_out` latest scheduled run as one that didn't finish, never as the run before it).
- If wrong: (a) fails loud: a cancelled check reported on the PR's head blocks the merge. (b) is harmless to the reading, since `_read` treats both conclusions alike, but the wording of the report would name the wrong one.
- How to check: (a) push twice in quick succession to a test PR and read the older run's conclusion and the head's checks. (b) run the template with a job limit of one minute and a command that sleeps, then read the job's and the run's conclusions.
- Last confirmed: not yet confirmed.

**GH-13. A billing stop on Actions (a spending limit reached) leaves a run's jobs never started rather than failed.**
- How solid: seen on a project the factory built; GitHub's billing pages describe the refusal but not how a run then looks, so the run's shape is undocumented.
- Relied on by: `scripts/gc_factory/nightly.py` (`never_started`, used in `_read` to report a failed run whose jobs never began as "didn't run").
- If wrong: silent. A billing stop would be shown as an ordinary failed nightly run.
- How to check: read a run stopped by a billing limit through `gh api repos/<owner>/<repo>/actions/runs/<id>/jobs`, or compare with GH-03's billing page.
- Last confirmed: not yet confirmed.

**GH-14. GitHub disables a scheduled workflow in a public repository with no activity for 60 days, and the workflow's state then reads `disabled_inactivity`.**
- How solid: documented (GitHub's page on disabling and enabling workflows; not re-read for this entry); the state name is as the REST API returns it.
- Relied on by: `scripts/gc_factory/nightly.py` (`_read`, which reports any state other than `active` as "the workflow is disabled").
- If wrong: silent. A disabled nightly workflow in a public repository would look like a run that never happened, and the "didn't run" line would give no reason.
- How to check: `gh api repos/<owner>/<repo>/actions/workflows/<file>` on a quiet public test repository, and read `state`.
- Last confirmed: not yet confirmed.

**GH-15. A scheduled run starts within 2 hours of its due time.**
- How solid: undocumented. GitHub says scheduled runs can be delayed under load, and gives no bound.
- Relied on by: `scripts/gc_factory/nightly.py` (`late_after`, the interval plus 2 hours, after which a daily or weekly run counts as late; `_read`, a run not finished with no scheduled run passed or failed for two such limits counts as stuck).
- If wrong: fails loud, but noisily. A longer delay would show "didn't run" for a run that was only late.
- How to check: read the `created_at` of the last several scheduled runs and the gaps between them.
- Last confirmed: holds on gh 2.102.0 (2026-12-31), for 145 scheduled runs of one workflow in each of seven public repositories (`pallets/flask`, `astral-sh/ruff`, `python/mypy`, `psf/requests`, `django/django`, `scikit-learn/scikit-learn`, `pytest-dev/pytest`), each compared with its cron line: the latest started 34 minutes after it was due. Six workflows run daily and one twice a month; none of them is weekly.

**GH-16. A workflow run listed by `GET /repos/<repo>/actions/runs` carries `head_branch`, the branch it ran on, which stays the same for every push to one PR's branch whether the PR is open or merged; its `pull_requests` field lists only open PRs whose head matches, so it can't count a merged PR's runs.**
- How solid: documented (GitHub's REST reference for workflow runs); not re-read for this entry.
- Relied on by: `scripts/gc_factory/doctor.py` (`estimate_minutes`).
- If wrong: silent. The minutes per merged PR are wrong, and the owner chooses between Actions and local mode on a wrong figure.
- How to check: list `actions/runs?event=pull_request&status=completed&per_page=30` and compare its `head_branch` values with the head branches of the merged PRs (`gh pr list --state merged --json headRefName`), and count the runs with an empty `pull_requests`.
- Last confirmed: the `head_branch` half on gh 2.102.0 (2026-12-31), on this repository: the `headBranch` of all 30 of the latest completed `pull_request` runs was the head branch of a merged PR, and the four PRs with two runs each had the same one on both. The `pull_requests` half on 2026-12-12, in PR #181's review (27 of 30 runs empty).

**GH-17. GitHub ends a run it couldn't start, such as one whose workflow file is invalid, as `completed` with conclusion `startup_failure`, and the run has no jobs.**
- How solid: the conclusion's name is as GitHub's REST reference lists it, but this entry has not read a live run, so that such a run has no jobs is not confirmed.
- Relied on by: `scripts/gc_factory/nightly.py` (`_read`, cause `startup`).
- If wrong: fails loud with the wrong fix. Such a run reported as `failure` with no jobs reads as a billing stop (GH-13) and the line gives the billing fix; one with another conclusion reads as "didn't finish".
- How to check: in a scratch repository, commit a workflow with an invalid expression that runs on push, then read the run's `conclusion` with `gh api repos/<owner>/<repo>/actions/runs?per_page=1` and its jobs' `total_count`.
- Last confirmed: not yet confirmed.

**GH-18. `GET /repos/<repo>/compare/<a>...<b>`, with `a` an ancestor of `b`, lists the files changed from `a` to `b`, each with `additions` and `deletions` as `pulls/<n>/files` gives them, and at most 300 files; `pulls/<n>/commits` lists a PR's commits oldest first, each with its `parents`.**
- How solid: documented for the file list (GitHub's REST reference for commits and pull requests, which states the 300-file cap of a compare); not re-read for this entry.
- Relied on by: `scripts/gc_factory/tier.py` (`fetch_compare_files`, `first_commit_reformat`).
- If wrong: silent for a compare that left files out, which would undercount a PR's size after a confirmed reformat; the rule that a list of 300 or more files leaves nothing out guards the known cap.
- How to check: on a PR with two or more commits, compare `gh api repos/<owner>/<repo>/compare/<first commit>...<head>` with `git diff --numstat <first commit> <head>`, and check that `gh api repos/<owner>/<repo>/pulls/<n>/commits` lists the commits in `git log --reverse` order, each with its parent.
- Last confirmed: holds on gh 2.102.0 (2026-12-22), on PRs #472 and #473: the compare from first commit to head gave the same files, additions and deletions as `git diff --numstat` (11 and 9 files), `pulls/<n>/commits` was in `git log --reverse` order with the same parents, and `pulls/473/files` matched a compare over the whole PR. The 300-file cap was not tested.

**GH-19. GitHub serves a commit to `git fetch origin <full sha>` after a force push has removed it from every branch, for long enough after a rebase for the queue to read it.**
- How solid: undocumented. GitHub doesn't say whether, or for how long, a commit that no branch holds can still be fetched by its SHA.
- Relied on by: `scripts/gc_factory/tier.py` (`rebase_unchanged`, which fetches the head an independent review checked when the checkout doesn't have it).
- If wrong: harmless. The fetch fails, the review isn't kept, the PR goes to `needs-review` as it did before, and `gc-factory tier merge` and `gc-factory deliver` refuse it until a second review.
- How to check: after a task branch is rebased and force-pushed, run `git fetch origin <old head sha>` in a fresh clone, then `git cat-file -e <old head sha>^{commit}`.
- Last confirmed: not yet confirmed.

**GH-20. `gh release create <tag> --target <full SHA>` creates the tag at that commit when it doesn't exist and publishes the release with it; and a tag ruleset with no bypass actors and the "Restrict updates" and "Restrict deletions" rules refuses moving or deleting a matching tag for every account, an admin included, while allowing a new one.**
- How solid: documented for `gh release create` (its `--target` flag, for a tag that doesn't exist yet) and for tag rulesets (GitHub's rulesets documentation); the refusal for an admin with an empty bypass list is observed (see "Last confirmed").
- Relied on by: `docs/AUTOMATION.md` "Project-specific" (tag and publish), `.claude-plugin/marketplace.json` (its `ref` names the tag), and decision record 0075.
- If wrong: fails loud for the first: the lead's `git rev-parse v<version>^{commit}` check after the release finds the tag missing or on another commit, before the owner updates. Silent for the second: a moved tag would name another commit, and the next update would install it unreviewed.
- How to check: after a release is published, `git fetch origin --tags` and `git rev-parse v<version>^{commit}` print the release's merge commit. For the ruleset, never on this repository's release tags: on a scratch repository of the owner's with the same ruleset, push a new tag `v0.0.1` (it goes through), then move it (`git tag -f v0.0.1 HEAD~1`, `git push --force origin refs/tags/v0.0.1`) and delete it (`git push origin --delete v0.0.1`): GitHub refuses both.
- Last confirmed: holds on gh 2.102.0 (2026-12-21). `gh release create v0.6.0 --target a57d59ce00ace767835f5868dfc2097a64efe770` created the tag at that commit (checked with `git rev-parse v0.6.0^{commit}` and `git ls-remote --tags origin`). With the `release tags` ruleset active and an empty bypass list, the owner's own pushes, as the repository admin, to delete `v0.6.0` and to force-move it to `a57d59c^` were both refused.

## Anthropic account

**AN-01. Usage is limited by a weekly window and, on some packages, a five-hour window, which reset at the times the usage endpoint reports.**
- How solid: documented (Claude's usage limits help pages) for the two windows; that a package (Ultra) has no five-hour window is the owner's statement (2026-12-31); the reset times come from the undocumented endpoint (AN-02).
- Relied on by: `scripts/gc_factory/usage.py`, `skills/lead-start/SKILL.md` (usage pauses), `templates/docs/AUTOMATION.md` (§11), `scripts/gc_factory/steps.py` (the usage-pause topics).
- If wrong: silent. The lead resumes too early or too late, or paces against a window that no longer exists.
- How to check: run `gc-factory usage` and compare its limits and reset times with what `/usage` shows in Claude Code.
- Last confirmed: holds on Claude Code 2.1.353 (2026-12-21). The owner compared `/usage` with `gc-factory usage`: the five-hour reset (12:30 UTC) and the weekly reset (2026-12-23 05:00 UTC) matched.

**AN-02. The usage endpoint answers with `five_hour` and `seven_day`, each holding `utilization` (percent used, higher is worse) and `resets_at`; with no five-hour limit in force, `five_hour` is null or its `utilization` is null.**
- How solid: undocumented. On a package without a five-hour limit (Ultra) the owner's own reply had `five_hour: null` (2026-12-31); an entry whose `utilization` is null has not been seen.
- Relied on by: `scripts/gc_factory/usage.py` (`parse_usage`, which reads an empty five-hour entry as no five-hour limit, and rejects any other missing or malformed window rather than reading it as low usage).
- If wrong: fails loud, and open. `usage` prints "usage unavailable" and work continues unpaced.
- How to check: as for CC-06; a changed shape shows as "usage unavailable".
- Last confirmed: the reply's shape for a package with no five-hour limit, on 2026-12-31, printed by the owner without the token: `five_hour` null, and `seven_day` with a percentage and a reset time. With both windows, on Claude Code 2.1.355 (2026-12-22): `gc-factory usage` printed each with a percentage and a reset time.

**AN-03. A session that reaches a limit stops until the reset, and resumes only when started again.**
- How solid: undocumented. `docs/DEFERRED_WORK.md` records an unattended retry mode that was not verified.
- Relied on by: `skills/lead-start/SKILL.md` (usage pauses and the one-shot check), `templates/docs/AUTOMATION.md` (§11), `scripts/gc_factory/steps.py` (the usage-pause topics).
- If wrong: hard stop if sessions stopped for good, or wasteful but safe if they resumed on their own and the lead's scheduled check then duplicated the restart.
- How to check: read the usage-limit behaviour in the Claude Code documentation for the installed version; at the next real pause, note whether the session resumed unprompted.
- Last confirmed: not yet confirmed.
