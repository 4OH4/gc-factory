## 2026-12-16: Every triage comment carries the heading

The lead's waiter ([0057](decisions/0057-the-lead-waits-on-a-local-poller.md)) skips a comment whose first line is an agent heading, because agents post as the owner's account. Its list now has four headings: `Independent review`, `Delivery review`, `Evaluation scores` and `Triage:` (the last added in PR #248). Only the architect's "became a task" comment began with `**Triage:**`, so its other comments on a triaged request (moved to a later phase, a `needs-human` question, closed) still woke the lead for a turn that found nothing to do.

The architect brief now says that every comment on a request it triages starts with `**Triage:**`, whatever the outcome, so a triage request wakes the lead once. This extends record 0057's list and reverses nothing, so there is no new record. The same PR corrects `docs/REVIEW.md` lines that described an unmerged check as present and adds four failure patterns from PRs #247, #249 and #251.
