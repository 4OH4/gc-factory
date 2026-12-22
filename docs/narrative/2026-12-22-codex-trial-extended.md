## 2026-12-22: the Codex trial extends to first drafts

Codex reviewed four merged PRs (#505, #512, #514 and #515) and found nothing. Claude's reviews had already cleared all four, so the result says little about how well Codex finds defects. The owner decided to finish the trial with PR #513 and then extend it: ask Codex to review ahead of Claude, and keep its comments away from Claude's agents.

The design ([phases/phase-7.md](phases/phase-7.md)) puts the extension in one operating note in this repository (#523). The worker posts the request just before it hands over, because the batch workflow starts Claude's review straight after, sooner than the lead could act. Nothing waits for the answer. The note also says that a comment that is exactly the request isn't the owner's, and that no agent reads what Codex writes. Nothing goes into the plugin, so no release is needed.

It runs on up to fifteen `feat` and `fix` PRs in the next phase, because Phase 7 has none left, and Phase 7's milestone doesn't wait for it. One read-only agent then compares the two reviewers' findings for the owner (#522). Whether Codex's findings may ever reach Claude's reviews stays the owner's decision.
