# Backlog

The single tasks an agent can pick up, for a project in `backlog` tracking mode. This repo uses it until T22 moves its open tasks to GitHub issues; this file is then deleted.

## Format

Each task is a level-2 heading `## T<n>: <title>`, followed by its fields as a list, then its sections. IDs are never reused. `gc-factory task` and `gc-factory board` read this file, and `gc-factory doctor` checks it.

- **Status:** one of `triage` (a rough request, not yet in this shape), `agent-ready`, `needs-human`, `blocked`, `done` or `dropped`. Ready, In progress and the review stages are worked out by `gc-factory board`; they are not written here.
- **Phase:** the phase in `docs/PROJECT_PLAN.md`.
- **Depends on:** task IDs, or `none`.
- **Area** and **Size** (S, M or L; split L before it is `agent-ready`).
- **Risk:** `high` and the reason, only where a task needs the stronger model or sits above the cost-of-failure statement.

The sections follow the agent-task issue template: Context, Task (opening with **Summary:**), Acceptance examples, Acceptance criteria, Scope (in and out), Interfaces, How to verify and Notes. A task's status changes in a PR like any other change, except the stages `gc-factory board` keeps outside the file.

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

## T28: Work out task status from GitHub, with no Project board

- **Status:** agent-ready
- **Phase:** Phase 4
- **Depends on:** none
- **Area:** scripts
- **Size:** L
- **Risk:** high: the merge gate and the briefs read task status

### Context

Today a task's status (Backlog, Ready, In progress, Agent review, Human review, Done) is stored: on a GitHub Project board in `github` mode, and in a local file in `backlog` mode. Agents move cards with `gc-factory board set` and `board promote`. Storing it costs a board to create, a `gh` token permission (`project`), GitHub's GraphQL budget, and per-machine state that a cloud session can't see. Everything the status says can be worked out from GitHub: labels, dependencies, branches and PRs. The owner chose GitHub issues as the only way to track tasks, with no board. This is the first step, and it unblocks moving this repo to issues (T22).

### Task

**Summary:** `gc-factory board show` works out each task's status from GitHub on every call, in both tracking modes, and nothing stores it. `board set`, `board promote`, the Project board code and its config keys go, along with every brief and skill step that moved a card. A decision record says why.

**Details:** the status of a task, first match wins:
- **Done:** the issue is closed (in `backlog` mode, as today: `Status: done`, or a merge on the default branch that closes it).
- **Human review:** an open PR closes it and its `gc-factory tier queue` stage is `awaiting-owner` or `held`.
- **Agent review:** an open PR closes it, at any other stage.
- **In progress:** a branch `task-<ID>-*` exists on the remote, with no open PR.
- **Ready:** `agent-ready`, and every dependency is Done.
- **Backlog:** anything else.

Reads use REST, not GraphQL. Remove: the GraphQL board code, `bootstrap --create-board`, `[github] project_owner` and `project_number`, the `project` scope check in `doctor`, the local status file, the GraphQL-budget warnings in the briefs and the `CLAUDE.md` template, and every `board set` and `board promote` step (11 places in the briefs and skills). Write decision record 0035 (tasks are GitHub issues, with status worked out rather than stored), noting that T29 removes the `backlog` mode.

### Acceptance examples

- Given an `agent-ready` issue whose dependencies are all closed and with no branch, when `board show` runs, then it is under Ready.
- Given that issue with a pushed branch `task-12-parse-dates` and no PR, then it is under In progress; once a PR that closes it is open and awaiting review, under Agent review; once it is Tier C and waiting only for the owner, under Human review; once the PR merges and closes it, under Done.
- Given a dependency that is still open, then the task is under Backlog even with `agent-ready`.
- Given the snippet and briefs after the change, when a reader searches for `board set`, `board promote` or `project_number`, then nothing is found outside the narrative and decision records.

### Scope

