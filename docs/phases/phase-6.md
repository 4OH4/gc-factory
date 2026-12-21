# Phase 6 design: a simpler factory

Phase 6 makes the factory simpler in two places: the rules agents follow, and the steps the owner takes to set up a new project. On 2026-12-20 the owner found the factory had become very risk averse and slow. Rules have been added after each real defect and none has been taken away, and Phase 5 missed its target for orchestration tokens per merged PR (the tokens the lead, the delivery manager and the workflow's step agents spend for each merged PR, weighted by price; lower is better): 748,268 over batches 19 to 22 and 451,750 over batches 23 to 30, against about 394,600. The owner decided the same day to design and build this phase before Phase 5's milestone report was signed off, holding only the work that depended on the driver question until that sign-off (Phase Log #370). The goal, exit criterion and demo are in the plan's Phase 6 entry (`docs/PROJECT_PLAN.md`).

## Approach

**The review came first, and decided most of the phase.** The owner widened #88 on 2026-12-20: part 1 reviews every rule agents follow, and part 2 the owner's first-time setup, with part 1 first because its cuts may change part 2. #373 wrote `docs/RULES_REVIEW.md` (PR #382): one row per rule, with the failure it prevents, whether "Cost of failure" calls that failure cheap or one that matters, whether it has ever caught a defect, and what it costs; then the cuts in six groups, the owner's questions and the evidence for #89's open recommendations. It found the cost in three places: long how-to passages in the lead's skill, blocks repeated across the step-agent briefs, and the reviewer reading every decision record. All five core controls stay.

**The cuts, as filed.** Each group is one task, because a rule changes in one PR across all its homes (`CLAUDE.md` rule 3):

- *#385, the step-agent briefs (group 1).* One short harness block per brief; the worker's PR step points at the PR template; the reviewer reads only the decision records that apply, and its write-up and tier step shrink. The tier step keeps every check `gc-factory tier classify` can't make: the formatting-only check with its `diff -r`, the early-project weakening check, the operating-notes override check, a Needs-human item where the tier rules miss a risk, and the `Confirm later` check. Brief text only, Tier A.
- *#386, review of the head (group 2).* The rework rule stated once in the method, its copies cut to what each reader acts on, and the gate's "posted after the head" route closed, so a review covers the head only by naming it or an earlier head it is an unchanged rebase of. It tightens the gate, so the owner reviews it at the release (`CLAUDE.md`, "Cost of failure"), not as a question. Record 0072.
- *#387, the lead's how-to into command output (group 3).* A new `gc-factory steps <topic>` prints the lead's steps for one escalation type, rare waiter exit or usage pause, with the pause's `CronCreate` schedule worked out; the waiter prints a `do:` line naming the topic. The routine exit-0 steps stay in the skill, because printing them at every wake would cost more than reading them once. Also: step 2 ("Find where the phase stands") trimmed, which the review had expected of #374; the Phase Log's "Decisions to confirm" taking in #374's `Waived:` notes; the Phase Log time rule shortened; the cost-of-failure line named only in a referral; idle shutdown trimmed; and an empty answer from a step agent, reviewer or judgement call retried once. It waits for #374, whose `Waived:` notes it refers to. The largest share of the word cut.
- *#388, the `CLAUDE.md` files (group 4).* The template loses its board explanation, the hooks and stash lines and the "`gc-factory checks` must pass" line (which #385 puts in the worker's step); the task-writing rules move to the architect brief; this repo's rules 1 and 2 become tests with no list of exempt files; `docs/REVIEW.md` loses "Scripts" lines a regression test now covers. Tier C, the owner merges it, but it loosens nothing.
- *#391 and #392 (groups 5 and 6),* on the owner's yes: the `Checks done:` line required only for code or tests (a gate loosening), and this repo's checks (a rolling sample of the dependency register, `claude plugin validate .` at the release review, a deferred sandbox trial). Both are `needs-human`, because each loosens a limit, and the owner merges them.

**The owner's questions in one issue (#390).** Every loosening the review proposes (its eight questions), #89's six open recommendations with the review's evidence and a recommendation on each, and a pointer to #376, so the owner answers Phase 6's open questions at one sitting. The owner answered on 2026-12-20, every item as recommended: yes to questions 1, 4, 5 and 6, so #391 and #392 are built; no to 2, 3 and 8, so the Delivery review comment, the lead's decision on a third review, and test-first and "no network in tests" with no setup choice all stay; yes to #89's recommendations 1, 3, 4, 5, 6 and 8. The owner answered A on #376 the same day.

**#89's recommendations, as three tasks.** They group by file, so no two touch the same one:

- *#429, the plugin's own documents (recommendations 1, 3 and 4).* A Principles section in `docs/PROJECT_CONCEPT.md`, the concept's Purpose linking to the method's goal instead of restating it, `docs/ARCHITECTURE.md` keeping only its technical principles, and `README.md`'s Status brought up to date. Tier C, because the concept is the owner's.
- *#430, the judgement roles (recommendations 5 and 8).* A purpose paragraph of three to five lines at the top of the lead's start skill, the architect brief and the reviewer brief, and the lead reading the concept and the plan's current phase before it checks a design (step 3) and prepares a milestone (step 6). Recommendation 8 was to ride in #387, which merged first, so it is here; the method already says the lead keeps the work aligned with the project's goals (§5.1), so only the skill changes. `/gc-factory:lead-milestone` is entered from the start skill, so it needs no paragraph of its own.
- *#431, the shared stance (recommendation 6).* A paragraph of at most 100 words in the template's "Who decides what": agents are trusted with judgement, act on a rule's purpose where it doesn't fit and say why, a fixed list of limits that never bend, and the "Where the line sits" test, moved from the method's §6. The owner's condition was that it fit in what #388 cut: #388 took the template from 2,253 words to 1,797 and added nothing to it (the 54 words it moved went to the architect brief), so at most 100 words back leaves at least 356 of the cut. `needs-human`, because it lets every agent depart from the letter of a rule that doesn't fit, and Tier C by its file.

Recommendations 5 and 6 add words the roles read: up to about 180 for #430 and 100 for #431. The roles read 14,051 words on 2026-12-20 against the target of 13,134 (`tests/word_counts.py --base 84e3069`), so the phase will report about 1,200 words over it. The target is reported, not required, and the owner chose these recommendations knowing they add words.

**What runs beside the review's cuts.**

- *#374, the judgement principle and the lead's own waivers* (PR #381, in rework). Its never-waived list gains "a step that waits for the human's word"; no cut overlaps it.
- *#376, the owner's answer on the settings file,* then *#377, the setup handover,* revised from the review: the review cuts no setup question or doctor check. The setting questions come in one form; the offers come in one more, only after every dry run and fragment they would apply has been shown; `gc-factory lead start` prints the doctor's offline failures as `setup:` lines; the handover names only "merge the setup PR, then run `/gc-factory:lead-start`". The owner answered A on #376: `factory-init` writes `.claude/settings.json` into the setup PR, only after the owner's yes in the chat. So #377 is `needs-human` and high-risk (it changes who writes the permission settings), and carries record 0071.
- *#389, a flaky test.* `tests/test_tier_queue.py` reads the time once at import and fails at random in a full run; it failed three times on 2026-12-20.
- *Phase 5's addressed items, filed after its sign-off.* Two `process` tasks, which the method makes Tier C, so each carries `needs-human` and the owner merges it: the lead files a task before it opens any PR, so a batch run reviews it (#413; three of the lead's own PRs reached the owner unreviewed in Phase 5), and a finish starts no run or agent (#414). One product task: the batch workflow tells the reviewer what a `docs/REVIEW.md` line is, and a judgement call that finds no new pattern leaves a note rather than an escalation (#412). The original defect, a reviewer filling the field with its "For human review" items, isn't fixed in code: three runs on 2026-12-20 opened REVIEW.md-line tasks correctly (400, 403, 407) because those reviewers guessed the field's meaning, and run `wf_194ed3e4-504` escalated the reviewer's check of the existing lines, ending "No new pattern to add". #412 also adds the method-upgrade line Phase 5's review proposed. Each task states the measure that shows it worked.

**The driver.** At Phase 5's sign-off (2026-12-20) the owner kept batches as the batch workflow, as the report recommended, and the token measure is taken again over this phase's batches. #378 (the first build agent takes the usage reading, so a task that needs no rework starts one step agent instead of two) is the first cut under that choice. #387's changes to `batch.js` are small (one retry), and `gc-factory steps` serves the lead under any driver.

**Tagged releases (#358, #359)**, built on the owner's word of 2026-12-20. #358 is this repo's own release process: each release gets a `v<version>` tag and a GitHub release, the release review starts from the newest tag, and the marketplace entry points at the tag, so an update installs exactly the commit the owner reviewed and merges no longer wait for the owner's update. It is built before release 0.7.0, so that 0.7.0 is the first release installed from its tag. #359 offers projects the same at each milestone as a setup choice, off by default (`[release] at_milestone`), because a rule every project must follow is the rigid process the owner wants to avoid: a research repository or a continuously deployed service gains nothing from a version raise and a release page each phase. Its steps are printed by `gc-factory steps release`, so the milestone skill gains two short lines. This repo doesn't set the key: its own process is #358's.

**Releases in this phase.** This repo runs the plugin installed in the owner's user scope, so a cut reaches no agent until a release and the owner's update. The lead proposes a release once #374, #385 and #388 have merged, so the next batches run on the shorter briefs, and another after #386 and #387, so the milestone's token measure reflects them.

**Outcomes in the review.** `docs/RULES_REVIEW.md` stays as the review found things. The lead records each group's outcome (the PR that made it, or the owner's "no") in it in one documents change at the milestone, so the cut tasks don't all edit the same file.

## Demo

On the owner's machine, with the plugin updated to the release that carries the phase's work:

1. Open `docs/RULES_REVIEW.md`. Each rule has its failure, class, record and cost; each cut group names the PR that made it or the owner's "no"; the five core controls are marked kept.
2. `uv run python tests/word_counts.py --base <this design's first merge commit>` prints each role's count against this design's, and the total against the target of 13,134 (a fifth below 16,418).
3. In an empty scratch GitHub repository the owner has created with a README, run `/gc-factory:factory-init` and accept the defaults. The setting questions come as one form, and the offers as another after their dry runs are shown; the handover lists "merge the setup PR, then run `/gc-factory:lead-start`". The setup PR holds `tests/test_project.py` and `.claude/settings.json`, and its merge check passes.
4. After the merge, `/gc-factory:lead-start` in the scratch repository prints no `setup:` line and starts the architect. Remove a deny rule from `.claude/settings.json` and run `gc-factory lead start` again: it prints a `setup: settings snippet: ...` line.
5. In this repo, `gc-factory steps` lists the lead's topics, and `gc-factory steps pause-5h --reset <a time>` prints the one-shot check to schedule.
6. `gc-factory log show` has a `Waived:` note if the lead waived a step, and the milestone report lists it.
7. `uv run python tests/token_use.py --from <first batch start> --until <last batch end> --merged <PRs>` prints Phase 6's orchestration tokens per merged PR beside Phase 5's 451,750, against about 394,600.

## Epics

1. **Fewer rules and a cheaper batch.** #373 the rules review (merged); #385, #386, #387 and #388, the cuts; #391 and #392, the cuts that loosen a limit, on the owner's answers; #389, the flaky queue test; #378 the first build agent takes the usage reading. Parent issue: #88 (part 1). *Demo:* steps 1, 2, 5 and 7.
2. **The first-time setup.** #375 `init` writes a first test (merged); #376 the owner's answer on the settings file (answered A); #377 two forms, the setup check in `lead start`, the settings file in the setup PR, and a two-step handover (`needs-human`). Parent issue: #88 (part 2). *Demo:* steps 3 and 4.
3. **Goals and judgement.** #374 the judgement principle and the lead's own waivers (`needs-human`, the owner merges it); #390 the owner's decisions on the review's loosenings and #89's recommendations 1, 3, 4, 5, 6 and 8 (answered); #429 the principles in the concept, one copy of each goal and the README's status (Tier C); #430 the judgement roles' purpose paragraphs and the lead reading the concept and current phase; #431 the shared stance in the template `CLAUDE.md` (`needs-human`). Parent issue: #89. *Demo:* step 6.
4. **Phase 5's addressed items.** #413 the lead files a task before any PR it opens, and #414 a finish starts nothing (both `process`, `needs-human`); #412 the REVIEW.md-line step. No parent issue: each is one PR, and the Phase 5 report is their source. *Demo:* none of its own; the measures at the milestone (PRs the lead opened that reached the owner unreviewed, target 0; escalations from the REVIEW.md-line step that need no decision, target 0; starts after a finish request flagged by the owner, target 0).
5. **Tagged releases.** #358 this repo's releases tagged and installed from the tag (`needs-human`, Opus); #359 a release at each milestone for projects, a setup choice off by default (`needs-human`). No parent issue: two tasks with no dependency between them. *Demo:* after release 0.7.0, `git ls-remote --tags origin` lists `v0.7.0` at the release's merge commit and the installed plugin's commit is that one; after the release that carries #359, `gc-factory steps release` in this repo prints `release: off`.

## Task graph

```
#373 rules review (merged) ─┬─ #385 step-agent briefs ── #386 review of the head (Opus) ── #387 lead how-to into gc-factory steps (also after #374)
                            ├─ #388 CLAUDE.md files (Tier C)
                            └─ #390 owner's questions (answered) ─┬─ #391 Checks done line (needs #385, #386; Opus) ─┬─ #430 purpose paragraphs, lead reads the goals (also after #377)
                                                                  │                                                 └─ #431 shared stance in the template (Tier C)
                                                                  ├─ #392 this repo's checks
                                                                  └─ #429 principles in the concept, one copy of each goal, README status (Tier C)
#374 principle + waivers (PR #381, needs-human)
#375 first test (merged) ─┐
#376 settings file: A ────┴─ #377 setup forms, lead start check, handover (needs-human; Opus) ── #430
#389 queue test clock
#378 usage from the first build agent ── #412 REVIEW.md-line step (batch.js after #378)
#413 lead files a task before its own PRs (process, needs-human; not beside #387)
#414 a finish starts nothing (process, needs-human)
#358 this repo's tagged releases (needs-human; Opus; before release 0.7.0)
#359 projects' release at each milestone, a setup choice (needs-human)
```

**Files each task touches, for batching.**

| Task | Files |
|---|---|
| #385 | `agents/worker.md`, `agents/test-author.md`, `agents/reviewer.md`, `agents/delivery-manager.md` |
| #386 | `scripts/gc_factory/tier.py`, `tests/test_tier.py`, `tests/test_tier_queue.py`, `scripts/workflows/batch.js` (a comment), `templates/docs/AUTOMATION.md` §8 and §9, `agents/delivery-manager.md`, `skills/lead-start/SKILL.md`, `docs/ARCHITECTURE.md`, records 0058, 0065, 0072 |
| #387 | `scripts/gc_factory/steps.py` (new), `scripts/gc_factory/cli.py`, `scripts/gc_factory/status.py`, `scripts/workflows/batch.js`, `skills/lead-start/SKILL.md` (steps 1, 2, 4 and 5 and the later sections), `templates/docs/AUTOMATION.md` §6, `tests/test_steps.py`, `tests/test_status_wait.py`, `tests/test_batch_workflow.py`, `docs/ARCHITECTURE.md` |
| #388 | `templates/CLAUDE.md`, `CLAUDE.md`, `agents/architect.md`, `docs/REVIEW.md`, `tests/test_plugin_rules.py` (new), `templates/docs/AUTOMATION.md` §13 (if needed) |
| #389 | `tests/test_tier_queue.py` |
| #391 | `scripts/gc_factory/tier.py`, `tests/test_tier.py`, `agents/reviewer.md`, `templates/docs/AUTOMATION.md` §7.3 and §9, `docs/ARCHITECTURE.md`, record 0073 |
| #392 | `docs/AUTOMATION.md`, `docs/DEPENDENCY_ASSUMPTIONS.md`, `CLAUDE.md`, `tests/release_review.py`, `docs/DEFERRED_WORK.md`, record 0074 |
| #429 | `docs/PROJECT_CONCEPT.md`, `docs/ARCHITECTURE.md` ("Design principles"), `README.md` ("Status") |
| #430 | `skills/lead-start/SKILL.md` (the opening, step 3 and step 6), `agents/architect.md`, `agents/reviewer.md` (the openings) |
| #431 | `templates/CLAUDE.md` ("Who decides what"), `templates/docs/AUTOMATION.md` §6 |
| #377 | `skills/factory-init/SKILL.md`, `skills/lead-start/SKILL.md`, `scripts/gc_factory/lead.py`, `tests/test_lead.py`, `docs/ADOPTION.md`, `docs/DEPENDENCY_ASSUMPTIONS.md`, `docs/ARCHITECTURE.md`, record 0071 |
| #374 | `templates/docs/AUTOMATION.md` §3, `skills/lead-start/SKILL.md`, `skills/lead-milestone/SKILL.md`, records 0021, 0069, 0070 |
| #378 | `scripts/workflows/batch.js`, `tests/test_batch_workflow.py`, `templates/docs/AUTOMATION.md` §5.3, `docs/ARCHITECTURE.md` |
| #412 | `scripts/workflows/batch.js` (the reviewer's prompt and `fileReviewMdLines()`), `tests/test_batch_workflow.py`, `tests/fixtures/workflow/`, `templates/docs/AUTOMATION.md` §7.4, `docs/REVIEW.md` (one line) |
| #413 | `templates/docs/AUTOMATION.md` §5.1, `skills/lead-start/SKILL.md` (step 4, the carried-items line), `skills/factory-doctor/SKILL.md` (the two upgrade rows) |
| #414 | `skills/lead-finish/SKILL.md` |
| #358 | `tests/release_review.py`, `tests/test_release_review.py`, `tests/test_version.py`, `.claude-plugin/marketplace.json`, `.factory/config.toml` (`[tiers] tier_c`), `docs/AUTOMATION.md` ("Project-specific"), `CLAUDE.md` ("Cost of failure"), `docs/DEPENDENCY_ASSUMPTIONS.md`, record 0075 |
| #359 | `scripts/gc_factory/config.py`, `scripts/gc_factory/steps.py`, `tests/test_config.py`, `tests/test_steps.py`, `skills/lead-milestone/SKILL.md`, `skills/factory-init/SKILL.md`, `templates/factory/config.toml`, `templates/docs/AUTOMATION.md` §4, `docs/CONFIGURATION.md`, `docs/ARCHITECTURE.md`, record 0076 |

Every narrative entry is its own new file, so narrative entries share nothing. `docs/ARCHITECTURE.md` and `templates/docs/AUTOMATION.md` are shared by several tasks in different sections: the second to merge rebases.

**Batches.** First: #385, #388 and #389, which share no file. #388 shares `templates/docs/AUTOMATION.md` with PR #381 (§13 against §3) and `docs/REVIEW.md` with #393; hold it back if either is still open when the batch starts, or let the second to merge rebase. Second: #386, after #385 and #389. Third: #387, after #386 and #374 (PR #381). #391, #392, #429 and #377 can run in one batch: #429 shares only `docs/ARCHITECTURE.md` with #391 and #377, each in its own section, and #392 shares only `docs/DEPENDENCY_ASSUMPTIONS.md` with #377 (a new entry against "When to review"); the second to merge rebases. #430 and #431 wait for #391, which shares `agents/reviewer.md` with #430 and `templates/docs/AUTOMATION.md` with #431; #430 also waits for #377, which shares `skills/lead-start/SKILL.md` with it. #431 shares no file with #392: this repo's `CLAUDE.md` and method copy take #431's change at the next upgrade.

**Phase 5's items, for batching.** #414 shares no file with any open task or PR and can run in any batch. #412 shares `batch.js` and its tests with #378 (in a run when filed) and #387, so it runs after #378 merges and not in #387's batch; it shares `docs/REVIEW.md` with PR #399 (task 388), where the second to merge rebases. #413 shares `skills/lead-start/SKILL.md` and `templates/docs/AUTOMATION.md` with PR #381 (task 374; the "These steps are defaults" paragraph and §3) and with #387 (steps 1, 2, 4 and 5 and §6); #387 rewrites step 4, where #413 adds its sentence, so #413 doesn't run in #387's batch, and the second to merge rebases. #412 and #413 touch different sections of the method (§7.4 and §5.1).

**Tagged releases, for batching.** #358 and #359 share no file, and no open task shares one with either, so they run in one batch. #358 goes before release 0.7.0: if 0.7.0 is called first, #358's PR tags it too and its marketplace `ref` names it.

## Contract changes and decision records

- **Records.** 0069 (a rule earns its place by the cost of failure) and 0070 (the lead waives a process step itself, superseding 0021), both in #374; 0071 (`factory-init` writes the settings file at setup, amending 0027), in #377; 0072 (a review covers the head only by naming it, superseding the posted-after route in 0058 and 0065), in #386; 0073 (the `Checks done:` line only for code or tests), in #391; 0074 (a rolling sample of the register at each milestone, superseding 0049's cadence), in #392; 0075 (releases tagged and installed from the tag), in #358; 0076 (projects can release at each milestone, a setup choice), in #359. #429, #430 and #431 need no record: #431's stance applies records 0020 and 0069. These numbers are reserved here, so parallel PRs don't take the same one (`docs/REVIEW.md`).
- **Interfaces.** `setup.has_tests(root) -> bool` and a `first_test` parameter on `setup.file_map` (#375, merged); `lead.setup_failures(root) -> list[str]` and the `setup:` lines `gc-factory lead start` prints (#377); `tier.review_covers` narrowed, its signature unchanged (#386); `steps.TOPICS`, `steps.text(topic, reset=None)`, `steps.cron_after(reset, minutes=5)`, the command `gc-factory steps <topic> [--reset <time>]` and `status.do_lines(lines)` (#387); `release_review.last_release` from the newest `v*` tag, its signature unchanged, and the marketplace entry's `source` pinned by `ref` (#358); `[release] at_milestone`, `Config.release_at_milestone`, `steps.release_text(at_milestone, early_project)` and the topic `gc-factory steps release` (#359); `tier.checks_statement_failure(review, needs_checks=True)` and `tier.touches_code_or_tests(paths, config)` (#391); the batch workflow's `TEST_AUTHOR` and `WORKER` answers gain an optional `usage` and the status `paused` (#378).
- **Register.** #377 adds an entry for `AskUserQuestion` taking several questions in one call, with `multiSelect`. #358 adds two: a `github` marketplace source with a `ref` installing that tag, and `gh release create` with a tag ruleset that refuses moving or deleting a tag.
- **New document.** `docs/RULES_REVIEW.md` (#373, merged).

## Check against later phases

No phase after 6 is planned. Three things this phase should not close off:

- **Tagged releases (#358, #359).** #358 changes how a release reaches this repo and the alpha-test project, and one line of "Cost of failure"; it relies on the release review of control code (`tests/release_review.py`, record 0059), which no cut drops; #392 only adds `claude plugin validate .` to it. #359 is off unless a project chooses it, so it changes nothing for a project that doesn't.
- **The evaluation suite** (deferred, `docs/DEFERRED_WORK.md`). Its cases grade refusing unsafe merges and leaving the owner's decisions to the owner. #386 narrows what the gate accepts, which a case that relied on a review posted after the head would need to follow; a cut that removes a behaviour a case grades names the case in its PR, so the rework the suite already needs covers it.
- **A Python driver**, which the owner didn't choose at Phase 5's sign-off but may if the token measure calls for it later. `gc-factory steps` serves the lead under any driver; #387's retry, #378 and #412 are the only changes tied to the workflow's step agents.

## What the human and agents need first

- **The owner:** merge #374, #388, #413 and #414 and, when built, #391, #392, #377, #429, #431 and #359; before merging #358, create the `release tags` tag ruleset and add two permission rules (`gh release create` allowed, `gh release delete` denied), the steps its PR lists, then merge it once the lead has tagged the past releases; call a release once #374, #385 and #388 have merged, and another after #386 and #387, then update the installed plugin and restart Claude Code; for the demo, create one empty scratch repository on GitHub with a README (agents don't create repositories).
- **Agents:** nothing new beyond #358's two permission rules, which the owner adds. No credentials, cloud set-up or CI job. The tests of #378, #387 and #412 need `node`, as the batch workflow's tests do.

## First point the human can use something

`docs/RULES_REVIEW.md` and #390, answered on 2026-12-20, which set the rest of the phase. After the first release, the shorter briefs and the lead's waivers are in use, and `factory-init` in a scratch repository writes a first test.

## Cost of failure

No difference from the statement in `CLAUDE.md`, which Phase 5's report confirms for this phase. High-risk tasks, on Opus: #386 and #391 (the merge gate's conditions), #374 (it lets the lead decide what needs the owner today), #377 (it changes who writes the permission settings) and #358 (it changes what every update installs, and a mistake there is silent). The owner merges #374, #391, #392, #413, #414, #377, #431, #358 and #359 (`needs-human`), #388 (Tier C: both `CLAUDE.md` files) and #429 (Tier C: the concept). #430 is Tier A by its files. #413 and #414 are `process` tasks, Tier C by the method, though their files alone classify Tier A or B here. #385 and #389 are Tier A, and #386, #387 and #412 Tier B, by their files; #386 tightens the gate, so the owner reviews it at the release.

## Decisions to confirm later

- **The goal, exit criterion and demo in the plan,** carried there after Phase 5's sign-off. The word count is reported against its target, not required, as the token figure is: the review's estimate meets the target with no slack, and a required figure would push the cuts towards words rather than rules. Undo: make it an exit condition again.
- **The review is an agent task that writes a document,** and the architect filed the cuts from it. Undo: none needed now; the cuts are tasks.
- **One issue for the owner's questions (#390),** with #376 kept as its own issue and cross-referenced, because #377 depends on it by number. Undo: answer each in its own issue.
- **#391 and #392 were filed with the questions,** so each question named the work a yes would start; both are now `agent-ready`. Undo: none needed now.
- **The reviewer reads only the decision records the task cites or the diff touches (#385),** where it read all 68; the review found no catch that came from reading them all. Undo: restore the full read in the brief.
- **#387 retries an empty answer only from a step agent, a reviewer or a judgement call;** a test author, worker or delivery step that returns nothing still escalates at once, because partial work or a half-finished merge needs the lead's look. Undo: widen the retry in `call()`.
- **#387 keeps the waiter's routine exit-0 steps in the skill,** moving only the rare cases, because the lead takes the routine steps at every wake. Undo: move them too, if the token measure shows the skill's size costs more.
- **#388 moves the task-writing rules to the architect brief,** leaving one line in the template, though the lead also files tasks now and then; the issue form carries the shape. Undo: restore the section.
- **#385 to #388 are agent-ready before #374 merges,** with shared files left to batching rather than dependencies, so the cuts don't wait on an owner merge. Undo: add `Depends on #374`.
- **Outcomes recorded in `docs/RULES_REVIEW.md` at the milestone,** not by each cut task. Undo: each cut task updates its group's row.
- **#88 and #89 are the parent issues** for epics 1 and 2 and epic 3; the releases epic has none, being two independent tasks. Undo: file separate epic issues.
- **#374 builds #89's recommendations 2 and 7 ahead of the rest.** Undo: none needed now; #390 is answered.
- **A first test at setup, not exit code 5 accepted (#375),** because it loosens nothing. Undo: delete the template, and the owner decides the exit-code option.
- **#413 and #414 carry `needs-human`,** because the method makes `process` tasks Tier C and their files don't on this repo's tier rules. Undo: remove the label, and a batch's delivery step merges them as Tier A or B.
- **#412 says "no new pattern" with an `accept` that names no task,** not a new judgement action, so neither answer schema changes; the note carries the lines, so a missed task number still reaches the lead. Undo: add an action to `JUDGEMENT`.
- **#412 carries the method-upgrade `docs/REVIEW.md` line** Phase 5's review proposed, rather than its own task. Undo: move the line to a separate PR.
- **#378's mechanism** (the first build agent takes the usage reading; a lowered limit holds later starts but not the agent that read it), from PR #259's follow-up. Undo: a step agent per task, as today.
- **Record numbers 0069 to 0076 reserved** for #374, #377, #386, #391, #392, #358 and #359. Undo: renumber.
- **#358 and #359 keep `needs-human`** with `agent-ready`: the board needs only `agent-ready` to list a task as Ready, and the label routes each merge to the owner. Undo: none needed.
- **Recommendation 6 (#431) fits in what #388 cut.** The owner's condition was "only if it fits in what #388 cut". #388 took the template from 2,253 words to 1,797 and added none to it, and #431 is capped at 100 words, so the template keeps at least 356 words of the cut. The stricter reading, that the phase's word target must still be met, would drop it: the roles read 14,051 words against 13,134 before #430 and #431. Undo: close #431, or revert its PR.
- **#89's recommendations as three tasks, grouped by file** (#429 the plugin's documents, #430 the judgement roles, #431 the template). Undo: split #430 into recommendation 5 and recommendation 8.
- **#430 and #431 wait for #391, and #430 for #377,** because they share a file each; #429 shares only `docs/ARCHITECTURE.md` with #391 and #377, in other sections, so it has no dependency. Undo: drop the `Depends on` lines and keep them out of one batch by hand.
- **Recommendation 5 covers the lead's start skill only,** not `/gc-factory:lead-milestone` or `/gc-factory:lead-finish`, which the lead enters from it, and recommendation 8 reads the concept in the start skill's steps 3 and 6, so the method doesn't change: §5.1 already says the lead keeps the work aligned with the project's goals. Undo: add the paragraph and the read to the milestone skill.
- **#431 leaves this repo's `CLAUDE.md` and method copy to the next upgrade,** as every project gets it. Undo: edit both in #431.
- **#391 and #392 keep `needs-human`** with `agent-ready`: each loosens a limit, which "Cost of failure" in `CLAUDE.md` sends to the owner in its own PR. Undo: none; the owner's yes chose the change, and the label routes its merge.
