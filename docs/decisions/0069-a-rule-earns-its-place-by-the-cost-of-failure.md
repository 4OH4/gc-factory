# 0069: A rule earns its place by the cost of the failure it prevents

- **Status:** Accepted
- **Date:** 2026-12-20
- **Related:** [0016](0016-cost-of-failure.md) (cost of failure), [0020](0020-briefs-are-complete-by-themselves.md) (briefs are complete by themselves), [0070](0070-the-lead-waives-a-process-step-itself.md); task #89 (recommendation 2), task #374, the rules review in task #373; [`docs/GOALS_AND_JUDGEMENT_PROPOSAL.md`](../GOALS_AND_JUDGEMENT_PROPOSAL.md)

## Context

Agents working in a project get detailed rules from the plugin but almost no statement of what the rules are for. The point of using agents rather than hard code is that they bring judgement and flexibility. Much of the detail in the briefs guards against extreme agent behaviour that is unlikely in practice, and its cost is a more rigid process. A review of the briefs and skills on 2026-12-05 (`docs/GOALS_AND_JUDGEMENT_PROPOSAL.md`) found that the roles that make judgement calls are not told what the method is for, that a step could be waived only with the owner in the chat, and that rules written after incidents had replaced judgement in places.

There was no test for whether a proposed rule should exist at all. Record 0016 says how much a problem matters, and record 0020 keeps the reasons for rules in the method document and only the rules in the briefs. Neither says when a rule is worth adding.

## Decision

The owner agreed this principle on 2026-12-05, in this wording:

> Agents are trusted with judgement. A rule earns its place when the failure it prevents is one the cost-of-failure statement says matters, or can't be undone. Such a rule is enforced by a script or setting where possible. Elsewhere, a brief states the purpose and leaves the call to the agent, who records it. No rule is added for an unlikely extreme behaviour whose cost would be cheap.

## Why

- The cost-of-failure statement (record 0016) already says which failures matter in a project. Tying rules to it puts effort where it matters and nowhere else.
- A rule enforced by a script or setting holds whatever an agent reads; a rule in a brief costs context on every dispatch and is applied literally when its purpose is missing.
- It narrows record 0020's rules-only stance for briefs: where a script or setting can't enforce a rule, the brief gives its purpose and leaves the call to the agent, instead of a rule to apply literally.

## Consequences

- The Phase 6 rules review (task #373) applies it to the existing briefs, skills and checks, as its yardstick for what to keep, enforce or cut.
- A PR that adds a rule says which failure the rule prevents and how the cost-of-failure statement classes it (matters, can't be undone, or cheap). This gives a reviewer the test for whether a proposed rule earns its place.
- Record 0070 is its first application: the lead waives a process step itself, because a skipped step is reversible and visible at the milestone.
- To undo: supersede this record; rules already cut under it are restored by their own PRs.
