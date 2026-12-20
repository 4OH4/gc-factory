# Phase 5 milestone report

**Settings in force:** none. `[limits] weekly_resume`, `[milestones] sign_off` and `[tiers] early_project` are all at their defaults (`false`, `owner`, `false`), so the owner signs off this report by merging it.

Phase 5, "Automate the loop", ran from 00:06 UTC on 15 December (after PR #214, Phase 4B's report) to 10:39 UTC on 20 December 2026 (PR #367), in batches 1 to 30 and five runs on 20 December. It set out to turn the delivery manager's batch loop, a 2,700-word brief a model followed through every step, into a script, and to stop the lead waking every 15 minutes whether or not anything had changed. The exit criterion asked for the phase's tasks to be merged, a batch of at least three tasks to run end to end as the batch workflow with no recurring check, a measure of orchestration tokens per merged PR (the tokens spent by the lead, the delivery manager and the workflow's step agents, weighted by price; lower is better) a third below Phase 4B's, and the tests and CI passing.

**Takeaways.** Everything in the exit criterion is met except the token target. Batches now run as the plugin's named workflow, `gc-factory:batch`; the delivery manager makes only judgement calls (its brief fell from 2,739 to 1,220 words); the lead waits on a local poller; and `gc-factory deliver` takes a reviewed PR through delivery in one command. Moving the owner's review of the code that enforces the limits from each PR to each release raised the share of plugin PRs that agents merged from 67% to 75% (53 of 71), still under the 80% target. For the first time, agent merges that later needed a behaviour fix are within target: 5 of 53 (9%), against at most 1 in 10. The plugin went from 0.3.0 to 0.6.0 in four releases.

**Caveats.** Orchestration tokens per merged PR were 703,325 over the first four workflow batches, above Phase 4B's 591,836, and 451,750 over batches 23 to 30, a quarter below it but above the target of about 394,600. Whether batches stay a workflow or move to a Python driver is carried to Phase 6's design. On 20 December the owner found the factory had become very risk averse and slow; a review of every rule is now part 1 of #88, Phase 6's first item. Four residual risks were accepted, so the known-risks document now lists twelve. PRs #365 and #368 merged after release 0.6.0, so the installed plugin doesn't carry them yet.

## Try it

1. Run `gc-factory pace`. It prints this repo's priority, parallel work, with up to two runs at once.
2. In your own terminal, run `gc-factory status --since <an hour ago> --wait --every 1 --idle-after 3m`. With nothing happening it prints `idle: nothing for 3m` and exits 4. Start it again and comment on this report's PR: it should exit within about a minute with an `owner:` line naming your comment.
3. Run `gc-factory lead context`. It should be refused as an unknown command: the lead's context counter is gone (#28).
4. At the next batch, `/gc-factory:lead-start` starts the batch workflow by name; `/workflows` shows each task's stage, and `CronList` shows no recurring status check.

What the drafting agent ran at 10:44 UTC on 20 December, from a checkout of `main` at 14cdd0c with the installed 0.6.0, against the demo in `docs/phases/phase-5.md`:

| Step | Result |
|---|---|
| 1. `gc-factory version` | `0.6.0` |
| 2. The poller in the owner's terminal | Not run (it is the owner's step). `gc-factory status --since 2026-12-20T10:14Z` printed PR #367 merged, five comments by the owner's account, and `open PRs: none from the owner` |
| 3. `gc-factory deliver <PR> --dry-run` | Not run: no reviewed PR was open (`gc-factory tier queue`: `no open PRs`) |
| 4 and 5. A batch run by the lead | Not run by the drafting agent. Evidence from the Phase Log: batch 19 (the exit batch, run `wf_f0084d37-e2f`) merged PRs #313, #315 and #317, and batch 20 merged PRs #321 to #325, each through the gate, with no escalation |
| 6. `tests/token_use.py` | See "Process measures": three windows measured |
| 7. `wc -w agents/delivery-manager.md` | 1,220 words, against 2,739 at the design |
| 8. `gc-factory pace` | `priority: parallel work (the default)`, `runs: up to 2 at once` |
| 9. `gc-factory lead context` | `invalid choice: 'context' (choose from 'start', 'finish', 'sync')`, exit 2 |
| Also | `gc-factory usage`: 34% of the 5-hour limit and 53% of the weekly limit used, `parallel: 10`; `gc-factory workflow path batch` prints the installed 0.6.0 script; `gc-factory doctor`: `healthy`; `uv run pytest -q`: 2,412 passed on `main`; on this report's branch one `test_tier_queue.py` age test failed once in a full run and passed alone |

