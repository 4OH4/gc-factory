# 0045: This repo runs the factory from the installed plugin

- **Status:** Accepted. Supersedes in part [0034](0034-this-repo-runs-from-a-pinned-plugin.md) (the pinned copy)
- **Date:** 2026-12-05
- **Related:** [0025](0025-plugin-code-protected-outside-the-repo.md), [0034](0034-this-repo-runs-from-a-pinned-plugin.md); `CLAUDE.md` ("Cost of failure", "Workflow (this repo)"); `docs/AUTOMATION.md` ("Project-specific")

## Context

Record 0034 runs this repo from a pinned clone of the plugin, loaded with `claude --plugin-dir` and refreshed with `git pull`. The owner also installed the plugin from this repository's marketplace for the alpha-test project, in user scope, so it loads in every session.

On 2026-12-05 the lead found that this repo's sessions were running that installed copy (version 0.1.0, commit a1ccabb, installed on 2026-12-01), not the pinned clone (commit 74169ea). There were two copies, and nothing showed which one ran.

## Decision

This repo runs the factory from the plugin installed in the owner's user scope from this repository's marketplace (`gc-factory@gc-factory`), the same copy the alpha-test project uses. There is no pinned clone and no `--plugin-dir`.

The owner's control point is the update: `claude plugin marketplace update gc-factory`, then `claude plugin update gc-factory@gc-factory`, then restarting the sessions in both projects. The lead says when, once the PRs it should bring have merged and CI is green on `main`. Auto-update stays off for this marketplace, so nothing reaches a project without the owner.

The rest of 0034 stands: the plugin's code is not Tier C here, and after an update that raises the method version, the lead opens this repo's upgrade PR, which the owner merges.

The plugin's version is raised to 0.2.0 in the same change, with a test (`tests/test_version.py`) that its four places agree and a rule in `CLAUDE.md` "Checks" for raising it, so that `doctor` tells each project its method copy is behind.

## Why

It is simpler: one update command, and nothing to pass when starting a session. There is one copy, so there is no question which copy an agent runs.

## The cost

An update reaches both projects at once, including the alpha-test project, which runs unattended with every autonomy setting on. Neither project can be held back alone. A defect merged to `main` still reaches neither until the owner updates.

## Alternatives

- Keep the pinned clone. Two copies to keep track of, and this repo's lead was already running the other one.
- Install separately for each project with `--scope project`, so each can be updated alone. More steps for the owner; this is the option to revisit.

## Revisit

When someone other than the owner installs the plugin, or when one project needs to stay on an older version.
