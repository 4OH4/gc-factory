## 2026-12-22: Phase 7 milestone and release 0.8.0

Phase 7, "Refinement and efficiency", is done ([milestone report](milestones/phase-7.md)). The three largest token costs were trimmed: the reviewer's reading, the step agents' starting context and the lead's instructions. None of the savings is measured yet, because the changes take effect only in the installed plugin. The report's PR therefore carries release 0.8.0, and the next phase measures each change and keeps or reverts it.

Codex reviewed five merged PRs and found nothing. Claude's reviews had already cleared them, so the owner extended the trial to first drafts.

The deferred entry on merging several PRs more efficiently is removed: the phase had no clash between PRs that shared a file, and the design set two as the most that would leave it not worth building. Risk entry 14 is added: an agent can raise the weekly usage threshold without the owner's word, which the owner accepted with PR #505 ([record 0078](decisions/0078-a-temporary-weekly-threshold-and-a-late-rise.md)).
