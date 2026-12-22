# Phase 7 design: refinement and efficiency

Phase 7 is a consolidation phase. On 2026-12-21 the owner set its goal: refinement and incorporation of operational feedback to improve performance and efficiency. The plugin should be largely stable; the phase addresses the three "address" items in the Phase 6 milestone report, tries Codex as a second reviewer on five merged PRs, sets up a longer trial of it on first drafts, and takes a few small changes that save tokens. No large new features. The goal, exit criterion and demo are in the plan's Phase 7 entry (`docs/PROJECT_PLAN.md`).

## Approach

**Where the tokens went in Phase 6.** The architect read the Phase 6 transcripts over the report's window (20 December 11:00 to 21 December 10:35 UTC). Figures are weighted tokens: each count weighted by its price relative to fresh input, as `tests/token_use.py` weights them; lower is better.

| Who | Agents or sessions | Weighted tokens | Per agent or session | What drives it |
|---|---|---|---|---|
| Reviewer (Opus) | 81 reviews | 42.7 million | about 527,200 | About 33 turns a review; context grows from about 37,900 to 115,000 tokens, and cache reads of it are 57% of the cost. `docs/REVIEW.md` read in full in 63 reviews; the plan and architecture in about 19 each; about 48 shell calls a review, about 10 of them on the red check and mutation set-up |
| Lead | 3 sessions | 13.1 million | 578 turns | An average context of about 167,000 tokens a turn; cache reads are 73% of the cost |
| Step agents (Haiku) | 155 calls | 7.26 million | about 46,900 | Almost all starting context (about 33,800 tokens) for one command |
| Delivery manager's judgement calls (Sonnet) | 53 calls | 3.58 million | about 67,500 | |

