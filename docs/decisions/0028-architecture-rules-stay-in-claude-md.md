# 0028: Architecture rules stay in `CLAUDE.md`

- **Status:** Proposed (taken on the owner's behalf during extraction; Accepted once the owner merges it)
- **Date:** 2026-11-29
- **Related:** [0016](0016-cost-of-failure.md), [0020](0020-briefs-are-complete-by-themselves.md); [extraction map: `CLAUDE.md`](../EXTRACTION_MAP.md#claudemd-186-lines)

## Context

The documentation convention adds `docs/ARCHITECTURE.md`, which describes the functional blocks of the software. A project's architecture rules (for example "core code depends only on the interfaces in one module", or "contracts change only in their own PR") could move there, beside the blocks they govern. In the source project they lived in `CLAUDE.md`. The owner was not available, so this was decided on the owner's behalf during extraction.

## Decision

The architecture rules stay in `CLAUDE.md`. `docs/ARCHITECTURE.md` describes the blocks and links to the rules, rather than repeating them.

Two reasons. Every agent has `CLAUDE.md` in context, so no brief needs to carry the rules and no agent needs to read another file to find them. And `CLAUDE.md` is Tier C, so agents can't change a hard rule; `docs/ARCHITECTURE.md` is Tier B, where an agent could change it with only a `Confirm later` entry.

## Consequences

- Hard rules are always in view, and only the human can change them.
- `CLAUDE.md` grows with the rules; they need to stay short.
- A reader of `docs/ARCHITECTURE.md` follows a link to find the rules.
