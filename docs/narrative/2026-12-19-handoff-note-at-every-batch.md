## 2026-12-19: The handoff note is rewritten at every batch start and close

The lead used to rewrite its handoff note only at a checkpoint, decided by `gc-factory lead context` from the size of Claude Code's session transcript. Between checkpoints the note went stale, and it grew into about 600 words of history that the Phase Log already holds.

On 2026-12-19 the owner decided to make the note simple and always current. The lead now rewrites it at every batch start and close, as a statement of the work in flight of at most 250 words, with no history. The counter, the command, `[limits] checkpoint_tokens` (now a refused removed key) and the restart suggestion are gone, and one undocumented dependency, the transcript format, no longer serves the lead. The compaction hooks stay.

Decision record: [0066](decisions/0066-handoff-note-at-every-batch.md), which supersedes the checkpoint in [0019](decisions/0019-lead-context-checkpoint-and-compaction-hook.md).
