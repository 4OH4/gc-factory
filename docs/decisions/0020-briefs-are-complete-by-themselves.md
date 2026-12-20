# 0020: The method document describes; the briefs are complete by themselves

- **Status:** Accepted; superseded in part by [0043](0043-options-go-in-config-and-commands-not-briefs.md); narrowed by [0069](0069-a-rule-earns-its-place-by-the-cost-of-failure.md)
- **Date:** 2026-11-01
- **Related:** [0005](0005-the-two-gear-model.md), [0019](0019-lead-context-checkpoint-and-compaction-hook.md); [case study: the lead's context](../case-studies/news-bot.md#the-leads-context); [`agents/`](../../agents/), [`skills/`](../../skills/)

## Context

`docs/AUTOMATION.md` explains the whole method and the reasons behind each rule. If agents had to read it to do their jobs, every agent would carry it in context: reading it cost the lead about 12k tokens a session on the first project. And if rules lived in two places, the method and the briefs would drift apart.

## Decision

`docs/AUTOMATION.md` describes what we expect to happen, and why. It is not the implementation: the agent briefs, the skills and the scripts are, and they are derived from it.

- No agent needs `docs/AUTOMATION.md` in context. Each brief and skill must be complete by itself, carrying every rule its role needs.
- A change to a rule in `docs/AUTOMATION.md` goes into the matching brief, skill or script in the same PR.
- What every agent needs (the cost of failure, the architecture rules, the day-to-day workflow) lives in `CLAUDE.md`, which every agent has in context.

## Consequences

- Agents carry only what their role needs, which saves context and usage.
- The same rule appears in more than one place, so a change touches the method and each brief that applies it. Reviewers check that they agree.
- `docs/AUTOMATION.md` is free to explain reasons at length, because no agent pays to read it.