**Untested by agents:** steps 2 to 5 in this session. The owner's own run tests step 2; the next batch tests steps 3 to 5 on 0.6.0.

## Goal check

| Part of the exit criterion | Evidence | Met? |
|---|---|---|
| The tasks are merged or closed by an investigation's result, except the parked #24 | The Phase 5 milestone has 148 closed issues and none open. #24 stays parked; #88 and #89 moved to Phase 6 by the owner's decision of 19 December | Yes |
| With the plugin updated to a release that carries #230, a batch of at least three tasks runs end to end as the batch workflow, each task merged, marked ready or escalated with its reason | Release 0.5.0 (PR #308) carried #230. Batch 19 merged three PRs (tasks 309, 311 and 316) and batch 20 four (tasks 320, 312, 318 and 324), each through `gc-factory tier merge`. Batch 25 marked two Tier C PRs ready for the owner (#342, #343) and merged one | Yes |
| The lead runs no recurring status check and is woken only by the poller, the workflow's end or the owner | From release 0.4.0 (16 December) the lead waited on `gc-factory status --wait`, and its sessions ended on the poller's idle exit (Phase Log, 17 to 20 December). `CronList` was not checked by the drafting agent | Yes, from the Phase Log |
| `tests/token_use.py` reports the batch's orchestration tokens per merged PR beside Phase 4B's batches 25 to 33, aiming for a third fewer | Reported: 703,325 over batches 19 to 22, and 451,750 over batches 23 to 30, against 591,836 and a target of about 394,600 | Reported; the target is not met |
| Tests and CI pass | 2,412 tests pass offline at 14cdd0c; CI (`lint`, `test`) passed on PR #367, the last merge | Yes |

## Decisions to confirm

Merging this report confirms every `Confirm later` entry from the phase that the owner hasn't already approved. The owner approved the entries on the 21 PRs the owner merged by merging them: #234, #239, #248, #254, #255, #261, #270, #274, #278 to #281, #295, #308, #310, #342, #343, #346, #364, #365 and #367. The rest are below, grouped, each with how to undo it.

