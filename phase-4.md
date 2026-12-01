# Phase 4 log

## What's new

- **Batch 1** (2026-11-30, about 1 hour 15 minutes): three PRs merged by agents, one held for the owner.
  - PR #12 (Tier A): T25, the second evaluation fixture, is on hold (`blocked`), through housekeeping task T36.
  - PR #13 (Tier B): T35, the Phase 5 investigation, in `docs/PHASE_5_FINDINGS.md`, with five proposed tasks (T-A to T-E).
  - PR #15 (Tier B): T30. Every infrastructure file is Tier C, and the CI rule is one list: named checks must pass, and every other reported check must pass too. Records 0036 and 0037.
  - PR #14 (Tier C, draft, `hold`): the first of three parts split out of T28 (task status worked out from GitHub). Held while the owner chooses between one oversized PR and further splitting.
- **Batch 2** (2026-12-01, about 1 hour): T28 as one PR over the size limit, by the owner's decision.
  - PR #16 (Tier A, merged): follow-up tasks T39 (the gate reads every check run and commit status), T40 (infrastructure paths: Terraform and `infra/` by default, other tools by config, per the owner's correction), T41 (closing keywords only in the PR header; review patterns).
  - PR #17 (Tier C, ready, waiting for the owner): T28, task status worked out from GitHub, no Project board. 815 source and 1,853 total lines; the gate's size refusal is expected. Record 0035 supersedes 0031.
  - PR #14 closed in favour of PR #17.
- **Batch 3** (2026-12-01, about 15 minutes of agent time): three PRs merged by agents, no rework.
  - PR #19 (Tier A): T45, the architect's backlog update: adds T43 (task status and the PR queue count only the owner's account) and T44 (a task shows In progress as soon as its branch exists), and edits T21, T22, T34 and T41.
  - PR #20 (Tier A, high risk): T39. The merge gate and `tier queue` read every page of check runs and every commit status; a name reported both ways keeps the worse state.
  - PR #21 (Tier B): T41. Closing keywords only in the PR header line, in the method template, the PR template, four briefs and lead-milestone; eight new REVIEW.md lines.
- The design step was skipped by the owner's agreement: PR #10's plan section and the backlog entries serve as Phase 4's design.

## Decisions to confirm

- PR #13: the Phase 5 findings come from the installed Claude Code's own text (2.1.333), not a documentation read, because agents make no outbound requests. The throwaway-plugin spike is left to T-A.
- PR #15: a skipped CI job blocks the merge, named or not. Undo: treat an unnamed `skipped` check as absent in `check_failures` and `ci_state`.
- PR #15: records 0036 and 0037 Accepted; 0003 and 0030 carry status lines saying which part each supersedes.
- PR #15: removed config keys are refused with a "removed key" message. This repo's `.factory/config.toml` and the eval fixture's config still set them, so the upgrade PR at the next pin refresh must drop them.
- PR #17: one-off size waiver for T28 (owner's decision, 2026-12-01). Splitting a removal broke rule 3 at every cut, and every part was Tier C anyway.
- PR #17: an old `[github]` config section is refused, not warned about, matching T30's removed keys. Undo: `git revert a52f445`.
- PR #17: a `blocked` task is never Ready, in both modes; the method, the CLAUDE.md template, ARCHITECTURE.md and the extraction map say so.
- PR #17: record 0035 Accepted, superseding 0031.
- PR #16 (architect): T39 counts commit statuses with the worse state winning, so a failing optional status blocks the merge; T40's config template stops copying the default list; T41 is brief text only, no gate check.
- PR #12 (lead): T25 shows Done on the board because the merge commit says "Closes T25"; left as is (cost of failure: cheap, the task is on hold).
- PR #20: `gh.api` joins pages only when every page is a list, and otherwise returns the pages as they came (no GitHub endpoint mixes them). Undo: change that one test in `scripts/gc_factory/gh.py`.
- PR #21: no narrative entry, because the design didn't change. Undo: add one.
- PR #19: six entries in its PR header, all checked accurate by the reviewer.
- Owner (chat, 2026-12-01): agents may create this repo's labels and the Phase 4 and Phase 5 milestones for T22. T22 runs alone after batch 3.

