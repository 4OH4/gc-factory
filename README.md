# gc-factory

A Claude Code plugin for agentic software delivery on GitHub. A lead agent owns a phase of work; an architect turns it into tasks with acceptance examples; a workflow script runs batches of tasks through a test author, a worker, CI and an independent reviewer, calling a delivery manager only where a step needs judgement; a merge gate decides from the diff which PRs agents may merge; and by default the human signs off each phase at a milestone, with a working demo.

The aim is high-quality software at high velocity, with human attention spent where it matters: on working software, on decisions that can't be reversed, and on the rules that govern the agents. Reversible decisions are made by agents and recorded for the human to confirm later.

## Who it is for

A developer or small team who owns a GitHub repository, uses Claude Code, and wants agents to deliver whole phases between planned check-ins, without giving them control of their own limits. The method, its reasons and its lessons are in [`templates/docs/AUTOMATION.md`](templates/docs/AUTOMATION.md); why it exists is in [`docs/PROJECT_CONCEPT.md`](docs/PROJECT_CONCEPT.md).

## What it contains

- **Agents:** `gc-factory:architect`, `delivery-manager`, `test-author`, `worker`, `reviewer`, `step`.
- **Skills:** `/gc-factory:lead-start`, `lead-finish`, `lead-milestone`, and (Phase 2) `factory-init`, `factory-doctor`.
- **Hooks:** one guides the compaction summary to keep the lead's open work, a second brings the lead back to it afterwards, a third sends a factory agent back once if its worktree is dirty when it reports, and a fourth names the lead's session after its repository when you start it.
- **`gc-factory`**, a command on the agents' `PATH`: the merge gate (`tier`), the merge check and the lint and test commands from the config, run locally or awaited from GitHub (`checks`), a reviewed PR taken through the merge check, the Delivery review and the gate's merge in one command (`deliver`), task status (`board`), tasks (`task`), the owner's PR comments (`pr`), the Phase Log (`log`), session start and finish (`lead`), folding narrative entry files into the narrative at a milestone (`narrative`), long-running jobs watched by a script (`watch`), usage pacing (`usage`), what the project's priority means for runs at once and batch and phase sizes (`pace`), the batch workflow's worktree commands (`workflow path|release|step`), the GitHub bootstrap (`bootstrap`), branch protection on the default branch and deleting merged branches, applied by the owner (`protect`), and the auto-mode exception for task-branch pushes that the owner adds to their own settings (`automode`, read-only). Standard-library Python 3.11+, no install step.
- **Templates** for the documentation convention every project gets, the issue and PR templates, and a settings snippet the human applies.

Tasks are GitHub issues and phases are milestones. PRs, CI and the merge gate use GitHub too, and each task's status is worked out from GitHub rather than stored.

## Quick start

In Claude Code, in your project:

```
/plugin install gc-factory --marketplace 4OH4/gc-factory
/gc-factory:factory-init
```

The repository is its own plugin marketplace (`.claude-plugin/marketplace.json`). On Claude Code older than 2.1.275, add the marketplace first with `/plugin marketplace add 4OH4/gc-factory`, then `/plugin install gc-factory@gc-factory`. To try a local clone for one session instead, run `claude --plugin-dir /path/to/gc-factory`.

Merge the setup PR it opens, which carries the permission settings on your yes, then run `/gc-factory:lead-start`, which checks the setup first. If your own terminal says `gc-factory: command not found` (Claude Code puts the plugin on the PATH only in its own shell), ask Claude Code to run `gc-factory launcher --install`, or run `/gc-factory:factory-doctor`. The full steps are in [`docs/ADOPTION.md`](docs/ADOPTION.md); every setting is in [`docs/CONFIGURATION.md`](docs/CONFIGURATION.md).

## Status

In development. The owner uses it on this repo and one other project. The current phase is in [`docs/PROJECT_PLAN.md`](docs/PROJECT_PLAN.md). Tasks are [GitHub issues](https://github.com/4OH4/gc-factory/issues).

## Developing

```bash
uv sync                        # the pinned test and lint tools
uv run pytest -q               # the script tests, offline
uv run ruff check scripts tests
uv run ruff format --check scripts tests
bin/gc-factory help
```

Rules for agents working on this repo are in [`CLAUDE.md`](CLAUDE.md).

## Credits

The method was built and first run on [news-bot](https://github.com/4OH4/news-bot), a personal news feed, through three phases in October and November 2026. [The case study](docs/case-studies/news-bot.md) shows how it ran there. Licensed under the Apache License 2.0.
