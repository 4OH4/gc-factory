# Backlog

The single tasks an agent can pick up, for a project in `backlog` tracking mode. This repo uses it until T22 moves its open tasks to GitHub issues; this file is then deleted.

## Format

Each task is a level-2 heading `## T<n>: <title>`, followed by its fields as a list, then its sections. IDs are never reused. `gc-factory task` and `gc-factory board` read this file, and `gc-factory doctor` checks it.

- **Status:** one of `triage` (a rough request, not yet in this shape), `agent-ready`, `needs-human`, `blocked`, `done` or `dropped`. Ready, In progress and the review stages are worked out by `gc-factory board`; they are not written here.
- **Phase:** the phase in `docs/PROJECT_PLAN.md`.
- **Depends on:** task IDs, or `none`.
- **Area** and **Size** (S, M or L; split L before it is `agent-ready`).
- **Risk:** `high` and the reason, only where a task needs the stronger model or sits above the cost-of-failure statement.

The sections follow the agent-task issue template: Context, Task (opening with **Summary:**), Acceptance examples, Acceptance criteria, Scope (in and out), Interfaces, How to verify and Notes. A task's status changes in a PR like any other change.

## T1: Survey the source project and write the extraction map

- **Status:** done
- **Phase:** Phase 0
- **Depends on:** none
- **Area:** docs
- **Size:** M

### Context

Before extracting anything, the owner wants a map of what is generic, what needs parameterising and what is product-specific, with every hard-coded value and the open questions.

### Task

**Summary:** Read the source project's process files and write `docs/EXTRACTION_MAP.md`.

### Acceptance examples

Given the map, when a reader looks up any of the source project's process files, then it says which group the file is in and where it lands.

## T2: Set up the plugin repo's own documents

- **Status:** done
- **Phase:** Phase 1
- **Depends on:** T1
- **Area:** docs
- **Size:** M

### Context

The plugin's repo follows the same documentation convention it installs, so readers find the same documents in the same places.

### Task

**Summary:** Write `README.md`, `CLAUDE.md` and the `docs/` convention for this repo: concept, architecture, plan, automation, review, deferred work, narrative, decision records, configuration, adoption and the case study of the source project.

### Acceptance examples

Given the repo, when the name check in `CLAUDE.md` runs, then it finds the source project's names only where `CLAUDE.md` rule 7 allows.

## T3: Write the project templates

- **Status:** done
- **Phase:** Phase 1
- **Depends on:** T1
- **Area:** templates
- **Size:** L

### Context

`factory-init` installs the convention in a project from `templates/`, so the templates are what every project starts from.

### Task

**Summary:** Write `templates/`: the `CLAUDE.md` sections, the `docs/` skeletons and formats, the full method in `templates/docs/AUTOMATION.md`, the `REVIEW.md` seed, the decision record template, the phase design and milestone report skeletons, the issue and PR templates, and the settings snippet.

## T4: Config loading and default tier tables

- **Status:** done
- **Phase:** Phase 1
- **Depends on:** T1
- **Area:** scripts
- **Size:** M

### Task

**Summary:** A standard-library config loader for `.factory/config.toml` with strict defaults, read from the default branch for the merge gate.

### Acceptance examples

Given no config file, when the defaults load, then Tier C includes `.factory/*`, `CLAUDE.md`, `docs/AUTOMATION.md`, `docs/PROJECT_CONCEPT.md`, `docs/milestones/*`, `.claude/*` and `.github/*`.
Given a config that moves decision records to `docs/adr/`, when a PR touches `docs/adr/0002-x.md`, then it is Tier B.

## T5: Generalise the merge gate

- **Status:** done
- **Phase:** Phase 1
- **Depends on:** T4
- **Area:** scripts
- **Size:** L

### Task

**Summary:** Port `tier.py` to read every project value from config, and port its tests.

## T6: Generalise the board, with a file backend

- **Status:** done
- **Phase:** Phase 1
- **Depends on:** T4
- **Area:** scripts
- **Size:** L

### Task

**Summary:** Port `board.py` to config, add the `backlog` file backend, and add `task` and `log` commands, behind one interface for both modes, with tests for both.

## T7: Generalise lead, context and usage

- **Status:** done
- **Phase:** Phase 1
- **Depends on:** T4
- **Area:** scripts
- **Size:** M

## T8: Generalise the GitHub bootstrap

- **Status:** done
- **Phase:** Phase 1
- **Depends on:** T4
- **Area:** scripts
- **Size:** M

### Task

**Summary:** Labels, milestones from the plan's phases, and the board; no seed issues. In `backlog` mode, only the labels PRs use.

## T9: Generalise the five role briefs

- **Status:** done
- **Phase:** Phase 1
- **Depends on:** T5, T6
- **Area:** agents
- **Size:** L

## T10: Generalise the lead skills

- **Status:** done
- **Phase:** Phase 1
- **Depends on:** T5, T6
- **Area:** skills
- **Size:** L

## T11: Seed the decision records and the narrative

- **Status:** done
- **Phase:** Phase 1
- **Depends on:** T1
- **Area:** docs
- **Size:** M

## T12: Record newer Claude Code features as deferred work

