# 0066: The lead rewrites its handoff note at every batch start and close

- **Status:** Accepted
- **Date:** 2026-12-19
- **Related:** [0019](0019-lead-context-checkpoint-and-compaction-hook.md) (its checkpoint is superseded; its compaction hooks stand), [0046](0046-guide-the-compaction-summary.md); [`docs/LEAD_CONTEXT.md`](../LEAD_CONTEXT.md); register entry CC-10 in [`docs/DEPENDENCY_ASSUMPTIONS.md`](../DEPENDENCY_ASSUMPTIONS.md)

## Context

Record 0019 had the lead run `gc-factory lead context` at each batch close. The command read Claude Code's newest session transcript, an undocumented file, added up the token counts and said `checkpoint:` past 150,000 tokens (or after three batches if it could not read the file). Only then did the lead rewrite its handoff note and tell the owner they could restart to save usage. In between, the note went stale, and it grew into a running history (about 600 words in this repo) that duplicated the Phase Log, which is the record.

## Decision

The lead rewrites the handoff note at every batch start and every batch close, after curating the Phase Log. The note is a statement of the work in flight now, at most 250 words, with absolute UTC dates and times and no history. What merged, what happened and why belong in the Phase Log.

`gc-factory lead context`, `scripts/gc_factory/context.py` and `[limits] checkpoint_tokens` go. A config that still sets the key is refused as a removed key, so a project learns of it and its config is not changed on upgrade. The restart suggestion goes too.

## Why

- A note that is cheaper to keep current than to time needs no counter. Writing 250 words twice a batch costs little; a script, a config key and a dependency on an undocumented file format to decide when to write it cost more.
- A short current note recovers a compacted or fresh session better than a long note that is sometimes stale.
- The restart suggestion is not needed: the waiter's idle exit already ends a quiet session, and a session with a run going must not end, because the run stops with it.
- The 250-word limit is a judgement (this repo's note ran to about 600 words, mostly history). To change it, change the number in `/gc-factory:lead-finish` step 4.

## Kept from 0019

The compaction hooks in `hooks/hooks.json` and the "After compaction" steps in `/gc-factory:lead-start` are unchanged.
