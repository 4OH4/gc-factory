# Phase 4B milestone report

**Settings in force:** none. `[limits] weekly_resume`, `[milestones] sign_off` and `[tiers] early_project` are all at their defaults (`false`, `owner`, `false`, read with `gc-factory config get --gate`), so the owner signs off this report by merging it.

Phase 4B, "Lessons from the first project", ran from 17:20 UTC on 5 December to 21:32 UTC on 14 December 2026, in batches 2 to 33. It set out to fix the frictions the owner's analysis of the first alpha-test project found in the plugin's own defaults, before Phase 5 scripts the delivery manager's loop. The exit criterion asked for the phase's tasks merged or closed by an investigation's result (task 107 excused while the owner holds task 28), `factory-init` offering local checks by default, this repo's default branch protected, and the tests and CI passing.

**Takeaways.** All of that is on `main`. The plugin is at 0.3.0, and both projects run it from the owner's installed copy. A project can now run its merge check on its own machine instead of on GitHub Actions, which is what stopped the alpha-test project's merges; agents clean up their worktrees; long work stays out of a delivery manager's rounds, and `gc-factory watch` watches it with a script; narrative entries no longer collide; and `main` here is protected. Agents merged 39 of the 58 PRs that changed the plugin (67%), below the target of at least 80% and below Phase 4's 79%: this phase changed the merge gate and the method more than any before it, and those changes go to the owner by rule. No agent merge was reverted, and 4 of 39 needed a later fix, at the target's limit of 1 in 10. No PR needed a size waiver, against 3 in Phase 4.

**Caveats.** The gate's trust of a local status can't be shown in this repo, which stays in Actions mode; its tests show it. Six residual risks were referred to the owner and accepted, and the known-risks document now lists eight. Task 107 (the amount of parallel work as a setup choice) carries forward, waiting on task 28, which the owner holds. Two questions about the alpha-test project are open (see "Risks").

## Try it

1. In this repo, run `gc-factory doctor`: it should say `healthy`, with `merge check`, `branch protection` and `delete head branches` all `ok`.
2. In an empty folder with a `pyproject.toml` (`uv init --bare`), run `gc-factory init --owner example-owner --repo example-owner/demo`, then look at `.factory/config.toml` (`where = "local"`, `required = []`) and `.github/workflows/ci.yml` (nightly and on request, not on every push).
3. On any open PR, run `gc-factory tier classify <PR>`: it prints the PR's size against the limits.
4. Next time a long command runs in the lead session, `gc-factory watch plan` gives the times the lead looks at it, instead of the lead polling.

What agents ran, from a checkout of `main` at 9fac3a0, against the demo in `docs/phases/phase-4B.md`:

| Step | Result |
|---|---|
| 1. `gc-factory phase` | `4B`; `log where --phase 4B` prints issue #126 |
| 2. `init` in a scratch folder | `where = "local"`, `required = []`, a `ci.yml` on `schedule` and `workflow_dispatch`; `doctor --offline` there: `merge check ok (local)` |
| 3. `gc-factory checks <open PR>` | On this report's PR #214: `merge check: GitHub checks green at 41780e9`; nothing posted (Actions mode) |
| 4. `doctor`, `protect --dry-run` | `healthy`; merge check, branch protection (with the admin bypass) and delete head branches `ok`; no `actions minutes` line; the dry run changes nothing |
| 5. `tier classify 186` (the branch-protection config PR) | Tier C, with the note that frames it as a settings question |
| 6. A sentence added to `agents/worker.md` | `worker +6`, every other role `+0` |
| 7. `lead start` | One ready-to-run command for two leftover worktrees (14 December) |
| 8. Narrative fold | This PR folds the phase's 27 entry files |
| 9. `gc-factory version` | `0.3.0`; `doctor`: `method version ok` |
| 10. `tier classify 213` | `399 of 400 source lines, 1017 of 1500 lines in total` |
| 11. `gc-factory usage` | Both limits and `parallel: 10`, with no fallback line |

