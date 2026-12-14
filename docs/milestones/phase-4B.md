# Phase 4B milestone report

**Settings in force:** none. `[limits] weekly_resume`, `[milestones] sign_off` and `[tiers] early_project` are all at their defaults (`false`, `owner`, `false`, read with `gc-factory config get --gate`), so the owner signs off this report by merging it.

Phase 4B, "Lessons from the first project", ran from 16:51 UTC on 5 December (PR #91, its first merge) to 21:32 UTC on 14 December 2026, in batches 2 to 33. It set out to fix the frictions the owner's analysis of the first alpha-test project found in the plugin's own defaults, before Phase 5 scripts the delivery manager's loop. The exit criterion asked for the phase's tasks merged or closed by an investigation's result (task 107 excused while the owner holds task 28), `factory-init` offering local checks by default, this repo's default branch protected, and the tests and CI passing.

**Takeaways.** All of that is on `main`. The plugin is at 0.3.0, and both projects run it from the owner's installed copy. A project can now run its merge check on its own machine instead of on GitHub Actions, which is what stopped the alpha-test project's merges; agents clean up their worktrees; long work stays out of a delivery manager's rounds, and `gc-factory watch` watches it with a script; narrative entries no longer collide; and `main` here is protected. Agents merged 39 of the 58 PRs that changed the plugin (67%), below the target of at least 80% and below Phase 4's 79%: this phase changed the merge gate and the method more than any before it, and those changes go to the owner by rule. No agent merge was reverted, but at least 6 of 39 (15%) needed a later fix, over the target of at most 1 in 10 and level with Phase 4. The method then asks for a tier rule to tighten, or the owner to accept the rate with a reason: that choice is in the status table. No PR needed a size waiver, against 3 in Phase 4.

**Caveats.** The gate's trust of a local status can't be shown in this repo, which stays in Actions mode; its tests show it. Six residual risks were referred to the owner and accepted, and the known-risks document now lists eight. Task 107 (the amount of parallel work as a setup choice) carries forward, waiting on task 28, which the owner holds. Two questions about the alpha-test project are open (see "Risks").

## Try it

1. In this repo, run `gc-factory doctor`: it should say `healthy`, with `merge check`, `branch protection` and `delete head branches` all `ok`.
2. In an empty folder, run `git init` and `uv init --bare`, then `gc-factory init --owner example-owner --repo example-owner/demo`, then look at `.factory/config.toml` (`where = "local"`, `required = []`) and `.github/workflows/ci.yml` (nightly and on request, not on every push).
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

Merging this report confirms every `Confirm later` entry from the phase that the owner hasn't already approved. The owner approved the entries on the 22 PRs the owner merged, among them #122, #146, #150, #155, #160, #163, #168, #169 and #170, by merging them. The rest are below, grouped, each with how to undo it.

<details><summary>The phase design (PRs #112, #119, #135, #145, #174, #211)</summary>

- Every design decision is listed, each with its undo, in `docs/phases/phase-4B.md`, "Decisions to confirm later". The ones with most effect: Phase 4B before Phase 5; the exit criterion and demo, which excuse task 107 while task 28 is held; a failed read of the usage limits uses the strictest values the clone holds, not a pause (built by PR #154; undo: `fallback_limits` in `usage.py`); and in a test-first task, a confirmed reformat goes in its own PR (undo: teach `test_author_commits` to skip a leading confirmed reformat).
- The architect, when filing tasks: task 175 labelled `needs-human`, so the release PR is Tier C (undo: remove the label); the release rule in "Project-specific" and CC-13, not a decision record (undo: write a record); task 176's `conftest` gives every `tmp_path` a backslash and a space (undo: the fixture in `tests/conftest.py`); task 184's `lead sync` as its own command (undo: a step in `lead start`); task 207 as record 0053, superseding 0039 in part, not an edit of 0039 (undo: edit 0039 and withdraw 0053).

</details>

<details><summary>The merge gate and tiers (3)</summary>

- **PR #125:** a "Merge after" note shows only at `awaiting-owner`, and "skipped" is accepted only as a whole clause. Undo: the stage check and the clause rule in `tier.py`.
- **PR #166 (task 165):** Tier B, because it fails towards installing `ci.yml`. Only `pull_request` counts as running on PRs, read by indentation with no YAML parser, and `--with-ci` errors rather than skips. Undo: `runs_on_pull_requests` in `setup.py`.
- **PR #164 (task 78):** a project's own `ci.yml` counts as its own CI. Undo: `init`'s CI detection in `setup.py`.

</details>

<details><summary>Checks, nightly runs and CI templates (7)</summary>

- **PR #180 (task 100):** a nightly run in Actions mode too, which the plan didn't ask for; the worker narrowed the test author's `{{` assertion to unrendered placeholders, because `ci.yml` holds `${{ ... }}`. Undo: drop `schedule` from the Actions template.
- **PR #181 (task 101):** the question is `factory-init` step 3, item 8; six setup tests pass `--checks actions`; `doctor`'s minutes estimate makes up to about 32 `gh` calls; a non-dict reply warns `can't estimate:`. Undo: the step order in the skill; the estimate in `doctor.py`.
- **PR #185 (task 102):** a latest nightly that was cancelled or timed out reads `didn't finish`; a failed latest run stays FAILED past 26 hours. Undo: `nightly.py`'s conclusion map.
- **PR #187 (task 183):** the CI templates document `wrapper` and `timeout_minutes` rather than honour them; GH-13 to GH-15 added. Undo: pass `timeout_minutes` to each step and raise the job's limit.
- **PR #197 (task 191):** `lead finish` no longer prints the nightly line, and "has commits not on origin" shows only when the ancestry check confirms it. Undo: the call in `lead.py`; the single message.
- **PR #198 (task 190):** Actions runs are counted per PR by `head_branch` (GH-16); `init` refuses a `--checks` that disagrees with a kept config, and exits on a kept config with an unknown key. Undo: the flag wins with a warning.
- **PR #201 (task 199):** a nightly run queued for 52 hours with nothing passed or failed reads as stuck; GH-17. Undo: the threshold in `nightly.py`.

</details>

<details><summary>The lead, agents and watch (6)</summary>

- **PR #124 (task 103):** leftover worktrees are found by their `agent-<id>` folder. Undo: match by branch in `lead.py`.
- **PR #144 (task 137):** the PreCompact hook's wording. Undo: remove its entry in `hooks/hooks.json`.
- **PR #156 (task 105):** `pytest-timeout` as a development dependency, 300 s per test, and raised word-count budgets. Undo: `pyproject.toml` and the budgets.
- **PR #189 (task 182):** the test-author brief is kept, and both trailer layouts are accepted. Undo: restore the last-paragraph rule and add a brief sentence.
- **PR #193 (task 184):** `lead sync` prints only `update_main`'s warnings. Undo: print `config.warnings`.
- **PR #213 (task 109):** a look that falls on :00 or :30 moves a minute later; `watch plan` refuses an empty `status_command`; `watch` refuses when the default branch has no config, rather than reading the working tree; a running watcher counts as work in flight, so the lead session stays open for the job. Undo: the nudge rule in `looks`; the two checks in `watch.py`; the work-in-flight line in the lead skill.

</details>

<details><summary>Documents (4)</summary>

- **PR #159 (task 158):** the stale-after-another-merge case is folded into the PR #80 line of `docs/REVIEW.md`, with no narrative entry. Undo: split the line.
- **PR #178 (task 176):** the `docs/REVIEW.md` line on `shlex.quote` and `tmp_path`. Undo: delete the line.
- **PR #204 (task 203):** the lead wrote the three-line PR itself. Undo: revert it.
- **PRs #206 and #208 (tasks 205 and 207):** record 0053 names "a ruleset condition agents' credentials can't meet" and a non-admin account as what would close API merges, from GitHub's documentation, not a live test; this repo's `docs/AUTOMATION.md` copy keeps 0039's sentence until the next upgrade; one `docs/CONFIGURATION.md` clause changed. Undo: "none planned" in 0053; edit the copy now.

</details>

<details><summary>Accepted by the lead without a further review (cheap)</summary>

- Reworks: PR #136's last commit, #146's rework, #155's wording rework, #169's rework (tests, documents, GH-09 and one comment line in `tier.py`, after a review with no defects), #177's documentation fix. Rebases after review on PRs #140, #141 and #146, and #147's first rebase. PR #154's rework rewrote an existing test and merged without the second review that needed: cheap, because a bug on `main` reaches no project until the owner updates the plugin. Undo for any of them: a review now, and a fix if it finds a defect.
- The lead: `gc-factory protect` is the owner's step after task 162 merges (repository settings, `CLAUDE.md` "Workflow"). Undo: let the lead run it.

</details>

**Your own decisions this phase, for the record:** the name Phase 4B, and its tasks (#70, #78, #94, #132 in; #28 on hold); both projects on the installed plugin (record 0045); task PRs never raise the version; the residual risks on PRs #123, #136, #145, #147 and #150, and entry 7; a known-risks document, shipped to projects; working past the weekly threshold until its reset, one agent at a time (8 December); computed word counts, not committed ones (#167); no alpha-test PR for `statuses = ["local-checks"]`; release 0.3.0 after PR #170; CC-13's evidence; PR #150's reformat as the first commit; cheap review notes carried to the milestone; branch protection with the admin bypass, applied 13 December.

## What was built

- **Where checks run** (#97 to #102, #172, #183, #190, #191, #199): a setup choice, local by default, with `gc-factory checks` running lint and tests on the owner's machine and posting a status the gate trusts only at the default branch's tip; a nightly GitHub run; the last nightly result in `status` and `lead start`; and an estimate of Actions minutes for a private repository.
- **GitHub settings** (#70, #78, #165, #162): `gc-factory protect` and `doctor`'s checks of branch protection and auto-delete; `init` keeps a project's own CI.
- **Agents that don't block or leave mess** (#103, #105, #109): clean worktrees and one command for leftovers; long work out of a delivery manager's rounds and a time limit on every test; `gc-factory watch`.
- **Records and limits** (#95, #167, #106, #110, #113, #132, #129): briefs kept short with a computed word count; narrative entries as files; a setting change as its own question PR; config commands and usage limits read from the default branch; the size count.
- **Knowing what we rely on** (#94, #151, #161, #203, #205, #207, #210): the dependency assumptions register, and the known-risks document, shipped to projects.
- **Releases** (#127, #175, #192): 0.2.0 and 0.3.0, and this repo running from the installed plugin.

Agents merged 39 PRs ([label `agent-merged`](https://github.com/4OH4/gc-factory/pulls?q=label%3Aagent-merged)): 91, 112, 116, 119 to 121, 124, 125, 135, 143 to 145, 148, 149, 154, 156, 159, 164, 166, 174, 178 to 181, 185, 187 to 189, 193, 196 to 198, 201, 204, 206, 208, 211 to 213. The owner merged 22: 122, 123, 136, 139 to 141, 146, 147, 150, 152, 153, 155, 157, 160, 163, 168 to 170, 177, 186, 195, 202.

## Deferred work

No entry in `docs/DEFERRED_WORK.md` was due: two look again at the Phase 5 milestone or after the first full eval run, and the rest when the owner chooses or a condition arrives. Five entries are added, from the status table below.

## Risks and parked work

- **Known risks.** One added: **entry 8, an agent's comment can lower the size count** (PR #150; the owner, 13 December). None removed: no merged change closed an entry. Entry 7 was written directly by PR #212.
- **Alpha-test project, the owner's questions:** whether it has the deny rule `Bash(gh api *statuses*)` that this repo now has (pushed 14 December), and whether its own `docs/RISKS.md` needs entry 7. There a forged passing check would merge failing code to its `main`.
- **Carried forward to Phase 5:** #107 (waits on #28), #28 (on hold), #24 (the owner's decision).
- No PR is parked, and no cloud resources are running.

## Process measures

The numbers in `docs/AUTOMATION.md` §10, counted from the Phase Log and GitHub.

| Measure | What it counts, and which way is better | Target | Phase 4B | Phase 4 |
|---|---|---|---|---|
| PRs merged by agents | Share of PRs changing the plugin that agents merged through the gate. Higher is better | At least 80% | **39 of 58 (67%), missed.** The owner merged 19 plugin PRs, each Tier C by rule: changes to the gate or tier rules (#123, #150, #157, #169, #170), the method or `templates/CLAUDE.md` (#122, #139, #141, #146, #163, #168), `needs-human` investigations and decisions (#140, #147, #155, #160), releases (#136, #177), and #153 and #202. The other 3 (#152, #186, #195) were this repo's own setup. Counted from PR #91 (16:51 UTC, 5 December); the owner's PR #93 (13:19, the analysis guide) and PR #80 (Phase 4's report) belong to Phase 4 | 26 of 33 (79%) |
| Stop-the-line events | Work paused for what only the owner could do. Fewer is better | As few as possible | **At least 13:** 6 risks referred and accepted (PRs #123, #136, #145, #147, #150, and #169's, which became entry 7); 6 pushes or commits refused by the classifier, passed to the owner; 1 design decision (PR #150 parked on 13 December until the owner chose how the reformat is counted); 0 size waivers. The owner's other decisions in the chat (see "Decisions to confirm") aren't counted here, so this is a lower bound, not like-for-like with Phase 4 | 22, counting the owner's decisions, 10 refused pushes and 3 waivers |
| Agent merges reverted or needing a behaviour fix | How often an agent merge was wrong. Lower is better | At most 1 in 10 | **0 reverted; at least 6 of 39 (15%), over the target:** PR #124 (task 103; its printed worktree-removal command broke on a path that needs quoting, fixed by PR #178, task 176); PR #164 (task 78; it counted any workflow as CI, changed by PR #166, task 165); PR #180 (task 100; fixed by PR #187, task 183); PR #181 (task 101; PR #198, task 190); PR #185 (task 102; PR #197, task 191); PR #197 (task 191; PR #201, task 199). Each was found by a later review, not by a project | 4 of 26 (15%) |
| Decisions the owner overturned | Lower is better | At most 1 in 5 | **1:** committed word counts, replaced by computed ones (#167, record 0052) | 2 |
| Rework rounds per PR | Lower is better | Falling | **At least 16 PRs reworked**, from the batch reports (#125, #136, #146, #150, #154, #155, #163, #168, #169, #170, #177, #181, #202, #206, #211, #213, the last twice); batches 25 to 27 needed none. Separately, 10 PRs needed a narrow review or the lead's acceptance after a rebase alone | 28 rounds on 17 of 38 |
| Defects review found that tests should have caught | Lower is better | Falling | **At least 5** (#125, #163, #181 twice, #213), plus untested guards that mutation checks found in #170 (6), #150 (3) and #213 (2) | 6 |
| Tasks reworked because the plan was wrong | Reported | Reported | **4:** #95's committed counts (#167), #129's count (#209), #132's fallback (#142), and record 0039's claim about protection (#207) | 6 |
| Usage pauses | Reported | Reported | **1** five-hour pause (5 December, 18:57 to 21:24 UTC); the weekly limit reached 98% under the owner's override (9 December) | 0 |

## Process review

**Against the last milestone.** No size waivers (3 in Phase 4) and fewer refused pushes (6 against 10). The share of agent merges needing a later fix was level at 15%, still over target. The stop-the-line count isn't comparable, because this phase's doesn't count each decision of the owner's. The share agents merged fell, because the phase's work was mostly gate and method changes, which go to the owner by rule. Rework fell through the middle of the phase and returned on new designs (#150, #213). `CLAUDE.md` grew from 2,529 to 2,676 words (`gc-factory doctor`: 1,205 in project sections). Every project rule in it came into play.

**How the last milestone's changes turned out.** All six of Phase 4's addressed items were built: refused pushes and commits fell from 10 to 6; the size limit now counts what a reviewer reads (no waiver needed); the wording-only rework rule (#131) and `tier classify`'s size line (#128) are in use; the version is raised by release, not per PR (#139). The plugin went from 0.1.0 to 0.3.0 during the phase, and this repo's method copy with it (PRs #152, #195).

**The owner's own friction.** The owner pushed their own settings commit after it held `main` for a session; ran #108's overnight test; and was asked six times to accept a residual risk.

| Item | Status | Evidence and recommendation |
|---|---|---|
| **Agent merges needing a later fix: at least 6 of 39 (15%), over the target of at most 1 in 10** (measures) | **Your decision** | `docs/AUTOMATION.md` §10: an exceeded failure rate tightens the tier rules through a Tier C PR, or the owner accepts it with a reason. All six were found by later reviews, none by a project, and none loosened the gate or a tier rule. Five of them were in new code that reads GitHub or writes a project's CI (nightly reporting, the Actions-minutes estimate, the CI templates, `init`'s CI detection), and one was a printed command. **Option A, tighten:** a PR that adds a `gc-factory` command or a CI template goes to the owner (Tier C). It would have sent PRs #180, #181 and #185 to you, and lowered the share agents merge further. **Option B, accept:** each fix is cheap by "Cost of failure", because a bug on `main` reaches a project only through a release and your update, and review caught all six. **Recommendation: B**, and keep the measure. If Phase 5 is also over 1 in 10, take A. **Measure:** the rate at the Phase 5 milestone |
| **A rebase after review sends a PR back to review** (proposal) | **Address (process)** | 10 PRs (#122, #123, #140, #141, #146, #147, #155, #157, #160, #170) lost `merge-now` after a rebase and needed a narrow review or the lead's acceptance. Recommendation: `tier queue` keeps the review's stage when `git range-diff` shows the PR's own lines unchanged. Tier C (the queue feeds the gate). **Measure:** narrow rebase-only reviews per phase, 10 now, target 0 |
| **The size count shows only after a push, and a trim to fit dropped behaviour** (batch 33) | **Address (process)** | PR #213's worker pushed once only to read its size, then trimmed 450 source lines to 391 and dropped an encoding guard and a test that the PR text still claimed. Recommendation: `gc-factory tier classify` takes a local branch, so a worker sees the count before pushing, and one worker-brief line: diff a trim commit against the one before it. **Measure:** pushes made only to read the size, and behaviour lost to a trim, both 0 |
| **`gc-factory watch` follow-ups** (PR #213's review) | **Address (product task)** | A re-plan without `--started` resets the start time, giving a spurious first look and a wrong duration; two surviving mutations (`pid_alive`, the recorded first look); `--first-look` without `--expect` isn't saved; `lead start` lists record files without checking job names and suggests `watch plan` for a finished job; record writes aren't atomic. **Measure:** the two mutations caught |
| **Untested guards in gate code** (PR #150's review: three one-line guards in `first_commit_reformat` that no test reaches) | **Address (product task, test)** | The gate's code matters by "Cost of failure", so an untested guard there is worth a test even though each one fails closed. Add them to the `watch` test task above, as one test task. **Measure:** the three guards and `watch`'s two mutations caught |
| **REVIEW.md patterns not yet added** (proposals, batches 23 to 33) | **Address (product task, docs)** | About twelve reviewers' lines from PRs #150, #160, #163, #170, #213 and batches 23 to 32 wait. One docs task adds them. **Measure:** none of them recurs in a review |
| **The rule 7 name check is run by hand** (proposal) | **Address (product task, test)** | Delivery reviews ran lint, tests and CI, but skipped the name check twice (#159). Recommendation: the check as a test in `tests/`, so CI runs it. `claude plugin validate` can't run in CI and stays a manual step. **Measure:** no PR merges with a name the rule forbids |
| **Refused shell commands** (13 batches) | Accept | Task #130's harness block is in the briefs, and refusals fell: none in batches 18 and 33. The classifier's choices are not ours to change. Batch reports keep counting them |
| **The harness and the installed copy** | Accept | Each comes from Claude Code or from the installed plugin lagging `main`, not from the method, and costs a step or a warning: test authors can't prototype a fake in `scripts/`, which is refused as a source edit (batch 20); `uv run` warns in every worktree that `VIRTUAL_ENV` doesn't match (batches 20 and 33); the Monitor tool's schema wasn't loaded in a delivery manager, so it handed back early and was woken again (batch 26); the installed 0.3.0's `tier tests` falsely flags a `Test-Author:` trailer set off by a blank line, fixed on `main` by PR #189 and reaching projects at the next update (PR #150) |
| **Resolved during the phase** | Accept | Record numbers taken twice (the lead assigns them now); `word_counts.toml` conflicts (#167); the backslash in pytest's folder (#178, #189); `Test-Author:` trailers in their own paragraph (#189); narrative conflicts (#146); the task's model line missed (the lead names it); review notes breeding tasks (the owner's 13 December rule); a `needs-human` label removed after its question was answered (restored; it is a tier input); the owner's commit holding `main` (pushed) |
| **One-offs caught by review or a check** | Accept | Task text the tests contradicted (#183, #184); the lead's reversed scope comment (#184); a fake answering any path (#181); test assertion changes by a worker, with reasons (#198, #213); a test author's force push (#150); a rebase worker resolving one conflict per commit (#170); stale `.pyc` files in mutation checks; `!` commands in VS Code reaching the lead as text; a staged edit left in a worktree; a `Closing:` message that found no lead (batch 31); plan defects found at review; a lead session closed without `lead finish`; a board read missed after a merge; Ruff ISC004; concurrent `git fetch` locks; a delivery manager that started its first worker without naming the review round, so all reviews ran after all workers (batch 26, no cost); task 199 asking for a test through `gc-factory checks` that could never fail, so the test author called `checks._fetch` directly; `status --since` listing the lead's own log notes; task 70 putting the owner's steps in "For human review", which belongs to the reviewer; PR #150's branch keeping two superseded commits in its history |
| **Cheap review notes, carried by the owner's rule** | Accept | Each fails closed, is wording only, or needs a case not yet seen: batch 27's (the 52-hour clock's tests, the `Nightly.when` comment, GH-17); PR #208's two understatements; PR #211's and #212's wording; #170's (`FETCH_HEAD` shared by two runs, the setup test, `\` in `setup_command`); #160's, #156's, #157's, #165's, #163's, #154's, #148's and #149's; the earlier notes on #120 to #125 and #140 to #146; the stalled delivery manager with nowhere to send a PR; `narrative fold` leaving relative links; #147's rule having no record (its narrative entry has the reason). None has come up again as a defect |
| **#147's proposed follow-ups** (the setup command on a clean checkout, hook and config warnings) | Accept | In `docs/RISKS.md` entry 2, by the owner's choice |
| **`tier queue` doesn't show a PR's size notes** (PR #150's review) | Accept | `gc-factory tier classify <PR>` prints them, and the queue is a one-line summary per PR; the gate reads them at merge either way |
| **The reformat route can't run end to end** (PR #150's review) | **Defer** | `tier classify` counts the reformat before any review confirms it, so an oversized reformat PR still stops at `merge blocked` and needs the owner's waiver. No PR has needed it yet. `docs/DEFERRED_WORK.md` |
| **This repo's method copy lags the plugin's** (record 0039's claim that protection with no bypass closes every route; §7.2 and §9 on the size count, record 0054) | **Defer** | These are in the method part, which the next upgrade replaces, after a release the owner calls. `docs/DEFERRED_WORK.md` |
| **Claude Code's Bash sandbox, to keep agents' code inside their worktree** (task 113) | **Defer** | Would close RISKS.md entry 2 and narrow entry 5; untested. `docs/DEFERRED_WORK.md`, at the Phase 5 milestone |
| **Seed `templates/docs/REVIEW.md` with the general patterns** (proposal) | **Defer** | Useful once a second project builds its own list; the alpha-test project is the only one. `docs/DEFERRED_WORK.md` |
| **The dependency register's `silent` entries were not checked this milestone** | **Defer** | `docs/AUTOMATION.md` "Project-specific" asks for each `silent` entry to be checked at each milestone. This phase confirmed CC-03 (a background command's exit wakes an idle session, task 108), CC-13 and CC-14 (plugin updates) on Claude Code 2.1.334, and part of the branch-protection entry. Most of the other 20 `silent` entries have never been confirmed, and each needs a live run. `docs/DEFERRED_WORK.md`, at the Phase 5 milestone |
| **A project hook for `lead-milestone`** (proposal, PR #155) | Accept | The dependency register's check is in "Project-specific", and the name check becomes a test (above), which leaves the hook nothing to do |

Statuses: 1 for your decision, 6 address (2 process tasks, and 4 rows for 3 product tasks: the gate's guard tests join the `watch` test task), 8 accept, 5 defer.

**What this phase taught about the method** is recorded in `docs/AUTOMATION.md`, "Project-specific".

## Next phase

**Next is Phase 5, "Automate the loop".** Its tasks aren't written. Before the architect writes them, `docs/PHASE_5_FINDINGS.md` should be re-read against what this phase changed in the loop: rounds with no long waits (#105), `gc-factory watch` (#109), `gc-factory checks` (#99), and, when #28 is released, the parallel-work setting (#107). In local mode no CI runs on a PR, so a session started by GitHub events would react to the `gc-factory/checks` status, not a check-run event. Lead sessions started by GitHub events still need the owner's consent to try a cloud routine.

**Proposed for Phase 5's start:** the two process tasks and three product tasks in the table above, then the architect's design.

## Cost of failure

**Unchanged for Phase 5.** The stage is still development before any release, with the owner as the only user and two projects on the owner's installed copy. Branch protection on `main` changes no line. Agents act as an admin, so the bypass covers them (record 0053, `docs/RISKS.md` entry 5). And a bug merged to `main` still reaches no project until the owner updates the plugin. `CLAUDE.md` is not changed.
