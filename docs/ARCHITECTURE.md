# gc-factory: architecture

`gc-factory` is a Claude Code plugin. The plugin holds the method and the machinery; each project it is installed in holds its own config and documents. This file describes the plugin's blocks and which block enforces which rule.

## Overview

```
plugin (this repo)                         target project
───────────────────                        ──────────────
agents/      role briefs ─────────────┐    CLAUDE.md            rules every agent reads (Tier C)
skills/      lead sessions, init,     │    .factory/config.toml project values (Tier C)
             doctor                   ├──▶ docs/                the documentation convention
hooks/       compaction, clean tree    │    .github/             issue and PR templates
bin/         gc-factory launcher ─────┤    .claude/settings.json  permissions (the human applies)
scripts/     the rules, in Python ────┘
templates/   what factory-init installs ─▶ (copied once, then the project's own)
```

Claude Code loads the agents, skills and hook while the plugin is enabled, and puts `bin/` on the `PATH` of the agents' shell commands. The scripts read the project's `.factory/config.toml`. Nothing in the plugin names a project.

## Blocks

| Block | What it does | Where it lives | Status |
|---|---|---|---|
| Role briefs | One brief per Gear 2 or Gear 1 subagent: architect, delivery manager (one judgement call for the batch workflow), test author, worker, reviewer. Each is complete by itself, so no agent needs `AUTOMATION.md` in context. A command may print the instruction that applies in a case, if the brief names it. `tests/word_counts.py` prints how each brief's word count differs from the default branch | `agents/*.md` | Built |
| Lead skills | The lead's session start, finish and milestone: starting each batch as a batch workflow run with the Workflow tool, and what to do when the waiter (`gc-factory status --wait`) wakes it, usage pauses and recovery after compaction | `skills/lead-start`, `lead-finish`, `lead-milestone` | Built |
| Setup skills | `factory-init` installs the convention and config in a project, offers the owner branch protection on the default branch and deleting merged branches, and offers the auto-mode exception for task-branch pushes and a launcher so the owner's own terminal can run `gc-factory`; `factory-doctor` checks it, the GitHub settings included, and estimates the Actions minutes a private repository in Actions mode uses | `skills/factory-init`, `factory-doctor`, backed by `gc-factory init`, `settings`, `protect`, `automode` (read-only), `launcher`, `upgrade` and `doctor`. `upgrade` also adds each document the convention gained since a project was set up (`setup.added_doc_paths`: `docs/RISKS.md` and the operating notes, `docs/OPERATING.md`) where it is missing, and never changes such a document once it exists; doctor warns while one is missing, and counts the operating notes in `CLAUDE.md`'s size, because `CLAUDE.md` imports them | Built |
| Compaction hooks | Before compaction, guide the summary to keep the lead's open work; after it, tell the lead to follow its "After compaction" steps | `hooks/hooks.json` | Built |
| Clean-tree hook | When a factory agent is about to report or stop, sends it back once if its worktree has uncommitted or untracked files, or a rebase, merge or cherry-pick in progress; fails open | `hooks/hooks.json`, `scripts/gc_factory/hook.py` | Built |
| Launcher | `gc-factory <command>`: one entry point, so one permission rule covers every script | `bin/gc-factory` | Built |
| Scripts | The rules, in standard-library Python (3.11+); `workflow.py` is the batch workflow's worktree commands (`gc-factory workflow release`, `step`, `path`: save and detach a finished agent's worktree, settle or free worktrees, deliver a ready PR); `provenance.py` is the checkout check: `tier merge`, `deliver` and the merge check's status post exit 2 when the running code sits in a git checkout of the project they act on (`workflow step` reports the refusal as the result's `stopped` outcome and exits 0), while dry runs, read-only commands and the tests still run a checkout's code ([0059](decisions/0059-control-code-reviewed-at-each-release.md)) | `scripts/gc_factory/` | Built |
| Batch workflow | A Workflow tool script that takes each task of a batch through the test author (test-first work), the worker, the reviewer and a delivery step, each task on its own, at most `parallel` tasks building at once. Build agents release their own worktrees (`gc-factory workflow release`), and one that leaves work is started again once; where a stage doesn't come back clean, one delivery-manager call judges what comes next, with at most two reviews in code. A fresh task's first build agent takes the usage reading; step agents (Haiku, low effort) run `gc-factory workflow step` for a carried task's usage, settling worktrees and delivery. Returns the batch report as data. Its tests run it under `node` with stub Workflow functions | `scripts/workflows/batch.js` (registered by the manifest's `workflows` field and run by name, `gc-factory:batch`), `tests/workflow_harness.mjs`; [0062](decisions/0062-the-batch-workflow-is-javascript-under-scripts.md), [0064](decisions/0064-the-batch-workflow-is-a-named-plugin-workflow.md) | Built; the lead runs every batch with it |
| Templates | The documentation convention, the `CLAUDE.md` sections, the full method, issue and PR templates, the settings snippet (with the uv, Ruff and pytest allow rules), the CI workflows (one per mode of `[checks] where`; `factory-init` installs one for a Python or empty repository), a first test for a Python or empty repository with no tests, and the config | `templates/` | Built |
| Manifest | Name, version and description; Claude Code finds the other blocks by folder, and the `workflows` field registers `scripts/workflows`, so the batch workflow runs by name as `gc-factory:batch` | `.claude-plugin/plugin.json` | Built |
| Tests | Offline tests for the scripts, and `word_counts.py`, which prints the change in words each role reads (the briefs, the lead's start skill and the `CLAUDE.md` template) against the default branch; the CI `lint` job runs it on pull requests | `tests/` | Built |
| Eval suite | Seven cases and their graders for `claude plugin eval`, a fixture project with planted traps, and a shared set-up script | `evals/` | Built |

## Which script enforces which rule

| Rule (in `templates/docs/AUTOMATION.md`) | Enforced by |
|---|---|
| The tier comes from the diff (§9), with the owner-set `[tiers] early_project` and `[milestones] sign_off` moving named files to Tier B | `gc-factory tier classify` (`scripts/gc_factory/tier.py`, `classify`; `Config.is_tier_c_path` and `Config.early_project_tier_b` in `config.py`) |
| The operating notes are Tier B in every project, and Tier C for a change that could bring other text into every agent's context unseen (§9, [0060](decisions/0060-operating-notes-in-a-tier-b-file.md)) | `config.OPERATING_NOTES_PATH`, a fixed entry in `Config.tier_b_paths`; `tier.operating_notes_risk` (an added `@` import, a rename onto or off the path, a deletion, a file that isn't regular at the head, no patch), with the head's file mode from `fetch_regular` (GitHub's trees, one folder at a time) or `local_regular` (`git ls-tree`); the reviewer checks each change against `CLAUDE.md`, which the Tier B reason tells it |
| Agents can't loosen their own limits (principle 6) | The fixed Tier C list in `config.py`; the autonomy settings (`[limits] weekly_resume`, `[milestones] sign_off`, `[tiers] early_project`) are keys in that fixed Tier C config, read from the default branch (`config get --gate`); `gc-factory usage` reads its thresholds in `[limits]` from the default branch too, and uses the strictest known values when it can't; the gate reads config from the branch GitHub reports as the default, after a fetch that must succeed, and stops when it can't (`config.load_for_gate`); every command the scripts run from config is read the same way, with no fallback to the working tree, and doesn't run when that read fails (`lead.default_branch_setup_command` for `[lead] setup_command`, `watch.gate_settings` for `[watch] status_command`); `gc-factory protect` only creates or tightens the `gc-factory` ruleset and turns auto-delete on, and without `--dry-run` applies only an `admin_bypass` choice recorded on the default branch, read the same way; the scripts live outside the project |
| Merge only through the gate, and only when every condition holds (§9) | `gc-factory tier merge`, which first refuses when its own code sits in a git checkout of the project, so that in this repo only the installed plugin, which the owner updates after a release, merges (`provenance.refuse_from_checkout`, before any GitHub read; [0059](decisions/0059-control-code-reviewed-at-each-release.md)) (`gate_failures`, with `check_failures` for CI and `review_failure`, which refuses unless the latest independent review covers the head by the queue's own test, `review_covers`: its `Checked at` line, when it has one, alone decides, naming the head or an earlier head of which the head is an unchanged rebase (`rebase_unchanged`), and a `Checked at` line with no full SHA covers nothing; a review without that line names the head anywhere in its text; and when it was posted counts for nothing; [0058](decisions/0058-the-gate-requires-a-review-of-the-head.md), [0072](decisions/0072-a-review-covers-the-head-only-by-naming-it.md)); `gc-factory deliver` merges only by calling `tier.cmd_merge`, the same path, refuses from a checkout before it posts or labels anything, and checks no gate condition of its own; before it posts the Delivery review it stops on the gate's own reads of the independent review (`review_failure`) and "For human review", so it can stop earlier than the gate but never merge where the gate wouldn't. Plus the settings snippet, which allows no `gh api` command and denies `gh pr merge`, `gh api` calls that name a merge or commit statuses, and pushes to the default branch; commands that run other commands get past it (`docs/DEFERRED_WORK.md`). Behind it, the `gc-factory` ruleset (`gc-factory protect`) requires a pull request for every change to the default branch. With `[branch_protection] admin_bypass = true` the admin bypass covers agents too, since they act as the owner's account, so it holds every other account and the deny rules stay the control on agents; with `false` nobody can push directly. Either way the ruleset requires no approvals, so it doesn't stop a merge through the API that skips the gate ([0053](decisions/0053-what-protection-without-a-bypass-closes.md)). `gc-factory tier merge` merges through the pull request, so the ruleset doesn't stop it |
| A setting change is a question, in a PR of its own (§9) | `classify` (`settings_mix`, `settings_related`), `queue_stage` (stage `rework`, with the block as a note) and the `question` mark in `records_for` |
| Only `gc-factory checks` posts the merge check's status (decision record 0044) | The settings snippet's deny rule `Bash(gh api *statuses*)`, which `gc-factory doctor` requires, and `gc-factory tier merge` (`run_record_failure`), which accepts the status only with a run record naming the default branch's current commit; `checks.post_status` posts nothing from a git checkout of the project (`provenance.refuse_from_checkout`) |
| The merge check runs only the owner's configured commands, and passes only when each of them does (§8) | `gc-factory checks` (`scripts/gc_factory/checks.py`), which reads `[checks]` setup, lint and test from the default branch (`config.load_for_gate`), never the working tree, and posts `success` only when every step exited 0 on the PR merged with the default branch, with the run record that `run_record` writes and only `tier.run_record_failure` reads |
| A nightly failure in local mode stops the line, and a nightly run that didn't happen reaches the owner (§6) | `gc-factory status` and `gc-factory lead start` (`scripts/gc_factory/nightly.py`): the line each prints carries the instruction for `[checks] where` |
| Review states its checks and covers the head; Defect and Needs human items block (§7.3) | `gate_failures`, `review_failure`, `review_covers`, `checks_statement_failure`, `unresolved` |
| Tier B needs a `Confirm later` entry (§6) | `confirm_later_failure`, which says what to write |
| An accepted risk is noted in the Phase Log with its six parts, and the milestone copies it into `docs/RISKS.md` (§4, §8) | `gc-factory log note --risk` (`phaselog.missing_risk_parts`), which refuses a note that lacks a part before any GitHub call |
| One size limit for every PR, counting removed lines towards the total only, and counting from after the PR's first commit when the latest owner review confirms it is formatting only (§7.2) | `size_counts`, `count_blocks`, `first_commit_reformat`, `fetch_compare_files` |
| Evaluation expectations and the code they score never share a PR (§6) | `classify` blocks; `evaluation_failure` needs the scores |
| Test changes are visible to the reviewer (§7.3) | `gc-factory tier tests` |
| Finished PRs don't wait unnoticed (§11) | `gc-factory status --wait`, the lead's waiter, which wakes it within 5 minutes of a merge of the owner's PR, for a PR waiting over 20 minutes in `ready-for-delivery-review` or `ready-to-merge`, for an owner's PR whose "For human review" section holds an unresolved **Needs human:** item, and for a workflow agent with no activity for 30 minutes (`--run`, read from the run's local records), with no model turn while nothing changes ([0057](decisions/0057-the-lead-waits-on-a-local-poller.md)); `gc-factory tier queue --label`, which keeps the `merge-now` label on the PRs the owner can merge now, and prints why a PR is held when the reason is a field's wording or a "Merge after" number that isn't a PR it can wait for |
| A task is Ready only when it is `agent-ready`, not `blocked`, and its dependencies are done (the owner's closed issues or merged PRs), and its status is worked out, never stored (§1, §8) | `gc-factory board show` (`board.status_of`, with each PR's stage from `tier.queue_records`; it marks a task `long` when its body has a `**Long-running:**` line, so the lead keeps it out of a batch) |
| Trust only the owner's text (§4) | `gc-factory task show`, `gc-factory task triage`, `gc-factory pr comments`, `gc-factory status`, `gc-factory board show`, `gc-factory tier queue` and `gc-factory lead start` (`tier.is_owner`, `tier.not_owners_line`); `gc-factory status --wait` exits, waking the lead, only for the owner's account's activity (`status.read_snapshot`, `status.news`), and counts the rest |
| Long jobs are watched by a script, not model turns (§11) | `gc-factory watch` |
| Parallelism follows usage (§11), and what to do on a weekly pause (wait, or resume after the reset) | `gc-factory usage` |
| How many runs at once, and the batch and phase sizes (§5.3) | `gc-factory pace`, `gc-factory status --wait` |
| Narrative entries are files, folded at each milestone (§13) | `gc-factory narrative fold` (`scripts/gc_factory/narrative.py`) |
| Never delete unmerged work when tidying (§11); `lead start` removes a merged, unlocked worktree with its leftover files (one `--force`, never two) and prints the owner a command only when a removal fails | `gc-factory lead start` / `finish` |
| Agents leave their worktree clean (§11) | `gc-factory hook clean-tree` |
| The lead reads the default branch as merged, not as it was at session start (§11) | `gc-factory lead sync` (`lead.update_main`) |

## How the blocks connect

- **Agents to scripts.** Briefs and skills call `gc-factory` commands by name, never paths. Plugin variables such as `${CLAUDE_PLUGIN_ROOT}` are not set in the agents' shell, so the launcher finds the scripts beside itself.
- **Scripts to the project.** `config.load` reads `.factory/config.toml` from the current checkout; `config.load_for_gate` reads it from the branch GitHub reports as the default (`config.github_default_branch`), after a forced fetch from `origin`, ignoring the checkout's replace refs and its `core.useReplaceRefs` setting (`config.load_default_branch`), and raises `config.DefaultBranchUnreadable` when it can't, which the gate's commands turn into a one-line error. `gc-factory pace` reads `[pace] priority` through it, as `gc-factory status --wait` does for the `closing:` line; `gc-factory usage` reads `[limits]` through it once per run; if the read fails, it uses the strictest known values (for each threshold, the lowest of the defaults, the working tree and the last fetched copy of the default branch), with `weekly_resume` off. `gc-factory lead start` and `finish` read `[lead] setup_command` through it and skip the command, with a warning, when it fails or when the default branch has no config yet. Missing keys take strict defaults (`config.DEFAULTS`).
- **Tasks are issues.** `task`, `board` and `log` read GitHub issues, with a log issue for the Phase Log. `board` works out each status from the task, the remote's `task-*` branches and the owner's open PRs, over REST. Briefs say "the task" and call these commands.
- **Permissions.** A plugin can't ship permission rules, so `factory-init` prints `templates/settings/settings.json` for the human to merge into `.claude/settings.json`, and `factory-doctor` checks that every deny rule in the snippet is applied.

## What the design relies on in Claude Code

`docs/DEPENDENCY_ASSUMPTIONS.md` is the register of everything the plugin assumes about Claude Code, GitHub and the Anthropic account, ranked by how quietly each fails. The assumption below is its first entry (CC-01); it is harmless if it stops holding.

An agent that a subagent starts runs in the foreground, so a subagent running a batch would have to work in rounds, waiting for its slowest agent. The lead therefore runs each batch as a workflow script, whose agents run side by side, and starts long tasks itself, in the background ([decision 0063](decisions/0063-a-batch-runs-as-a-workflow-script.md), [decision 0048](decisions/0048-long-work-and-delivery-manager-rounds.md)). No brief relies on a subagent's background starts, so nothing breaks if nested starts begin to run in the background.

- **Result (foreground).** Tested on Claude Code 2.1.334 on 5 December 2026, in a session in this repo started by the lead at the owner's request. The first-level agent's Agent tool accepted `description`, `prompt`, `subagent_type`, `model`, `effort` and `isolation`, and had no `run_in_background` parameter. The agent passed `run_in_background: true` anyway: the call was not rejected and had no effect. Its start call for a second-level agent took about 110 seconds, the length of the child's whole run. The child's metadata said `requestShape: "foreground"`, `spawnDepth: 2`. The first-level agent, started by the lead with `run_in_background`, said `"background"`, `spawnDepth: 1`. So only the lead can start agents in the background.
- **Not tested.** Whether the plugin's own `gc-factory:delivery-manager` agent type behaves differently as the first-level agent. It has the same Agent tool, so no difference is expected.
- **How to check it again.** In a Claude Code session, ask a first-level agent to start a second-level one with `run_in_background: true` and a command that sleeps for 60 seconds, and to note the time before and after the start call. The start call returns within a few seconds when background starts work, and after about 60 seconds when they don't. Then read the two newest subagent metadata files (`~/.claude/projects/<folder>/<session>/subagents/agent-<id>.meta.json`): `requestShape` is `"background"` or `"foreground"`, and `spawnDepth` is 2 for the second-level agent.

`skills/lead-start/SKILL.md` step 4 and `templates/docs/AUTOMATION.md` §5.3 describe how the lead runs a batch; the register's CC-17 to CC-21 and CC-23 to CC-28 list what the batch workflow relies on.

## Design principles

- The method's rules are written once, in `templates/docs/AUTOMATION.md`; briefs, skills and scripts implement them, and a change to a rule changes all of them in the same PR.
- Strict defaults: a missing config key never loosens a rule.
- Standard library only, so the plugin needs no install step; the batch workflow is JavaScript that imports nothing, run by Claude Code's Workflow tool.
- Briefs stay complete by themselves, and short. A brief may leave a case-specific instruction to a `gc-factory` command that prints it when it applies, naming the command at that step. A new option goes to a setup question in config first, then a command, then a rarely run skill; prose in a brief or the `CLAUDE.md` template is the exception (decision record 0043).

The hard rules for working on this repo are in `CLAUDE.md`.

## Repository layout

```
.claude-plugin/   the plugin manifest
agents/           role briefs
skills/           skills, one folder each
hooks/            hooks.json
bin/              gc-factory launcher (the plugin's own; `gc-factory launcher --install` writes the owner's, for their own terminal)
scripts/          gc_factory package and its entry point; workflows/ holds the batch workflow
templates/        what factory-init installs in a project
tests/            script tests
evals/            eval cases, graders and the fixture project (Phase 3)
docs/             this repo's own documents, in the convention
```