**Untested by agents:** `factory-init` end to end on a fresh private repository on GitHub (creating it is the owner's step), and with it the gate accepting a local status in practice; `#98`'s tests show the rule (`uv run pytest -q tests/test_tier.py`).

## Goal check

| Part of the exit criterion | Evidence | Met? |
|---|---|---|
| The phase's tasks merged, or closed by an investigation | Every Phase 4B task is closed except #107, #28 and #24. The investigations closed with their results: #104 (agents a delivery manager starts run in the foreground, PR #140), #108 (a background command's exit wakes an idle lead session in about a second, and an 8 h 20 min run ended normally; record 0055), #113 (PR #147) | Yes |
| Except #107 while #28 is held | #28 is on hold at the owner's request; #107 depends on it. #24 (a marketplace listing) is the owner's decision | Excused |
| `factory-init` offers local checks by default and reaches a green `factory-doctor` | PRs #170, #180, #181; demo step 2 offline. The run on a fresh GitHub repository is the owner's | Script yes; full run is the owner's test |
| This repo's default branch is protected | The owner merged PR #186 and the lead ran `gc-factory protect` on 13 December: a ruleset requiring a PR, with no force push or deletion, and an admin bypass. Record 0053 says what that does and doesn't stop | Yes |
| Tests and CI pass | 1,720 tests pass offline at 9fac3a0, and CI (`lint`, `test`) passed on PR #213, the last merge | Yes |

## Decisions to confirm

