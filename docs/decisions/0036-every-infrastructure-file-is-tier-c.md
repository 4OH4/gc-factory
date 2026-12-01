# 0036: Every infrastructure file is Tier C

- **Status:** Accepted
- **Date:** 2026-11-30
- **Related:** supersedes the infrastructure part of [0003](0003-risk-tiers-from-the-diff-and-the-merge-gate.md); [0009](0009-cloud-resources-in-a-limited-scope.md), [0016](0016-cost-of-failure.md); task T30; [the simplicity review](../PROJECT_NARRATIVE.md#2026-11-30-a-simplicity-review-and-phases-4-and-5); case study: [Terraform rules](../case-studies/news-bot.md#terraform-rules)

## Context

Record 0003 made risky infrastructure changes Tier C and left the rest to the delivery manager. The plugin carried that over as the `[tiers.infra]` rules: about 115 lines of patterns that read each Terraform diff, context lines included, for access rules, billing, delete and retention rules, protection settings and the removal of a data store, with a configurable list of Google Cloud, AWS and Azure resource types that hold data. Everything those patterns didn't catch was Tier B.

The patterns came from one project on one cloud. Each gap a review found there became another pattern, because a one-line change often shows its risk only through lines that didn't change: `member = "allUsers"` is an access change only inside an access resource, and a shorter retention default names retention only on a context line. A project on another provider, or using resource types the list doesn't name, gets weaker protection without knowing it. The simplicity review on 2026-11-30 asked whether this machinery earns its place in a plugin meant to cover what most projects need, and the owner decided it doesn't.

## Decision

We will make every file matching `[tiers.infra] paths` (by default `infra/*`, `*.tf`, `*.tfvars` and `*.tf.json`) Tier C, whatever its diff, including a file moved out of one of those paths. The pattern rules, the `store_resources` list and the `enabled` switch go; `paths` stays, as a plain addition to the Tier C list. A config that still sets a removed key is refused, with a message that names it as removed and says to delete the line, so an old setting can't be silently ignored.

Infrastructure as code stays part of the method; agents still write it. Only the merge moves to the human.

This reverses record 0009's position that cloud changes shouldn't wait for the human, for the files in `[tiers.infra] paths`: agents still apply them inside the limited scope, but only after the owner has merged them.

Alternatives considered: keeping the patterns and adding other providers (more rules that fail quietly when wrong, and no end to the list); keeping the patterns off by default (a project would then get Tier B for every infrastructure change unless it turned them on, which is looser); making infrastructure files Tier B (agents would merge access and billing changes).

## Consequences

- The rule is stricter than before: every infrastructure change waits for the owner, where most used to be agent-merged.
- The gate no longer depends on reading any cloud provider's syntax, so a project on any provider gets the same protection.
- A project whose infrastructure changes often will send the owner more merges. If that swamps the owner, finer rules can come back (`docs/DEFERRED_WORK.md`).
- A project that wants an infrastructure folder treated differently changes `paths`, which is a Tier C change to its config.