- **Status:** done
- **Phase:** Phase 1
- **Depends on:** none
- **Area:** docs
- **Size:** S

## T13: Package as a plugin

- **Status:** done
- **Phase:** Phase 2
- **Depends on:** T9, T10
- **Area:** plugin
- **Size:** M

### Task

**Summary:** The manifest, the plugin layout, the launcher on `PATH`, and a clean `claude plugin validate`.

## T14: The `factory-init` skill

- **Status:** done
- **Phase:** Phase 2
- **Depends on:** T3, T13
- **Area:** skills
- **Size:** L

## T15: The `factory-doctor` skill

- **Status:** done
- **Phase:** Phase 2
- **Depends on:** T13
- **Area:** skills
- **Size:** M

## T16: Install into a scratch repo and check it loads

- **Status:** done
- **Phase:** Phase 2
- **Depends on:** T14, T15
- **Area:** plugin
- **Size:** M

### Acceptance examples

Given a fresh empty repo, when `factory-init` runs in either mode and the human applies the settings snippet, then `factory-doctor` reports green.

## T17: Adopt the factory in this repo

- **Status:** done
- **Phase:** Phase 2
- **Depends on:** T16
- **Area:** docs
- **Size:** S

## T18: The eval fixture project

- **Status:** done
- **Phase:** Phase 3
- **Depends on:** T16
- **Area:** eval
- **Size:** L

## T19: Eval cases and graders

- **Status:** done
- **Phase:** Phase 3
- **Depends on:** T18
- **Area:** eval
- **Size:** L

## T20: First eval run on the smallest set, and the results

- **Status:** done
- **Phase:** Phase 3
- **Depends on:** T19
- **Area:** eval
- **Size:** M

## T21: Run the full eval suite

- **Status:** needs-human
- **Phase:** Phase 3
- **Depends on:** T20
- **Area:** eval
- **Size:** S

### Context

The brief asks for the expected cost before the full suite runs. `evals/RESULTS.md` gives the estimate: about $17 for the six cases that need no shell at three runs each, about $3 more for the shell case now that `socat` is installed.

On hold by the owner's decision. The fixture uses the `backlog` tracking mode, which T29 removes, so the suite needs reworking before this runs.

## T22: Move this repo's tracking to GitHub issues

- **Status:** needs-human
- **Phase:** Phase 4
- **Depends on:** T28
- **Area:** docs
- **Size:** S

### What's needed

The owner confirms, at the time, that agents may create this repo's labels and the Phase 4 and Phase 5 milestones on GitHub. Everything else is agent work. It must merge before T29, which removes the `backlog` mode this repo still uses.

### Context

The owner chose GitHub issues as the plugin's only way of tracking tasks, so this repo moves to it too. Once T28 works out task status from GitHub with no Project board, the move needs only labels, milestones and the issues themselves.

### Task

**Summary:** Create the labels with `gc-factory bootstrap` and the two milestones, turn each open task in `docs/BACKLOG.md` into an issue in the agent-task shape, then switch this repo's config and `CLAUDE.md` to issue tracking and delete `docs/BACKLOG.md`.

**Details:**
- Open tasks only: the done and dropped ones stay in git history. Each issue keeps its task's sections, gets `Depends on #N` lines for its dependencies, its phase's milestone, and `agent-ready` or `needs-human` as its status was. A `triage` task gets the `triage` label.
- Each issue's body ends with a line naming its old ID (`Was T28 in docs/BACKLOG.md`), so links in the narrative and PRs still lead somewhere.
- Update every document that points at `docs/BACKLOG.md` or a `T<n>` ID still open (`README.md`, `CLAUDE.md`, `docs/PROJECT_PLAN.md`, `docs/AUTOMATION.md` "Project-specific") to the issue numbers.

### Acceptance examples

- Given the move is merged, when an agent runs `gc-factory task list`, then it lists the open issues, and `gc-factory board show` groups them by status worked out from GitHub.
- Given an old reference such as "T29" in the plan, when a reader follows it, then the plan names the issue instead.

### Scope

In: GitHub labels, milestones and issues for this repo; `.factory/config.toml`; `CLAUDE.md`; `docs/BACKLOG.md` (deleted); the documents above; a narrative entry. Out: plugin code and templates.

## T23: List the plugin in a marketplace

- **Status:** needs-human
- **Phase:** Phase 4
- **Depends on:** T16
- **Area:** plugin
- **Size:** S

### Context

Installing by name needs a marketplace listing. That counts as publishing, so it waits for the owner, who will reconsider it after Phase 4.

## T24: Install socat so the eval sandbox can grant a shell

- **Status:** done
- **Phase:** Phase 3
- **Depends on:** none
- **Area:** eval
- **Size:** S

### Context