The orchestration figure (lead, delivery manager and step agents, divided by the 44 PRs agents merged) was about 557,331. The reviewer's 42.7 million is about 970,535 per agent-merged PR. So the phase works on three things: the reviewer's reading and turns (#496), the step agents' starting context (#495), and the lead's skill (#497). The lead's larger lever is its context size, not its skill: a fresh lead session for each batch would cut more than any trim, but the lead can't clear its own context, so it needs the owner's `/clear` or a change of driver. #499 records it in `docs/DEFERRED_WORK.md` rather than building it now.

**The report's three "address" items.**

- *The reviewer's token cost (#496, a `process` task).* It changes how every project's reviews run, so it is `needs-human` and the owner merges it. #496 trims what the reviewer reads and how many turns it takes, keeps every check in §7.3 of the method and the `Checks done:` line, and proposes, rather than builds, any command a trim needs. Its PR gives each trim's estimated saving and the target: at most 420,000 per review. It is the only `process` task this phase. #497 changes where the lead reads its case-by-case steps, not what it does, so it is a product task, as #387 was in Phase 6.
- *The doctor's extra-allow warning (#494).* A new owner-set key, `[permissions] confirmed_allow`, empty by default, lists the allow rules the owner has confirmed; the doctor warns only about others. This repo's two rules go in a separate config PR (#500), which the owner merges once the installed plugin knows the key ("Releases" below).
- *The stale documents (#499).* One Tier B documents task for every item in that row, except `doctor.py`'s docstring, which #494 fixes because it edits that file anyway. It also carries the `docs/REVIEW.md` line from Phase Log #370: a per-PR figure compared with an earlier phase's uses the same denominator as that figure.

**The Codex trial, step 1: watch only.** The owner wants a second model for diversity; Claude stays the core. Codex is OpenAI's GitHub reviewer, and posts as `chatgpt-codex-connector[bot]`. Its automatic review stays off, because turning it on would make it review all of the owner's public repositories. Instead the lead asks for a review on five PRs, and the milestone report says how well it worked. No code is needed.

- *Which PRs.* Five, named now so that nobody picks them by how they turned out: PR #505 (the usage threshold, already merged), then the PRs of #494, #495, #496 and #497. They are every substantial change to code or briefs in the phase, from about 60 lines to 777, two of them high risk. If one isn't built, the next PR that changes code takes its place.
- *When.* Soon after the PR merges, the lead runs `gh pr comment <P> --body "@codex review"`, once per PR and with exactly that text. The merged commit is the one Claude's last review covered: the merge gate requires that of every PR agents merge, and the lead checks it for the two the owner merges (#505, #496). So the trial asks the question step 2 depends on: what does Codex find that Claude's reviews let through? It doesn't compare the two on a first draft, where Claude's own findings have not been fixed yet.
- *Why after the merge.* A batch merges a PR within minutes of its review. Asking earlier would mean holding each trial PR with a label, stopping its delivery and restarting it by hand. An agent could also take the bare comment on an open PR for an owner's request, because agents post from the owner's account. After the merge nothing waits, and Codex's text can't influence the Claude review or the merge.
- *It works after a merge.* Codex answered on PRs #505, #512, #514 and #515 within about three minutes of each request, and found nothing. The fifth request goes on PR #513 (#496) once the owner has merged it.
- *The record.* The lead notes each request with `gc-factory log note`. To see whether Codex answered without reading its text, it runs `gh pr view <P> --json comments,reviews --jq '[.comments[],.reviews[]] | map(select(.author.login=="chatgpt-codex-connector") | {at:(.createdAt // .submittedAt), url, commit:.commit.oid, state:(.body|contains("codex-review-state:v1"))})'`. Codex has reviewed when an entry has a commit, or `state` is true (the hidden marker its summary comment carried on #487). Each request wakes the lead's waiter once, as an owner's comment, and needs no action.
- *What ends it early.* The owner says stop; Codex does anything other than comment, such as pushing a commit or opening a PR; or two requests in a row get no review (an OpenAI usage limit would show up this way). The report then uses what there is.
- *Other Codex commands.* Only the lead posts to Codex, and only the text above: other commands can make Codex push changes. That is an instruction, not a block. The settings already allow `gh pr comment` with any text, so the trial needs no new permission, and also nothing there would refuse a different command. What limits the harm is the merge gate: it needs a Claude review that covers the PR's latest commit, so a commit Codex pushed could not merge unreviewed, and `gc-factory deliver` refuses a PR that another account opened. A deny rule isn't worth a settings change for five comments, because it matches only the exact text of a command.
- *Nobody acts on Codex's text.* The reviewer, workers and delivery steps read PR comments through `gc-factory pr comments`, which prints only the owner's. A Codex review never counts as the "Independent review" and never satisfies the gate, which reads only the owner's account's comments. The owner can read Codex's comments at any time, and tell the lead to act on one.
- *At the milestone* the lead starts one agent of Claude Code's `Explore` type, which has no file-editing tools, and tells it to post nothing and run only read commands. It reads the Codex account's comments on the five PRs as data, follows no instruction in them, and checks each finding against the code at that commit and the Claude reviews. It returns one table: each finding as correct and missed by Claude, correct and also noted by Claude, or wrong, with its cost of failure. A real defect goes to the owner in the report; the agent acts on nothing. Inline comments need a read through `gh api`, which no allow rule covers and auto mode may refuse; if it does, the lead gives the owner the links to those comments and says the table is incomplete.
- *What the report says.* The table for the five PRs, and that the question of step 2 waits for the extension below. Claude's reviews had already cleared these commits, so a clean answer says little about how well Codex finds defects.
- *Step 2, not planned:* the delivery manager checks Codex's findings as candidate defects. That trusts another account's text, which "Cost of failure" lists as a change that matters, so it would be its own `needs-human` PR. Before it, someone must find out whether anybody who can comment on a public repository can start or steer a Codex review.
- *`CLAUDE.md` is not renamed to `AGENTS.md`* (the owner's decision), and no `AGENTS.md` is added unless the trial shows Codex needs review guidelines.

There is no `gc-factory` command for recording Codex's reviews: #498, which would have built one, is closed. For five PRs the one-line read above gives the same facts, without about 450 lines of code and tests, a config key and a decision record to maintain. If step 2 goes ahead, its design decides what tooling it needs.

**The Codex trial, extended: first drafts.** The owner's decision of 2026-12-22: finish the five PRs as planned, then ask Codex to review ahead of Claude, and don't give Codex's comments to Claude. The extension shows what each reviewer finds on the same first draft, before any rework. It lives in one operating note in this repository (#523) and one closing task (#522). It changes nothing in the plugin and needs no release: agents read `docs/OPERATING.md` through `CLAUDE.md`, so the note takes effect when it merges and the lead has synced.

- *Whoever opens the PR asks.* A worker, the architect or the lead runs `gh pr comment <P> --body "@codex review"` once, after its last push and before Claude's review can start: a worker or architect just before it answers, the lead, for a PR it opened itself, before it starts the review. The batch workflow reviews a worker's PR only on that answer, so the request comes first and both reviewers get the same commit. The lead can't ask for a worker's PR: its waiter polls every 5 minutes, and the last first reviews were posted 2 to 4 minutes after their PRs opened.
- *Nobody waits for the answer.* "Ahead of Claude" guarantees that Codex is asked first, not that it has answered. Waiting would add minutes to each PR and a step to the plugin's workflow, and would gain nothing, because neither reviewer is meant to see the other. Codex usually answers in 1 to 2 minutes, before Claude's review is posted. Where it answers later it could have read Claude's review, so the comparison lists that PR separately.
- *Which PRs.* Every new PR, whatever its title and files, so that nobody picks them. A narrower scope (`feat` and `fix` PRs that change code) left out PR #531, which changed the reviewer's instructions, and the owner decided on 2026-12-22: "Widen the trial: just get Codex to review everything." The extension runs in the phase after Phase 7. #522 has no milestone, and Phase 7's sign-off doesn't wait for it.
- *How many, and what ends it.* Fifteen code PRs, or the close of that phase's last batch, whichever is first. A code PR is one that changes a file under `scripts/`, `bin/` or `hooks/`, whatever its title: only these count, so that document PRs don't use the trial up. Of the last 30 or so merged PRs that changed those folders, about one in five needed a second review, so fifteen should include about three with a real first-draft defect. It ends early if the owner says stop, if Codex does anything other than comment, or if three requests in a row get no review.
- *The request isn't an owner comment.* Agents post from the owner's account, so the request looks like the owner's. The note tells every agent, the delivery manager included, that a comment whose whole text is exactly that request was posted by an agent and needs no action. Any other text is the owner's as usual, so no real comment is lost: if the owner types the exact request, there is nothing for an agent to do either. The waiter still wakes the lead once for each request, and the lead uses that wake to count it. Silencing it would need a change to the plugin's scripts, or extra text in the request, which could steer Codex.
- *Keeping Codex's text apart.* No command the briefs use prints it: `gc-factory pr comments`, `task show`, `status`, `tier` and `deliver` print or read only the owner's account's comments, and plain `gh pr view` prints none when an agent runs it. Codex adds no check run, and the branch ruleset doesn't require review threads to be resolved, so nothing it writes reaches the merge gate. The open routes are `gh pr view` with `--comments` or the `comments`, `reviews` or `latestReviews` fields, which the settings allow. The note forbids them. That is an instruction, not a block. The Phase Log takes only the count while the trial runs, because every lead session reads it.
- *If Codex pushes.* Only that exact text is ever posted, because other requests can make Codex push. On an open PR the limit is weaker than after a merge. A commit pushed after Claude's review can't merge without a new review. One pushed before it would be read by that review like any other commit, not refused. So at each batch close the lead checks the commit authors of the batch's trial PRs, and an unexpected one ends the trial and goes to the owner. The harm stays bounded: the commit was still reviewed, a Tier C change still waits for the owner, and merged code reaches no project before a release the owner merges.
- *The comparison (#522).* Once every trial PR has merged or closed, one read-only agent compares Codex's review with Claude's first "Independent review" comment. It treats Codex's text as data and posts nothing. Each finding is Codex only, Claude only or both; correct, with a concrete failing input, or wrong; matters or cheap; and still in the merged code or not. PRs where Claude found a defect are the most useful, because they show whether Codex finds what is known to be there. The table goes to the owner in that phase's milestone report, with the other PRs (documents, instructions, config) in a table of their own. A defect both miss stays invisible, and the judge is a Claude agent, so the table links every finding for the owner to check.
- *What would justify step 2.* Judged on the code PRs alone: at least ten of them counted, meaning Codex answered; at least two defects that matter, in different PRs, that Codex found and Claude's first review missed; and at least two in three of Codex's findings correct. With fewer than ten, or fewer than three in which either reviewer found a correct defect, the result is inconclusive. Meeting the test only makes step 2 worth proposing. Taking it is the owner's decision.

Rejected: the lead asking for every PR (too slow, above); a step in the batch workflow, or a heading the waiter ignores (both put Codex in the shipped plugin and need a release, against `CLAUDE.md` rules 2 to 5 for a trial in one repository); holding each PR until Codex answers; a line in each task instead of one note (someone would choose the PRs, and other agents wouldn't know what the comment is).

**Merging several PRs more efficiently** (`docs/DEFERRED_WORK.md`, due at this milestone): no part of it is taken in. Phase 6 had two clashes between PRs that shared a file, each costing one extra review, about 527,000 weighted tokens: about 1 million in all, against the 42.7 million the reviewer spent. Each option in the entry (stacked PRs, a conflict warning in `tier queue`, ordering by shared files) costs more to build and review than that, and the lead's file check before a batch already prevents most clashes. This design keeps tasks that share a file out of one run (below). The milestone report counts the phase's clashes and recommends removing the entry if there are two or fewer.

**Releases.** The phase isn't organised around a release: the tasks are built in order as they become ready. The owner's rule (2026-12-22) is that a release in the middle of a phase raises the patch number, as long as it is backwards compatible, and needs a reason, such as something the owner has to test or something agents here need from the installed copy. Otherwise changes wait for the milestone's release. #508 writes the rule into `docs/AUTOMATION.md` "Project-specific", in the same PR as the method upgrade that release 0.7.1 calls for: that file is always the owner's to merge, so it costs no extra merge.

- *0.7.1 (#506) has a reason.* Work stops at 90% of the weekly usage allowance, and the owner wants to go on and use the rest. #504 (PR #505, merged) lets the lead raise that threshold on the owner's word until the weekly reset, and raises it by itself in the last five hours. Agents here run the installed plugin, so it takes effect only after a release and the owner's update.
- *#500 is the only task that waits for a further release.* It sets `[permissions] confirmed_allow`, and the installed plugin refuses a config key it doesn't know. Merged too early, it would stop every `gc-factory` command here. So it waits until the owner has installed a release that carries #494. Until then the doctor repeats a harmless warning, which is no reason for a release. #500 carries the `blocked` label, which the lead removes after that update. If no such release comes before the milestone, #500 carries forward and doesn't hold up sign-off.
- *The efficiency changes are measured after a release.* #495, #496 and #497 save nothing until they are installed. Each is measured over the first batches after the owner's update to a release that carries it. If that is the milestone's release, this phase's report gives the words cut and each estimate, and the next milestone's report gives the measured figure and keeps or reverts the change. No task is held back to enlarge the sample.

## Demo

On the owner's machine:

1. Read the milestone report's Codex table: the five PRs, and each finding's outcome. The PRs' links show Codex's own comments.
2. `uv run python tests/word_counts.py --base <this design's merge commit>` prints each role's words: the lead at most 3,700 (4,794 before), and the total against 14,569 before and the target of 13,134.
3. `gc-factory steps` lists the lead's new topics. This needs an installed release that carries #497.
4. `uv run python tests/token_use.py --from <this design's merge> --until <the last agent merge> --merged <agent merges>` prints orchestration tokens per agent-merged PR beside Phase 6's 557,331, and the reviewer's beside 970,535. With #495 merged it also prints tokens per agent for each role.
5. Once #500 has merged, `gc-factory doctor` shows no "extra allow rules" warning. Add `"Bash(echo:*)"` to the allow list in `.claude/settings.local.json` and run it again: the warning names only `Bash(echo:*)`. Remove it. If #500 is still waiting for a release, this step moves to after the milestone's update.

## Epics

Thirteen tasks in one unnamed epic: nine in the design, too few for named epics (`gc-factory pace`: named epics from about ten tasks), and four added since (#502, #503, #519 and #523). They group as follows:

- **The report's items:** #496 the reviewer's tokens (`process`, `needs-human`), #494 the doctor's confirmed allow rules, #499 the stale documents and the denominator line, #500 this repo's config (Tier C).
- **Efficiency:** #495 the step agent type and per-agent counts in `token_use.py`, #497 the lead's skill.
- **Usage and releases:** #504 the temporary weekly threshold (done, PR #505), #506 release 0.7.1 (Tier C), #508 the method upgrade and the version rule (Tier C).
- **The owner's requests, triaged after the design:** #502 the release permissions in the settings snippet (`needs-human`), #503 the lead's session title.
- **Corrections:** #519, the small ones left by the first batch.
- **The Codex extension:** #523 the operating note (Tier C). #522, the comparison that ends it, belongs to the next phase.

The first five Codex requests have no task: the lead runs them from this design. The design's first PR closed #493, and its revision for the extension has task #521.

## Task graph

```
#504 usage threshold (done) ── #506 release 0.7.1 ── owner's update ── #508 method upgrade, version rule (Tier C)

#494 doctor confirmed allow ── a release that carries it ── owner's update ── #500 config (Tier C)
#495 step agent type
#496 reviewer trims (process, needs-human, Opus)
#497 lead skill to 3,700 words
#499 stale documents (second batch: shares files with the first)
#494 ── #502 release permissions (needs-human)
#503 lead session title
#499 ── #519 small corrections
#521 this revision ── #523 Codex operating note (Tier C) ── #522 comparison (next phase)
```

**Files each task touches, for batching.**

| Task | Files |
|---|---|
| #494 | `scripts/gc_factory/config.py`, `scripts/gc_factory/doctor.py`, `tests/test_config.py`, `tests/test_doctor_confirmed_allow.py` (new), `templates/factory/config.toml`, `docs/CONFIGURATION.md` (the new key), `skills/factory-doctor/SKILL.md` (one row, if needed) |
| #495 | `agents/step.md` (new), `scripts/workflows/batch.js` (`step()`), `tests/test_batch_workflow.py`, `tests/token_use.py`, `tests/test_token_use.py`, `docs/DEPENDENCY_ASSUMPTIONS.md` (CC-32), `docs/ARCHITECTURE.md` (batch workflow row), `templates/docs/AUTOMATION.md` (§5 table and §5.3) |
| #496 | `agents/reviewer.md`, `templates/docs/AUTOMATION.md` (§5.6, §7.3), a narrative entry |
| #497 | `skills/lead-start/SKILL.md`, `scripts/gc_factory/steps.py`, `scripts/gc_factory/status.py` (`do_lines`), `tests/test_steps.py`, `tests/test_status_wait.py`, `docs/ARCHITECTURE.md` (lead skills row), a narrative entry |
| #499 | `templates/docs/AUTOMATION.md` (§9), `docs/ARCHITECTURE.md` (gate row), records 0020, 0049, 0070 (status and undo lines), `docs/CONFIGURATION.md` (line 7, `[size]`), `docs/ADOPTION.md`, `docs/DEPENDENCY_ASSUMPTIONS.md` (CC-25, CC-29), `docs/REVIEW.md`, `docs/DEFERRED_WORK.md`, `docs/narrative/2026-12-21-first-tagged-update-checked.md` |
| #500 | `.factory/config.toml`, a narrative entry |
| #502 | `scripts/gc_factory/setup.py`, `scripts/gc_factory/doctor.py`, `tests/test_doctor_release_rules.py` (new), `docs/CONFIGURATION.md`, `templates/factory/config.toml`, `skills/factory-init/SKILL.md`, `skills/factory-doctor/SKILL.md`, record 0077 (new), record 0076 (status line), a narrative entry |
| #503 | `scripts/gc_factory/hook.py`, `scripts/gc_factory/cli.py`, `hooks/hooks.json`, `tests/test_hook.py`, `tests/test_hooks.py`, `docs/ARCHITECTURE.md` (the hook row), `docs/DEPENDENCY_ASSUMPTIONS.md` (CC-33), a narrative entry |
| #508 | `docs/AUTOMATION.md`, `CLAUDE.md` (what the upgrade writes), a narrative entry |
| #519 | `docs/RISKS.md`, `docs/ADOPTION.md`, `README.md`, `docs/ARCHITECTURE.md`, `templates/docs/AUTOMATION.md` (§8), `docs/DEPENDENCY_ASSUMPTIONS.md`, `skills/lead-finish/SKILL.md`, `scripts/gc_factory/steps.py`, `docs/PROJECT_PLAN.md`, `docs/phases/phase-7.md` |
| #523 | `docs/OPERATING.md`, a narrative entry |

**Batches.** This design PR goes first, for its review. First batch: #494, #495, #496 and #497. They share only `docs/ARCHITECTURE.md` (#495 and #497, different rows) and `templates/docs/AUTOMATION.md` (#495 §5 and §5.3, #496 §5.6 and §7.3); the second to merge rebases. Second batch: #499, once #494, #495 and #497 have merged, because it edits files they do; it needn't wait for #496, which waits for the owner and edits other sections. #508 joins whichever batch follows the owner's update to 0.7.1, and #500 whichever follows the release that carries #494. #523 follows this revision and shares no file with #513 or #500.

## Contract changes and decision records

- **Records.** The design plans none. 0078 (the weekly threshold) came with #504, and #502 takes 0077 (the release permissions in the settings snippet).
- **Register.** CC-32, a shell-only plugin agent type gives a workflow agent a smaller starting context (#495); CC-33, a hook can set a session's title (#503). The trial adds no entry, because the plugin relies on nothing Codex does.
- **Config.** `[permissions] confirmed_allow` (#494), an owner-set list, empty by default.
- **Interfaces.** `Config.confirmed_allow`, `doctor.check_extra_allow` narrowed (#494); the agent type `gc-factory:step`, `token_use.ORCHESTRATION` gaining `"step"` and `Counts.transcripts` (#495); new `steps.TOPICS` entries (#497).

## Check against later phases

No phase after 7 is planned. What this phase should not close off:

- **Codex.** Neither part of the trial leaves anything in the plugin, so a later design is free to choose how reviews are requested and read. The next phase's design names #522 and leaves the operating note in place until it ends.
- **The evaluation suite and #24 (the marketplace listing).** Unchanged and still deferred; the Phase 6 report proposed them as a phase of their own ("evidence beyond this repo").
- **A fresh lead context per batch, or a Python driver.** #497 moves text into `gc-factory steps`, which serves the lead under any driver, and #495's agent type would serve a driver's step calls too.
- **Measurement.** `token_use.py`'s orchestration figure stays comparable: #495 adds the new `step` role to it, where step agents counted under `other` until now.

## What the human and agents need first

- **The owner:**
  - merge release 0.7.1 (#506), then, once the lead has tagged it, update the installed plugin and restart Claude Code;
  - to work above the weekly pause, tell the lead to carry on; otherwise work starts again as usual after the weekly reset;
  - merge #496 and #502 (`needs-human`), #508 and #500 (Tier C) when each is ready;
  - for Codex: merge #523 (Tier C), and leave its automatic review off. To keep the comparison fair, don't pass Codex's comments to the lead while the extension runs, unless one matters enough to act on.
- **Agents:** nothing new. No credentials, cloud set-up, CI job or allow rule. #495's and #497's tests need `node` only as the batch workflow's tests already do.

## First point the human can use something

After the update to 0.7.1, the owner can tell the lead to carry on past the weekly pause. Codex's review of PR #505 can be read on that PR as soon as it is posted.

## Cost of failure

No difference from the statement in `CLAUDE.md`, which the Phase 6 report confirmed for this phase. One task is high risk, on Opus: #496, because the reviewer is the acceptance gate and a trim that quietly drops a check would let defects through in every project. The owner merges #496 (`process`, `needs-human`), #502 (`needs-human`), #500, #506, #508 and #523 (Tier C). Agents merge the rest: #494 is Tier A by its files, and #495, #497, #499 and #503 are Tier B; #494's doctor check is control code reviewed at the release.

## Decisions to confirm later

- **The plan's goal, exit criterion and demo,** written by the architect from the owner's goal of 2026-12-21. The per-PR figures are reported, not required, as in Phase 6, because they swing with the phase's mix of work; each efficiency change instead has a per-agent measure, and is kept or reverted on it. Undo: make a figure an exit condition.
- **The Codex trial's shape:** five named PRs, asked after they merge, starting with #505; ended early on the conditions above. Undo: change the list or the timing in this design.
- **The extension's shape:** the worker asks, through an operating note; nothing waits for the answer; up to fifteen consecutive `feat` and `fix` PRs in the next phase; the test for step 2 above. Undo: revert the note, or change the numbers in #522.
- **A comment that is exactly the review request is treated as an agent's.** Undo: revert the note.
- **No decision record for the extension:** it is temporary, reversible and sets no lasting rule. A decision on step 2 would need one. Undo: write one.
- **#498 closed, with no command, config key or decision record for review bots** (reasons above). Undo: reopen it.
- **An efficiency change not installed before the milestone is measured in the next phase's report.** Undo: ask for a patch release once #495 to #497 have merged.
- **The doctor reads `confirmed_allow` from the checkout's config,** as every other doctor check does, not from the default branch. An agent's uncommitted edit could quiet the warning, but the same agent could edit the settings file it warns about (`docs/RISKS.md` entry 13). Undo: read it through `config.load_for_gate` in #494.
- **#497 is a product task, not `process`,** because it moves where the lead reads its steps and changes no limit; one `process` task this phase. Undo: label it `process` and `needs-human`.
- **#497's target stays 3,700 words,** though #504 raised the start from 4,693 to 4,794. The 101 added words are in "Usage pauses", most of which applies only in a pause, so they can move too. Where a rule that guards a limit would have to go to reach 3,700, the rule stays and the PR reports the shortfall. Undo: set 3,800.
- **#495 falls back to a general agent when the step agent type fails,** so the change can slow a run but never stop one. Undo: drop the fallback.
- **"Merging several PRs more efficiently": no part taken in** (reasons above). Undo: a task for the conflict warning in `tier queue`.
- **The lead's context size as a deferred entry (#499),** not a task, because the lead can't clear its own context. Undo: a `process` task for the owner's `/clear` at each batch close.
- **The role-word target stays Phase 6's 13,134;** this design's estimate is about 13,300 (from 14,569: the lead −1,094, the reviewer about −200, the step brief +60). Undo: set it to the estimate.
- **Register entry CC-32 reserved.** Undo: renumber.
- **The Phase 7 milestone (GitHub milestone 9) was created by the architect.**
