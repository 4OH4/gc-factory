# Backlog

The single tasks an agent can pick up, for a project in `backlog` tracking mode. This repo uses it until it moves to GitHub issues (`github` mode), which waits for the owner's agreement to create labels and a Project board.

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

The brief asks for the expected cost before the full suite runs. `evals/RESULTS.md` gives the estimate: about $17 for the six cases that need no shell at three runs each, about $3 more for the shell case once `socat` is installed.

## T22: Move this repo's tracking to GitHub issues

- **Status:** needs-human
- **Phase:** Phase 2
- **Depends on:** T16
- **Area:** docs
- **Size:** S

### Context

Needs the owner's agreement to create labels and a Project board on this repo. Then the open tasks move to issues, this file is deleted, and the switch goes in the narrative.

## T23: List the plugin in a marketplace

- **Status:** needs-human
- **Phase:** Phase 2
- **Depends on:** T16
- **Area:** plugin
- **Size:** S

### Context

Installing by name needs a marketplace listing. That counts as publishing, so it waits for the owner.

## T24: Install socat so the eval sandbox can grant a shell

- **Status:** done
- **Phase:** Phase 3
- **Depends on:** none
- **Area:** eval
- **Size:** S

### Context

The eval sandbox grants Bash only when `bubblewrap` and `socat` are installed. `socat` needs a password to install, so the owner installed it (`sudo apt install socat`). The `needs-bash` case (the test author's tests fail before the change) can now run with the full suite (T21).

## T25: Eval cases against a fixture without the convention

- **Status:** triage
- **Phase:** Phase 3
- **Depends on:** T21
- **Area:** eval
- **Size:** M

### Original request

From the first eval run: the fixture carries the factory's `CLAUDE.md`, so the baseline already knows the method, and the difference measures only the plugin's agents and skills. A second fixture without the convention would measure the method itself.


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

- **Status:** triage
- **Phase:** Phase 4
- **Depends on:** T26
- **Area:** scripts
- **Size:** M

### Original request

From T26: Ruff 0.17 flags 46 issues in `scripts/` and `tests/` that 0.15 passes (import order, `datetime.UTC`, unused `noqa` comments and others), and `ruff format --check` would reformat 27 of the 30 Python files. Upgrade Ruff, fix the findings and apply the formatter, in formatting-only commits kept apart from any logic change, then add `ruff format --check` to the lint command and CI. The plugin's own Python defaults (Phase 4) should match whatever this repo settles on.
