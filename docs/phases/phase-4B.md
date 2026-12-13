# Phase 4B design: lessons from the first project

Phase 4B applies what the first alpha-test project taught (`docs/PROJECT_PLAN.md`, "Phase 4B"). Its tasks were written from the owner's decisions of 2026-12-05, and each carries its own design: the interfaces, the acceptance examples and the scope. This file sets the order, says which tasks share files, what the owner must do, and how the milestone is shown. Task 70's design stays in `docs/phases/phase-4.md`, "Task 70: what this design settles".

## Approach

**#114 goes first, alone, and has merged (PR #116).** Before it, the scripts read only whole-number phase names, so `gc-factory phase` couldn't see Phase 4B. It had to merge before the Phase 4 milestone report (PR #80): when that marks Phase 4 done, the current phase must already be 4B. So, on the owner's word, it was built while PR #80 waited for the owner's sign-off, rather than after the Phase 4 milestone closed. Every task in the milestone with no other dependency in the phase (#95, #96, #97, #103, #104, #108, #111, #113) has a `Depends on #114` line, and every other task waits through one of those. #117, filed after #114 merged, needs no such line. The design file is named as #114 specifies: `phase-<name>.md`, with the name exactly as `gc-factory phase` prints it.

**#175 is the 0.3.0 release,** which the owner called on 2026-12-12 after PR #170, so that the next update brings Phase 4B's work so far. It raises the version in the four places #127 did, and a task merged after it, such as #100 and #171, reaches neither project until the next release.

**Then the constraint and the narrative.** #95 records where options go; #167 later computes each role's word-count change against the default branch instead of committing it. #106 follows straight after #95: most tasks in this phase add a narrative entry, and once entries are files they stop colliding. #96 fixes the gate's text parsing before the gate's other changes.