In: `scripts/gc_factory/board.py`, `tasks.py`, `bootstrap.py`, `doctor.py`, `config.py` and their tests; the briefs and skills that move cards; `templates/` (CLAUDE.md, method, config); `docs/CONFIGURATION.md`, `docs/ARCHITECTURE.md`, `docs/DEFERRED_WORK.md` (the board's Status options entry goes); decision record 0035. Out: removing the `backlog` mode (T29).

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

## T39: The merge gate reads every check run and every commit status

- **Status:** agent-ready
- **Phase:** Phase 4
- **Depends on:** none
- **Area:** scripts
- **Size:** M
- **Risk:** high: changes what the merge gate reads before an agent merges

### Context

Before an agent merges a PR, the merge gate (`gc-factory tier merge`) reads the CI results GitHub holds for the PR's head commit, and since T30 every reported result must have passed. But it reads only the first 100 check runs (the results GitHub Actions and most CI apps post), and it ignores commit statuses (an older way to post a result, still used by some CI services, deployment previews and coverage tools). So a failing result posted as a status, or a failing check run after the hundredth, doesn't block the merge. That could let a failing change through, which "Cost of failure" in `CLAUDE.md` counts as mattering. This task closes both gaps, and bundles three small notes from PR #15's reviews on the same code and its documentation.

References: PR #15 (T30) and its two independent reviews; decision records 0030 and 0037; the Phase 4 log, "Follow-ups".

### Task

**Summary:** `fetch_checks` in `scripts/gc_factory/tier.py` reads every page of check runs and every commit status on the head commit, and returns them as one map from check name to state, which the gate (`check_failures`) and `gc-factory tier queue` (`ci_state`) already judge. `gh.api` learns to return the pages of an endpoint that answers with an object rather than a list. The `ci_state` tests gain a `skipped` case, and `docs/CONFIGURATION.md` corrects its advice on where to put a job that would report `skipped`.

**Details:**
- **Check runs:** call `gh_api(f"commits/{sha}/check-runs?per_page=100", paginate=True)`, which returns a list of page objects, and join each page's `check_runs`. Keep the newest run of each name by `started_at`, as today.
- **Commit statuses:** call `gh_api(f"commits/{sha}/status?per_page=100", paginate=True)` (GitHub's combined status, which already keeps only the latest status of each context), which returns a list of page objects, and read each page's `statuses`. Each status becomes a check named by its `context`, with its `state`: `success`, `pending`, `failure` or `error`. `pending` is already in `CI_PENDING`; move that constant above `fetch_checks` if needed.
- **A name reported both ways** keeps the worse state: a failing state (neither `success` nor in `CI_PENDING`) over a pending one over `success`. If both are failing, keep the check run's.
- **`gh.api` with `paginate=True`:** when the pages are lists, join them into one list, as now; when the pages are objects, return the list of page objects. Today object pages are flattened as if they were lists, which yields their keys.
- **Fakes:** the tests' fakes that answer the check-runs path with one object (`fake_github` and `test_latest_check_run_wins` in `tests/test_tier.py`, and the fake in `tests/test_tier_queue.py`) change to answer with pages, and answer the status path. The queue fake's `commits/(\w+)` branch would otherwise answer the status path with a commit.
- **`ci_state`:** add a `skipped` check to its tests, with checks named and with none, expecting `failing`. PR #15's second review showed that treating `skipped` as green passes every test today.
- **`docs/CONFIGURATION.md`, `[checks]`:** say that commit statuses count like check runs, by their context name. In the paragraph on skipped jobs, replace "a workflow of its own that doesn't run on pull requests" with "a workflow of its own that runs only on pushes to the default branch or on a schedule", and say why: a workflow triggered by any push, with no branch filter, also runs on the PR branch, and its skipped job lands on the PR's head commit.
- No new decision record: record 0037 already says every reported check must pass, and this makes the gate read them all. Add a `docs/PROJECT_NARRATIVE.md` entry, because a project with a failing optional status (a coverage tool, say) will now be blocked until it fixes or removes it.

### Acceptance examples

- Given 101 check runs on the head commit, the first 100 passing and the 101st, `e2e`, failed on the second page, when `gc-factory tier merge` decides, then it refuses the merge, naming `e2e`.
- Given check runs `lint` and `test` passing, and a commit status with context `ci/jenkins` and state `failure`, when the gate decides, then it refuses, naming `ci/jenkins`. The same with state `error`.
- Given a commit status `deploy/preview` with state `pending` and every other check passing, then the gate refuses with the check named as pending, and `gc-factory tier queue` shows the PR's CI as running.
- Given `lint` and `test` named in `[checks] required` and passing as check runs, and a commit status with context `test` and state `failure`, then the gate refuses, naming `test`.
- Given every check run passing and every status `success`, then CI doesn't block the merge.
- Given no checks named, no check runs and one commit status with state `success`, then CI doesn't block (there is at least one reported check).
- Given a `skipped` check, with checks named or not, when `ci_state` reads it, then it returns `failing`.
- Given `gh` returns two pages of an endpoint whose pages are objects, when `gh.api` is called with `paginate=True`, then it returns both page objects; given two pages of a list endpoint, it returns one joined list.
- Given `gh` fails while reading statuses, then `gc-factory tier merge` stops with the error and merges nothing.

### Acceptance criteria

- [ ] A failing check run past the first page, and a failing or pending commit status, block the merge and show in `tier queue`.
- [ ] `gh.api` returns object pages unjoined and list pages joined; every existing caller still gets what it got before.
- [ ] `ci_state` has a tested `skipped` case.
- [ ] `docs/CONFIGURATION.md` says statuses count and gives the corrected advice on skipped jobs; `docs/PROJECT_NARRATIVE.md` has an entry.
- [ ] A mutation that drops the status read, or reads only the first page of check runs, fails a test.

### Scope

In: `scripts/gc_factory/tier.py` (`fetch_checks`, and `CI_PENDING`'s position), `scripts/gc_factory/gh.py` (`api`), `tests/test_tier.py`, `tests/test_tier_queue.py`, a new `tests/test_gh.py`, `docs/CONFIGURATION.md` (`[checks]` section), `docs/PROJECT_NARRATIVE.md`.

Out: which checks must pass, or how `skipped` is judged (it still blocks); every other gate rule; `scripts/gc_factory/config.py`; decision records. The removed-key message from PR #15's notes is already done (commit 814dcf5 says "delete the line"), so nothing here changes it.

**Overlap with the T28 branch (`task-T28-status-from-github`):** it rewrites `gh.py`'s module docstring (this task changes `api` only), splits `cmd_queue` out into `queue_records` in `tier.py` (this task changes `fetch_checks` only), and edits the `[project]` and `[github]` sections and the example of `docs/CONFIGURATION.md` (this task edits `[checks]`). Both add a narrative entry at the end of `docs/PROJECT_NARRATIVE.md`. Whichever merges second rebases.

### Interfaces

- `tier.fetch_checks(sha: str) -> dict[str, str]`: unchanged signature; check name (a run's `name` or a status's `context`) to state.
- `tier.gh_api(path: str, *extra: str, paginate: bool = False) -> Any`: the seam the tests fake. `fetch_checks` calls exactly `gh_api(f"commits/{sha}/check-runs?per_page=100", paginate=True)` and `gh_api(f"commits/{sha}/status?per_page=100", paginate=True)`, and each returns a list of page objects (`[{"check_runs": [...]}, ...]` and `[{"statuses": [{"context": ..., "state": ...}]}, ...]`).
- `gh.api(repo: str, path: str, *extra: str, paginate: bool = False) -> Any`: tests fake `gh.run(*args: str, input_text: str | None = None) -> subprocess.CompletedProcess[str]`, whose stdout with `--paginate --slurp` is a JSON array of pages.
- `tier.check_failures(checks: dict[str, str]) -> list[str]`, `tier.ci_state(checks: dict[str, str]) -> str` and `tier.gate_failures(pr, classification, checks, comments) -> list[str]`: unchanged.

### How to verify

- `uv run pytest -q` and `uv run ruff check scripts tests`.
- Mutations: return only the check runs from `fetch_checks`; read only the first page; let a `success` check run win over a failing status of the same name. Each must fail a test.
- Optional, live: `gc-factory tier merge <an open PR> --dry-run` reads the real endpoints and merges nothing.

### Notes

- `fix(tier)`: test-first, with a separate test author.
- The cost of reading statuses is one more REST call per PR in `tier merge` and `tier queue`, on REST's own allowance.

## T40: Default infrastructure paths that cover the common tools

- **Status:** agent-ready
- **Phase:** Phase 4
- **Depends on:** none
- **Area:** scripts
- **Size:** S

### Context

Since T30, every infrastructure file is Tier C, so the owner merges it: a one-line change can open access to the public, change who pays or destroy stored data (decision record 0036). But "infrastructure file" means only what `[tiers.infra] paths` matches, which by default is `infra/` and Terraform's own files (`*.tf`, `*.tfvars`, `*.tf.json`). OpenTofu files, Terragrunt and Packer files, Azure Bicep files, and a Pulumi or CDK project's settings outside `infra/` are Tier A or B today, so agents could merge a change the owner should see. The paths are now the only protection for infrastructure, so the default should cover the tools a project is likely to use. And `factory-init` copies the default list into each project's config, so a widened default would never reach the projects that already exist.

References: PR #15's notes ("Lower priority"); decision records 0009 and 0036; `docs/REVIEW.md`, "a rule must match the whole class of change".

### Task

**Summary:** Widen the default `[tiers.infra] paths` to the infrastructure files that can be told by name or extension in any folder, and leave everything else to `infra/` or a project's own list. The config template stops copying the list, so a new project follows the plugin's default. Record 0009 gets the status line that says which part record 0036 superseded.

**Details:**
- **The new default**, in this order: `infra/*`, `*.tf`, `*.tf.json`, `*.tfvars`, `*.tfvars.json`, `*.tofu`, `*.tofu.json`, `*.hcl`, `*.bicep`, `Pulumi.yaml`, `Pulumi.*.yaml`, `cdk.json`.
- **Why these.** Each is a name or extension that means infrastructure in a widely used tool, so the pattern can't miss one and rarely catches anything else. OpenTofu reads `.tofu` files as Terraform reads `.tf`; `*.tfvars.json` is Terraform's JSON variable file. `*.hcl` covers Terragrunt (`terragrunt.hcl`) and Packer (`*.pkr.hcl`), and also Terraform's provider lock file (`.terraform.lock.hcl`), which makes a provider upgrade Tier C: accepted, because it is rare and a human merge is the cheap way to be wrong. `*.bicep` is Azure's own infrastructure language. `Pulumi.yaml` and `Pulumi.<stack>.yaml` hold a Pulumi project's settings and each stack's cloud settings and encrypted secrets. `cdk.json` says how a CDK app runs and holds its feature flags.
- **Why not more.** CloudFormation and SAM templates have no fixed name or extension (any `*.yaml` or `*.json`), so matching them would make every workflow and config file Tier C. CDK and Pulumi program code is ordinary TypeScript or Python with no fixed name. Kubernetes manifests, Helm charts, Ansible playbooks and Serverless files deploy applications more than cloud accounts, and their names vary. A project that uses any of these keeps them under `infra/` or adds their folder to `paths`. The gate matches names only; it doesn't read a file's content to decide.
- **Config template** (`templates/factory/config.toml`, `[tiers.infra]`): comment out the `paths` line and show the default in the comment, with one line: setting `paths` replaces the default list, so keep its entries and add yours; CloudFormation templates and CDK or Pulumi program code go under `infra/` or here. An existing project's config is not changed.
- **`docs/CONFIGURATION.md`, `[tiers.infra]`:** the new default, and the "why not more" paragraph in two or three sentences.
- **Method template** (`templates/docs/AUTOMATION.md` §9, the "Infrastructure" paragraph): replace the inline list of defaults with "by default `infra/` and the files of common infrastructure tools that can be told by name (`gc-factory config get tiers.infra.paths` prints them)", so the method needn't change when the list does.
- **Record 0009's status line:** "Accepted; its position that infrastructure changes needn't wait for the human superseded by [0036](0036-every-infrastructure-file-is-tier-c.md)", matching the lines on records 0003 and 0030. The record's body stays as it is.
- Add a `docs/PROJECT_NARRATIVE.md` entry: what the default now covers and why it stops there.

### Acceptance examples

- Given a PR that changes only `live/prod/terragrunt.hcl`, when the gate classifies it, then it is Tier C, with a reason naming the file. The same for `network/main.tofu`, `images/base.pkr.hcl`, `envs/dev.tfvars.json`, `azure/main.bicep`, `Pulumi.prod.yaml`, `Pulumi.yaml` and `cdk.json` in the repo root or any folder.
- Given a PR that changes only `config/settings.yaml` or `src/stack.ts`, then the infrastructure paths don't make it Tier C.
- Given a project config with `paths = ["ops/*"]`, then `ops/deploy.sh` is Tier C and `cdk.json` is not made Tier C by the infrastructure rule (the project's list replaces the default, as today).
- Given a fresh repository, when `gc-factory init` writes its config, then the file sets no `paths` under `[tiers.infra]`, and the loaded config's infrastructure paths equal the plugin's default.
- Given record 0009, when a reader opens it, then its status line names record 0036 and the part it superseded.

### Acceptance criteria

- [ ] The default list is exactly the twelve entries above, and `docs/CONFIGURATION.md` and `gc-factory config get tiers.infra.paths` agree with it.
- [ ] Every example path above is Tier C, and the two ordinary files are not made Tier C by this rule.
- [ ] A config written by `gc-factory init` doesn't set `paths`, and gets the default.
- [ ] Record 0009's status line, the method template's §9 paragraph and a narrative entry are updated.

### Scope

In: `scripts/gc_factory/config.py` (the `tiers_infra` default only), `templates/factory/config.toml` (`[tiers.infra]` only), `templates/docs/AUTOMATION.md` (§9, the "Infrastructure" paragraph), `docs/CONFIGURATION.md` (`[tiers.infra]`), the status line of `docs/decisions/0009-cloud-resources-in-a-limited-scope.md`, `docs/PROJECT_NARRATIVE.md`, `tests/test_tier.py` (the infrastructure path cases), `tests/test_cli.py` (the default list it prints), `tests/test_setup.py` (a new test after `test_the_written_config_is_valid_and_strict`).

Out: this repo's `.factory/config.toml` (Tier C; it sets no `paths`, so it gets the new default when the pin is refreshed); the eval fixture; the other default lists the template copies (`tier_c`, `tier_b`); reading file content to find infrastructure; record 0036's text, which is history.

**Overlap with the T28 branch:** it removes the `[github]` defaults from `config.py` and adds a warning in `parse` (this task changes only the `tiers_infra` default), removes `[github]` from the config template and changes its `tracking` comment (this task edits `[tiers.infra]`), edits §4, §5.3, §8, §11, §13 and §15 of the method template (this task edits §9), edits `docs/CONFIGURATION.md`'s `[project]` and `[github]` sections, and changes the placeholder test at the end of `tests/test_setup.py`. Both add a narrative entry.

**Overlap with T39 and T41:** T39 edits the `[checks]` section of `docs/CONFIGURATION.md` and the check tests in `tests/test_tier.py`; T41 edits §5.6 of the method template. Different sections, but the delivery manager shouldn't run this task alongside either: run it after T39.

### Interfaces

- `config.DEFAULTS["tiers_infra"]["paths"]` and `Config.infra_paths() -> tuple[str, ...]`; `config.defaults() -> Config`; `config.parse(text: str, source: str = ...) -> Config`.
- `tier.classify(files: list[ChangedFile], needs_human: bool) -> Classification`, through `tests/test_tier.py`'s existing helpers `classify(...)` and `F(path, changes, previous_path=None, patch=None)`; the parametrised `test_every_infra_file_is_tier_c_whatever_it_changes` takes the new paths.
- `gc-factory init` through `tests/test_setup.py`'s `fresh_repo` and `run_init` helpers.

### How to verify

- `uv run pytest -q` and `uv run ruff check scripts tests`.
- `bin/gc-factory config get tiers.infra.paths` from a checkout with no config prints the twelve entries.
- Mutation: drop `*.hcl` from the default; a test must fail.

### Notes

- `fix(tier)`: test-first, with a separate test author.
- Not marked high risk: the change only adds Tier C patterns. The reviewer checks that no existing default entry was dropped.
- PR #15's note on the dead true-or-false branch in `config._merge` is left out on purpose: no default is true or false today, but removing the branch would make a future true-or-false key refuse every value, because Python counts `True` as a number.

## T41: Closing keywords only in the PR header line, and five review patterns

- **Status:** agent-ready
- **Phase:** Phase 4
- **Depends on:** none
- **Area:** agents
- **Size:** S

### Context

A closing keyword (`close`, `fix` or `resolve` in any of their forms, followed by a task reference) marks that task done when the PR merges. In `github` mode GitHub closes any issue named after one anywhere in a PR body or in a commit message that reaches the default branch. In `backlog` mode `gc-factory tier merge` copies every one it finds in the body into the merge commit, and `gc-factory board` counts each of those tasks as Done. In PR #12 a delivery manager mentioned T25 after a closing keyword in the body's prose, and T25, which was only being put on hold, now shows as Done. The briefs say the header line carries the task's closing line, but not that nothing else may carry one. Batch 1's reviews also found five new kinds of defect for `docs/REVIEW.md`, which the next batches should have before they start.

References: the Phase 4 log, "Friction" (closing keywords) and "Follow-ups"; PRs #12, #13, #14 and #15.

### Task

**Summary:** The method template and every brief or skill that writes a PR body or a commit message say that a closing keyword appears only in the PR header line, and why; a task mentioned anywhere else is named without one ("T25 stays open", "see #12"). The PR template's header comment says the same. Five lines join `docs/REVIEW.md`, each naming the PR that showed it.

**Details:**
- **Method template** (`templates/docs/AUTOMATION.md` §5.6, the sentence on the order of a PR body): the header holds the task's closing line, and it is the only place for a closing keyword, because GitHub closes any issue named after one anywhere in a body or a merged commit message, and `gc-factory tier merge` copies every one in the body into the merge commit.
- **`templates/github/pull_request_template.md`:** the header comment adds that this line is the only place for a closing keyword.
- **`agents/worker.md`:** the Rules line on scratch files (before `gh pr create` or `gh pr edit`, confirm the body has the closing line in the header and no closing keyword anywhere else); step 8 (no closing keyword in a commit message); step 9's header-line bullet.
- **`agents/reviewer.md`:** the "Write up" bullet that re-fetches the body: write no closing keyword in "For human review", and list one found outside the header line as a note with the fix.
- **`agents/delivery-manager.md`:** a new last bullet under "Limits": when it edits a PR body, for example to mark an item Accepted, it writes no closing keyword.
- **`agents/architect.md`:** the "Deliver" bullet on the design PR's task: the closing line goes in the header line only, and commit messages carry none.
- **`skills/lead-milestone/SKILL.md`** step 5: the Phase Log task's closing line goes in the header line only.
- **`docs/REVIEW.md`**, five lines, each ending with its PR:
  - under a new heading "Designs": a design built on a tool's reference carries over the tool's hard limits, so check each limit the reference states before planning on it (for example, a workflow script has no shell access) (PR #13);
  - under "Gates": a PR that changes a task's status without finishing it must not close that task, because the merge marks every task it closes as done; it closes a housekeeping task instead (PR #12);
  - under "Agent briefs and skills": a change split across PRs must leave the default branch coherent after each merge, in every tracking mode: cut it by rule, not by file type, and check each mode's route to Ready and Done (PR #14);
  - under "Gates": a gate rule stricter than GitHub's own handling of a state (such as a `skipped` check, which GitHub treats as passing) needs a test for that state and documentation of how a project avoids it (PR #15);
  - under "Scripts": a config key refused once it is removed also stops the upgrade command that would fix the config, so the error names the key as removed and says how to fix it (PR #15).

### Acceptance examples

- Given the method template and the worker, reviewer, delivery manager and architect briefs and the `lead-milestone` skill, when a reader looks for where a closing keyword may go, then each says only the PR header line, and the method says why.
- Given a worker following its brief on a task whose Context mentions another task, when it opens the PR, then the header line closes its own task and the other task is named without a closing keyword.
- Given a reviewer that finds a closing keyword in a PR body's prose, then its write-up lists it as a note with the fix, and its own text adds none.
- Given `docs/REVIEW.md`, then it has the five lines above, each naming its PR, under the headings given.

### Acceptance criteria

- [ ] The rule and its reason are in §5.6 of the method template and in the PR template's header comment.
- [ ] The worker, reviewer, delivery manager and architect briefs and the `lead-milestone` skill each carry the rule where they write a body or a commit.
- [ ] The five `docs/REVIEW.md` lines are added.
- [ ] No closing keyword followed by a task reference appears in this PR's own body outside its header line.

### Scope

In: `templates/docs/AUTOMATION.md` (§5.6 only), `templates/github/pull_request_template.md`, `agents/worker.md`, `agents/reviewer.md`, `agents/delivery-manager.md`, `agents/architect.md`, `skills/lead-milestone/SKILL.md`, `docs/REVIEW.md`.

Out: any script (see Notes); `templates/CLAUDE.md` and this repo's `CLAUDE.md` and `.github/pull_request_template.md`, which are Tier C here (the briefs carry the rule by themselves); `agents/test-author.md`, which writes only `test:` commits that name a behaviour and no PR body, and whose steps the T28 branch renumbers.

**Overlap with the T28 branch:** in `worker.md` it edits steps 1, 11 and 12, Rework and Chains (this task edits the scratch-file Rules line and steps 8 and 9); in `reviewer.md` the last line before "Report back" (this task, the "Write up" bullet); in `delivery-manager.md` the GraphQL bullet under "Limits" and steps 8 and 9 (this task adds a bullet at the end of "Limits"); in `architect.md` the `github`-mode task paragraph and the triage bullet (this task, the "Deliver" bullet); in the method template §4, §5.3, §8, §11, §13 and §15 (this task, §5.6). PR #14 (T37) edits the same briefs in the same places as T28.

### Interfaces

None: documents only.

### How to verify

- `grep -rn -i "closing keyword" agents skills/lead-milestone templates/docs/AUTOMATION.md templates/github/pull_request_template.md` finds the rule in each file in scope.
- `uv run pytest -q` and `uv run ruff check scripts tests` still pass; `claude plugin validate .` passes.

### Notes

- `docs:` work, with no test author. `docs/REVIEW.md` makes the PR Tier B, so it needs a `Confirm later` entry.
- No gate check is added: a task closed by mistake is a cheap failure (it is reopened by hand). If it recurs, the gate could refuse a closing keyword outside the header line, in `scripts/gc_factory/tier.py`.

## T42: Add batch 1's follow-ups to the backlog

- **Status:** agent-ready
- **Phase:** Phase 4
- **Depends on:** none
- **Area:** docs
- **Size:** S

### Context

Phase 4's first batch left follow-ups in the Phase Log: two gaps in the merge gate that could let a change through that the owner should see or that failed CI, a rule for the briefs on closing keywords, five new review patterns, and cheap notes from PR #15's reviews. They sit only in the log, so no delivery manager can pick them up. Writing them as tasks lets the next batch take them.

### Task

**Summary:** Add T39 (the gate reads every check run and commit status), T40 (default infrastructure paths that cover the common tools) and T41 (closing keywords only in the PR header line, and five review patterns) to `docs/BACKLOG.md`, folding in PR #15's cheap notes where a task touches the same file, and record the notes left out.

### Acceptance examples

- Given the backlog after the change, when `gc-factory task list` runs, then T39, T40 and T41 are listed as `agent-ready` in Phase 4.

### Scope

In: `docs/BACKLOG.md`. Out: every other task, including T27, T28, T37, T38 and the Phase 5 proposals, which wait on the owner.

### Notes

PR #15's cheap notes, and where each went:
- A `skipped` case in the `ci_state` tests, and the advice on push-only workflows in `docs/CONFIGURATION.md`: T39.
- The config template copying the default infrastructure paths, and record 0009's status line: T40.
- The removed-key message: already done in PR #15 (commit 814dcf5); its review pattern is in T41.
- The dead true-or-false branch in `config._merge`: left out (T40's Notes say why).
- The method template's version, still 0.1.0: left out. No rule says when to raise it, and T28 to T32 all change the template in Phase 4, so it is better raised once when the phase's template changes are in, with a rule for when, than by each task.
- This repo's own `docs/AUTOMATION.md` §6 still lists infrastructure as decide-and-record: left out. The file is Tier C and follows the template at the next pin refresh.
