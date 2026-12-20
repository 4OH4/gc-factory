# gc-factory: concept

## Purpose

The goal is to deliver high-quality software at high velocity, with minimal unplanned human oversight. Human code review becomes the bottleneck once agents can write code faster than a person can read it. This method lets AI agents keep working where they safely can, using a risk-managed approach to decide when to make a decision themselves and when to ask for human input. The bar is the cost of failure, which varies by project and by stage: it is different during development than in production.

The plugin's purpose is to package this method, so that any project can install it as a Claude Code plugin, configure it and measure whether it is worth its cost.

## Principles

- Simple and opinionated: one way to do each thing (the plan's NFR-5 is the testable form).
- Controls in proportion to the cost of failure ([decision record 0016](decisions/0016-cost-of-failure.md)).
- Agents are trusted with judgement; a rule earns its place by the failure it prevents ([record 0069](decisions/0069-a-rule-earns-its-place-by-the-cost-of-failure.md)).
- Human attention goes to working software, decisions that can't be undone, and the limits agents work under.
- The human owns the limits, and agents can't loosen them.
- No install step.

## Motivations

The method was built and run on one project before being extracted here. Four observations shaped it:

- **Human review was the bottleneck.** PRs waited days for review, and path rules, not a lack of agent capacity, held most of them back. Adding more agents would have added work to a queue that was already stuck.
- **Most decisions are cheap to change.** In a project under development, a wrong choice of data model, rule or dependency can usually be corrected later. Waiting for approval costs more than an occasional fix, so agents decide and record reversible choices for the human to confirm at a milestone.
- **Passing tests aren't enough.** Independent reviewers found more than 40 distinct defects in work that had already passed its tests: fields only the unit tests set, tests that could not fail, rules that matched one example rather than the whole class of change.
- **Some mistakes can't be reverted.** Harm to third parties, a bill, a leaked secret or deleted data stays with the human, however good the automation becomes. Those always stop the line.

The evidence is in [the case study](case-studies/news-bot.md).

## Who it is for

A developer or small team who owns a repository on GitHub, uses Claude Code, and wants agents to deliver whole phases of work between planned human check-ins, without giving up control of what agents may change themselves.

## Scope

### In scope

- The method, as a document a project installs and keeps (`templates/docs/AUTOMATION.md`).
- The role briefs (lead, architect, delivery manager, test author, worker, reviewer) and the lead's session skills.
- The scripts that enforce the rules: the merge gate, the board, tasks, the Phase Log, session start and finish, usage pacing, the GitHub bootstrap.
- A documentation convention every project gets, and the skills that install and check it.
- Tasks as GitHub issues, with phases as milestones and status worked out from GitHub.
- The merge check: the project's lint and tests, run locally or on GitHub Actions as the project chooses, and a CI workflow template (decision record 0044).
- An eval suite that measures the plugin against working without it.

### Out of scope

- Hosting or deployment for the target project, and CI beyond the merge check.
- Product-specific rules: each project adds its own to its `CLAUDE.md` and config.
- A merge gate that works without GitHub (recorded in `DEFERRED_WORK.md`).

## What success looks like

A fresh repository goes from `factory-init` to a configured project with one command plus the human's settings step; `factory-doctor` reports it healthy; and the eval suite shows the plugin catching defects, refusing unsafe merges and leaving the human's decisions to the human more often than the same model without it.
