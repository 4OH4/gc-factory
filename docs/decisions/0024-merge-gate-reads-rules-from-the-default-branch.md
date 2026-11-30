# 0024: The merge gate reads its rules from the default branch

- **Status:** Proposed (taken on the owner's behalf during extraction; Accepted once the owner merges it)
- **Date:** 2026-11-29
- **Related:** [0003](0003-risk-tiers-from-the-diff-and-the-merge-gate.md), [0023](0023-config-in-factory-config-toml.md), [0025](0025-plugin-code-protected-outside-the-repo.md); [extraction map: decisions made on the owner's behalf](../EXTRACTION_MAP.md#decisions-made-on-the-owners-behalf); [`scripts/gc_factory/config.py`](../../scripts/gc_factory/config.py)

## Context

In the source project the tier rules were code in the merge gate's script, and the script itself was Tier C, so a PR couldn't change the rules that judged it without the human. In the plugin, the rules are config in the target repo ([0023](0023-config-in-factory-config-toml.md)). A branch could carry a looser copy of the config, and a gate that read the working tree would then judge the PR by the PR's own rules. That would break the principle that agents can't loosen their own limits. The owner was not available, so this was decided on the owner's behalf during extraction.

## Decision

`gc-factory tier` reads `.factory/config.toml` from the remote default branch (`origin/<default branch>`), not from the working tree. It falls back to the working tree only when the remote branch has no config yet, as in a new repo, and says so.

A change to the config is Tier C, so it reaches the default branch only through the human's merge, and only then does the gate use it.

## Consequences

- A PR is always judged by rules the human has merged.
- A PR that changes the config is judged by the old rules until it merges. That is intended.
- In a new repo, before the config is on the default branch, the gate uses the working tree's copy and warns. The human's first merge of the config closes that gap.
- Tier rules stay a safety net against mistakes, not a security boundary: an agent with the owner's credentials could still act outside the gate, which is what the permission rules and the human's review guard against.
