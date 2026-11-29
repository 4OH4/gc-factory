# 0030: With no checks named, every check must pass

- **Status:** Proposed (taken on the owner's behalf during extraction; Accepted once the owner merges it)
- **Date:** 2026-11-29
- **Related:** [0003](0003-risk-tiers-from-the-diff-and-the-merge-gate.md), [0023](0023-config-in-factory-config-toml.md); [extraction map: decisions made on the owner's behalf](../EXTRACTION_MAP.md#decisions-made-on-the-owners-behalf)

## Context

The merge gate refuses a PR unless CI is green. The source project named its required checks in the gate's code (lint, test and a Docker build), plus checks required only when present (Terraform and the client). A new project using the plugin may have no CI ruleset yet, or different check names. The gate needs a default that is safe before the project names its checks. The owner was not available, so this was decided on the owner's behalf during extraction.

## Decision

`[checks] required` and `[checks] conditional` in `.factory/config.toml` name the checks. With none named, every check run reported on the head commit must have passed, and there must be at least one. A project names its checks once it has a ruleset.

## Consequences

- A new project can't merge on zero checks, and a failing check of any name blocks the merge.
- A flaky or optional check blocks merges until the project names its required checks, or marks the optional one conditional.
- Naming checks is a Tier C config change, so the human decides which checks matter.
