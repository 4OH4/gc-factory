# 0003: Risk tiers from the diff, and the merge gate

- **Status:** Accepted; the infrastructure part superseded by [0036](0036-every-infrastructure-file-is-tier-c.md); the Tier C list for early projects superseded in part by [0042](0042-early-project-tiers.md)
- **Date:** 2026-10-17
- **Related:** [0002](0002-independent-review-is-the-acceptance-gate.md), [0024](0024-merge-gate-reads-rules-from-the-default-branch.md), [0029](0029-milestone-reports-are-tier-c.md), [0030](0030-default-required-checks.md); case study: [the review bottleneck](../case-studies/news-bot.md#the-review-bottleneck), [the 25 tiered PRs](../case-studies/news-bot.md#the-25-tiered-prs), [four reviews of the rules PR](../case-studies/news-bot.md#four-reviews-of-the-rules-pr); [`scripts/gc_factory/tier.py`](../../scripts/gc_factory/tier.py); issues [67](https://github.com/4OH4/news-bot/issues/67) and [70](https://github.com/4OH4/news-bot/issues/70)

## Context

Human review time is scarce, so it should go where the risk is. On 2026-10-17 the first tiers let the lead merge a small set of low-risk PRs. They were drawn too narrowly: of 25 tiered PRs, only 3 were eligible, and the rest queued for the owner, held back by path rules rather than size or risk. On 2026-10-31 the tiers were redrawn into their current form. The same day, the files that define the checks, and the merge gate's own tests, became human-merged wherever they sit, because otherwise an agent could weaken lint, the tests or the gate without the human. One size limit replaced a set of per-feature conditions, and oversized PRs are split rather than sent to the human.

## Decision

A PR's tier comes from its diff, through `gc-factory tier classify`, so nobody's judgement decides their own level of scrutiny.

- **Tier A:** everything not in B or C. The delivery manager merges it.
- **Tier B (decide and record):** the plan, the architecture, `docs/REVIEW.md`, decision records, dependency manifests, test infrastructure and anything the project adds in config. The delivery manager merges it, with a `Confirm later` entry.
- **Tier C (human merges):** the factory's own files (`.factory/`, `.claude/`, `.github/`, `CLAUDE.md`, `.gitignore`, `docs/AUTOMATION.md`, `docs/PROJECT_CONCEPT.md`, `docs/milestones/`); the files that define the checks, by name in any folder; risky infrastructure changes (the optional `[tiers.infra]` rules); and any `needs-human` PR.

`gc-factory tier merge` is the only way agents merge. It refuses unless CI is green and the PR mergeable; there is no `hold` label, **Needs human:** item or unresolved **Defect:**; an independent review states its checks; a Delivery review says "Verdict: merge" for the head commit; a Tier B PR has a `Confirm later` entry; and any evaluation it triggers shows no drop in score. One size limit applies to every PR: 400 source lines and 1,500 in total. A larger one is split, one sub-task per part.

Tier rules are a safety net against mistakes, not a security boundary. The human can revert any merge, or add `hold` to stop one.

Alternatives considered: the human reviews everything (the bottleneck); agents judge their own risk (against "agents can't loosen their own limits").

## Consequences

- Re-run on the same 25 PRs, the redrawn rules would have allowed 19 agent merges and left 6 for the human.
- The path rules fail quietly when wrong, so rule code gets the closest review, and each gap found becomes a `docs/REVIEW.md` line.
- If agent-merged PRs fail more often than the measure allows, the rules tighten through a Tier C PR.