<details><summary>The phase design (PRs #233, #243, #259, #268, #275, #290, #321, #335, #348)</summary>

- **The design (PR #233):** record 0056 makes the owner's local-driver direction a decision; the lead runs the workflow and the delivery manager keeps only judgement calls; an escalated task leaves the workflow and rejoins later; only the owner's account wakes the poller, which polls every 5 minutes; `deliver` stops at every judgement point and needs `--mark-ready` for Tier C; the exit target of a third fewer orchestration tokens; no epic issues. Undo: a record superseding 0056, and a plan PR.
- **After the live run (PR #259):** build agents release their own worktrees with `gc-factory workflow release`; leftovers are saved under `refs/gc-factory/leftover/`; step agents run on Haiku at low effort; a workflow that is cut off is not resumed, and a new run takes its work as carried items. Undo: a design PR.
- **Fewer owner merges (PRs #268, #275):** in Phase 5, not a new phase; records 0059 and 0060; a gate change goes to the owner per PR only when it widens what agents may merge or decide; the checkout check is code, not a deny rule; an added `@` import in the operating notes is Tier C; `.claude/rules/` rejected. Undo: a record superseding 0059 or 0060.
- **Batch 11's and 19's follow-ups (PRs #290, #321):** all five follow-ups before the exit batch; the hung-agent time limit lives in the poller, at 30 minutes, because a workflow script has no clock; #287 treats any rework after a review as needing a second review, with no new record; #289 drops the one-PR chain until the workflow takes one. Undo: one condition in `batch.js` for each.
- **Retiring the rework route (PR #335) and the design file (PR #348):** the retirement as two tasks, because together they passed the size limit; PR #348's five one-line fixes outside the design file. Undo: revert.
- **PR #243:** the Phase 4B report left as written, though two of its rows rested on the dropped name-check test.

</details>

<details><summary>Commands and the poller (12)</summary>

- **PR #236 (`status --wait`):** a stall line repeats at most three times per head and stage; the poller exits 5 when its session ends (register entry CC-16); record 0057 supersedes 0022 in part; a log note carries a hidden marker so the lead's own notes don't wake it. Undo: each in `status.py`.
- **PR #251 (`deliver`):** the Delivery review has five fixed lines; a dry run runs the gate with the planned review added; for every tier it stops before posting if a "For human review" item is open or there is no Independent review. Undo: each in `deliver.py`.
- **PR #260 and PR #276 (workflow commands):** `step --deliver` reports the last line that isn't a `Confirm later` line; `lead start` deletes leftover refs before tidying worktrees; a leftover ref is kept when `git rev-list` fails. Undo: in `workflow.py` and `lead.py`.
- **PRs #292 and #294:** a clean `release` deletes its own leftover, and `lead start` deletes one whose branch commit has merged; the rare wrong deletion is accepted because its commit is printed. Undo: drop either rule.
- **PR #291, #298, #302, #306, #313:** the poller wakes on a Needs-human item at a line start, and reads an owner PR's "For human review" as the gate does (a mention there wakes the lead too); at twice the 30-minute limit the lead restarts the whole run; the `hung:` line carries the lead's action, so the skill is shorter; a comment headed `**Agent note:**` wakes nobody. Undo: each in `status.py`, and the skill paragraph restored.
- **PR #296:** any rework after a review gets a second review in the workflow, even an unchanged rebase; a ready Tier C PR goes back to draft before a review. Undo: `runItem` in `batch.js`.
- **PR #322:** `lead start` and `settle` treat a pushed copy of a merged branch as clean, read from git's reflog (no register entry, as the register doesn't cover git). Undo: `pushed_copy` in `lead.py`.
- **PR #326:** the batch workflow is named in the manifest's `workflows` field (record 0064), with a scratch-folder copy as fallback. Undo: remove the field and restore the path instruction.
- **PR #347:** the handoff note's 250-word limit; record 0066; the note records the time the last check ended, not the last PR checked. Undo: lead-finish step 4.
- **PR #355:** `[pace] priority` is read from the default branch, as `[limits]` is; record 0067; `factory-init` question 9. Undo: `config.load()` in `pace.main`.
- **PR #232 (launcher):** installs to `~/.local/bin`; needs `python3`; a hand-made launcher counts as found. Undo: `--dir`.
- **PR #235 (token measure):** one-hour cache writes weighed at 2, other cache writes at 1.25, where the task said 1.25 for all. Undo: one constant.

</details>

<details><summary>The test-only rework route (PRs #297, #303, #307, #315, #323)</summary>

Each hardened the route by which a rework that only added tests skipped a second review, and each carried its own `Confirm later` items (patterns, harmless refusals, a count check). The owner retired the route on 19 December (PR #346, record 0065), and PR #349 deleted its code, so nothing in them is left to confirm.

</details>

<details><summary>Documents and failure patterns (14)</summary>

- **`docs/REVIEW.md` lines** in PRs #227, #247, #253, #283, #317, #325, #330, #341, #345, #351, #354 and #368: where each line sits and its wording. Undo: delete the line.
- **PR #253:** merged at Tier B, though its task expected Tier C for the architect brief (the classifier, under record 0034, puts brief edits at Tier B). Undo: revert the lines.
- **PR #337:** CC-18's heading reworded to six interactive auto-mode starts in the VS Code extension and one in the terminal. Undo: reword it.
- **PR #356:** a test runs the narrative fold's entry check over `docs/narrative/`; projects get a `docs/REVIEW.md` line instead. Undo: delete the test.

</details>

<details><summary>The lead's own calls (accepted without a further review; cheap)</summary>

- Extra reviews: a third on PRs #234, #239, #281 and #298, a fourth and fifth on PR #273 and a fourth on PR #295, each because a fix for a defect that matters is never merged unreviewed. No third review on PRs #244 and #251 (the second review's defect failed closed, or was wording). PR #259 merged on a Delivery review after a rebase that touched two lines.
- Record 0059 for PR #261 renumbered 0061, because PR #268 took 0059 and 0060.
- One delivery manager for batch 10's carried work and batch 11; batches 19 to 26 ran the batch script from a copy in the session's scratch folder, because the Workflow tool refused the plugin's folder (CC-21).
- Task 252 made Tier C with `needs-human` (it changes the gate), and task #363's missing `needs-human` added after the reviewer found it. Task #369 filed after PR #367 had opened, so a run could review it.
- Undo for any of them: a review now, and a fix if it finds a defect.

</details>

**Your own decisions this phase, for the record:** the local driver (15 December); dropping the name-check test (task 223) and accepting the risk; working past the 90% weekly threshold (15 December); the gate's rework route for test commits only (16 December), then its retirement (19 December); `agents/` off the fixed Tier C list; no Tier D and no allow threshold; control code reviewed at each release; operating notes in a Tier B file; four releases; accepting the installed-commit risk with no check; the named plugin workflow (option D); the backlog decisions of 19 December (#28 and #107 rescoped, #22 and #25 to deferred work, #24 parked, #88 and #89 to Phase 6); removing merged worktrees with their leftover files (#314); versions, tags and GitHub releases (#358, #359, filed only); the rules review in #88.

## What was built

- **Batches run as a workflow** (#217, #229, #230, #256, #287, #299, #319, with #271, #286, #293, #312): the lead starts `gc-factory:batch` with the batch's tasks; the script takes each task through test author, worker, review, rework and delivery, and calls the delivery manager only for a judgement. `gc-factory workflow` commands release each agent's worktree and run the steps between stages.
- **Delivery in one command** (#225): `gc-factory deliver <PR>` runs the merge check, the Delivery review and the gate's merge, or marks a Tier C PR ready, stopping where judgement is needed.
- **A local driver** (#226, #246, #285, #288, #305, #309): `gc-factory status --wait` wakes the lead only when the owner's account acts, a run hangs, or a PR needs the owner.
- **The merge gate** (#219, #220, #252, #332, #333): a rebase that leaves a PR's commits unchanged keeps its review; `tier classify HEAD` gives the size before a push; every rework after a review needs a review of the head. The test-only rework route (#257, hardened by #272, #300, #304, #311, #318) was retired.
- **Fewer owner merges** (#263, #264, #265, #266): `gc-factory` refuses to merge or post a status from a checkout; `tests/release_review.py` lists control-code changes since the last release, which the owner reviews once per release; operating know-how goes in `docs/OPERATING.md`, a Tier B file.
- **The lead's housekeeping** (#28, #107, #314, #224, #221, #218, #237, #240, #245, #353): the handoff note at every batch start and close, `gc-factory pace`, merged worktrees removed, the owner's launcher, `watch` fixes, the token measure, and fixes to timestamps, flaky tests and narrative entries.
- **Releases** 0.4.0 (PR #270), 0.5.0 (PR #308), 0.5.1 (PR #343) and 0.6.0 (PR #364), and this repo's method copy with them (PRs #274, #310, #367).

Agents merged 53 PRs ([label `agent-merged`](https://github.com/4OH4/gc-factory/pulls?q=label%3Aagent-merged)): 227, 231 to 233, 235, 236, 238, 243, 244, 247, 249, 251, 253, 259, 260, 268, 273, 275, 276, 283, 290 to 292, 294, 296 to 298, 302, 303, 306, 307, 313, 315, 317, 321 to 323, 325, 326, 328, 330, 335, 337, 341, 345, 347 to 349, 351, 354 to 356, 368. The owner merged 21: 234, 239, 248, 254, 255, 261, 270, 274, 278 to 281, 295, 308, 310, 342, 343, 346, 364, 365, 367. PR #228 closed unmerged.

## Deferred work

Five entries in `docs/DEFERRED_WORK.md` were due at this milestone:

- **The unattended retry mode and idle compaction: accept, removed.** The phase had one 5-hour pause (batch 10), and the lead resumed at the reset with nothing lost; the handoff note is now rewritten at every batch start and close (PR #347). No need was shown.
- **This repo's method copy lags the plugin's: resolved, removed.** The 0.6.0 copy (PR #367) matches the installed template and says what records 0053 and 0054 say.
- **The dependency register's `silent` entries: stays deferred, to the Phase 6 milestone.** This phase confirmed CC-17 to CC-21 (task 217, Claude Code 2.1.347), CC-19's worktree lock and CC-28's named workflow (2.1.353), and CC-18's launch from the terminal; most others are still unconfirmed. #88's rules review should weigh whether a check at every milestone earns its cost.
- **Claude Code's Bash sandbox: stays deferred, to the Phase 6 milestone,** and named in #88's rules review, because a sandbox could replace some deny rules.
- **Merging several PRs more efficiently: stays deferred, to the Phase 6 milestone.** This phase's cases are added to it (status table).

One entry is added: the review-coverage check's posted-after route (status table).

## Risks and parked work

- **Known risks.** Four added, from the Phase Log's accepted-risk notes: **entry 9**, the rule 7 names are checked by hand only (15 December, task 223); **entry 10**, the operating notes are Tier B, so a line that loosens a rule is caught only by review (16 December, record 0060); **entry 11**, the installed plugin may not be the commit the owner reviewed at the release (17 December, PR #280; #358 would close it); **entry 12**, the tidy step can discard an interrupted agent's uncommitted files (20 December, PR #365, which reaches the installed copy at the next release). None removed: no merged change closed an entry. Entry 6 now names the release review as a check on a shortened default list (PR #278's review note).
- **Carried forward:** #24 (parked); #88, #89, #358 and #359 in Phase 6 (#358 and #359 filed only, until the owner says build).
- **On `main` but not installed:** PR #365 (merged worktrees removed with their leftover files) and PR #368 (a `docs/REVIEW.md` line). They reach the projects at the next release.
- No PR is parked, and no cloud resources are running.

## Process measures

The numbers in `docs/AUTOMATION.md` §10, counted from the Phase Log and GitHub.

| Measure | What it counts, and which way is better | Target | Phase 5 | Phase 4B |
|---|---|---|---|---|
| Orchestration tokens per merged PR (the phase's own measure) | Tokens of the lead, the delivery manager and other agents with no factory role (the workflow's step agents), with cache writes and reads weighted by their price relative to fresh input, divided by the PRs agents merged. Lower is better | About 394,600, a third below Phase 4B's batches 25 to 33 | **Not met.** Batches 19 to 22 (18 December 09:00 to 19 December 21:40 UTC, 10 PRs, #313 to #330): **703,325**: lead 495,454, delivery manager 32,727, other 175,144 (Phase Log, measured at 21:33 UTC; rerun now, the same window gives 748,268, probably because the window ran on past the measurement). Batches 23 to 30 (19 December 21:40 to 20 December 00:25 UTC, 11 PRs, #335 to #356): **451,750**: lead 224,502, delivery manager 63,832, other 163,415. All workflow batches together (21 PRs): 592,949 | 591,836: lead 337,823, delivery manager 186,702, other 67,311 |
| PRs merged by agents | Share of PRs changing the plugin that agents merged through the gate. Higher is better | At least 80% | **53 of 71 (75%), missed.** The owner merged 18 plugin PRs, each Tier C by rule: gate rules (#234, #239, #254, #261, #346), releases (#270, #308, #343, #364), `needs-human` tasks (#255, #365), the method, `templates/CLAUDE.md` or `CLAUDE.md` (#248, #278 to #281, #295), and a plan PR closing a `needs-human` task (#342). Not counted: this repo's three method upgrades (#274, #310, #367) | 39 of 58 (67%) |
| Stop-the-line events | Work paused for what only the owner could do. Fewer is better | As few as possible | **At least 7:** 4 residual risks referred and accepted (PR #280 held for one); task 217 waiting two sessions for the owner at hand; the weekly 90% pause, passed by the owner's override; five questions that left the lead idle from 11:06 UTC on 18 December to 20:28 on 19 December. 0 size waivers. The owner's other decisions in chat aren't counted | At least 13 |
| Agent merges reverted or needing a behaviour fix | How often an agent merge was wrong. Lower is better | At most 1 in 10 | **0 reverted; 5 of 53 (9%), within target:** PR #236 (the poller woke on triage comments; fixed by PR #248), PR #251 (`deliver` could merge before a second review; PR #254), PR #260 (`--free` missed a worktree stopped mid-rebase; PR #276), PR #292 (a kept ref gave an untrue reason; PR #294), PR #297 (a nested function hid an early `return`; PR #303). Not counted: PR #291's narrowing, which batch 12's review notes called a delay, not a defect (widened by PR #298) | 6 of 39 (15%) |
| Decisions the owner overturned | Lower is better | At most 1 in 5 | **2:** the release work split into six tasks, consolidated to two (#357 to #362 into #358 and #359, 20 December); the name-check test that Phase 4B's report had marked address (task 223). The owner also reversed their own decision of 16 December on the rework route | 1 |
| Rework rounds per PR | Lower is better | Falling | **At least 24 of 74 PRs reworked:** #234, #239, #244, #251, #255, #259, #260, #261, #268, #273, #275, #276, #280, #290, #295, #298, #307, #321, #328, #337, #342, #343, #348, #365. PR #273 took five reviews, and PRs #234 and #295 four each. Batches 16, 19, 21, 29 and 30 needed none | At least 16 of 61 |
| Defects review found that tests should have caught | Lower is better | Falling | **At least 8:** tests that could not fail (#228, #232, #234), a test that depended on the git version (#239), a missing guard test (#261), two defects on one path (#298), a pattern that stopped flagging two forms (#307), an untested case that would discard a fresh branch's files (#365) | At least 5 |
| Tasks reworked because the plan was wrong | Reported | Reported | **At least 6:** #229 and #230 after the live run (#217); #267, revised after its PR opened; #304, whose example contradicted its rule; the rework route's five hardening tasks, ended by retirement; #319, after CC-21 contradicted #217's finding; the release work's six tasks | 4 |
| Usage pauses | Reported | Reported | **1** five-hour pause (16 December, 23:15 to 23:40 UTC, batch 10); weekly use reached 89%, and the owner overrode the 90% pause (15 December). A workflow run used about 0.2 to 1.8 million subagent tokens (the run for PR #368, and batch 20) | 1 |

## Process review

**Against the last milestone.** Agents merged a larger share (75% against 67%), and the share of agent merges needing a fix fell from 15% to 9%, inside the target for the first time. Rework rose with the number of PRs (24 of 74 against 16 of 61), concentrated on the gate and on the release review, which by "Cost of failure" are reviewed until clean. Fewer stop-the-line events were counted, but the longest wait was a day and a half on five owner questions. `CLAUDE.md` grew from 2,676 to 3,245 words (`gc-factory doctor`: 1,605 in project sections, against 1,205; 79 in `docs/OPERATING.md`): the cost-of-failure statement for control code reviewed at each release (PR #280), rule 1 for the JavaScript batch workflow (PR #279), and the 0.5.0 method sections (PR #310). Rules 2 and 6 didn't come into play (status table).

**How the last milestone's changes turned out.** All of Phase 4B's addressed items were built. A rebase that leaves a PR's commits unchanged keeps its review (PR #234): no review of an unchanged rebase is recorded since, against 10 in Phase 4B, though rebases with conflicts still needed one (#279, #281, #295). `tier classify HEAD` gives the size before a push (PR #239): no push only to read the size and no behaviour lost to a trim is recorded. The `watch` follow-ups and the gate's guard tests merged (PR #231), and the reviewers' patterns (PR #227, then eleven more `docs/REVIEW.md` PRs); one near-repeat, a status left stale in one place of a design (PR #337), became its own line (PR #341). The owner dropped the name-check test (task 223) and accepted the risk (entry 9). The owner accepted Phase 4B's failure rate with a reason (option B), with option A to follow if Phase 5 was also over 1 in 10; it wasn't.

**The plugin was upgraded during the phase**, from 0.3.0 to 0.6.0, and this repo's method copy with it (`gc-factory version` and the method line both read 0.6.0). For this project that brought: `gc-factory deliver` and the poller (0.4.0); the refusal to merge from a checkout, the operating notes, and batches run as the batch workflow (0.5.0); the named workflow and the worktree fixes (0.5.1); every rework reviewed, the handoff note at each batch, `gc-factory pace`, and the refusal of `[limits] checkpoint_tokens` (0.6.0). Four releases in five days each needed a pause on merges until the owner had updated, which #358 would end.

**The owner's own friction.** The factory has become very risk averse and slow (20 December): carried as #88 part 1. The release work was split into six tasks where two would do. The lead started a run after being asked to finish, and told the owner PR #367 was ready though it hadn't been reviewed (no `merge-now` label). The owner asked why the script-path refusal (CC-21) wasn't caught before the first real run, and was asked about a launch warning they may have seen. Five questions waited a day and a half for an answer.

| Item | Status | Evidence and recommendation |
|---|---|---|
| **Orchestration tokens per merged PR: the target is not met** (measures) | **Your decision, at Phase 6's design** | The delivery manager's share fell as designed (186,702 to 32,727 and 63,832), but the step agents' rose (67,311 to about 165,000 to 175,000), and the lead's was 495,454 in batches 19 to 22, when it spent long sessions on the owner's questions and CC-21, and 224,502 in batches 23 to 30. **Option A, keep the workflow** and cut what's left: fewer step agents per task, and lead sessions that only run batches. **Option B, a Python driver** that starts headless `claude -p` runs: it would remove the step agents' share, since a script runs commands itself, and fits rule 1, but whether a headless run can use the plugin's agents and worktrees is untested, and pacing, permissions and progress would need building. The lead's share is the same under either. **Recommendation: A**, measured again over Phase 6's first full batches, and B only if the step agents remain the largest avoidable share. **Measure:** orchestration per merged PR, target about 394,600 |
| **A PR the lead opened reached the owner unreviewed** (PR #367; PRs #274 and #310 were merged unreviewed) | **Address (process task)** | The batch workflow takes only items tied to a task, so an upgrade PR opened without one is never reviewed. Recommendation: the step that opens the upgrade PR files its task first; this PR already says so for this repo, in "Project-specific". **Measure:** PRs the lead opens that reach the owner unreviewed, 3 this phase, target 0 |
| **The lead started a run after the owner asked it to finish** (owner, 20 December) | **Address (process task)** | One sentence in `lead-finish`: once the owner asks to finish, start no run or agent, and record what's left for the next session. **Measure:** none flagged by the owner |
| **The workflow's `docs/REVIEW.md` step was given "For human review" text, not failure patterns** (run `wf_f73bcc0d-465`) | **Address (product task)** | It opened nothing and escalated a judgement call. Fix what `batch.js` hands the step, and in the same task add the proposed `docs/REVIEW.md` line: check a method upgrade against the installed plugin's template, not `main`'s, because `main` moves on after a release (the PR #367 review). **Measure:** no misrouted escalation |
| **A release task filed without `needs-human`** (task #363: PR #364 classified Tier B, and the reviewer caught it) | **Address (done in this PR)** | The `docs/REVIEW.md` line merged (PR #368). The release bullet in "Project-specific" now says the release task carries `needs-human`; #359 should say the same for projects. **Measure:** release PRs classified Tier B, target 0 |
| **An unconfirmed register entry broke the first real run** (CC-21; proposal) | **Address (done in this PR)** | Task 217 tried only the scratch folder, and the narrative summarised it as "outside the project". The release bullet now says: before a release relies on an unconfirmed entry, run its check on the real setup, or put the fallback in the instruction. **Measure:** no release-time surprise from an unconfirmed entry |
| **Guides should warn of the workflow's launch warning and a batch's cost** (proposal) | **Address (in #88, part 2)** | Part of the first-time setup review. **Measure:** the owner's count of setup steps |
| **Several PRs that share files** (GitHub's clean merge state hid a clash between PRs #234 and #239; `tier queue` called PRs #278 and #279 mergeable together; stacked PRs #280 and #281 kept a stale diff; PR #236 waited on PR #234; the proposal that `deliver` notice a stale base) | **Defer** | The lead's local test merge caught both clashes. `docs/DEFERRED_WORK.md`, "Merging several PRs more efficiently", at the Phase 6 milestone |
| **The review-coverage check's posted-after route** (carried; a review posted after the head commit covers it though it checked an older one, and PR #270's reviewer noted a backdated committer date passes it) | **Defer** | Needs a deliberate act; the workflow reviews after every rework. `docs/DEFERRED_WORK.md`, at #88's review of the gate's conditions. If you prefer, it becomes a known-risk entry instead |
| **`CLAUDE.md` rules 2 (no project values) and 6 (credentials) didn't come into play** | Accept | Each guards a failure that "Cost of failure" says matters (rule 6) or that reaches every project (rule 2); no PR changed `usage.py`. #88 part 1 reviews every rule |
| **The test-only rework route kept leaking** (five rounds, batches 16 to 20) | Accept (resolved) | Retired by your decision (PR #346, record 0065) and deleted (PR #349) |
| **False `[Needs human]` flags** (PRs #248, #251, #279, #343 and a log note) | Accept (resolved) | PRs #291 and #298, and a `docs/REVIEW.md` line (PR #345) |
| **The installed copy lagged `main`** (`tier tests` and `Test-Author:` trailers; no `deliver`; `workflow release` refused in every agent, batches 19 to 22; the script path, CC-21) | Accept (resolved) | Each closed by a release: 0.4.0, then 0.5.1 with PR #322 and the named workflow, used from batch 27 |
| **The harness** | Accept | Each comes from Claude Code and cost a step: git commands refused in another agent's worktree, a refspec `git push -u` and a `--force-with-lease=<branch>:<sha>` refused, a compound mutation command refused, the working folder resetting, `uv run`'s `VIRTUAL_ENV` warning, subagents asked for the background running in the foreground, reviewers side by side sharing one scratchpad (#296 and #298), a worktree with no `.venv`, Node.js missing until the owner installed it |
| **Reviews that took several rounds** (PR #234: four reworks; PR #273: five reviews; PR #298: two defects on one path; PR #295: a rebase that dropped its own change) | Accept | Each review found a real case in code whose failure matters, and each case became a `docs/REVIEW.md` line |
| **Planning slips** (the architect read merged PRs as open; #267 revised after its PR opened; #304's example contradicted its rule; #258 listed two of five shared files; the release work in six tasks) | Accept | Each was caught by a test author, a review or the owner. The lesson is in "Project-specific": brief the architect with the outcome, not a task per owner step |
| **Resolved during the phase** | Accept | The delivery manager's message to `lead` (PR #281; task 277 closed); the release change list written from titles (#266); the poller's `--batch` form (PR #326); a word count of +0 (correct: it covers `templates/CLAUDE.md` only); worktrees piling up (PRs #322, #365); flaky tests (PRs #236, #244, #249); the `delivery review` heading match (PR #254, then PR #346); 16 narrative entries the fold refused (PR #356); `tests/release_review.py` reading only `origin/main` (`--until HEAD`) |
| **Cheap review notes, carried by the owner's rule** | Accept | Batch 3's, #227's to #236's, #233's, `deliver`'s untested refusals, #278's, #273's, #280's, #283's, batch 20's, #317's, #326's, batch 24's, batch 28's and 30's dropped notes, #368's Verification without results, older register versions, #255's two `docs/REVIEW.md` lines, the poller's rate use (about 1,100 GitHub calls an hour, no limit hit), a SIGINT hang in `checks._stop` (local mode only), and the `test_tier_queue.py` age tests, one of which failed again in a full run while this report was drafted and passed alone three times (a timing flake: keep watching, and fix it if it fails in CI). None has come up again as a defect. #278's note on entry 6 is done in this PR |

Statuses: 1 for your decision; 6 address (2 process tasks, 1 product task, 2 done in this PR, 1 in #88); 2 defer; 9 accept.

**What this phase taught about the method** is recorded in `docs/AUTOMATION.md`, "Project-specific".

## Next phase

**Next is Phase 6, being designed now.** On 20 December you chose to design Phase 6 and let agents build it before signing off this report (Phase 6 log, #370). Tasks that depend on the driver question in the status table wait for your answer; the rest are built. Proposed goal: a simpler factory. Its items are #88 (part 1, a review of every rule agents follow against the cost of failure, after the owner found the factory risk averse and slow; part 2, the owner's first-time setup), #89 (how goals and agent judgement reach agents), and tagged releases installed from the tag (#358 for this repo, #359 for projects), which end the pause on merges between a release and the owner's update. #358 and #359 stay on hold until you say build (20 December).

**Proposed for Phase 6's start:** #88 part 1 first, because its cuts may change what the rest of the phase builds; then the two process tasks and the product task above.

**Found this phase that changes the plan:** the release work and the rules review joined Phase 6, and `docs/PROJECT_PLAN.md`'s Phase 6 item 1 now describes #88's two parts. No settings question is recommended: every autonomy setting stays at its default.

## Cost of failure

**Unchanged for Phase 6.** The stage is still development before any release, with the owner as the only user and two projects on the owner's installed copy. Phase 5 already moved the review of control code from each PR to each release (PR #280), and the statement in `CLAUDE.md` describes that. Tagged releases (#358) would change a line, once built. `CLAUDE.md` is not changed.