## Friction

- **Rework rounds on documents (5, PRs #16 and #17).** PR #16 took three rounds (the owner's T40 correction, dependency and risk fields, stale PR text); PR #17 two, both stale extraction-map text. One worker reported updating a PR body when it hadn't; a reviewer caught it.
- **Splitting a large change (3 occurrences, PR #14).** Each cut of T28 left main inconsistent in a new way: briefs calling removed commands, then no route to Ready in `github` mode. The template edits made every part Tier C, so the split saved the owner no merges.
- **Closing keywords (2, PRs #12 and #12's merge).** The gate needs a closing line and the board counts that task Done, so a status change needs a housekeeping task; and `tier merge` copies every "Closes T<n>" in the body, including prose.
- **Second review skipped for a docs-only rework (1, PR #13).** The method exempts only test-only reworks. Accepted after the fact as cheap.
- **Harness refusals (many, every agent, including batch 3's delivery manager, a reviewer and the T39 worker).** Compound commands, heredocs joined to git, gh or uv, process substitution, `HOME=...` prefixes and force-pushes were refused; agents re-ran steps one at a time. Worktrees holding untracked files can't be removed by agents or the lead.
- **`gc-factory phase` reports Phase 3 (1, lead).** It treats only "done" as finished, not "paused", so log commands need `--phase 4`.
- **Pinned copy lags the plugin (3, PRs #15 to #17).** Worktrees' own `bin/gc-factory` refuses this repo's config (T30's removed keys); reviewers used the pinned copy.
- **Worker started on a stale commit (1, PR #17).** Its commit landed on the wrong branch; it reset and re-pushed.
- **`tier classify` prints no size (1).** Workers measured size by hand.
- **Test author outside its scope (1, T39).** It changed a fake in `tests/test_board_status.py`, mechanically; the delivery manager allowed it.
- **Wrong tier in a PR header (1, PR #20).** The worker wrote Tier B, then corrected it to Tier A.
- **Stale overlap paragraphs (2, T39 and T41).** Both called the T28 branch unmerged after PR #17 merged; workers ignored them on the lead's instruction.
- **No outbound network for agents (1, T35).** Documentation pages couldn't be read.

## Proposed process changes

- Count removed lines at a lower weight in the size limit, or let a PR that is mostly deletions through as one. Reviewing a deletion costs less than reviewing new code, and splitting a removal produced three defects.
- Settle whether a docs-only rework needs a second review (PRs #13 and #17 skipped one).
- `tier classify` prints the counted size against the limit.
- `gc-factory phase` skips a paused phase.

## Follow-ups

- Closing keywords only in the PR header line, and the batch 1 review patterns: task T41.
- The gate reads every check run and commit status: task T39.
- Infrastructure paths, Terraform by default: task T40.
- PR #15's cheap notes: placed in T39 and T40, or dropped with reasons (dead `config._merge` branch; method version bump at phase end; this repo's docs/AUTOMATION.md §6 follows the pin refresh). Recorded in T42's notes.
- Batch 2 follow-ups: written as T43 and T44 and folded into T21, T22, T34 and T41 in PR #19 (done). They were: status from GitHub counts only the owner's PRs (matters: trust rule); a task being built shows Ready until its branch is pushed; T34 drops the `gh project` allow rules; T22 drops `[github]` and T30's removed keys from this repo's config and checks T25; the eval fixture's board mentions; surviving mutations in PR #17; three more REVIEW.md lines for T41.
- Phase 5 tasks T-A to T-E: add to the backlog after the owner reads the findings. Undecided.
- T27 (Ruff reformat): last, alone, after the logic tasks.
- Leftover worktrees (agent-afd8fbb7854993cda, agent-a36b6fadd510c7549, agent-a73d96d00a02b2027 and others): owner to remove.
- Batch 3 reviewers' notes, to be written as tasks or folded into tasks by the architect after T22 moves tracking to issues (undecided until then):
  - matters (trust rule): T34's new `status` command would list other accounts' PRs; T43 doesn't say a `Depends on` naming another account's closed issue never counts.
  - matters: T43's Context has a closing keyword followed by `#12`, which a worker copying the Context into a PR body would carry in github mode.
  - cheap: `templates/github/workflows/claude.yml` may leave a skipped result on a PR's head commit, which the gate blocks; PR #20's three surviving mutations; `docs/EXTRACTION_MAP.md` item 8 still says "every check run"; `task show` fails for a task added after the branch was cut; T44 doesn't cover an agent that stops before committing; T43's overlap paragraph omits T29; T21's note overstates two fixture files; T41-era wording gaps (keyword definition missing from architect and lead-milestone, a blank line splitting REVIEW.md's Gates list, §5.6 silent on commit messages); this repo's `.github/pull_request_template.md` lacks the new comment (Tier C).
  - two REVIEW.md patterns: moving a step earlier in a brief changes what each stop path leaves behind; a rule forbidding text must be checked against steps that copy text word for word.
- T22 (move to GitHub issues): next, alone; the owner merges it (Tier C).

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

### 2026-12-01 00:50 UTC

PR #17 (T28) merged by the owner. Lead opened PR #18, the upgrade PR for the pin refresh (decision record 0034): drops [github], [checks] conditional and [tiers.infra] enabled from this repo's config, runs gc-factory upgrade for docs/AUTOMATION.md and CLAUDE.md. Prepared by the lead directly, without an independent review, because it is mechanical and Tier C (the owner reviews it). Friction: the gate needs a closing task, so an upgrade PR with no task can only be merged by the owner (fine for Tier C).

### 2026-12-01 00:51 UTC

Owner merged PR #18 and refreshed the pin to 72c4059 (2026-12-01). The pinned gc-factory reads this repo's config, and board show now works status out from GitHub: Ready are T27, T34, T39, T41.

### 2026-12-01 00:56 UTC

Architect opened PR #19 (Tier A, docs/BACKLOG.md only, closes housekeeping T45): T43 (status and PR queue count only the owner's account; also hides other accounts' issue and PR titles; depends on T28, T39; high risk), T44 (push the task branch as soon as it is created; depends on T41); edits to T34 (drop gh project allow rules; the owner removes the matching lines from this repo's .claude/settings.json), T22 (T25 moves as an open issue labelled blocked; config now a check), T21 (what the eval rework must update), T41 (eight REVIEW.md lines). Confirm later in its header: T43 widened to titles; commands stop with no owner login; T43 leaves templates/CLAUDE.md alone to stay Tier B; dependencies added to keep files apart; eval note in T21, not T29. T39 and T40's overlap paragraphs still call the T28 branch unmerged.

### 2026-12-01 00:58 UTC

Batch 3 started: carried PR #19 (T45, backlog follow-ups), T39 (gate reads every check run and status), T41 (closing keywords only in the PR header; review patterns; starts after #19 merges because #19 edits T41). T34 waits for the next batch: it shares agents/delivery-manager.md with T41 and docs/CONFIGURATION.md with T39. T27 (Ruff reformat) stays last, alone.

### 2026-12-01 01:00 UTC

Owner confirmed in chat (2026-12-01 ~01:05 UTC): agents may create this repo's labels and the Phase 4 and Phase 5 milestones for T22 (move to GitHub issues). This settles T22's needs-human question. Lead plan: T22 runs alone once batch 3 has closed and PR #19 has merged, so no PR is open with a 'Closes T<n>' line when the task IDs become issue numbers, and docs/BACKLOG.md isn't deleted under an open edit. The task message carries the confirmation, since T22's entry still says needs-human and the move deletes the file.