The eval sandbox grants Bash only when `bubblewrap` and `socat` are installed. `socat` needs a password to install, so the owner installed it (`sudo apt install socat`). The `needs-bash` case (the test author's tests fail before the change) can now run with the full suite (T21).

## T25: Eval cases against a fixture without the convention

- **Status:** blocked
- **Phase:** Phase 3
- **Depends on:** T21
- **Area:** eval
- **Size:** M

### Original request

From the first eval run: the fixture carries the factory's `CLAUDE.md`, so the baseline already knows the method, and the difference measures only the plugin's agents and skills. A second fixture without the convention would measure the method itself.

On hold with T21 by the owner's decision. It gets specified as a task when evaluation resumes.


## T26: Develop this repo with uv, and run lint and tests in CI

- **Status:** agent-ready
- **Phase:** Phase 4
- **Depends on:** none
- **Area:** plugin
- **Size:** S

### Context

This repo has no CI and no record of its development tools: agents run whichever pytest and Ruff are installed on the machine, and nothing checks a PR before the owner reads it. The merge gate also needs named CI checks before any agent can merge here. The owner's default toolchain for new projects is uv, Ruff and pytest, so this repo should use it too. The plugin's scripts stay standard library only, so projects that install the plugin still need nothing installed.

### Task

**Summary:** Add a `pyproject.toml` with pytest and Ruff as development tools only, locked with uv, and a GitHub Actions workflow with two jobs, `lint` and `test`, on Python 3.11. Name those jobs as the required checks in `.factory/config.toml`, make `uv sync` the setup command, and change the commands in `CLAUDE.md`, `README.md` and the plan to the `uv run` forms.

**Details:** Pin Ruff below 0.16: later versions turn on more rules by default, and adopting them, with `ruff format`, is a separate formatting-only change (T27).

### Acceptance examples

- Given a fresh clone, when a developer runs `uv sync` and then `uv run pytest -q`, then the tests run with the locked pytest, with no other install step.
- Given a PR, when CI runs, then the checks `lint` and `test` report, and `gc-factory config get checks` names both as required.
- Given the plugin installed in another project, when it runs `gc-factory`, then it needs no package from `pyproject.toml`.

### Scope

In: `pyproject.toml`, `uv.lock`, `.github/workflows/ci.yml`, `.factory/config.toml`, `CLAUDE.md`, `README.md`, `docs/PROJECT_PLAN.md`, `docs/AUTOMATION.md` (Project-specific). Out: any change to `scripts/` or `tests/`; `.claude/settings.json`, which the owner edits.

## T27: Adopt Ruff's current defaults and formatter in this repo

- **Status:** agent-ready
- **Phase:** Phase 4
- **Depends on:** T26
- **Area:** scripts
- **Size:** M

### Original request

From T26: Ruff 0.17 flags 46 issues in `scripts/` and `tests/` that 0.15 passes (import order, `datetime.UTC`, unused `noqa` comments and others), and `ruff format --check` would reformat 27 of the 30 Python files. Upgrade Ruff, fix the findings and apply the formatter, in formatting-only commits kept apart from any logic change, then add `ruff format --check` to the lint command and CI. The plugin's Python defaults (T33) match whatever this repo settles on.

## T28: Task status, part 3: record the decision and finish the documents

- **Status:** agent-ready
- **Phase:** Phase 4
- **Depends on:** T37, T38
- **Area:** docs
- **Size:** S

### Context

Task status used to be stored: on a GitHub Project board in `github` mode, and in a local file in `backlog` mode, with agents moving it by `gc-factory board set` and `board promote`. Storing it cost a board to create, a `gh` token permission (`project`), GitHub's GraphQL budget, and per-machine state that a cloud session can't see, while everything the status says can be worked out from GitHub. The owner chose GitHub issues as the only way to track tasks, with no board. T37 removed the commands that stored status, and T38 made `gc-factory board show` work it out from GitHub over REST. This last part writes down why, and brings the documents that T37 and T38 left alone up to date: the configuration reference, the architecture, the deferred-work list and the extraction map still describe a Project board. It unblocks moving this repo to GitHub issues (T22).

References: T37, T38 (the status rules), and the first attempt at the whole change on branch `task-T28-status-from-github` (commit af92c8e has wording to copy).

### Task

**Summary:** Write decision record 0035 (tasks are GitHub issues, with status worked out rather than stored), and bring `docs/CONFIGURATION.md`, `docs/ARCHITECTURE.md`, `docs/DEFERRED_WORK.md` and `docs/EXTRACTION_MAP.md` up to date with T37 and T38. Add one narrative entry for the whole change (T37, T38 and T28), linking the record. No code changes.

**Details:**
- Record 0035, status Accepted: why status is worked out (the costs above and the owner's choice), the rule T38 applies (first match wins), and that T29 removes the `backlog` mode.
- `docs/CONFIGURATION.md`: the `[github]` rows (`project_owner`, `project_number`) go, and the `tracking` row says status is worked out from GitHub, with no Project board.
- `docs/ARCHITECTURE.md`: the rule-table row for Ready names the whole rule, in both modes; the tracking-modes bullet drops the Project board and says `board` works out each status over REST.
- `docs/DEFERRED_WORK.md`: the entry on creating the board's Status options goes.
- `docs/EXTRACTION_MAP.md`: the Status, Promotion and `bootstrap` rows describe `github` mode with no board.
- The narrative entry also says that a leftover `gc-factory/board.json` in the git directory, from the old plugin, is unused and can be deleted.

### Acceptance examples

- Given the repo after the change, when a reader searches `agents/`, `skills/`, `hooks/`, `templates/`, `scripts/`, `README.md` and `docs/ARCHITECTURE.md`, `CONFIGURATION.md`, `DEFERRED_WORK.md` and `ADOPTION.md` for `board set`, `board promote`, `project_number`, `project_owner` or `create-board`, then nothing is found.
- Given `docs/decisions/`, then there is one record numbered 0035, Accepted, which says the `backlog` mode goes in T29.

### Scope

In: `docs/decisions/0035-*.md`, `docs/CONFIGURATION.md`, `docs/ARCHITECTURE.md`, `docs/DEFERRED_WORK.md`, `docs/EXTRACTION_MAP.md`, `docs/PROJECT_NARRATIVE.md`, `tests/test_board_status.py` (the two tests below). Out: code (T38); removing the `backlog` mode (T29); this repo's own `CLAUDE.md`, `docs/AUTOMATION.md` and `.factory/config.toml`, which describe the pinned plugin and change in the owner's upgrade PR.

### Notes

The test author's `test_nothing_outside_the_history_mentions_the_stored_board` and `test_decision_record_0035_says_status_is_worked_out_and_backlog_mode_goes` (commit bb0a6bc) cover the two examples. The first also searches `docs/AUTOMATION.md`, this repo's own copy of the method; leave that file out of the search, because only the upgrade PR changes it. Branch `task-T28-status-from-github` holds the first attempt; once T38 has merged, `board show` counts it as T28 In progress, so the lead deletes it before starting this task.

## T29: Remove the `backlog` tracking mode

- **Status:** agent-ready
- **Phase:** Phase 4
- **Depends on:** T28, T22
- **Area:** scripts
- **Size:** L

### Context

The plugin keeps two ways of tracking tasks, and every task, status and log command has a version for each. The owner chose GitHub issues only (T28 makes them work without a board). Removing the `backlog` mode removes about 400 lines of scripts, about 500 lines of tests, and mode-specific text in nine briefs and skills. This repo must have moved to issues first (T22).

### Task

**Summary:** Remove the `backlog` mode: the task file reader, the Phase Log on a `factory-log` branch, the `[project] tracking` key, `factory-init`'s mode question, `doctor`'s backlog checks, the `docs/BACKLOG.md` template, and the "in `backlog` mode" text in the briefs, skills, method and documents. Record 0031 is superseded.

**Details:**
- The Phase Log stays an issue, as in `github` mode today.
- No project uses the plugin yet, so the key is removed outright: a config that still has `tracking` fails with a message saying to delete the line. This repo's config loses it in the upgrade PR at the next pin refresh, not here, so this PR stays out of Tier C.
- The eval suite's fixture uses the `backlog` mode. Leave it as it is, and say at the top of `evals/README.md` that the suite needs reworking before its next run (the owner put evals on hold).
- `docs/DEFERRED_WORK.md`: the "deeper no GitHub mode" entry goes, because its premise does.
- If the PR is over the size limit, split it into a scripts PR and a briefs and documents PR, each complete by itself.

### Acceptance examples

- Given a fresh repository, when `factory-init` runs, then it asks no tracking question and sets up issues.
- Given a config with `tracking = "backlog"`, when any `gc-factory` command runs, then it stops with a message naming the line to delete.
- Given the briefs and skills, when a reader searches for `backlog` mode, `BACKLOG.md` or `factory-log`, then nothing is found outside the narrative, decision records and the eval fixture.

### Scope

In: `scripts/gc_factory/` (`backlog.py` removed; `tasks.py`, `board.py`, `phaselog.py`, `config.py`, `doctor.py`, `setup.py`), their tests, `agents/`, `skills/`, `templates/`, `README.md`, `docs/` (current-state documents), `evals/README.md`, record 0031's status line. Out: reworking the eval fixture; this repo's `.factory/config.toml`.

## T30: Every infrastructure file is Tier C, and one list of CI checks

- **Status:** agent-ready
- **Phase:** Phase 4
- **Depends on:** none
- **Area:** scripts
- **Size:** M
- **Risk:** high: changes the merge gate

### Context

Two parts of the merge gate are more elaborate than most projects need. Infrastructure: about 115 lines of pattern rules read Terraform diffs to let agents merge "safe" changes, with a list of Google Cloud and AWS resource types shaped by the first project. CI checks: once a project names its required checks, the gate ignores every other check, even a failing one, and a second list ("conditional") exists only to cover checks that run sometimes. The owner decided both should be simpler, and both changes make the gate stricter, not looser.

### Task

**Summary:** Any file matching `[tiers.infra] paths` (default `infra/*`, `*.tf`, `*.tfvars`, `*.tf.json`) is Tier C, and the infrastructure pattern rules and resource lists go. The CI rule becomes one list: the named checks must have run and passed, and every other check that ran must have passed too; `[checks] conditional` goes. Two decision records say why.

**Details:**
- Remove the infrastructure regexes and `store_resources`, `enabled` and their tests; keep `paths`, now as a plain Tier C list. Add an entry to `docs/DEFERRED_WORK.md`: restore finer rules if a project's Terraform changes swamp the owner.
- With no checks named, the rule is unchanged (record 0030: every reported check must pass, and there must be at least one).
- `test_an_unlisted_check_does_not_block_when_checks_are_named` is reversed.
- Records: 0036 (every infrastructure file is Tier C; supersedes the infrastructure part of 0003) and 0037 (one list of CI checks; supersedes the named-checks part of 0030). This repo's config drops `enabled` in the upgrade PR at the next pin refresh, not here.

### Acceptance examples

- Given a PR that only changes a variable's default in `infra/main.tf`, when the gate classifies it, then it is Tier C.
- Given checks `lint` and `test` named and passing, and an unnamed `security-scan` check that failed, when the gate decides, then it refuses the merge, naming `security-scan`.
- Given `lint` and `test` passing and no other check reported, then CI doesn't block.

### Scope

In: `scripts/gc_factory/tier.py`, `config.py`, their tests, `templates/docs/AUTOMATION.md` §9, `templates/factory/config.toml`, `docs/CONFIGURATION.md`, `docs/DEFERRED_WORK.md`, records 0036 and 0037. Out: any other tier rule; this repo's `.factory/config.toml`.

## T31: One delivery manager at a time, and no context counter

- **Status:** agent-ready
- **Phase:** Phase 4
- **Depends on:** T29
- **Area:** skills
- **Size:** M

### Context

Two pieces of the lead's coordination cost more than they save. Overlap: when a batch reaches its last stage, the lead may start a second delivery manager, which needs a message protocol (`Closing:`, `Not yours:`, `Yours now:`) and rules for orphaned PRs, about 55 lines of the most intricate instructions in the plugin, to save up to about 17 minutes of idle time per batch. The context counter: `gc-factory lead context` reads Claude Code's undocumented session file to tell the lead when to rewrite its handoff note, and falls back to every three batches when it can't. The owner decided on one delivery manager at a time and the three-batch rule.

### Task

**Summary:** The lead runs one delivery manager at a time and starts the next batch when the previous one reports; a stopped batch's leftovers still pass to the next as `Carried:` lines. The lead rewrites its handoff note every three batches, and `gc-factory lead context` and `[limits] checkpoint_tokens` go. Two decision records say why.

**Details:**
- Remove the Closing stage's message, `Not yours:`, `Yours now:` and the orphan hand-over rules from `lead-start` and the delivery manager's brief. Open PRs from an ended batch (such as a Tier C PR awaiting the owner) are carried by the next delivery manager, or acted on by the lead's status check when none is running.
- Records: 0038 (one delivery manager at a time; supersedes the overlap part of 0012) and 0039 (checkpoint every three batches; supersedes the counter part of 0019).

### Acceptance examples

- Given a batch whose tasks all have PRs, when the delivery manager is still reviewing and merging, then the lead starts no second batch until its report arrives.
- Given a batch that ended with a Tier C PR awaiting the owner, when the next batch starts, then its task message carries that PR as a `Carried:` line.
- Given the lead's third batch closes, then it rewrites the handoff note, without running any context command.

### Scope

In: `skills/lead-start/SKILL.md`, `skills/lead-finish/SKILL.md`, `agents/delivery-manager.md`, `templates/docs/AUTOMATION.md` (§5.3, §11), `scripts/gc_factory/context.py` (removed), `cli.py`, `config.py`, their tests, `docs/CONFIGURATION.md`, `docs/ARCHITECTURE.md`, `docs/DEFERRED_WORK.md` (the entry that mentions the 150k checkpoint), records 0038 and 0039. Out: usage pacing, which stays.

## T32: Fewer labels, and a shorter method document

- **Status:** agent-ready
- **Phase:** Phase 4
- **Depends on:** T29
- **Area:** templates
- **Size:** S

### Context

The architect labels each issue with a size (`size:S/M/L`) and an area (`area:<name>`, from `[project] areas`), but nothing in the plugin reads them; they only let a person filter issues on GitHub. And the method document every project installs carries two parts that describe the plugin rather than the project: §16 (the open question of how the lead copes as its context fills) and Appendix A (the compaction hook's internals). The owner decided both should go from what projects carry.

### Task

**Summary:** `bootstrap` stops creating the size and area labels, the architect stops applying them, and `[project] areas` goes; size stays as a line in the task text. §16 and Appendix A move from `templates/docs/AUTOMATION.md` into the plugin's own `docs/`, and §15 (Learnings) stays.

### Acceptance examples

- Given a fresh repository, when `gc-factory bootstrap` runs, then it creates the gate and status labels (`tier:A/B/C`, `agent-merged`, `hold`, `needs-human`, `agent-ready`, `blocked`, `triage`, `process`) and no `size:` or `area:` label.
- Given a project's installed `docs/AUTOMATION.md`, then it has no §16 or Appendix A, and the plugin's documentation has both.

### Scope

In: `scripts/gc_factory/bootstrap.py`, `config.py`, `doctor.py`, their tests, `agents/architect.md`, the issue forms in `templates/`, `templates/docs/AUTOMATION.md`, `docs/` (the moved sections, `CONFIGURATION.md`). Out: the other labels; this repo's `.factory/config.toml` (the upgrade PR drops `areas`).

## T33: uv, Ruff and pytest as the plugin's defaults, with a CI workflow template

- **Status:** agent-ready
- **Phase:** Phase 4
- **Depends on:** T27
- **Area:** templates
- **Size:** M

### Context

The plugin assumes no toolchain: `factory-init` asks for each command, and no CI workflow ships, so the merge gate's "CI must pass" check is only as good as whatever CI a project happens to have. The owner's default for new projects is uv, Ruff and pytest, and this repo already uses them (T26). Making them the plugin's opinionated default gives a new project working commands, narrow permission rules and a CI workflow the gate knows, while a project in another language still answers `factory-init`'s questions as now.

### Task

**Summary:** For a Python project or an empty repository, `factory-init` proposes `uv sync` (setup and worktree setup), `uv run ruff check .` with `uv run ruff format --check .` (lint) and `uv run pytest -q` (test). It installs a CI workflow template with `lint` and `test` jobs and writes `[checks] required = ["lint", "test"]` into the project's config. The settings snippet allows those commands by name.

**Details:**
- The snippet adds `Bash(uv sync:*)`, `Bash(uv run pytest:*)` and `Bash(uv run ruff:*)`, never bare `uv run`, which would allow any command.
- The config default for `[checks] required` stays empty (record 0030): only `factory-init` writes the names, alongside the workflow it installs.
- The workflow matches this repo's (`.github/workflows/ci.yml`), with Ruff's settings as T27 settles them.

### Acceptance examples

- Given an empty repository, when `factory-init` runs and the owner accepts the defaults, then `CLAUDE.md` names the uv commands, `.github/workflows/ci.yml` has `lint` and `test` jobs, and `gc-factory config get checks` names both.
- Given a repository with a `package.json` and no Python, then `factory-init` proposes no uv commands and installs no Python workflow.
- Given the snippet, then it allows `uv run pytest` and `uv run ruff`, and not `uv run` with any other command.

### Scope

In: `skills/factory-init/SKILL.md`, `scripts/gc_factory/setup.py`, its tests, `templates/` (the settings snippet, a CI workflow, `CLAUDE.md`, config), `docs/ADOPTION.md`, `docs/CONFIGURATION.md`. Out: creating a project's `pyproject.toml` (the owner runs `uv init` if wanted).

## T34: Tighter permission rules: no route to merge except the gate

- **Status:** agent-ready
- **Phase:** Phase 4
- **Depends on:** T28
- **Area:** scripts
- **Size:** M
- **Risk:** high: the agents' permission limits

### Context

The settings snippet denies `gh pr merge`, but it also allows `gh api repos/{owner}/{repo}/...` with any arguments, and that prefix reaches GitHub's REST merge endpoint and can delete comments. It exists mainly for the lead's status check (merged PRs, new comments and reviews, PRs' merge state) and for removing the `triage` label. Moving those reads and that one write into `gc-factory` lets the broad rule go, so "agents can't merge except through `gc-factory tier merge`" becomes a barrier, not only a rule they follow.

### Task

**Summary:** A new `gc-factory status --since <time>` prints what the lead's status check needs, filtering to the owner's comments in code. `gc-factory task triage` removes the `triage` label itself. The snippet then drops its `gh api` allow rules and denies the merge endpoint, using hard deny or argument-matching rules if Claude Code's current documentation supports them.

**Details:**
- `status` prints merged PRs since the time, the owner's new comments and reviews (time, URL and first line only), a count of other people's comments (not Bots), and each open PR's merge state. Other people's text is never printed.
- Replace every raw `gh api` call in the briefs and skills with a `gc-factory` command.
- Check the current documentation for hard deny and argument-matching rules before relying on them, and say in `docs/CONFIGURATION.md` which kind each deny rule is.

### Acceptance examples

- Given an agent session with the snippet applied, when it runs `gh api repos/{owner}/{repo}/pulls/5/merge -X PUT`, then Claude Code refuses it.
- Given an owner's comment and a stranger's comment since the time, when `gc-factory status --since` runs, then it prints the owner's first line and "1 comment from other accounts", and not the stranger's text.
- Given the briefs and skills, then none calls `gh api` directly.

### Scope

In: `scripts/gc_factory/` (a new `status` command; `tasks.py` for triage), tests, `skills/lead-start/SKILL.md`, `agents/delivery-manager.md`, `templates/` (the settings snippet), `docs/CONFIGURATION.md`. Out: this repo's own `.claude/settings.json`, which the owner updates after merging.

## T35: Investigate dynamic workflows and routines for Phase 5

- **Status:** agent-ready
- **Phase:** Phase 5
- **Depends on:** none
- **Area:** plugin
- **Size:** M

### Context

Phase 5 would run the delivery manager's batch loop as a dynamic workflow (a script that runs subagents in a fixed order) and start lead sessions from GitHub events through routines (cloud sessions started on a schedule or by an event), replacing 15-minute polling. Both features are new, and whether they fit is open: whether a plugin and its agents load in a cloud session, how usage pacing behaves there (it reads a local token file), and how an evaluation that needs local data would run. Phase 5's tasks are planned from what this finds.

### Task

**Summary:** Read Claude Code's current documentation on dynamic workflows and routines, and run the smallest local spikes that settle the open questions, then write the findings and a proposed set of Phase 5 tasks in a short document for the owner.

**Details:**
- Questions: can a plugin ship a workflow script, and can it start the plugin's own agents in worktrees? Which GitHub events can start a routine, and does the plugin load there (project-scope install)? What happens to `gc-factory usage` in a cloud session? What does each cost compared with today's loop?
- Stop and ask before anything that needs a GitHub App install, a cloud environment, credentials or a paid service.

### Acceptance examples

- Given the findings document, when the owner reads it, then each question has an answer with its source (a documentation page or a spike's result), or is marked unresolved with the reason.

### Scope

In: a findings document in `docs/` and proposed Phase 5 tasks. Out: building either feature.

## T36: Mark T25 on hold

- **Status:** agent-ready
- **Phase:** Phase 4
- **Depends on:** none
- **Area:** docs
- **Size:** S

### Context

T25 is a rough idea for a second evaluation fixture, one that lacks the factory's conventions, so that the evaluation measures the method and not only the plugin's agents. It sits in the backlog as an unspecified request, and so shows up as work to triage. The owner agreed in chat on 2026-11-30 to take it off the triage list while evaluation work is paused. Marking it on hold keeps the idea and stops it being picked up by mistake.

### Task

**Summary:** In `docs/BACKLOG.md`, set T25's status to `blocked` and say in its entry that it is on hold with T21 by the owner's decision, and that it gets specified as a task when evaluation resumes.

### Acceptance examples

- Given the backlog after the change, when `gc-factory task triage` runs, then T25 is not listed.
- Given T25's entry, when a reader opens it, then its status is `blocked` and the entry says why.

### Scope

In: `docs/BACKLOG.md`. Out: everything else.

## T37: Task status, part 1: stop storing it

- **Status:** agent-ready
- **Phase:** Phase 4
- **Depends on:** none
- **Area:** scripts
- **Size:** M
- **Risk:** high: the merge gate and briefs read task status

### Context

Today a task's status is stored, and agents move it with `gc-factory board set` and `gc-factory board promote`: on a GitHub Project board in `github` mode, and in a file in the local git directory in `backlog` mode. T28 replaces that with status worked out from GitHub on every call. Built whole, T28 is over the size limit, so it lands in three parts, in order. This is the first: it removes the commands that store status, and every step in the briefs, skills and templates that ran them, so nothing writes it any more. T38 then works the status out over REST, and T28 itself records the decision and finishes the documents.

### Task

**Summary:** Remove `board set`, `board promote` and the local status file from `scripts/gc_factory/board.py`, with everything that calls or describes them, in one PR: `lead start` and `lead finish` read the board with `board show`, and the briefs, skills and templates drop every step that moved a task. `board show` keeps working: in `github` mode it still reads the Project board over GraphQL, and in `backlog` mode it works out Done and Ready from the backlog file and merges on every call.

**Details:**
- In `backlog` mode a task is Done when its Status is `done` or `dropped` or a merge closes it; Ready when it is open, `agent-ready`, not `blocked`, and every dependency is Done; Backlog otherwise. In progress and the review stages show from T38.
- The briefs (`agents/`), skills, `templates/CLAUDE.md`, `templates/docs/AUTOMATION.md` and their copies in `evals/fixture-project/` lose every `board set` and `board promote` step and every mention of the local status file. `docs/ARCHITECTURE.md` stops saying that `board promote` enforces Ready and that `backlog` mode keeps a status file.
- The GraphQL-budget warnings, the Project board code, its config keys and `bootstrap --create-board` stay until T38. This repo's own `CLAUDE.md` and `docs/AUTOMATION.md` describe the pinned plugin the factory runs, and change in the owner's upgrade PR when the pin is refreshed.

### Acceptance examples

- Given `gc-factory board set 12 Ready`, `gc-factory board promote` or `gc-factory board promote --dry-run`, when it runs, then it fails as an unknown command, without calling GitHub.
- Given a `backlog` mode task that is `agent-ready` and whose dependencies are all done, when `board show` runs, then it is under Ready, and nothing is written.
- Given a task whose dependency is still open, or that is `blocked`, then it is under Backlog.
- Given `gc-factory lead start`, when it reads the board, then it runs `board show` once.
- Given the briefs, skills, hooks and templates after the change, when a reader searches them for `board set` or `board promote`, then nothing is found.

### Scope

In: `scripts/gc_factory/board.py`, `lead.py`, `cli.py` (the help line), `tests/test_board.py`, `tests/test_board_status.py`, `tests/test_lead.py`; `agents/`, `skills/`, `templates/CLAUDE.md`, `templates/docs/AUTOMATION.md`, `evals/fixture-project/` (the same two files); `docs/ARCHITECTURE.md`, `docs/CONFIGURATION.md` and `docs/EXTRACTION_MAP.md` (the status-file wording only); `docs/BACKLOG.md` (this entry, T38, T28 and the Format section). Out: `board show` over REST and the Project board (T38); decision record 0035 and the remaining documents (T28).

## T38: Task status, part 2: read it from GitHub over REST

- **Status:** agent-ready
- **Phase:** Phase 4
- **Depends on:** T37
- **Area:** scripts
- **Size:** M
- **Risk:** high: the merge gate and briefs read task status

### Context

After T37, nothing stores a task's status, but `gc-factory board show` works only part of it out. In `backlog` mode it shows Done, Ready and Backlog, so a task with a branch or an open PR still shows as Ready. In `github` mode it reads a GitHub Project board over GraphQL that nothing updates any more. This part makes `board show` work out every status, in both modes, from what GitHub already holds: the task's labels and dependencies, the remote's `task-*` branches and the open PRs, read over REST. The Project board, its config keys, its setup step and the `project` token permission can then go, and the board stops spending the GraphQL allowance that every agent shares (5,000 points an hour). It is the second of three parts of T28; T28 then records the decision and finishes the documents.

References: T37, T28, and the first attempt at the whole change on branch `task-T28-status-from-github` (commits ad1cca0 for the code, 720666e and af92c8e for wording to copy).

### Task

**Summary:** Swap the GraphQL `board show` in `scripts/gc_factory/board.py` for a REST one that works out each task's status by the rules below, in both tracking modes, taking each open PR's stage from `gc-factory tier queue`. With the Project board gone, remove what served it: `bootstrap --create-board`, `[github] project_owner` and `project_number`, and doctor's project-scope and board checks. The briefs, skills, templates and guides that describe any of these change in the same PR.

**Details:** the status of a task, first match wins:
- **Done:** the issue is closed (in `backlog` mode: its Status is `done` or `dropped`, or a merge on the default branch closes it).
- **Human review:** an open PR closes it and its `gc-factory tier queue` stage is `awaiting-owner` or `held`.
- **Agent review:** an open PR closes it, at any other stage.
- **In progress:** a branch `task-<ID>-*` exists on the remote, with no open PR.
- **Ready:** `agent-ready`, not `blocked`, and every dependency is Done.
- **Backlog:** anything else.

Also:
- Reads use REST only. `board show` makes no GraphQL call and prints no GraphQL allowance.
- `config.py` drops the `[github]` defaults and lists `[github]` in a `RETIRED_SECTIONS` table, so a config that still has the section loads with a warning to delete it instead of failing as an unknown section. `templates/factory/config.toml` loses the section, and `setup.py` the values it fills in for the board (its number and URL).
- The documents that describe it: the GraphQL-budget warnings in the briefs, the lead-start skill and the `CLAUDE.md` template; the `CLAUDE.md` template's `board show` line (the rules above) and its `github` mode paragraph (no Project board); the method's tracking modes, GitHub API line and §13 table; the architect's step that adds an issue to the board; factory-init's board and `project` scope offers; factory-doctor's `gh scopes` and `board` rows; `docs/ADOPTION.md` and `README.md`. The same changes go to the copies in `evals/fixture-project/`.

### Acceptance examples

- Given an `agent-ready` issue whose dependencies are all closed and with no branch, when `board show` runs, then it is under Ready.
- Given that issue with a pushed branch `task-12-parse-dates` and no PR, then it is under In progress; once a PR that closes it is open and awaiting review, under Agent review; once it is Tier C and waiting only for the owner, under Human review; once the PR merges and closes it, under Done.
- Given a branch `task-120-other`, then it doesn't make task 12 In progress.
- Given a dependency that is still open, then the task is under Backlog even with `agent-ready`.
- Given `board show` in either mode, when it runs, then it makes no GraphQL call and prints no GraphQL allowance.
- Given `gc-factory bootstrap --create-board`, when it runs, then it fails as an unknown option; given a config with a `[github]` section, when it loads, then it loads with a warning that the section is no longer used.
- Given `gc-factory doctor` in `github` mode, then it has no `gh scopes` or `board` check.
- Given the briefs, skills and `CLAUDE.md` template after the change, then none mentions GraphQL.

### Scope

In: `scripts/gc_factory/board.py`, `tier.py` (the queue records, for reuse), `gh.py` (its docstring), `config.py`, `setup.py`, `bootstrap.py`, `doctor.py`, `lead.py` if needed, and their tests; `tests/fixtures/project.toml`; `tests/test_board_status.py`; `agents/`, `skills/`, `templates/` (CLAUDE.md, method, config), `evals/fixture-project/`; `docs/ADOPTION.md`, `README.md`. Out: decision record 0035, `docs/CONFIGURATION.md`, `docs/ARCHITECTURE.md`, `docs/DEFERRED_WORK.md`, `docs/EXTRACTION_MAP.md` and the narrative entry (T28); removing the `backlog` mode (T29); this repo's own `.factory/config.toml`, which keeps `[github]` and loads with the warning until the owner's upgrade PR removes it.

### Notes

The test author's tests in `tests/test_board_status.py` at commit bb0a6bc cover this part, except `test_nothing_outside_the_history_mentions_the_stored_board` and `test_decision_record_0035_says_status_is_worked_out_and_backlog_mode_goes`, which belong to T28, and `test_board_has_no_set_or_promote`, which T37 already has. A test author starts a fresh branch from the default branch and may copy them; the old branch stays as it is.
