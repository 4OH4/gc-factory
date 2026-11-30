# Phase 4 log

## What's new

## Decisions to confirm

## Friction

## Proposed process changes

## Follow-ups

## Notes

### 2026-11-30 23:14 UTC

Owner agreed in chat (2026-11-30): skip the architect's phase-4.md design step; PR #10's plan section and the backlog entries T22, T27-T34 serve as the design. Phase 4 is the working phase while Phase 3 stays paused.

### 2026-11-30 23:14 UTC

Owner agreed in chat (2026-11-30): set T25 (second eval fixture) from triage to on hold, so it stops appearing as a new request; small PR in batch 1.

### 2026-11-30 23:14 UTC

Friction (lead): gc-factory phase reports Phase 3 because it treats only 'done' as finished, not 'paused'; log commands default to Phase 3 and need --phase 4.

### 2026-11-30 23:14 UTC

Batch 1 plan: T28 and T35 in parallel; T30 after T28 merges (both touch config.py, templates/docs/AUTOMATION.md, templates/factory/config.toml, docs/CONFIGURATION.md, docs/DEFERRED_WORK.md); T25 status change. T27 (Ruff reformat of every Python file) waits for batch 2 so logic PRs don't rebase through a reformat.

### 2026-11-30 23:18 UTC

Friction (PR #12): in backlog mode the gate requires 'Closes T<n>' and the board then counts that task Done for good, so a PR can't change a task's status without closing it. T25 rework: PR #12 adds housekeeping task T36 and closes it instead; T25 set to blocked. Goes away with T28/T29 (status from issues).

### 2026-11-30 23:21 UTC

PR #12 merged, but its merge commit says 'Closes T25' as well as 'Closes T36': the delivery manager wrote 'Closes T25' in the PR's prose, and tier merge copies every closing phrase in the body. The board now shows T25 as Done, though its status in docs/BACKLOG.md is blocked. Lead decision: leave it (T25 is on hold; T28/T29 change how Done is worked out), no board fix. Cost of failure: cheap (the board misreports a task that is on hold). Follow-up (undecided, likely a small brief task in batch 2): worker and delivery-manager briefs write closing keywords only in the PR header line, because in github mode GitHub closes any issue named after a closing keyword anywhere in the body.

### 2026-11-30 23:29 UTC

T28 came to 883 source lines and 1,939 total against the size limit of 400 and 1,500, mostly removed code. Lead decision: split into three PRs (T37 stop storing status; T38 read status over REST; T28 briefs, skills, docs, record 0035), each part adding and closing its own backlog entry, as T36 did. No oversized PR and no change to the limit (human-owned). Proposed process change for the milestone: count removed lines at a lower weight in the size limit, because reviewing a deletion costs less than reviewing new code. Cost of failure line: a script that refuses something it should allow is cheap.

### 2026-11-30 23:29 UTC

Friction: PR #13 (T35 findings) had six review defects, fixed by a worker in 4cf01ae; the delivery manager skipped a second review because the rework was docs-only. The method exempts only test-only reworks. Accepted after the fact as cheap (unclear wording in a document), but either the rule or the delivery manager's practice needs settling.

### 2026-11-30 23:29 UTC

Follow-ups from batch 1: REVIEW.md pattern (a design built on a tool's reference carries over that tool's hard limits; a workflow script has no shell access); Phase 5 proposed tasks T-A to T-E in docs/PHASE_5_FINDINGS.md need adding to the backlog after the owner reads the findings (tied to Claude Code 2.1.333); the findings come from the installed tool's own text, not a documentation read, because agents make no outbound requests. Friction: the harness refused compound git, sed and heredoc commands for several agents; the T35 worktree (only an untracked PR body file) couldn't be removed by the delivery manager or the lead.

### 2026-11-30 23:41 UTC

PR #14 (T37) review: Needs human item: merging part 1 alone would leave briefs and skills on main calling the removed board set/promote, breaking CLAUDE.md rule 3 (a rule changes in one PR across all its homes) until part 3. Lead decision: rule 3 is hard, so no gap accepted; PR #14 reworked to remove the set/promote steps from briefs, skills and templates in the same PR (.md files count only towards the total size), falling back to retired no-op commands if it doesn't fit. PR #14 also adds T38's entry and rewrites T28 as part 3. Lesson for splits: cut by rule, not by file type.

### 2026-11-30 23:50 UTC

PR #14's rework touches templates/CLAUDE.md and the eval fixture's CLAUDE.md, which are fixed Tier C, so the owner must merge it, and T38 and T28 part 3 likely will be Tier C too. Lead decision: T30 starts now rather than after T28 (its overlap with #14 is two files, in different sections); T38 and T28 part 3 leave batch 1 and wait for the owner's merge of #14. Friction: cutting T28 by rule puts the template edits in every part, so the split makes the owner a merger three times over; worth weighing at the milestone against the size limit's weight for deletions.

### 2026-11-30 23:58 UTC

PR #14 failed its second review: in github mode nothing moves a task to Ready or Done once board promote is gone, so the lead would see no Ready task (rule 3). Also: record 0031 reversed with no new record; T38 likely ~553 source lines, over the limit; T28 text tells the lead to delete the branch its sources live on. Third defect from splitting T28. Lead decision: hold #14 and refer the split-versus-one-PR choice to the owner, because every part is Tier C anyway, so splitting no longer saves owner merges. Recommendation: one oversized T28 PR with record 0035.
