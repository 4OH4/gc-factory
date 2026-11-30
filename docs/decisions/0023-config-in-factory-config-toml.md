# 0023: Project settings live in `.factory/config.toml`

- **Status:** Proposed (taken on the owner's behalf during extraction; Accepted once the owner merges it)
- **Date:** 2026-11-29
- **Related:** [0024](0024-merge-gate-reads-rules-from-the-default-branch.md), [0003](0003-risk-tiers-from-the-diff-and-the-merge-gate.md); [extraction map: decisions made on the owner's behalf](../EXTRACTION_MAP.md#decisions-made-on-the-owners-behalf); [`scripts/gc_factory/config.py`](../../scripts/gc_factory/config.py)

## Context

In the source project, every project-specific value was written into the scripts and briefs: the repo name, the owner's login, the board number, document paths, CI check names, path tables for the tiers, size limits, the evaluation step. A plugin used by many projects needs those values in one place per project, which the scripts read. The brief suggested `.factory/config.toml` or similar and asked for the choice to be justified. The owner was not available, so this was decided on the owner's behalf during extraction and is listed in the extraction map for review.

## Decision

Each project's settings live in one file, `.factory/config.toml`, in TOML. The scripts read it; the briefs call the scripts rather than naming values. A missing key falls back to a strict default, so a missing key never loosens a rule. The file is Tier C.

Why TOML: it allows comments, it is easy to read, and Python reads it with the standard library (`tomllib`, Python 3.11 or later), so the plugin needs no install step.

Why a `.factory/` folder: `.claude/` is the obvious home, but agents can't write there, so `factory-init` couldn't create the file. A separate folder keeps it out of `.claude/` and can later hold other factory files.

Alternatives considered: YAML (needs a third-party parser); JSON (no comments); a `[tool.gc-factory]` table in `pyproject.toml` (not every project is Python, and that file is one of the files that define the checks).

## Consequences

- One file says how the factory is set up in a project, and `gc-factory doctor` can check it.
- Requires Python 3.11 or later on the machine.
- Because the file is in the target repo, a branch could carry a looser copy; the merge gate therefore reads it from the default branch ([0024](0024-merge-gate-reads-rules-from-the-default-branch.md)).
