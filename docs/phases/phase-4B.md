# Phase 4B design: lessons from the first project

Phase 4B applies what the first alpha-test project taught (`docs/PROJECT_PLAN.md`, "Phase 4B"). Its tasks were written from the owner's decisions of 2026-12-05, and each carries its own design: the interfaces, the acceptance examples and the scope. This file sets the order, says which tasks share files, what the owner must do, and how the milestone is shown. Task 70's design stays in `docs/phases/phase-4.md`, "Task 70: what this design settles".

## Approach

**#114 goes first, alone, and has merged (PR #116).** Before it, the scripts read only whole-number phase names, so `gc-factory phase` couldn't see Phase 4B. It had to merge before the Phase 4 milestone report (PR #80): when that marks Phase 4 done, the current phase must already be 4B. So, on the owner's word, it was built while PR #80 waited for the owner's sign-off, rather than after the Phase 4 milestone closed. Every task in the milestone with no other dependency in the phase (#95, #96, #97, #103, #104, #108, #111, #113) has a `Depends on #114` line, and every other task waits through one of those. #117, filed after #114 merged, needs no such line. The design file is named as #114 specifies: `phase-<name>.md`, with the name exactly as `gc-factory phase` prints it.

**Then the constraint and the narrative.** #95 records where options go and commits each role's word count, which later tasks update. #106 follows straight after it: most tasks in this phase add a narrative entry, and once entries are files they stop colliding. #96 fixes the gate's text parsing before the gate's other changes.

**Then the tracks, in parallel where their code files differ:**

- *GitHub settings:* #70, after #106 (they share four code files), then #78. #70 is high risk and `needs-human`, so the owner merges it; this repo's one-line config PR follows the owner's pin refresh, as `docs/phases/phase-4.md` describes.
- *Where checks run:* #97 and #96, then #98, #99, #100 (after #78), #101 (after #70 and #78) and #102. Local mode is offered by `factory-init` (#101) only once the gate can trust a local result (#98). This repo stays in Actions mode.
- *Agents that don't block or leave mess:* #103; #104, then #105; #108, then #109; #107, which waits for #28 while the owner holds it.
- *The owner's settings and the factory's assumptions:* #110 (after #96 and #106); #111, then #94; #113.
- *Phase names:* #117, the two tests #116's review found missing. Tests only, with no dependency.

**Shared files.** Code files decide what runs together: no two tasks in progress change the same script, skill or brief, except as noted below. Taken from each task's "Files / modules in scope":

