# Phase 6 milestone report

**Settings in force:** none. `[limits] weekly_resume`, `[milestones] sign_off`, `[tiers] early_project` and `[release] at_milestone` are all at their defaults (`false`, `owner`, `false`, `false`), so the owner signs off this report by merging it.

Phase 6, "A simpler factory", ran from 11:04 UTC on 20 December to 10:45 UTC on 21 December 2026, in about 30 workflow runs. On 20 December the owner found the factory very risk averse and slow: rules had been added after each defect and none taken away. The phase reviewed every rule against the cost of failure and cut the ones that guard only against cheap failures; cut the owner's first-time setup to two steps; gave agents a stated licence to use judgement; and made this repo's releases tagged, so that an update installs exactly the commit the owner reviewed. The exit criterion asked for those tasks to be merged, a setup demo in an empty repository, and two figures reported against targets: the words each role reads, and orchestration tokens per merged PR.

**Takeaways.** Every task in the exit criterion has merged, and release 0.7.0 carries them: it is the first release installed from its tag, and the check after your update confirmed the installed commit is the tagged one. All six groups of cuts from the rules review were built, and you answered its eight questions as recommended. The words the roles read on every start fell by 12% (16,418 to 14,468), short of the 20% target, because the reviews restored words that carry limits and the work you chose added some back. The token target was missed, and the figure went up. Orchestration tokens per merged PR (the tokens the lead, the delivery manager and the workflow's step agents spend, weighted by price, divided by the PRs agents merged, as Phase 5 counted it; lower is better) were about 557,331, 23% above Phase 5's 451,750 and 41% above the target of about 394,600. Counted over every merged PR for both phases, the rise is 17% (415,637 against 354,946), so it doesn't depend on the count. The share of agent merges needing a later fix rose to at least 6 of 44 (14%), all on control code fixed before the release.

**Caveats.** The setup demo needs an empty GitHub repository, which only you can create, so steps 3 and 4 below are untested by agents. The token window runs from the design's first merge to the release, so it also holds Phase 5's sign-off work, the lead's long sessions on your questions and the release hold; the Phase Log doesn't show how much of the rise each accounts for. This repo's method copy is still at 0.6.0 until you merge PR #491 (task 490), which also removes the now-spent release-hold text.

## Try it

1. Read `docs/RULES_REVIEW.md`, "Outcomes": each group of cuts names the PR that built it, and each question has your answer.
2. Run `uv run python tests/word_counts.py --base 84e3069`. It prints each role's words against the design's.
3. Create an empty scratch repository on GitHub with a README, clone it, and run `/gc-factory:factory-init` there with the default answers. Expect the setting questions as one form, then the offers as a second form after their dry runs; the setup PR holds `tests/test_project.py` and `.claude/settings.json`; the handover leaves you "merge the setup PR, then run `/gc-factory:lead-start`".
4. Merge that setup PR, then run `/gc-factory:lead-start` there: it should print no `setup:` line and start the architect. Remove one deny rule from that repository's `.claude/settings.json` and run `gc-factory lead start`: it should print a `setup: settings snippet: ...` line.
5. In this repo, run `gc-factory steps`, and `gc-factory steps pause-5h --reset "<a time>"`.

What the drafting agent ran at about 11:00 UTC on 21 December, with the installed 0.7.0, against the demo in `docs/phases/phase-6.md`:

| Step | Result |
|---|---|
| 1. The rules review's outcomes | Recorded in this PR: every group built, with its PR; every question answered |
| 2. `tests/word_counts.py --base 84e3069` | Template −330 (1,923), architect +134 (1,820), delivery manager −178 (1,042), reviewer −212 (2,187), test author −59 (878), worker −357 (1,925), lead −948 (4,693). Total 14,468 against 16,418 |
| 3 and 4. Setup in an empty repository | Not run: agents don't create repositories |
| 5. `gc-factory steps` | Lists 17 topics, from `design` to `release`. `steps pause-5h --reset "2026-12-21 12:30 +0000"` prints a one-shot `CronCreate` call for 12:35 |
| 6. `Waived:` notes | None in the Phase Log: the lead waived no step this phase |
| 7. `tests/token_use.py` | About 557,331 per agent-merged PR (415,637 over all 59); see "Process measures" |
| Release 0.7.0 | `git ls-remote --tags origin` lists `v0.7.0` at `da515bb`, the release's merge commit. After your update, `installed_plugins.json` names that commit and the install folder is not a git work tree (register entry CC-31) |
| `gc-factory steps release` | `release: off`: this repo doesn't set `[release] at_milestone`, as designed |
| Also | `gc-factory doctor`: healthy, with two warnings. The method copy is behind, which PR #491 fixes. Two allow rules sit beyond the settings snippet, `claude plugin validate` and `gh release create`: the lead asked you to add both, for PRs you merged (record 0074 and #358), so nothing is new there; the status table addresses the warning. CI passed on `main` at `da515bb` |

## Goal check

| Part of the exit criterion | Evidence | Met? |
|---|---|---|
| Every cut the rules review recommends is merged or declined by you | All six groups merged: PRs #397, #402 (with #406 and #410), #426 (with #428), #399, #436, #435. You answered all eight questions as recommended (#390) | Yes |
| #358, #359, #374, #375, #377, #378 and #412 to #414 are merged | PRs #473, #472, #381, #380, #437, #411, #422, #424, #417 | Yes |
| You decided #89's open recommendations, and the chosen ones are merged | All agreed (#390); built in PRs #434, #440 and #445 | Yes |
| In an empty scratch repository, `factory-init` with the default answers leaves you only "merge the setup PR, then run `/gc-factory:lead-start`", and the setup PR passes its merge check | Built in PR #437 with tests of the two forms and the handover; not run end to end | **Untested** (demo steps 3 and 4); your run tests it |
| Tests and CI pass | CI passed on every merge to `main`, the last at `da515bb` | Yes |
| Reported: role words against 13,134 | 14,468, 1,334 over, against 16,418 at the design | Reported; not met |
| Reported: orchestration tokens per merged PR against about 394,600 | About 557,331 per agent merge, against Phase 5's 451,750: up 23% | Reported; not met |

The two figures were reported rather than required, by the design's choice. Demo steps 3 and 4 are untested: merging this report accepts the phase as done with them untested, and your own run tests them.

## Decisions to confirm

Each was made by agents with a `Confirm later` entry. The undo is in brackets.

**The merge gate** (all tighten it, and the release review covered them):
- A commit's date no longer counts towards review coverage (record 0072, PR #402). [Revert #402.]
- An upper-case SHA in a `Checked at` line does not cover the head (PR #406). [Compare case-insensitively and change that test.]
- Shared test fixtures use a full 40-character head SHA (PR #410). [Revert #410 with test commit 2a6c313.]

**The batch workflow and the lead's skill:**
- A first build agent that answers "paused" with no usage reading is escalated, not retried (PR #411). [Treat it as a pause.]
- `lead-start` step 2 cut to each case and its action (PR #426). [Restore from `main`.]
- The layout of the "REVIEW.md lines: no task opened" note (PR #422).
- The lead's failed-second-review bullet kept a short how-to until `gc-factory steps` existed (PR #402); `steps second-review` now holds it.
- A retried usage reading keeps its first sequence number (PR #426); harmless, because a late reading can't overwrite a newer one (PR #425).

**The design and the plan:**
- The word target is reported at the exit, not required (PR #396). [Make it an exit condition again.]
- One issue for your questions (#390); #391 and #392 filed before your answers, without `agent-ready`; #387 waited for #374 (PR #396).
- The briefs' cuts fell about 45 words short of three minimums after the review restored words that carry limits (PR #397).
- #431 built on the reading that it fits in what #388 cut from the template (2,253 to 1,797 words) (PR #433). [Close #431.]
- #89's recommendations built as three tasks grouped by file; 5 and 8 change only the lead's start skill (PR #433). [Split #430, or add both to `lead-milestone`.]
- #391 and #392 kept `needs-human`, since each loosens a limit (PR #433). [Remove the label.]
- The deferred "posted-after" row removed; `needs-human` on #413 and #414; Phase 5's items as a fourth epic (PR #416).
- #412 uses an accept with no task number for "no new pattern", and carries the method-upgrade `docs/REVIEW.md` line (PR #416).
- Tasks that shared `docs/DEPENDENCY_ASSUMPTIONS.md` and `docs/ARCHITECTURE.md` ran in one batch, each in its own section; it cost one rebase on PR #437.
- The placement of new `docs/REVIEW.md` lines (PRs #439, #442).

**Setup, goals and testing:**
- `docs/ADOPTION.md` §1 recommends the install in your user scope, which keeps setup to two steps (the lead's option B on PR #437). [Restore §1's order.]
- The goal stays word for word in the concept, and the method's copy matches it with no test (your choice on PR #434). The method template isn't Tier C, so the two copies can drift.
- The testing rule's exception reads "checks that enforce a rule in `CLAUDE.md` stay"; the briefs grew 29 and 27 words, over the task's 25 (PRs #450, #465).
- Cross-reference tests (a skill names a real `steps` topic; a brief's action list equals the script's) were removed as wording checks; hooks and auto-mode copies became pointers (PR #451).

**Releases:**
- #358 cut by the lead while you were away: only v0.6.0 of the past releases was tagged; the update check ran once, at 0.7.0, and the register's sample takes over; no deny rule on `gh release delete`; no tag in the release review's header. Each has its undo on the task.
- The "nothing merges before the update" rule was kept for the first update from a tag only (the lead's decision on PR #473's review). It has now ended: the check passed.
- Releases at each milestone are one more option in `factory-init`'s question 10, now "Optional settings", which is full at four (PR #472).
- The pending-release note goes to the owner-notes task or the next phase's log (PR #483). [Edit the release topic in `scripts/gc_factory/steps.py`.]
- Record 0034 said this repo adds no Tier C entries until record 0075 amended it (PR #477); its status line now names the amendment (this PR).

**In this PR:**
- Removed risk entries keep their numbers, so entry 11's removal leaves a gap and references to entries 12 and 13 stay true. [Renumber and update the references.]

## What was built

Agents merged 44 PRs and you merged 15 ([agent-merged](https://github.com/4OH4/gc-factory/pulls?q=label%3Aagent-merged)). Release 0.7.0 (PR #487, tag `v0.7.0`) carries all of the phase's plugin work. Nothing has merged since the release, and PR #491 (this repo's method upgrade) changes no plugin file, so no release goes with this report.

- **The rules review** (`docs/RULES_REVIEW.md`, PR #382) and its cuts: shorter step-agent briefs (PR #397); one rule for review of the head, settled after two follow-up fixes (PRs #402, #406, #410; record 0072); the lead's case-by-case how-to moved into `gc-factory steps <topic>`, with the waiter printing which topic to run (PRs #426, #428); shorter `CLAUDE.md` files (PR #399); the `Checks done:` line only for PRs that change code or tests (PR #436, record 0073); the register sampled at each milestone and the manifest check at the release (PR #435, record 0074). The workflow's first build agent now takes the usage reading, one start fewer per task (PRs #411, #425).
- **Setup:** `factory-init` writes a first test (PR #380), asks its questions in two forms, writes `.claude/settings.json` on your yes, and hands over in two steps (PR #437, record 0071). The doctor warns about allow rules beyond the snippet in either settings file (PRs #459, #463, #467).
- **Goals and judgement:** a rule earns its place by the cost of failure, and the lead may waive a process step itself, never one that waits for you (PR #381, records 0069 and 0070); a Principles section in the concept (PR #434); a shared stance in the template `CLAUDE.md` (PR #440); purpose paragraphs for the lead, architect and reviewer (PR #445); no tests of a document's wording, and 25 such tests removed (PRs #450, #451, #465).
- **Phase 5's addressed items:** the lead files a task before any PR it opens (PR #424); a finish starts nothing new (PR #417); the workflow's `docs/REVIEW.md` step told what a line is (PR #422).
- **Releases:** tagged, and installed from the tag (PRs #473, #477, #482; record 0075); a release at each milestone as a setup choice for projects, off by default (PRs #472, #483; record 0076).
- 16 `docs/REVIEW.md` PRs from the reviews (PRs #384 to #489).

## Deferred work

Two entries in `docs/DEFERRED_WORK.md` were due:
- **The register's unconfirmed `silent` entries** (each milestone): the sample before release 0.7.0 confirmed CC-07, AN-01 and GH-20, and CC-04 in part; CC-31 was confirmed at the update. **Stays deferred**, to each milestone, as record 0074 sets.
- **Merging several PRs more efficiently** (this milestone): two more conflicts this phase (PRs #399 and #401 on `docs/REVIEW.md`; PR #437 after #435 and #436), each costing one review. **Stays deferred**, to the Phase 7 milestone: the cost is one review per clash, and the lead's file check before a batch prevents most.

## Risks and parked work

- **Risk entries:** removed entry 11 (the installed plugin might not be the commit you reviewed), closed by tagged releases now that the 0.7.0 update installed the tagged commit. Entry 13 (agents can rewrite either permission settings file with a shell write) was added during the phase (PRs #444, #457), so nothing is copied from the Phase Log. Entry 12 now says it applies from release 0.7.0, and entry 13's closing check, CC-30's agent-session check, is due now that 0.7.0 is installed.
- **Parked:** #24 (list the plugin in a marketplace), your decision.
- **Open:** PR #491 (task 490), the method upgrade and the hold text's removal, for your merge. No cloud resources.

## Process measures

The numbers in `docs/AUTOMATION.md` §10, counted from the Phase Log and GitHub. "At least" means the log may have missed some.

| Measure | What it counts, and which way is better | Target | Phase 6 | Phase 5 |
|---|---|---|---|---|
| Orchestration tokens per merged PR (the phase's figure) | The lead's, the delivery manager's and other agents' tokens, weighted by price, divided by the PRs agents merged, as Phase 5 counted it. The window is 20 December 11:00 to 21 December 10:35 UTC: 24,522,562 weighted tokens (lead 13,121,431, delivery manager 3,577,280, other 7,823,851) and 60 merges, of which #371, Phase 5's report, is left out as Phase 5's work, leaving 44 agent merges of 59. Lower is better | About 394,600 | **About 557,331 per agent merge: not met, up 23%.** Over all 59 merges, 415,637, against Phase 5's 354,946 counted the same way: up 17% | 451,750 (batches 23 to 30, 11 agent merges) |
| Role words | Words each role reads on every start, all roles together (`tests/word_counts.py`). Lower is better | 13,134 | **14,468.** Not met | 16,418 (at this phase's design) |
| PRs merged by agents | Share of the phase's PRs that agents merged through the gate. Higher is better | At least 80% | **44 of 59 (75%): not met.** You merged 15: nine `needs-human` tasks (#381, #417, #424, #435, #436, #437, #440, #472, #473), the release hold's removal step (#482, Tier C by its files), the release (#487), `CLAUDE.md` files (#399, #450), the concept (#434) and the config (#477) | 53 of 71 (75%) |
| Stop-the-line events | Work paused for what only you could decide. Fewer is better | As few as possible | **4:** your questions (#390, eight questions and six recommendations, answered in a day; #376) and two residual risks referred and accepted (entry 13, both settings files). The lead settled three Needs-human items itself (PRs #381, #437, #473), and the release hold waited on your update | At least 7 |
| Agent merges reverted or needing a behaviour fix | Lower is better | At most 1 in 10 | **0 reverted; at least 6 of 44 (14%): not met.** PR #402 (a text mention still covered the head; fixed by #406), #406 (a malformed `Checked at` line fell back to the text rule; #410), #411 (a late usage reading could raise the parallel limit; #425), #426 (a pause step pointed at a section that no longer said what to do; #428), #459 (a malformed settings file stopped the doctor; #463), #463 (a traceback when `.claude/` can't be listed; #467). Every fix merged before release 0.7.0, so none reached a project | At least 6 of 53 (11%) |
| Decisions you overturned | Lower is better | At most 1 in 5 | **At least 2:** on PR #434, the goal restored to the concept after the PR moved it out, and the test comparing the goal's two copies, which the lead recommended. You also held the mid-phase release the lead proposed twice | 2 |
| Rework rounds per PR | Lower is better | Falling | **At least 12 of 59 PRs reworked:** #381, #382, #397, #399, #411, #434, #437, #450, #457, #472, #473, #487. PR #437 took four reviews, and PRs #399, #434 and #450 three each | At least 24 of 74 |
| Defects review found that tests should have caught | Lower is better | Falling | **At least 5:** the five code fixes above other than #426's, each a case no test covered | At least 8 |
| Tasks reworked because the plan was wrong | Tasks whose design or text had to change after work started, because the plan was wrong. Lower is better | Reported | **At least 4:** #358 put a config change beside other files, which the gate refuses (split into #476); #359 became a setup choice on your word; #454's text claimed a route the snippet already allowed; #415's plan entry left stale lines (#418) | At least 6 |
| Usage pauses | Times a run stopped starting agents at the usage limit. Fewer is better | Reported | **0.** Weekly use reached 77%. One run couldn't read usage and paced at its fallback. A run used about 0.2 to 2 million subagent tokens | 1 |

## Process review

**Against the last milestone.** Agents merged the same share (75%), and every PR you merged was Tier C by rule or `needs-human`. Rework fell (12 of 59 against 24 of 74) and so did stop-the-line events (4 against at least 7), and your questions waited hours rather than a day and a half. Agent merges needing a fix rose to 14%, all on the merge gate, the workflow and the doctor, which "Cost of failure" ranks cheap until a release, and none reached one. `CLAUDE.md` fell from 3,245 to 2,857 words (`gc-factory doctor`: 1,608 in project sections, against 1,605; 79 in `docs/OPERATING.md`), from the shorter template sections (PR #399). Rules 6 (the login token) and 7 (third-party content) didn't come into play: no PR changed `usage.py` or brought in outside content. Each guards a failure "Cost of failure" says matters, so both stay.

**How the last milestone's changes turned out.** All three addressed items merged. No PR reached you unreviewed, against three in Phase 5: the lead filed a task for each piece of work it started outside a planned batch (#476, #480, #481, #484, #490). The workflow's `docs/REVIEW.md` step raised no escalation that needed no decision after PR #422. No start after a finish request was flagged. You accepted Phase 5's rate of agent merges needing a fix and kept the batch workflow; this phase's token figure rose 23%, so keeping the workflow has not yet brought the saving the target asked for.

**The plugin was upgraded during the phase**, from 0.6.0 to 0.7.0. For this project it brought the shorter briefs and skills, `gc-factory steps`, the review-coverage rule, the `Checks done:` change, the workflow's usage step, the doctor's settings warnings, the removal of merged worktrees with their leftover files (risk entry 12), and releases installed from their tag. This repo's method copy follows with PR #491.

**Your own friction.** "Very risk averse and slow" (20 December): the role words fell 12%, the lead's skill by 948 words, and three rules were loosened on your answers; review is the largest single cost: the reviewer spent about 970,535 tokens per agent merge, against Phase 5's 870,501, about 43% of all agents' tokens. Tests that compare document text were "bloat": now a rule, with 25 tests removed. A rule every project must follow was the rigid process you want to avoid: releases at milestones became a setup choice.

| Item | Status | Evidence and recommendation |
|---|---|---|
| **The reviewer is the largest token cost** (about 970,535 per agent merge, against Phase 5's 870,501; about 43% of all agents' tokens; found in this report) | **Address (process task)** | Not in the orchestration figure, so no target has covered it. Recommendation: measure the reviewer's tokens per merged PR at the next milestone and set a target, then trim what it reads (the cited records only was the first step). **Measure:** reviewer tokens per merged PR, reported beside orchestration |
| **The doctor's extra-allow warning fires on rules the owner has already confirmed** (`Bash(claude plugin validate:*)` and `Bash(gh release create:*)`) | **Address (product task)** | It fires on every doctor run in this repo, for rules the factory itself asked you to add, and the lead passed it on to you as if it were news. Recommended fix: an agent proposes the list of the allow rules you have approved in a config PR to `.factory/config.toml`, a Tier C file; your merge confirms it, and the doctor warns only on rules not in the list. **Measure:** no doctor warning for a rule you have already confirmed |
| **Small documents left stale by the phase's changes** (follow-ups: §9 and `docs/ARCHITECTURE.md` coverage wording against the code; record 0070's "three places"; record 0049 not marked superseded in part by 0074; record 0020's status line; `docs/CONFIGURATION.md` line 7 and its `[size]` table; `docs/ADOPTION.md` and CC-29 calling question 10 "the autonomy settings"; `docs/ARCHITECTURE.md` not listing `steps release`; `doctor.py`'s docstring; `docs/REVIEW.md` lines naming a removed scan or principle 8 as the source of two limits; CC-25's "Relied on by" overstating what `steps.py` reads; the deferred register row that repeats a standing milestone step; PR #491's narrative entry linking record 0075 by a pattern, not a path) | **Address (one documents task)** | Each is cheap and was accepted in its PR; together they mislead the next reader. One Tier B task in the next phase, not a process task. **Measure:** none open at the next milestone |
| **The workflow merged a `docs/REVIEW.md` PR (#489) during the release hold** | Accept (resolved) | The one-off hold ended with the pin's check, and tagged releases make later holds unnecessary: what merges after a release review no longer reaches the update |
| **The lead started a delivery run for a PR already waiting for you** (the queue hadn't refreshed; about 196,000 tokens) | Accept | Once, and cheap. If it recurs, a line in `docs/OPERATING.md`: read `tier queue` again after marking a PR ready |
| **A task's own text carried a false claim** (2: #454, #358) **and a fix to an overclaim left it elsewhere** (1: #437) | Accept | All caught at review, and each is now a `docs/REVIEW.md` line (PRs #457, #475, #439) |
| **Conflicts between PRs that share a file** (2) | Defer | `docs/DEFERRED_WORK.md`, "Merging several PRs more efficiently", at the Phase 7 milestone |
| **One gate fix uncovering the next** (3 rounds, PRs #402, #406, #410) **and fixtures on a 14-character SHA** (219 tests failed until #410) | Accept | Settled at #410, which stated the rule meant to settle it. The lesson is in "Project-specific" |
| **A PR merged before the step its header said came first** (#473 before the v0.6.0 tag; no update ran in the 8 hours) **and your uncommitted settings change stopping `lead sync`** (2) | Accept | Both are steps of yours the lead can't hold. The first can't recur: later releases are tagged by the lead after the merge |
| **The lead's own slips** (a run ID logged before the run started; the waiter started with `&`) **and the architect's push to PR #396 while its review ran** | Accept | Once each, caught and corrected at once; the gate made the review cover the new head |
| **Narrative entries refused by the checks** (links not relative to `docs/`, 3; a missing `## <date>` heading, 2) | Accept | `tests/test_narrative.py` catches each in CI, before merge |
| **Usage unreadable in one run; GitHub 503s for 16 minutes in batch 1** | Accept | Both fail open by design: pacing fell back to three agents, and the commands retried |
| **A `docs/REVIEW.md` PR from most runs** (16 this phase) | Accept | Each is agents' work, merged without you, and the list is what reviewers read |
| **Cheap review notes, carried by the rule on cheap problems** (`steps.py` reads `weekly_resume` from the working tree; `tier classify` could say whether a review needs the `Checks done:` line; other loosening keys in the settings files aren't checked; the pending-release note isn't read when the owner-notes PR merges, and with sign-off off a release publishes before its version PR; the test author has no exit when every example is about wording; whether `steps` text and `batch.js` prompts count as documents for the testing rule; doctor's sections check pins the template's decisions marker; `lead-milestone` could skip a risk already copied; #380's untested case of a project with its own PR workflow) | Accept | None has come up again as a defect. The release notes apply only with `[release] at_milestone` on, which no project here uses. Treat printed `steps` text as documents: test that a command picks the right topic, not its wording |
| **Phase Log follow-ups marked drop** (#397's narrative entry quotes the first commit's word counts; the design called #387 Tier A; no tests for bold, list-prefixed or lower-case `Checked at` lines; #483's failed-read test not checking the printed reason) **and #440's narrative figure** (1,891 words, now 1,895, folded unchanged) | Accept | Each is cheap: the narrative is history, `tier classify` decides tiers, and the code handles those line forms |
| **This repo's `CLAUDE.md` heads its rules `## Rules`, where the template says "architecture rules"** (PR #491's review) **and where record 0069's "name the failure a new rule prevents" lives** | Accept | The heading reads the same to an agent; it goes to the owner-notes PR if a later change touches that section. Record 0069 states the test, and the rules review applies it; no third home is needed |
| **`CLAUDE.md` rules 6 (credentials) and 7 (no third-party content) didn't come into play** | Accept | Each guards a failure "Cost of failure" says matters; the rules review kept both as core controls |
| **Done in this PR** (`docs/RULES_REVIEW.md`'s stale driver line and CC-04's expiry; `docs/phases/phase-6.md`'s goal line and owner steps; the proposal's row 3; record 0034's status; GH-20's lines; risk entries 11 to 13; the plan's "next release") | Accept (done) | |

Statuses: 3 address (1 process task, 1 product task, 1 documents task); 1 defer; 14 accept.

**What this phase taught about the method** is recorded in `docs/AUTOMATION.md`, "Project-specific".

## Next phase

**The plan has no Phase 7; you set its goal.** Proposed: **evidence beyond this repo.** Rework the evaluation fixture and run the suite against the no-plugin baseline (`docs/DEFERRED_WORK.md`), run the setup demo in a fresh repository, and run CC-30's agent-session check; then decide #24 (listing the plugin) on that evidence. Alongside it, the reviewer's token cost from the status table. An alternative is a second round of cuts aimed at the lead's skill (4,693 words, the largest role) and the reviewer's reading, if you want the 20% word target met first.

**Found this phase that changes the plan:** none beyond the above. No settings question is recommended: every autonomy setting stays at its default.

## Cost of failure

**Unchanged for the next phase, apart from the release hold.** The stage is still development before any release to anyone else, with you as the only user and two projects on your installed copy. Tagged releases mean an update installs exactly the commit the release review ends at, so the hold on merges between the review and your update has ended; PR #491 removes its sentence from "Cost of failure". This PR doesn't change `CLAUDE.md`.