Merging the Tier C PRs has already confirmed their own `Confirm later` entries. The rest are in the Phase Log ([issue #126](https://github.com/4OH4/gc-factory/issues/126), "Decisions to confirm"), each with how to undo it. The ones with most effect:

- **A failed read of the usage limits uses the strictest values the clone holds** (PRs #145, #154), not a pause. Undo: `fallback_limits` in `usage.py`.
- **The size limit counts removed lines towards the total only, and counts from after a confirmed first-commit reformat** (PR #150, record 0054). The commits from the reformat to the head must form one line; a compare of 300 or more files leaves nothing out. In a test-first task a reformat goes in its own PR. Undo: `size_counts` and `first_commit_reformat` in `tier.py`.
- **Local mode's gate accepts a `success` status only with a valid run record, tested against the default branch's current tip** (PRs #169, #170); a failing check run still blocks when its name is in `[checks] statuses`.
- **`gc-factory protect` only tightens:** it never adds a bypass, turns auto-delete off or deletes a ruleset (PR #160).
- **`gc-factory watch`** (PR #213): a look that falls on :00 or :30 moves a minute later; `watch` refuses when the default branch has no config, rather than reading the working tree; a running watcher counts as work in flight, so the lead session stays open for the whole job.
- **The CI templates document `wrapper` and `timeout_minutes` rather than honour them** (PR #187). Undo: pass `timeout_minutes` to each step.
- **Reviews stop turning merely cheap notes into tasks;** they carry to the milestone, where this report gives each a status (owner, 13 December).
- **Accepted as cheap without another review:** the reworks and rebases the Phase Log lists, including PR #154's rework, which rewrote a test and merged without the second review that needed.

## What was built

- **Where checks run** (#97 to #102, #172, #183, #190, #191, #199): a setup choice, local by default, with `gc-factory checks` running lint and tests on the owner's machine and posting a status the gate trusts only at the default branch's tip; a nightly GitHub run; the last nightly result in `status` and `lead start`; and an estimate of Actions minutes for a private repository.
- **GitHub settings** (#70, #78, #165, #162): `gc-factory protect` and `doctor`'s checks of branch protection and auto-delete; `init` keeps a project's own CI.
- **Agents that don't block or leave mess** (#103, #105, #109): clean worktrees and one command for leftovers; long work out of a delivery manager's rounds and a time limit on every test; `gc-factory watch`.
- **Records and limits** (#95, #167, #106, #110, #113, #132, #129): briefs kept short with a computed word count; narrative entries as files; a setting change as its own question PR; config commands and usage limits read from the default branch; the size count.
- **Knowing what we rely on** (#94, #151, #161, #203, #205, #207, #210): the dependency assumptions register, and the known-risks document, shipped to projects.
- **Releases** (#127, #175, #192): 0.2.0 and 0.3.0, and this repo running from the installed plugin.

Agents merged 39 PRs ([label `agent-merged`](https://github.com/4OH4/gc-factory/pulls?q=label%3Aagent-merged)): 91, 112, 116, 119 to 121, 124, 125, 135, 143 to 145, 148, 149, 154, 156, 159, 164, 166, 174, 178 to 181, 185, 187 to 189, 193, 196 to 198, 201, 204, 206, 208, 211 to 213. The owner merged 22: 122, 123, 136, 139 to 141, 146, 147, 150, 152, 153, 155, 157, 160, 163, 168 to 170, 177, 186, 195, 202.

## Deferred work

No entry in `docs/DEFERRED_WORK.md` was due: two look again at the Phase 5 milestone or after the first full eval run, and the rest when the owner chooses or a condition arrives. Four entries are added, from the status table below.

## Risks and parked work

- **Known risks.** One added: **entry 8, an agent's comment can lower the size count** (PR #150; the owner, 13 December). None removed: no merged change closed an entry. Entry 7 was written directly by PR #212.
- **Alpha-test project, the owner's questions:** whether it has the deny rule `Bash(gh api *statuses*)` that this repo now has (pushed 14 December), and whether its own `docs/RISKS.md` needs entry 7. There a forged passing check would merge failing code to its `main`.
- **Carried forward to Phase 5:** #107 (waits on #28), #28 (on hold), #24 (the owner's decision).
- No PR is parked, and no cloud resources are running.

## Process measures

The numbers in `docs/AUTOMATION.md` §10, counted from the Phase Log and GitHub.

| Measure | What it counts, and which way is better | Target | Phase 4B | Phase 4 |
|---|---|---|---|---|
| PRs merged by agents | Share of PRs changing the plugin that agents merged through the gate. Higher is better | At least 80% | **39 of 58 (67%), missed.** The owner merged 19 plugin PRs, each Tier C by rule: changes to the gate or tier rules (#123, #150, #157, #169, #170), the method or `templates/CLAUDE.md` (#122, #139, #141, #146, #163, #168), `needs-human` investigations and decisions (#140, #147, #155, #160), releases (#136, #177), and #153 and #202. The other 3 (#152, #186, #195) were this repo's own setup | 26 of 33 (79%) |
| Stop-the-line events | Work paused for what only the owner could do. Fewer is better | As few as possible | **6 risks referred and accepted** (PRs #123, #136, #145, #147, #150, and #169's which became entry 7); **6 pushes or commits refused** by the classifier, passed to the owner; **0 size waivers** | 22, with 10 refused pushes and 3 waivers |
| Agent merges reverted or needing a behaviour fix | How often an agent merge was wrong. Lower is better | At most 1 in 10 | **0 reverted; 4 of 39 (10%), at the limit:** #180 (fixed by #183), #181 (#190), #185 (#191), #197 (#199). Each was found by a later review, not by a project | 4 of 26 (15%) |
| Decisions the owner overturned | Lower is better | At most 1 in 5 | **1:** committed word counts, replaced by computed ones (#167, record 0052) | 2 |
| Rework rounds per PR | Lower is better | Falling | **At least 15 PRs reworked**, from the batch reports (#125, #136, #146, #150, #154, #155, #163, #168, #170, #177, #181, #202, #206, #211, #213, the last twice); batches 25 to 27 needed none. A further 10 narrow reviews followed rebases alone | 28 rounds on 17 of 38 |
| Defects review found that tests should have caught | Lower is better | Falling | **At least 5** (#125, #163, #181 twice, #213), plus untested guards that mutation checks found in #170 (6), #150 (3) and #213 (2) | 6 |
| Tasks reworked because the plan was wrong | Reported | Reported | **4:** #95's committed counts (#167), #129's count (#209), #132's fallback (#142), and record 0039's claim about protection (#207) | 6 |
| Usage pauses | Reported | Reported | **1** five-hour pause (5 December, 18:57 to 21:24 UTC); the weekly limit reached 98% under the owner's override (9 December) | 0 |

## Process review

**Against the last milestone.** Fewer owner interruptions (12 against 22), with no size waivers and fewer refused pushes, and fewer later fixes (10% against 15%). The share agents merged fell, because the phase's work was mostly gate and method changes, which go to the owner by rule. Rework fell through the middle of the phase and returned on new designs (#150, #213). `CLAUDE.md` grew from 2,529 to 2,676 words (`gc-factory doctor`: 1,205 in project sections). Every project rule in it came into play.

**How the last milestone's changes turned out.** All six of Phase 4's addressed items were built: refused pushes and commits fell from 10 to 6; the size limit now counts what a reviewer reads (no waiver needed); the wording-only rework rule (#131) and `tier classify`'s size line (#128) are in use; the version is raised by release, not per PR (#139). The plugin went from 0.1.0 to 0.3.0 during the phase, and this repo's method copy with it (PRs #152, #195).

**The owner's own friction.** The owner pushed their own settings commit after it held `main` for a session; ran #108's overnight test; and was asked six times to accept a residual risk.

| Item | Status | Evidence and recommendation |
|---|---|---|
| **A rebase after review sends a PR back to review** (proposal) | **Address (process)** | 10 PRs (#122, #123, #140, #141, #146, #147, #155, #157, #160, #170) lost `merge-now` after a rebase and needed a narrow review or the lead's acceptance. Recommendation: `tier queue` keeps the review's stage when `git range-diff` shows the PR's own lines unchanged. Tier C (the queue feeds the gate). **Measure:** narrow rebase-only reviews per phase, 10 now, target 0 |
| **The size count shows only after a push, and a trim to fit dropped behaviour** (batch 33) | **Address (process)** | PR #213's worker pushed once only to read its size, then trimmed 450 source lines to 391 and dropped an encoding guard and a test that the PR text still claimed. Recommendation: `gc-factory tier classify` takes a local branch, so a worker sees the count before pushing, and one worker-brief line: diff a trim commit against the one before it. **Measure:** pushes made only to read the size, and behaviour lost to a trim, both 0 |
| **`gc-factory watch` follow-ups** (PR #213's review) | **Address (product task)** | A re-plan without `--started` resets the start time, giving a spurious first look and a wrong duration; two surviving mutations (`pid_alive`, the recorded first look); `--first-look` without `--expect` isn't saved; `lead start` lists record files without checking job names and suggests `watch plan` for a finished job; record writes aren't atomic. **Measure:** the two mutations caught |
| **REVIEW.md patterns not yet added** (proposals, batches 23 to 33) | **Address (product task, docs)** | About twelve reviewers' lines from PRs #150, #160, #163, #170, #213 and batches 23 to 32 wait. One docs task adds them. **Measure:** none of them recurs in a review |
| **The rule 7 name check is run by hand** (proposal) | **Address (product task, test)** | Delivery reviews ran lint, tests and CI, but skipped the name check twice (#159). Recommendation: the check as a test in `tests/`, so CI runs it. `claude plugin validate` can't run in CI and stays a manual step. **Measure:** no PR merges with a name the rule forbids |
| **Refused shell commands** (13 batches) | Accept | Task #130's harness block is in the briefs, and refusals fell: none in batches 18 and 33. The classifier's choices are not ours to change. Batch reports keep counting them |
| **Resolved during the phase** | Accept | Record numbers taken twice (the lead assigns them now); `word_counts.toml` conflicts (#167); the backslash in pytest's folder (#178, #189); `Test-Author:` trailers in their own paragraph (#189); narrative conflicts (#146); the task's model line missed (the lead names it); review notes breeding tasks (the owner's 13 December rule); a `needs-human` label removed after its question was answered (restored; it is a tier input); the owner's commit holding `main` (pushed) |
| **One-offs caught by review or a check** | Accept | Task text the tests contradicted (#183, #184); the lead's reversed scope comment (#184); a fake answering any path (#181); test assertion changes by a worker, with reasons (#198, #213); a test author's force push (#150); a rebase worker resolving one conflict per commit (#170); stale `.pyc` files in mutation checks; `!` commands in VS Code reaching the lead as text; a staged edit left in a worktree; a `Closing:` message that found no lead (batch 31); plan defects found at review; a lead session closed without `lead finish`; a board read missed after a merge; Ruff ISC004; concurrent `git fetch` locks |
| **Cheap review notes, carried by the owner's rule** | Accept | Each fails closed, is wording only, or needs a case not yet seen: batch 27's (the 52-hour clock's tests, the `Nightly.when` comment, GH-17); PR #208's two understatements; PR #211's and #212's wording; #170's (`FETCH_HEAD` shared by two runs, the setup test, `\` in `setup_command`); #160's, #156's, #157's, #165's, #163's, #154's, #148's and #149's; the earlier notes on #120 to #125 and #140 to #146; the stalled delivery manager with nowhere to send a PR; `narrative fold` leaving relative links; #147's rule having no record (its narrative entry has the reason). None has come up again as a defect |
| **#147's proposed follow-ups** (the setup command on a clean checkout, hook and config warnings) | Accept | In `docs/RISKS.md` entry 2, by the owner's choice |
| **The reformat route can't run end to end** (PR #150's review) | **Defer** | `tier classify` counts the reformat before any review confirms it, so an oversized reformat PR still stops at `merge blocked` and needs the owner's waiver. No PR has needed it yet. `docs/DEFERRED_WORK.md` |
| **This repo's method copy keeps two out-of-date sentences** (record 0039's claim; the waiver sentence in "Project-specific") | **Defer** | They wait for the next upgrade, which follows a release the owner calls. `docs/DEFERRED_WORK.md` |
| **Claude Code's Bash sandbox, to keep agents' code inside their worktree** (task 113) | **Defer** | Would close RISKS.md entry 2 and narrow entry 5; untested. `docs/DEFERRED_WORK.md`, at the Phase 5 milestone |
| **Seed `templates/docs/REVIEW.md` with the general patterns** (proposal) | **Defer** | Useful once a second project builds its own list; the alpha-test project is the only one. `docs/DEFERRED_WORK.md` |
| **A project hook for `lead-milestone`** (proposal, PR #155) | Accept | The dependency register's check is in "Project-specific", and the name check becomes a test (above), which leaves the hook nothing to do |

Statuses: 5 address (2 process tasks and 3 product tasks), 7 accept, 4 defer.

**What this phase taught about the method** is recorded in `docs/AUTOMATION.md`, "Project-specific". **The dependency register:** this phase confirmed CC-03 (a background command's exit wakes an idle session; #108), CC-13 and CC-14 (plugin updates) and the usage read on Claude Code 2.1.334 and `gh` 2.102.0. The register's other `silent` entries were not checked again.

## Next phase

**Next is Phase 5, "Automate the loop".** Its tasks aren't written. Before the architect writes them, `docs/PHASE_5_FINDINGS.md` should be re-read against what this phase changed in the loop: rounds with no long waits (#105), `gc-factory watch` (#109), `gc-factory checks` (#99), and, when #28 is released, the parallel-work setting (#107). In local mode no CI runs on a PR, so a session started by GitHub events would react to the `gc-factory/checks` status, not a check-run event. Lead sessions started by GitHub events still need the owner's consent to try a cloud routine.

**Proposed for Phase 5's start:** the two process tasks and three product tasks in the table above, then the architect's design.

## Cost of failure

**Unchanged for Phase 5.** The stage is still development before any release, with the owner as the only user and two projects on the owner's installed copy. Branch protection on `main` changes no line. Agents act as an admin, so the bypass covers them (record 0053, `docs/RISKS.md` entry 5). And a bug merged to `main` still reaches no project until the owner updates the plugin. `CLAUDE.md` is not changed.