**Tasks from the Phase 4 milestone.** The report the owner signed off (PR #80) marked several items "address", and the owner decided on 2026-12-05 that this repo runs the factory from the plugin installed in the owner's user scope, the same copy the alpha-test project uses, not from a pinned clone. #127 raises the plugin's version to 0.2.0 and records that decision. It runs at once, beside batch 2, and should merge before the owner updates the installed plugin when batch 2 finishes, so that the update brings 0.2.0 and `doctor` then shows both projects their method copy is behind. #128 makes `tier classify` print every PR's size, after #96. The three process tasks, each stating what should improve and its measure, follow: #129 (the size limit's count, after #128), #130 (one block on working under the harness, after #95 and #103) and #131 (no second review after a wording-only rework). #132 reads the usage thresholds from the default branch, so an uncommitted edit can't turn pacing off; the architect filed it in Phase 5, and the owner moved it here on 2026-12-05. It has no dependency and shares no code file with another task. #133, the late review follow-ups, stays in Phase 5. Of the report row that grouped #128 with two other fixes, `gc-factory phase` skipping a paused phase is done by #114, and the missing `merge-now` in `docs/ADOPTION.md` is in #70's list of documents. #24 (a listing in another marketplace) and #28 (on hold) were carried here from Phase 4; #24 is the owner's decision and needs no agent work until then.

**Then the tracks, in parallel where their code files differ:**

- *GitHub settings:* #70, after #106 (they share four code files), then #78, then #165. #70 is high risk and `needs-human`, so the owner merges it; this repo's one-line config PR follows the owner's update of the installed plugin, as `docs/phases/phase-4.md` describes.
- *Where checks run:* #97 and #96, then #98, #99, #100 (after #165), #101 (after #70 and #165) and #102. Local mode is offered by `factory-init` (#101) only once the gate can trust a local result (#98). This repo stays in Actions mode. Two tasks follow up PR #170's reviews of #99: #171 makes the lead-milestone skill's Delivery review run `gc-factory checks` and sends a merge check that fails outside the PR's code to the lead; #172 fixes a shared `FETCH_HEAD` and the setup command's escaping, after #100 and #101 because all three change `setup.py`.
- *Agents that don't block or leave mess:* #103; #104, then #105; #108, then #109; #107, which waits for #28 while the owner holds it.
- *The owner's settings and the factory's assumptions:* #110 (after #96 and #106); #111, then #94; #113.
- *Phase names:* #117, the two tests #116's review found missing. Tests only, with no dependency.
- *From the milestone:* #127 now; #128, then #129; #130; #131; #132.

**Shared files.** Code files decide what runs together: no two tasks in progress change the same script, skill or brief, except as noted below. Taken from each task's "Files / modules in scope":

- *Scripts:* `scripts/gc_factory/config.py` (#70, #97, #98, #99, #102, #106, #107, #109), `setup.py` (#70, #78, #99, #100, #101, #105, #165, #172), `checks.py` (#99, #172), `cli.py` (#70, #99, #103, #106, #107, #109), `tier.py` (#96, #97's docstring, #98, #110, #128, #129), `lead.py` (#102, #103, #109, #113), `doctor.py` (#70, #95, #101), `board.py` (#105, #107), `phaselog.py` (#107, #117's docstring).
- *Skills:* `skills/factory-init/SKILL.md` (#70, #78, #99, #100, #101, #105, #106, #107, #165), `skills/lead-start/SKILL.md` (#102, #103, #105, #106, #107, #109, #110), `skills/lead-milestone/SKILL.md` (#70, #95, #106, #110, #171), `skills/factory-doctor/SKILL.md` (#70, #95, #101, and #128's description line).
- *Briefs:* `agents/worker.md` (#96, #103, #106, #128, #129, #130), `agents/delivery-manager.md` (#99, #105, #107, #130, #131, #171), `agents/reviewer.md` (#96, #106, #129, #130), `agents/test-author.md` (#103, #130), `agents/architect.md` (#105, #106).
- *Templates:* `templates/CLAUDE.md` (#99, #106), `templates/github/workflows/ci.yml` (#100, #105).

Two kinds of overlap don't hold a task back, and whichever PR merges second rebases. First, the documents and templates where each task adds its own rows or section: `docs/ARCHITECTURE.md`, `docs/CONFIGURATION.md`, `docs/ADOPTION.md`, `README.md`, `templates/docs/AUTOMATION.md` and `templates/factory/config.toml` (#70, #97, #98, #99, #101, #102, #106, #107, #109, #132 each add a section). Second, a brief that two tasks change by a sentence each in different sections, as #96 and #103 do to `agents/worker.md`; so do #128 and #129 to the worker's size step, beside #130's block in "Environment", and #131 to the delivery manager's rework step, beside #130's block. #127 changes lines of `CLAUDE.md`, `docs/REVIEW.md` and `templates/docs/AUTOMATION.md` that no other task changes; it also rewrites `docs/AUTOMATION.md` "Project-specific", where #94 later adds a step.

The test files follow their scripts.

**Suggested batches.** Batch 1: #114 alone (merged). Batch 2: #95, #96, #97, #103, #111, #117, and the investigations #104 and #108. In it, #96 and #97 meet only in `tier.py`'s docstring, and #96 and #103 only in different sentences of `agents/worker.md`. Batch 3: #106 beside #113, then whatever the board shows Ready that shares no code file with them. #113 shares `lead.py` with #103, so it waits if #103 is still open. #70 starts after #106 merges, through its `Depends on #106` line, because the two share `config.py`, `cli.py`, `skills/factory-init/SKILL.md` and `skills/lead-milestone/SKILL.md`.

#127 runs at once, beside batch 2, as a one-task batch or added to batch 2's delivery manager. In batch 3, #128 (once #96 has merged), #131 and #132 join; #130 joins when #95 and #103 have merged. #132 shares no code file with any task, so it can go into whichever batch has room first. #128 and #129 both change `tier.py`, as do #98 and #110: #129 waits for #128 through its dependency, and the lead keeps both apart from #98 and #110.

**#129 is reworked on PR #150's branch, and #210 runs beside it.** PR #150's review found that taking a confirmed reformat commit's lines off the PR's diff hides later edits to the same lines, so the owner chose a stricter rule on 2026-12-13: the reformat must be the PR's first commit, and the size is counted from what changed after it (`compare/<reformat>...<head>`). #129's text now says so, with the review's other notes and PR #143's double count folded in; its record is 0054. #210 adds `docs/RISKS.md` entry 7, for a passing check run that a workflow an agent pushes could post with its job token. The two share only `docs/DEPENDENCY_ASSUMPTIONS.md`, in different entries (#129 adds GH-18, #210 edits GH-09); separate entries don't hold the tasks back, so they can run in one batch.

## Demo

Every step runs in this repo, from an up-to-date checkout of `main`.

1. `gc-factory phase` prints `4B`, and `gc-factory log where --phase 4B` prints the Phase 4B log's URL (#114).
2. In an empty scratch directory with a `pyproject.toml` (`uv init`): `gc-factory init --owner example-owner --repo example-owner/demo` writes `[checks] where = "local"`, the local-mode CI workflow (nightly and on request) and `required = []`; `gc-factory doctor --offline` there names the merge check `ok` (#97, #99, #100, #101).
3. `gc-factory checks <an open PR>` waits for the PR's GitHub checks, prints `merge check: GitHub checks green at <head>`, and posts nothing, because this repo is in Actions mode (#99).
4. `gc-factory doctor` shows `merge check`, `branch protection` and `delete head branches` as `ok`, and no `actions minutes` line, because the repository is public; `gc-factory protect --dry-run` says there is nothing to change (#70, #101).
5. `gc-factory tier classify` on this repo's one-line branch-protection config PR prints the note that frames it as a settings question (#110).
6. In a scratch worktree, add a sentence to `agents/worker.md`: `uv run python tests/word_counts.py` prints `worker +N (...)` with every other line `+0` (#95, #167).
7. `gc-factory lead start` prints one ready-to-run command for leftover worktrees, or says there are none (#103).
8. The milestone PR itself runs `gc-factory narrative fold`, which moves the phase's entry files into `docs/PROJECT_NARRATIVE.md` (#106).
9. `gc-factory version` prints `0.2.0` or later, and after this repo's upgrade PR `gc-factory doctor` shows `method version` as `ok` (#127).
10. `gc-factory tier classify <an open PR>` prints the PR's size against the limits, with removed lines counted only in the total (#128, #129).
11. `gc-factory usage` prints the two limits and `parallel:`, with no `limits: the strictest known values` line, so it read `[limits]` from the default branch (#132).

The gate's handling of a local status (accepted only when tested against the default branch's current tip) can't be shown here, because this repo stays in Actions mode. #98's tests show it (`uv run pytest -q tests/test_tier.py`). Optionally, it can be shown in the fresh private repository from the exit criterion: `gc-factory checks <PR>` posts a status the gate accepts, and a merge to its default branch makes the gate ask for a fresh run.

## Epics

The plan lists the epics in build order. There are no epic issues: the milestone holds the tasks, and the task graph below shows how they connect.

## Task graph

```
#114 phase names (merged, PR #116)
 ├─ #95 word counts ─┬─ #106 narrative files ─┬─ #110 settings questions (also #96)
 │                   │                        ├─ #94 assumptions register (also #111)
 │                   │                        └─ #70 GitHub settings ── #78 existing projects' CI ── #165 CI on pull requests ── #100, #101
 │                   │                             └─ owner: merge, update the plugin ── this repo's config line (Tier C) ── owner: gc-factory protect
 │                   ├─ #99 (below)
 │                   ├─ #107 parallel work (also #28, on hold)
 │                   └─ #109 (below)
 ├─ #96 gate parsing ──┬─ #98 gate trusts local status (also #97)
 │                     └─ #110
 ├─ #97 checks decision ── #98 ── #99 gc-factory checks ── #100 CI templates (also #165) ── #101 setup question (also #70, #165)
 │                                                     ├── #102 nightly result (also #97, #100)
 │                                                     ├── #171 milestone Delivery review, failures to the lead
 │                                                     └── #172 own ref for the PR's head, setup-command escaping (also #100, #101)
 ├─ #103 clean worktrees
 ├─ #104 investigation ── #105 long work
 ├─ #108 investigation ── #109 gc-factory watch (also #95)
 ├─ #111 guide sources ── #94
 └─ #113 config commands from the default branch
#117 phase-name tests (no dependency)
#127 release 0.2.0, installed plugin (no dependency) ── owner: merge, update the plugin ── this repo's upgrade PR (Tier C)
#96 ── #128 size line ── #129 size count
#95, #103 ── #130 harness block
#131 wording-only rework (no dependency)
#132 usage thresholds from the default branch (no dependency)
#151 known-risks document (merged, PR #153) ── #161 ship it to projects
#210 RISKS.md entry 7, a workflow's check run (no dependency)
```

## Contract changes and decision records

- `gc-factory phase` prints a phase name such as `4B`; `--phase` takes one (#114).
- New commands: `gc-factory checks [setup | <PR>]` (#99), `gc-factory narrative fold` (#106), `gc-factory hook clean-tree` (#103), `gc-factory watch` (#109), `gc-factory protect [--dry-run]` (#70).
- New config: `[checks] where`, the lint and test commands, `timeout_minutes` and `nightly_workflow` (#97, #99, #102); `[branch_protection] admin_bypass` (#70); `[docs] narrative_entries` (#106); the parallel-work setting (#107) and the watch setting (#109), named in their tasks.
- The gate requires the `gc-factory/checks` status in local mode and checks its base (#98); the settings snippet denies agents posting commit statuses (#97); `tier classify` and `tier queue` treat a setting change as a question (#110).
- The plugin's version is 0.2.0, in four places a test keeps in step (#127). `tier classify` prints every PR's size (#128). The gate counts removed lines only towards the total limit; when the latest review confirms on a `Formatting only:` line that the PR's first commit is a reformat, it counts only what follows that commit, from GitHub's compare of it with the head (#129, with a new dependency entry GH-18). `gc-factory usage` reads `[limits]` from the default branch, and when a read fails, says so and uses the strictest values it holds without the network (#132).
- Decision records: where options go (#95), where checks run (#97), narrative entries as files (#106), long work and the delivery manager's rounds (#105), parallel work as a setup choice, superseding 0012 (#107), watching jobs (#109), setting changes as questions (#110), the dependency assumptions register (#94), this repo running from the installed plugin, superseding part of 0034 (#127), and how the size limit counts (#129, record 0054). Record 0039 (#70) exists. #28's record, superseding 0019, waits with #28.

## Check against later phases

- **Phase 5 (automate the loop)** scripts the delivery manager's loop, and this phase changes that loop: rounds with no long waits (#105), the parallel-work setting (#107), `gc-factory watch` (#109) and `gc-factory checks` (#99). Its investigation (`docs/PHASE_5_FINDINGS.md`) should be re-read against them before its tasks are written. In local mode no CI runs on a PR, so a session started by GitHub events can't wait for a check-run event; it would react to the `gc-factory/checks` status instead.
- **Phase 3 (evaluate):** the eval suite's rework (#22) must answer the new setup question, so its fixture passes `--checks` to `gc-factory init` explicitly.
- **Later phase names:** Phase 5 keeps its number. A phase inserted later takes a letter, as #114 allows.
- **Phase 5 already holds one task from the Phase 4 milestone:** #133 (late review follow-ups, which change `lead.py` and `skills/lead-milestone/SKILL.md` after this phase's tasks do).

## What the human and agents need first

- **When batch 2 finishes:** the owner merges #127, then updates the installed plugin (`claude plugin marketplace update gc-factory`, then `claude plugin update gc-factory@gc-factory`) and restarts the lead here and the sessions in the alpha-test project. One update reaches both projects. Until it, the lead's installed copy (0.1.0, commit a1ccabb) can't read a lettered phase name: its `gc-factory phase` prints `5`, not `4B`, so a lead session takes the current phase from the plan and this design rather than from that command, and plans no Phase 5 work. That copy has no `--phase 4B` either, so the Phase 4B log is read and written with `gh issue view` and `gh issue comment` on #126. After it, `doctor` shows this repo's method copy behind at 0.2.0, and the lead opens the upgrade PR (Tier C), which the owner merges.
- **Owner merges.** These come from the tier rules, not from judgement: a PR for a `needs-human` task is Tier C, and so is a PR that touches a fixed Tier C name (`CLAUDE.md` in any folder, `.github/`, `.factory/`) or a human-owned document (`docs/AUTOMATION.md`, `docs/PROJECT_CONCEPT.md`).
  - `needs-human`: #70 (high risk), #97 (it also changes `docs/PROJECT_CONCEPT.md`), #98, #110, the investigations #104 and #113, and the process tasks #129 (high risk) and #131, which change a condition of the gate and a review rule of the method. #108 changes no file, so it reaches the owner only if its result needs a PR.
  - By path: #94 (`CLAUDE.md`, this repo's `docs/AUTOMATION.md`), #95 (`CLAUDE.md`), #99 (`templates/CLAUDE.md`), #106 (`CLAUDE.md`, `templates/CLAUDE.md`, `evals/fixture-project/CLAUDE.md`, `.github/pull_request_template.md`) and #127 (`CLAUDE.md`, `docs/AUTOMATION.md`, `.factory/config.toml`).
  - After #70: the plugin update, this repo's config line and `gc-factory protect` (`docs/phases/phase-4.md`). After #127: the plugin update and this repo's upgrade PR.

  That is 13 of the 29 tasks agents build in this phase, counting the four that have merged (#103, #111, #114 and #117), and 14 if #108 ends in a PR. #132 is not among them: it is not `needs-human`, and its files make it Tier B (`docs/ARCHITECTURE.md`), so agents merge it. The milestone also holds #28, on hold, and #24, the owner's own decision on a listing elsewhere. #95, #97 and #127 are in batch 2 or beside it and #106 in batch 3, and #106, #70 and #78 wait on #95 in a chain, so the phase waits on the owner early. The delivery manager queues each one and carries on with Tier A and B work meanwhile.
- **After #175 merges (the 0.3.0 release):** the owner runs `claude plugin marketplace update gc-factory`, then `claude plugin update gc-factory@gc-factory`, then restarts the lead here and the sessions in the alpha-test project. `gc-factory version` then prints `0.3.0`, and `gc-factory doctor` in each project shows its method copy behind. The lead opens this repo's upgrade PR (Tier C), which the owner merges, and, once a later commit has merged with the version unchanged, runs CC-13's deciding check (`gitCommitSha` for `gc-factory@gc-factory` in `~/.claude/plugins/installed_plugins.json`, before and after the two update commands) and only then records the Claude Code version on its "Last confirmed" line.
- **After #97 merges and the plugin is updated,** the owner re-applies `gc-factory settings` to `.claude/settings.json`, because `gc-factory doctor` fails until the new deny rule is there.
- **Investigations** (#104, #108, #113) carry `needs-human`: a live run or an answer may be the owner's. Their texts say what.
- **For the exit criterion,** the owner creates an empty private repository before the milestone and gives the lead its name.
- **Agents** need no new allow-list entries: the new commands run under `Bash(gc-factory:*)`.

## First point the human can use something

After the owner's update when batch 2 finishes, the lead's own `gc-factory` takes phase names, so `gc-factory phase` prints `4B` and the log commands work without `gh` by hand. The first change the owner feels is #103: `gc-factory lead start` prints one command for leftover worktrees. For the alpha-test project, local checks are usable once #101 merges, or earlier through a Tier C config PR once #100 has merged.

## Cost of failure

As in `CLAUDE.md`. Several tasks change what lets agents merge, which "Cost of failure" says matters: what the gate accepts in `Checks done:` and `Confirm later` (#96), the gate's trust of a local status (#98), the command that posts it (#99, and #172's fix to how it fetches), the settings classification (#110), the config commands run from a working copy (#113), branch protection (#70), the gate's size count (#129) and the usage thresholds, read from the default branch so that agents can't loosen them (#132). Each is `**Risk:** high`, with Opus for the worker and the reviewer.

#127 changes the cost-of-failure statement itself, on the owner's decision: a bug merged to `main` reaches no project until the owner updates the installed plugin, and an update then reaches both projects at once.

## Decisions to confirm later

- **Phase 4B comes before Phase 5**, because Phase 5 would script a loop this phase changes. Undo: move the Phase 4B section after Phase 5 in the plan, and drop the `Depends on #114` lines.
- **The exit criterion and demo** were written by the lead and revised here: every demo step runs in this repo, and the local-mode gate is shown by #98's tests, with the fresh private repository as an option; the exit excuses #107 while the owner holds #28, and adds this repo's branch protection. Undo: restore the earlier lines in the plan.
- **The design file is `phase-4B.md`**, the name exactly as `gc-factory phase` prints it, letter in upper case. Undo: rename it and change #114's rule to lower case.
- **#114 holds the phase through `Depends on #114` lines** on the tasks with no other dependency in the phase, rather than a label or the lead's judgement. Undo: remove the lines.
- **#70 depends on #106**, rather than the lead keeping them in different batches, because the order holds across several batches and the board then shows it. Undo: replace #70's `Depends on #106` line with `Depends on #114`, and the lead keeps them apart.
- **#96 is high risk** (a `**Risk:** high` line), because it widens what the gate accepts. Undo: remove the line from #96's Notes and #96 from "Cost of failure" above.
- **The `templates/CLAUDE.md` wording from #116's review ("prints its number") is folded into #106**, which is Tier C on that file already, so it costs no extra owner merge; #117 keeps the tests and the docstring, and stays Tier A. Undo: move the line to #117, which then becomes Tier C.
- **#106 straight after #95**, rather than fifth. Undo: reorder the plan's epics.
- **#94 after #111 and #106**, because both edit `docs/FACTORY_ANALYSIS.md` and #94's narrative entry should be a file. Undo: remove its two `Depends on` lines.
- **Task 70's design stays in `docs/phases/phase-4.md`**, with a pointer here, so PR #80's edits to that file still apply. Undo: move its sections here.
- **No epic issues**, because the plan's ordered list and the graph above do the job. Undo: file a parent issue per epic with a checklist.
- **Shared documents don't hold tasks back;** shared scripts, skills and briefs do, except a brief that two tasks change by a sentence each in different sections. Undo: the lead treats the documents in "Shared files" as shared when batching, and keeps #96 and #103 apart.
- **NFR-5 says when a setup choice earns its place,** rather than the plan arguing an exception for this phase. Undo: restore NFR-5's earlier wording and add a line to Phase 4B instead.
- **One version number for the plugin and the method,** in four places a test keeps in step (the manifest, `gc-factory version`, `pyproject.toml` and the template's method line), with none in `marketplace.json`, so Claude Code reads it from one place (#127). Undo: give the method its own number in the template and drop it from the test.
- **This repo's method copy stays at 0.1.0 in #127,** and is brought up to date by the upgrade PR after the owner's update, so its version line never claims text it doesn't have. Undo: run `gc-factory upgrade` in #127's PR.
- **#129 counts removed lines towards the total only, and, when the review confirms the PR's first commit is a reformat, counts only what follows it,** rather than weighting removed lines or running the formatter in the gate. It loosens the count for an ordinary edit too: 300 lines edited count 300 source lines, not 600. The first-commit rule is the owner's (2026-12-13); the design here adds that the PR's commits must form one line from the reformat to the head, so a merge commit or a reordered history leaves nothing out. Undo: the counting in `size_counts` and `classify_pr`.
- **In a test-first task, a confirmed reformat goes in its own reformat-only PR,** not as the branch's first commit. `tier.test_author_commits` counts only the test author's commits at the start of the branch, so a leading reformat would hide edits to the test author's tests from `gc-factory tier tests`; `test_author_commits` stays unchanged. Undo: teach `test_author_commits` to skip a leading confirmed reformat, then let the worker commit the reformat first.
- **#129 doesn't change this repo's `docs/AUTOMATION.md`,** which describes the method of the installed plugin that builds this repo; the old count holds here until the owner updates it. The upgrade after the next release brings §7.2 and §9, and that upgrade's task rewrites the "Project-specific" sentence about removals and reformats going over the limit by waiver. Undo: edit the copy in #129's PR.
- **A compare that lists 300 files or more leaves nothing out** (GitHub's cap on a compare's file list, recorded as GH-18), so a cut-short list can't lower the count. Undo: the check in `fetch_compare_files`.
- **#210 writes `docs/RISKS.md` entry 7 directly,** at the owner's request, rather than through a Phase Log `--risk` note copied at the milestone; the lead adds no such note, so the entry isn't listed twice. Undo: delete the entry and note the risk with `gc-factory log note --risk`.
- **#129 and #131 are `needs-human`,** as the Phase 4 report said (changes to the gate and to the method's review rule), though by its files alone #129 would be Tier B, through its decision record and `docs/ARCHITECTURE.md`. #130 changes briefs only and is Tier A. Undo: remove the label.
- **#128 leaves out two items of its report row:** `gc-factory phase` and a paused phase (done by #114) and `docs/ADOPTION.md`'s `merge-now` (in #70). Undo: add them to #128.
- **#130 depends on #95 and #103** rather than running in batch 2, because both change the lines its block replaces. Undo: remove the lines and rebase.
- **#132 reads `[limits]` once per run from the default branch, and a failed read uses the strictest values the clone holds without the network:** for each threshold, the lowest of the plugin's default, the working tree's value and the value in the copy of the default branch the clone last fetched (`refs/remotes/origin/`), with `weekly_resume` off. The defaults alone would give a project whose merged thresholds are stricter (say `pause_at = 70`) 90 while the read fails, and an agent can make it fail with one edit to its working tree; the copy last fetched holds the merged values, and no file edit changes it. Pausing outright on a failed read would be stricter still, but it would need changes to how the delivery manager and the lead read `pause:`, and would stop all work on a passing network fault. Undo: `fallback_limits` in `usage.py`.
- **#132 joins batch 3,** or whichever batch has room first, because it has no dependency and shares no code file. Undo: the lead places it elsewhere.
- **#133 is in Phase 5,** as the report proposed. Undo: change its milestone.
- **PR #170's follow-ups are two tasks, not part of #102:** #171 for the wording (a `docs` task, no test author, no shared file with #102) and #172 for the three code faults (`fix`, test-first, high risk because it touches `checks.py`). #102 is already about 440 lines and changes neither file. Undo: fold #171 or #172 into another task and close it.
- **#171 keeps the failure rule in the delivery manager's brief** (at most 15 added words) rather than in `gc-factory checks`'s output, because the command can't tell a lock wait that exits non-zero from a failing test. Undo: have the command's last line name who acts, and shorten step 7 to "do what it says".
- **#172 waits for #100 and #101** through `Depends on` lines, since all three change `setup.py` and `tests/test_setup.py`. Undo: remove the two lines, and the lead keeps them in different batches.
- **The follow-up for task 70 from PR #82's review** (catch a config error from the repository check) went into #70's text rather than #133. Undo: move the bullet.
