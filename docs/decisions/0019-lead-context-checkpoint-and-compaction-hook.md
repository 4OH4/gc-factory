# 0019: The lead checkpoints at 150k tokens and carries on, with a compaction recovery hook

- **Status:** Superseded by [0066](0066-handoff-note-at-every-batch.md) in its checkpoint; the compaction hooks stand
- **Date:** 2026-11-01
- **Related:** [0013](0013-pace-against-usage-limits.md), [0015](0015-a-curated-phase-log.md), [0020](0020-briefs-are-complete-by-themselves.md), [0027](0027-hook-in-the-plugin-permissions-as-a-snippet.md); [case study: the lead's context](../case-studies/news-bot.md#the-leads-context); [`hooks/hooks.json`](../../hooks/hooks.json); [`scripts/gc_factory/context.py`](../../scripts/gc_factory/context.py)

## Context

The lead's context grows as a phase runs: on the first project, from 44k to 210k tokens over three batches, about 55k a batch, mostly its own work. Automatic compaction then summarises it at an unplanned moment, and a large context spends usage faster because every turn re-sends it. The lead can't clear or compact its own context, and neither can a timer: scheduled prompts reach the model as plain text, not as built-in commands. Stopping at a threshold would end unattended work after about three batches.

This is a working choice, not a settled answer; the open question is kept in the plugin's [`docs/LEAD_CONTEXT.md`](../LEAD_CONTEXT.md).

## Decision

- **Checkpoint and carry on.** At each batch close the lead runs `gc-factory context`. At 150k tokens (`[limits] checkpoint_tokens`), or after three batches if the size can't be read, it curates the Phase Log, rewrites its handoff note, tells the human they can restart to save usage, and starts the next batch. It also records each batch in the handoff note as it starts.
- **Recover after compaction.** A `SessionStart` hook with the `compact` matcher prints one line telling the session that ran `/lead-start` to follow that skill's "After compaction" section: read the handoff note and the Phase Log, then check running agents, scheduled checks and open PRs. The hook starts or stops nothing. `SessionStart` is used because `PostCompact` can't add to the context. The message is plain text for every session, because limiting it to the lead would need a marker file, and a broken marker would hide the message from the one session that needs it.
- **Agents don't depend on the lead's memory.** A delivery manager with an unanswered request sends it again.

Rejected: stopping at a threshold and waiting for the human (ends unattended work); restarting from outside the session (needs a spike, and reverses [0013](0013-pace-against-usage-limits.md)); leaving compaction unaided (nothing keeps the record fresh).

## Consequences

- Unattended work continues, and little depends on the compaction summary.
- The context stays large between compactions, which costs usage. Whether recovery works when compaction lands mid-batch is still unproven.
