# Automation: how this repo is built

This document says how `gc-factory` itself is built. The method the plugin ships, for other projects, is `templates/docs/AUTOMATION.md`.

## How it is built now

The repo is being built by hand, by one Claude Code session working from the owner's extraction brief, not by the factory. The owner reviews and merges every PR.

- **Phases** are the brief's: survey, extract, package, evaluate (`docs/PROJECT_PLAN.md`). Each phase is one PR, stacked on the previous phase's branch, so each diff reads on its own. They merge in order.
- **Tasks** are in `docs/BACKLOG.md`, in `backlog` mode's format. The repo moves to GitHub issues once the owner agrees to labels and a Project board (task T22).
- **Merging.** The owner merges everything. The repo has no `.factory/config.toml` gate in use yet, and no agent merges.
- **Checks.** Before each PR: `python3 -m pytest -q tests` and `ruff check scripts tests` pass, `claude plugin validate .` passes once the manifest exists, and a grep for the source project's names finds only the allowed places (`CLAUDE.md`, "Checks").
- **Decisions** taken on the owner's behalf are recorded in `docs/decisions/` and listed in the PR for review.
- **History** goes in `docs/PROJECT_NARRATIVE.md`; every other document describes the repo as it is now.

## How it will be built

Once Phase 2 can install the plugin into its own repo, this repo adopts the factory: `docs/AUTOMATION.md` becomes an installed copy of the template, with a "Project-specific" section recording what differs here (for example that the scripts this repo ships are its product, so changes to `scripts/` and `agents/` are Tier C). The switch is recorded in `docs/PROJECT_NARRATIVE.md` when it happens.
