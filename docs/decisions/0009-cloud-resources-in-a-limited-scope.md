# 0009: Agents manage cloud resources inside a limited scope

- **Status:** Accepted; its position that infrastructure changes needn't wait for the human superseded by [0036](0036-every-infrastructure-file-is-tier-c.md)
- **Date:** 2026-10-31
- **Related:** [0003](0003-risk-tiers-from-the-diff-and-the-merge-gate.md), [0007](0007-decide-and-record-reversible-decisions.md); [case study: cloud scope](../case-studies/news-bot.md#cloud-scope); the first project's [ADR-0007](https://github.com/4OH4/news-bot/blob/main/docs/adr/0007-agent-infrastructure-scope.md) and [ADR-0008](https://github.com/4OH4/news-bot/blob/main/docs/adr/0008-development-scope-is-the-existing-project.md)

## Context

A phase that runs with little human input still needs cloud resources created, changed and destroyed during development. If every cloud change waited for the human, cloud work would stay the bottleneck the model removes. But a bill, a leaked secret or deleted data can't be reverted. Three related rules were settled the same day: `terraform apply` only after merge, no access to secret values, and read-only roles so that `apply` can refresh what it can't change. Production was put out of scope at the same time.

This is optional in the plugin: the template's "Cloud resources" section applies only to a project that has cloud resources.

## Decision

Agents may apply and destroy infrastructure, but only inside a limited development scope.

- **The human sets up the scope once:** the development account or project, a service account limited to it, and short-lived credentials by impersonation. No long-lived keys on disk. The human does the first apply, because it creates access-control members, budgets and secrets that the service account can't.
- **Review comes first.** Infrastructure arrives by PR, and agents apply only after it merges, from the up-to-date default branch.
- **Roles enforce the limits, not instructions.** Agents can't change access control, billing or budgets, or delete the project. The service account has no access to secret values; it has read-only roles (secret names and metadata, never values) so `apply` can refresh the resources it can't change. Permission deny rules are prefixes a reordered command can get past, so they are only a second line.
- **Spending:** budget alerts don't stop spending, so the scope also needs quotas and resource limits. Resources are labelled, and the milestone report lists what is still running.
- **Production is out of scope** until decided. It starts when at least one user is not also a developer, and agents stop and ask before that point.

## Consequences

- Agents can build and test cloud work end to end.
- The human no longer sees a plan before each development change; the roles, quotas and labels limit the damage instead.
- How strong the limit is depends on how the human sets the scope up. On the first project, using the existing project rather than a separate one gave the account a route to stored data and secrets, a risk the owner accepted on the record (see the case study).
