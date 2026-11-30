# 0025: The plugin's code is protected by living outside the repo, and by version pinning

- **Status:** Proposed (taken on the owner's behalf during extraction; Accepted once the owner merges it)
- **Date:** 2026-11-29
- **Related:** [0003](0003-risk-tiers-from-the-diff-and-the-merge-gate.md), [0024](0024-merge-gate-reads-rules-from-the-default-branch.md); [extraction map: decisions made on the owner's behalf](../EXTRACTION_MAP.md#decisions-made-on-the-owners-behalf); [`skills/lead-milestone/SKILL.md`](../../skills/lead-milestone/SKILL.md)

## Context

In the source project, the scripts (including the merge gate) and their tests lived in the repo and were Tier C, so an agent couldn't weaken the gate or its tests without the human. In the plugin, the scripts live in the plugin, not in the target repo. The project's Tier C list can't protect files that aren't in the project. The owner was not available, so this was decided on the owner's behalf during extraction.

## Decision

The plugin's own code is protected by where it lives, not by a tier.

- Agents working in a project don't edit the plugin. The scripts, briefs and skills come from the installed plugin, outside the project's repo.
- The project's Tier C list covers what is in the project: the config file, `CLAUDE.md`, `docs/AUTOMATION.md`, the other human-owned documents, `.claude/`, `.github/` and the files that define the checks.
- A project that pins a plugin version controls when the gate's code changes. `/lead-milestone` notes any plugin upgrade in the milestone report, so the human sees it at sign-off.
- Changes to the plugin itself go through this repo's own review.

## Consequences

- The gate's code can't be changed by a PR in the project it judges.
- A project that doesn't pin a version takes gate changes on upgrade without a PR in its own repo. The milestone note makes that visible, but only after the fact.
- The plugin repo needs its own careful review of rule code, since every project that upgrades inherits it.
