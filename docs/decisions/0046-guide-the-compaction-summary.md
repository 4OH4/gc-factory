# 0046: A PreCompact hook guides the compaction summary and never blocks

- **Status:** Accepted
- **Date:** 2026-12-05
- **Related:** adds to [0019](0019-lead-context-checkpoint-and-compaction-hook.md); [0027](0027-hook-in-the-plugin-permissions-as-a-snippet.md); task 137; [`hooks/hooks.json`](../../hooks/hooks.json); [`docs/LEAD_CONTEXT.md`](../LEAD_CONTEXT.md)

## Context

Record 0019 copes with compaction after the fact: a `SessionStart` hook sends the lead back to its handoff note, the Phase Log and GitHub. That works only if the handoff note is current. When compaction lands in the middle of a batch, anything the lead learned since it last wrote the note (decisions, questions from agents it hasn't answered, PRs waiting on it) is known only to the conversation, and a summary written without guidance may drop it. Recovery from mid-batch compaction is the main thing still unproven.

Claude Code runs a `PreCompact` hook just before compaction. When it succeeds, what it prints goes to the model that writes the summary, as instructions (up to 10,000 characters), and is not added to the conversation. A `PreCompact` hook can also block compaction, with exit code 2 or a block decision.

## Decision

Add a `PreCompact` hook, with no matcher so it covers automatic compaction and `/compact`. It prints one block of plain text and exits 0. The text says that if the conversation ran `/gc-factory:lead-start`, the summary must keep the phase and batch in progress, each running delivery manager and its batch, unanswered questions from agents, scheduled checks and any usage pause with its reset time, PRs waiting on the lead, and decisions made since the handoff note was last written; otherwise it summarises as usual. The condition is in the text, not in a marker file, for the reason given in 0019. The `SessionStart` hook is unchanged, and the lead still checks the summary against its records and GitHub, which remain the source of truth.

The hook never blocks and never prints JSON. Claude Code doesn't retry a blocked compaction: a routine one is skipped and the context keeps growing, and one recovering from the context limit makes the current request fail. Either would stop unattended work. A test enforces this.

## Options weighed

- **Guide the summary only (chosen).** Cheap, reversible, and it can't stop work. It is still a model writing the summary, so it may leave things out.
- **Also block compaction until a checkpoint is written (rejected).** A shell command can't write the handoff note, which needs the lead's judgement. Blocking isn't retried, so work would stop.
- **No change (rejected).** Mid-batch recovery would rest on an unguided summary.

## Consequences

- The hook doesn't log compaction events. That would need a network call inside a hook, and the documentation doesn't say whether Claude Code waits for a `PreCompact` hook to finish.
- The change reaches a project only when the owner updates the plugin there, and applies to sessions started after that.
- Whether the guided summary really keeps the open work is tested by running `/compact` mid-batch and comparing the summary with the handoff note (`docs/LEAD_CONTEXT.md`, "To test it").

**Confirm later:** the wording of the hook's text, and whether guiding the summary is enough, are the owner's to review at the milestone. To undo it, remove the `PreCompact` entry from `hooks/hooks.json`; nothing else depends on it.
