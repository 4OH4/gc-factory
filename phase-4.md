# Phase 4 log

## What's new

- **Batch 1** (2026-11-30, about 1 hour 15 minutes): three PRs merged by agents, one held for the owner.
  - PR #12 (Tier A): T25, the second evaluation fixture, is on hold (`blocked`), through housekeeping task T36.
  - PR #13 (Tier B): T35, the Phase 5 investigation, in `docs/PHASE_5_FINDINGS.md`, with five proposed tasks (T-A to T-E).
  - PR #15 (Tier B): T30. Every infrastructure file is Tier C, and the CI rule is one list: named checks must pass, and every other reported check must pass too. Records 0036 and 0037.
  - PR #14 (Tier C, draft, `hold`): the first of three parts split out of T28 (task status worked out from GitHub). Held while the owner chooses between one oversized PR and further splitting.
- The design step was skipped by the owner's agreement: PR #10's plan section and the backlog entries serve as Phase 4's design.

## Decisions to confirm

- PR #13: the Phase 5 findings come from the installed Claude Code's own text (2.1.333), not a documentation read, because agents make no outbound requests. The throwaway-plugin spike is left to T-A.
- PR #15: a skipped CI job blocks the merge, named or not. Undo: treat an unnamed `skipped` check as absent in `check_failures` and `ci_state`.
- PR #15: records 0036 and 0037 Accepted; 0003 and 0030 carry status lines saying which part each supersedes.
- PR #15: removed config keys are refused with a "removed key" message. This repo's `.factory/config.toml` and the eval fixture's config still set them, so the upgrade PR at the next pin refresh must drop them.
- T28 split (lead): no change to the size limit without the owner. Referred to the owner on 2026-12-01: one oversized T28 PR, or carry on splitting.
- PR #12 (lead): T25 shows Done on the board because the merge commit says "Closes T25"; left as is (cost of failure: cheap, the task is on hold).

## Friction

- **Splitting a large change (3 occurrences, PR #14).** Each cut of T28 left main inconsistent in a new way: briefs calling removed commands, then no route to Ready in `github` mode. The template edits made every part Tier C, so the split saved the owner no merges.
- **Closing keywords (2, PRs #12 and #12's merge).** The gate needs a closing line and the board counts that task Done, so a status change needs a housekeeping task; and `tier merge` copies every "Closes T<n>" in the body, including prose.
- **Second review skipped for a docs-only rework (1, PR #13).** The method exempts only test-only reworks. Accepted after the fact as cheap.
- **Harness refusals (many, every agent).** Compound commands, heredocs joined to git, gh or uv, process substitution, `HOME=...` prefixes and force-pushes were refused; agents re-ran steps one at a time. Worktrees holding untracked files can't be removed by agents or the lead.
- **`gc-factory phase` reports Phase 3 (1, lead).** It treats only "done" as finished, not "paused", so log commands need `--phase 4`.
- **Pinned copy lags the plugin (1, PR #15).** The branch's own `bin/gc-factory` refuses this repo's config; reviewers used the pinned one.
- **`tier classify` prints no size (1).** Workers measured size by hand.
- **No outbound network for agents (1, T35).** Documentation pages couldn't be read.

## Proposed process changes

- Count removed lines at a lower weight in the size limit, or let a PR that is mostly deletions through as one. Reviewing a deletion costs less than reviewing new code, and splitting a removal produced three defects.
- Settle whether a docs-only rework needs a second review.
- `tier classify` prints the counted size against the limit.
- `gc-factory phase` skips a paused phase.

## Follow-ups

- Briefs: write closing keywords only in the PR header line (GitHub closes any issue named after one anywhere in the body). Undecided: small task.
- `docs/REVIEW.md` lines: a design built on a tool's reference carries over its hard limits (PR #13); a PR that changes a task's status without finishing it doesn't close it (PR #12); a split change leaves main coherent at every merge and checks every tracking mode (PR #14); a gate rule stricter than GitHub's handling of a check state needs a test and docs (PR #15); a refused removed key must say how to fix it (PR #15). Undecided: small task.
- PR #15 notes: `fetch_checks` reads only the first 100 check runs and ignores commit statuses (a failing check reported as a status wouldn't block); default infrastructure paths miss `*.tofu`, `*.hcl`, CloudFormation, CDK and Pulumi outside `infra/`; CONFIGURATION.md wording on push-only workflows reporting `skipped`; a `skipped` case in the `ci_state` tests; record 0009 status line; method template version still 0.1.0; dead branch in `config._merge`; the config template copies default `paths` into each project; this repo's docs/AUTOMATION.md §6 still lists infrastructure as decide-and-record. Undecided: the first two matter (gate could let something through), the rest cheap.
- Phase 5 tasks T-A to T-E: add to the backlog after the owner reads the findings. Undecided.
- T28: one oversized PR or carry on splitting. Waiting for the owner.
- T27 (Ruff reformat): held until T28 lands, so T28 doesn't rebase through a reformat. Carried to the next batch.
- Leftover worktrees (agent-afd8fbb7854993cda, agent-a36b6fadd510c7549 and others): owner to remove.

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

### 2026-12-01 00:23 UTC

Owner decided in chat (2026-12-01 00:2x UTC): T28 goes as one PR over the size limit, built from branch task-T28-status-from-github; a one-off waiver, the limit itself unchanged. PR #14 (T37, the first split part) closed in its favour; T37 and T38 are not used.

### 2026-12-01 00:28 UTC

Architect wrote batch 1's follow-ups as T39 (gate reads every check run and commit status, high risk), T40 (default infrastructure paths cover common tools), T41 (closing keywords only in the PR header; five REVIEW.md lines), in PR #16 (closes housekeeping T42), handed to batch 2's delivery manager as an orphan. T39 to T41 wait for T28 to merge (shared files). Confirm later from the architect: T40's list of twelve patterns adds *.bicep, and *.hcl makes Terraform provider-lock upgrades Tier C (accepted as rare and cheap); T40's config template stops copying the default list, so new projects follow the plugin's default; T39's commit statuses take the worse state, so a failing optional status blocks the merge; T41 is brief text only, no gate check (a wrongly closed task is cheap to reopen). Left out with reasons: dead true/false branch in config._merge (removing it breaks future boolean keys); method template version bump (raise once at phase end, with a rule); this repo's docs/AUTOMATION.md §6 (follows the template at the pin refresh).

### 2026-12-01 00:35 UTC

Owner correction in chat (2026-12-01): the default infrastructure paths keep to the tools he named (Terraform, and infra/); no OpenTofu, HCL, Bicep, Pulumi or CDK defaults. Other tools go in a project's own [tiers.infra] paths. T40 reworked in PR #16 to match.
