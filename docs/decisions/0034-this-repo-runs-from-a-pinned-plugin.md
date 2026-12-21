# 0034: This repo runs the factory from a pinned copy, and its plugin code is not Tier C

- **Status:** Accepted; superseded in part (the pinned copy) by [0045](0045-this-repo-runs-from-the-installed-plugin.md); amended by [0075](0075-releases-are-tagged-and-installed-from-the-tag.md), which makes `.claude-plugin/marketplace.json` this repo's one `[tiers] tier_c` entry
- **Date:** 2026-11-30
- **Related:** [0025](0025-plugin-code-protected-outside-the-repo.md), [0016](0016-cost-of-failure.md), [0003](0003-risk-tiers-from-the-diff-and-the-merge-gate.md); `CLAUDE.md` ("Cost of failure", "Workflow (this repo)"); `docs/AUTOMATION.md` ("Project-specific")

## Context

When this repo adopted the factory, its config made every plugin file Tier C (the briefs, skills, hook, scripts, templates and tests), on the reasoning that the first project's merge gate code was Tier C. A rule also said this repo's copy of the method, `docs/AUTOMATION.md`, must change in the same PR as the plugin's template of it, and that copy is on the fixed Tier C list. A third rule, from the hand-built extraction, said the owner merges every PR.

Together they made every Phase 4 PR Tier C, so the owner would have had to merge each one, and dependent tasks would wait on each merge. The project is in development, with no users and a low cost of failure. The method sets its controls by the cost of failure, and these were production-grade.

The first project needed its gate code to be Tier C because the agents ran that code from the same repo: a merged change to the gate changed the limits on the next PR. Here, the agents can run the plugin from a separate copy, which makes that reason fall away.

## Decision

We will run the factory in this repo from a pinned clone of the plugin, loaded with `claude --plugin-dir`, and treat the plugin's code here like any project's code:

- `[tiers] tier_c` in this repo's config adds nothing to the fixed Tier C list. Plugin changes are Tier A or B, and the delivery manager merges them through `gc-factory tier merge` after the independent review.
- The owner's control point is refreshing the pin. At each milestone, and at points the plan names, the lead prepares an upgrade PR (Tier C) that brings this repo's copy of the method and `CLAUDE.md` up to date, makes any config changes the new version needs, and summarises what changed in the merge gate, `usage` and the settings snippet. The owner merges it, then refreshes the pin.
- This repo's copy of the method may lag the template between refreshes.
- The rest stays: merging only through the gate, the fixed Tier C list (config, `CLAUDE.md`, `.claude/`, `.github/`, the method copy, the check configuration), trusting only the owner's login, and the rules on the login token and third-party content.

This is record 0025 applied to this repo: the plugin's code is protected by where it runs, not by a tier.

Alternatives: keeping the plugin's code Tier C makes the owner merge every change, which defeats an automated build at this stage. Removing the deny on `gh pr merge`, or letting agents merge Tier C, would loosen a limit that matters at every stage.

## Consequences

- Most Phase 4 PRs merge without the owner. The owner merges the upgrade PRs, T22 (which moves tracking and edits the config), T27 (which changes the check configuration) and anything else that touches the fixed list, and confirms Tier B decisions at the milestone.
- A defect merged to `main` reaches no agent here until the next refresh, and the upgrade PR is where the owner sees it. It would reach other projects only through a release, and none exists yet.
- An agent could still break the plugin in ways that the review misses. At this stage that is cheap: no project runs it.
- Revisit when another project installs the plugin from this repo, or when a release process exists: from then on, a change to `main` reaches users without a pin refresh in between.
