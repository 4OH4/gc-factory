## 2026-12-17: Each batch runs as the batch workflow

The lead now runs every batch as a run of the batch workflow script, started with Claude Code's Workflow tool from its own session, and starts no delivery-manager session for a batch. The script takes each task through its stages in code, and calls the delivery manager only where a stage doesn't come back clean. The delivery manager's brief is now one judgement call: it reads one PR, settles what it can (review defects, failed merge checks, "For human review" items, the owner's comments) and answers with the next action. It went from about 2,600 words to about 1,200, and the messages that kept two batches apart (`Closing:`, `Not yours:`, `Yours now:`) are gone, because each run holds only its own items.

Escalations now reach the lead in the run's result, when the run ends, rather than mid-batch. A run stops when the lead's session ends, so a new session starts a new run with the open PRs and branches carried, instead of resuming the old one. Every rework after a review goes to a second review, even one of only test commits, because the script has no step that reads such a rework's diff as decision record 0061 asks.

The reasons, and what stays from the two-gear model, fixed batches and the rule on long tasks, are in [decision record 0063](decisions/0063-a-batch-runs-as-a-workflow-script.md).
