# 0029: Milestone reports are Tier C

- **Status:** Accepted; that reports are always Tier C superseded in part by [0041](0041-milestone-sign-off-can-be-turned-off.md): Tier B when `[milestones] sign_off` is `"none"`
- **Date:** 2026-11-29
- **Related:** [0003](0003-risk-tiers-from-the-diff-and-the-merge-gate.md), [0006](0006-milestone-reviews-with-a-working-demo.md), [0016](0016-cost-of-failure.md); [extraction map: tiers for the documents](../EXTRACTION_MAP.md#tiers-for-the-documents)

## Context

The brief proposed default tiers for the convention's documents and asked for them to be confirmed or adjusted. It put `CLAUDE.md`, `docs/AUTOMATION.md` and `docs/PROJECT_CONCEPT.md` in Tier C, and phase designs and the rest of `docs/` in Tier A, which would have included `docs/milestones/`. The owner was not available, so this was decided on the owner's behalf during extraction.

## Decision

`docs/milestones/` is Tier C, so the human merges every milestone report.

A milestone report is the human's sign-off on the phase ([0006](0006-milestone-reviews-with-a-working-demo.md)), and merging it also confirms the cost-of-failure statement for the next phase ([0016](0016-cost-of-failure.md)). If an agent could merge one, an agent could sign off its own phase and settle its own scrutiny. The source project already had it in Tier C.

## Consequences

- Sign-off is always the human's positive act.
- The rest of the default document tiers stand as the brief proposed.