- *Scripts:* `scripts/gc_factory/config.py` (#70, #97, #98, #99, #102, #106, #107, #109), `setup.py` (#70, #78, #99, #100, #101, #105), `cli.py` (#70, #99, #103, #106, #107, #109), `tier.py` (#96, #97's docstring, #98, #110), `lead.py` (#102, #103, #109, #113), `doctor.py` (#70, #95, #101), `board.py` (#105, #107), `phaselog.py` (#107, #117's docstring).
- *Skills:* `skills/factory-init/SKILL.md` (#70, #78, #99, #100, #101, #105, #106, #107), `skills/lead-start/SKILL.md` (#102, #103, #105, #106, #107, #109, #110), `skills/lead-milestone/SKILL.md` (#70, #95, #106, #110), `skills/factory-doctor/SKILL.md` (#70, #95, #101).
- *Briefs:* `agents/worker.md` (#96, #103, #106), `agents/delivery-manager.md` (#99, #105, #107), `agents/reviewer.md` (#96, #106), `agents/architect.md` (#105, #106).
- *Templates:* `templates/CLAUDE.md` (#99, #106), `templates/github/workflows/ci.yml` (#100, #105).

Three kinds of overlap don't hold a task back, and whichever PR merges second rebases. First, the documents and templates where each task adds its own rows or section: `docs/ARCHITECTURE.md`, `docs/CONFIGURATION.md`, `docs/ADOPTION.md`, `README.md`, `templates/docs/AUTOMATION.md` and `templates/factory/config.toml` (#70, #97, #98, #99, #101, #102, #106, #107, #109 each add a section). Second, a brief that two tasks change by a sentence each in different sections, as #96 and #103 do to `agents/worker.md`. Third, `tests/word_counts.toml`: after #95, every PR that changes a brief, `skills/lead-start/SKILL.md` or the `CLAUDE.md` template updates it, and the PR that merges second regenerates it after rebasing. The test files follow their scripts.

**Suggested batches.** Batch 1: #114 alone (merged). Batch 2: #95, #96, #97, #103, #111, #117, and the investigations #104 and #108. In it, #96 and #97 meet only in `tier.py`'s docstring, and #96 and #103 only in different sentences of `agents/worker.md`. Batch 3: #106 beside #113, then whatever the board shows Ready that shares no code file with them. #113 shares `lead.py` with #103, so it waits if #103 is still open. #70 starts after #106 merges, through its `Depends on #106` line, because the two share `config.py`, `cli.py`, `skills/factory-init/SKILL.md` and `skills/lead-milestone/SKILL.md`.

## Demo

Every step runs in this repo, from an up-to-date checkout of `main`.

1. `gc-factory phase` prints `4B`, and `gc-factory log where --phase 4B` prints the Phase 4B log's URL (#114).
2. In an empty scratch directory with a `pyproject.toml` (`uv init`): `gc-factory init --owner example-owner --repo example-owner/demo` writes `[checks] where = "local"`, the local-mode CI workflow (nightly and on request) and `required = []`; `gc-factory doctor --offline` there names the merge check `ok` (#97, #99, #100, #101).
3. `gc-factory checks <an open PR>` waits for the PR's GitHub checks, prints `merge check: GitHub checks green at <head>`, and posts nothing, because this repo is in Actions mode (#99).
4. `gc-factory doctor` shows `merge check`, `branch protection` and `delete head branches` as `ok`, and no `actions minutes` line, because the repository is public; `gc-factory protect --dry-run` says there is nothing to change (#70, #101).
5. `gc-factory tier classify` on this repo's one-line branch-protection config PR prints the note that frames it as a settings question (#110).
6. In a scratch worktree, add a sentence to `agents/worker.md`: `uv run pytest -q tests/test_word_counts.py` fails, naming the brief and its committed count (#95).
7. `gc-factory lead start` prints one ready-to-run command for leftover worktrees, or says there are none (#103).
8. The milestone PR itself runs `gc-factory narrative fold`, which moves the phase's entry files into `docs/PROJECT_NARRATIVE.md` (#106).

The gate's handling of a local status (accepted only when tested against the default branch's current tip) can't be shown here, because this repo stays in Actions mode. #98's tests show it (`uv run pytest -q tests/test_tier.py`). Optionally, it can be shown in the fresh private repository from the exit criterion: `gc-factory checks <PR>` posts a status the gate accepts, and a merge to its default branch makes the gate ask for a fresh run.

## Epics

The plan lists the epics in build order. There are no epic issues: the milestone holds the tasks, and the task graph below shows how they connect.

## Task graph

```
#114 phase names (merged, PR #116)
 ├─ #95 word counts ─┬─ #106 narrative files ─┬─ #110 settings questions (also #96)
 │                   │                        ├─ #94 assumptions register (also #111)
 │                   │                        └─ #70 GitHub settings ── #78 existing projects' CI ── #100, #101
 │                   │                             └─ owner: merge, refresh pin ── this repo's config line (Tier C) ── owner: gc-factory protect
 │                   ├─ #99 (below)
 │                   ├─ #107 parallel work (also #28, on hold)
 │                   └─ #109 (below)
 ├─ #96 gate parsing ──┬─ #98 gate trusts local status (also #97)
 │                     └─ #110
 ├─ #97 checks decision ── #98 ── #99 gc-factory checks ── #100 CI templates (also #78) ── #101 setup question (also #70, #78)
 │                                                     └── #102 nightly result (also #97, #100)
 ├─ #103 clean worktrees
 ├─ #104 investigation ── #105 long work
 ├─ #108 investigation ── #109 gc-factory watch (also #95)
 ├─ #111 guide sources ── #94
 └─ #113 config commands from the default branch
#117 phase-name tests (no dependency)
```

## Contract changes and decision records

- `gc-factory phase` prints a phase name such as `4B`; `--phase` takes one (#114).
- New commands: `gc-factory checks [setup | <PR>]` (#99), `gc-factory narrative fold` (#106), `gc-factory hook clean-tree` (#103), `gc-factory watch` (#109), `gc-factory protect [--dry-run]` (#70).
- New config: `[checks] where`, the lint and test commands, `timeout_minutes` and `nightly_workflow` (#97, #99, #102); `[branch_protection] admin_bypass` (#70); `[docs] narrative_entries` (#106); the parallel-work setting (#107) and the watch setting (#109), named in their tasks.
- The gate requires the `gc-factory/checks` status in local mode and checks its base (#98); the settings snippet denies agents posting commit statuses (#97); `tier classify` and `tier queue` treat a setting change as a question (#110).
- Decision records: where options go (#95), where checks run (#97), narrative entries as files (#106), long work and the delivery manager's rounds (#105), parallel work as a setup choice, superseding 0012 (#107), watching jobs (#109), setting changes as questions (#110), the dependency assumptions register (#94). Record 0039 (#70) exists. #28's record, superseding 0019, waits with #28.

## Check against later phases

- **Phase 5 (automate the loop)** scripts the delivery manager's loop, and this phase changes that loop: rounds with no long waits (#105), the parallel-work setting (#107), `gc-factory watch` (#109) and `gc-factory checks` (#99). Its investigation (`docs/PHASE_5_FINDINGS.md`) should be re-read against them before its tasks are written. In local mode no CI runs on a PR, so a session started by GitHub events can't wait for a check-run event; it would react to the `gc-factory/checks` status instead.
- **Phase 3 (evaluate):** the eval suite's rework (#22) must answer the new setup question, so its fixture passes `--checks` to `gc-factory init` explicitly.
- **Later phase names:** Phase 5 keeps its number. A phase inserted later takes a letter, as #114 allows.

## What the human and agents need first

- **Before PR #80 merges:** #114 has merged (PR #116), and the owner refreshes the pin (`git -C /home/rst/repo/_ref/gc-factory-pinned pull --ff-only`, then restart the lead). The lead runs the pinned copy, so without the refresh its `gc-factory phase` would print 5 once Phase 4 is done. PR #80 is rebased onto `main` first, which now holds this design (PR #112) and #114.
- **Owner merges.** These come from the tier rules, not from judgement: a PR for a `needs-human` task is Tier C, and so is a PR that touches a fixed Tier C name (`CLAUDE.md` in any folder, `.github/`, `.factory/`) or a human-owned document (`docs/AUTOMATION.md`, `docs/PROJECT_CONCEPT.md`).
  - `needs-human`: #70 (high risk), #97 (it also changes `docs/PROJECT_CONCEPT.md`), #98, #110, and the investigations #104 and #113. #108 changes no file, so it reaches the owner only if its result needs a PR.
  - By path: #94 (`CLAUDE.md`, this repo's `docs/AUTOMATION.md`), #95 (`CLAUDE.md`), #99 (`templates/CLAUDE.md`) and #106 (`CLAUDE.md`, `templates/CLAUDE.md`, `evals/fixture-project/CLAUDE.md`, `.github/pull_request_template.md`).
  - After #70: the pin refresh, this repo's config line and `gc-factory protect` (`docs/phases/phase-4.md`).

  That is ten of the phase's 22 open tasks, eleven if #108 ends in a PR. #95 and #97 are in batch 2 and #106 in batch 3, and #106, #70 and #78 wait on #95 in a chain, so the phase waits on the owner early. The delivery manager queues each one and carries on with Tier A and B work meanwhile.
- **After #97 merges and the pin is refreshed,** the owner re-applies `gc-factory settings` to `.claude/settings.json`, because `gc-factory doctor` fails until the new deny rule is there.
- **Investigations** (#104, #108, #113) carry `needs-human`: a live run or an answer may be the owner's. Their texts say what.
- **For the exit criterion,** the owner creates an empty private repository before the milestone and gives the lead its name.
- **Agents** need no new allow-list entries: the new commands run under `Bash(gc-factory:*)`.

## First point the human can use something

After #114 merges and the pin is refreshed, `gc-factory phase` prints `4B`. The first change the owner feels is #103: `gc-factory lead start` prints one command for leftover worktrees. For the alpha-test project, local checks are usable once #101 merges, or earlier through a Tier C config PR once #100 has merged.

## Cost of failure

As in `CLAUDE.md`. Several tasks change what lets agents merge, which "Cost of failure" says matters: what the gate accepts in `Checks done:` and `Confirm later` (#96), the gate's trust of a local status (#98), the command that posts it (#99), the settings classification (#110), the config commands run from a working copy (#113) and branch protection (#70). Each is `**Risk:** high`, with Opus for the worker and the reviewer.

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
