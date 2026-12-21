# Phase 7 design: refinement and efficiency

Phase 7 is a consolidation phase. On 2026-12-21 the owner set its goal: refinement and incorporation of operational feedback to improve performance and efficiency. The plugin should be largely stable; the phase addresses the three "address" items in the Phase 6 milestone report, tries Codex as a second reviewer, and takes a few small changes that save tokens. No large new features. The goal, exit criterion and demo are in the plan's Phase 7 entry (`docs/PROJECT_PLAN.md`).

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

- *The reviewer's token cost (#496, a `process` task).* It changes how every project's reviews run, so it is `needs-human` and the owner merges it. It trims what the reviewer reads and how many turns it takes, keeps every check in §7.3 of the method and the `Checks done:` line, and proposes, rather than builds, any command a trim needs. Its PR gives each trim's estimated saving and the target: at most 420,000 per review. It is the only `process` task this phase. #497 changes where the lead reads its case-by-case steps, not what it does, so it is a product task, as #387 was in Phase 6.
- *The doctor's extra-allow warning (#494).* A new owner-set key, `[permissions] confirmed_allow`, empty by default, lists the allow rules the owner has confirmed; the doctor warns only about others. This repo's two rules go in a separate config PR (#500), which the owner merges.
- *The stale documents (#499).* One Tier B documents task for every item in that row, except `doctor.py`'s docstring, which #494 fixes because it edits that file anyway. It also carries the `docs/REVIEW.md` line from Phase Log #370: a per-PR figure compared with an earlier phase's uses the same denominator as that figure.

**The Codex trial, step 1: watch only.** The owner wants a second model for diversity; Claude stays the core. Codex, OpenAI's GitHub reviewer, posts as `chatgpt-codex-connector[bot]`. Automatic review is not on for this repo today: of PRs #482 to #492, only #487 was reviewed, after the owner commented `@codex review`.

- *How reviews are requested: the owner turns on Codex's automatic review for this repository, in Codex's own settings.* It needs no code, adds no route by which agents post on GitHub as the owner's account, and leaves nothing in the factory that could post `@codex address that feedback` (which pushes changes to a PR) or any other Codex command. Codex then reviews each PR when it is opened or marked ready. Workers open a PR once its work is done, so that is the head the first Claude review checks, and the comparison is like with like. It misses heads pushed after a rework, which the comparison doesn't need. The alternative, the batch workflow posting `@codex review` after each Claude review, would also cover rework heads, but it needs code in the workflow, a step command and a comment text held in config, for no gain in step 1.
- *Recording the outcome (#498).* `gc-factory review-bots <PR>...` reads each configured bot's reviews, inline comments and Codex's `codex-review-state:v1` marker, and prints, for each commit the bot reviewed, whether it is a head the Claude reviewer's "Independent review" named, how many inline comments it made and where (`path:line`), and the marker's validated fields. It prints nothing else: no review text ever reaches an agent through it. `[review_bots] logins`, empty by default, turns it on, so another review bot fits the same key. Decision record 0077 states the rule: a review bot is watched, never trusted; it never counts as the "Independent review" and never satisfies the gate, which reads only the owner's comments.
- *Nothing else changes.* The reviewer, workers and delivery steps read PR comments only through `gc-factory pr comments`, which prints only the owner's, so no agent sees Codex's text during the phase, and the two reviews stay independent.
- *At the milestone,* the lead runs `gc-factory review-bots` over the phase's merged PRs and reports coverage: how many PRs Codex reviewed at a head the Claude review checked. For each Codex finding, it reports one of three outcomes: correct and missed by Claude; correct and also found by Claude; or wrong. Classifying a finding means reading its text, which no agent does today. That is the owner's question 1 below; the recommendation is that a read-only agent does it at the milestone, as data, and acts on nothing. The report ends with a recommendation on step 2.
- *Step 2, not this phase unless step 1's evidence supports it:* the delivery manager checks Codex's findings as candidate defects. That trusts another account's text, which "Cost of failure" lists as a change that matters, so it would be its own `needs-human` PR, after GH-22 (who can start or steer a Codex review) is settled. Codex would never clear a defect, count as the "Independent review" or satisfy the gate.
- *`CLAUDE.md` is not renamed to `AGENTS.md`* (the owner's decision), and no `AGENTS.md` is added unless the trial shows Codex needs review guidelines.

**Merging several PRs more efficiently** (`docs/DEFERRED_WORK.md`, due at this milestone): no part of it is taken in. Phase 6 had two clashes between PRs that shared a file, each costing one extra review, about 527,000 weighted tokens: about 1 million in all, against the 42.7 million the reviewer spent. Each option in the entry (stacked PRs, a conflict warning in `tier queue`, ordering by shared files) costs more to build and review than that, and the lead's file check before a batch already prevents most clashes. This design keeps tasks that share a file out of one run (below). The milestone report counts the phase's clashes and recommends removing the entry if there are two or fewer.

**A release mid-phase, so the changes are measured in this phase.** This repo runs the plugin installed in the owner's user scope, so #495, #496 and #497 save nothing until a release and the owner's update. #500 also needs the release: the installed plugin refuses config keys it doesn't know, so #500 can't merge before an update that carries #494 and #498. The plan is one release, 0.8.0, once #494 to #498 have merged; then the owner's update; then #499, #500 and the phase's follow-ups run on it, and their reviews and step calls are the sample the per-agent measures count. #499 has no dependency, but the lead holds it for that batch so the per-review measure has more reviews to count. The owner says when versions change (question 2).

## Demo

On the owner's machine, with the plugin updated to release 0.8.0 or later and #500 merged:

1. `gc-factory doctor` shows no "extra allow rules" warning. Add `"Bash(echo:*)"` to the allow list in `.claude/settings.local.json` and run it again: the warning names only `Bash(echo:*)`. Remove it.
2. `gc-factory review-bots 487` prints Codex's review of #487: the commit it reviewed and no findings. `gc-factory review-bots <a Phase 7 PR>` prints that PR's line.
3. `uv run python tests/token_use.py --from <this design's merge> --until <the last agent merge> --merged <agent merges>` prints orchestration tokens per agent-merged PR against 557,331, and the reviewer's line against 970,535; run again from the update's time, it prints the reviewer's and step agents' tokens per agent against about 527,200 and 46,900.
4. `uv run python tests/word_counts.py --base <this design's merge commit>` prints each role's words; the lead at most 3,700, the total against 14,468.
5. Read the milestone report's Codex comparison: coverage, each finding's outcome, and the recommendation on step 2.

## Epics

Seven tasks, so one unnamed epic (`gc-factory pace`: named epics from about ten tasks). They group as follows:

- **The report's items:** #496 the reviewer's tokens (`process`, `needs-human`), #494 the doctor's confirmed allow rules, #499 the stale documents and the denominator line, #500 this repo's config (Tier C).
- **The Codex trial, step 1:** #498 `gc-factory review-bots`, the owner's switch, and #500.
- **Efficiency:** #495 the step agent type and per-agent counts in `token_use.py`, #497 the lead's skill.

The design PR closes #493.

## Task graph

```
#494 doctor confirmed allow ── #498 review-bots (Opus) ──┐
#495 step agent type                                     ├── release 0.8.0 ── owner's update ── #500 config (Tier C; also after #494, #498)
#496 reviewer trims (process, needs-human, Opus) ────────┤                                   └─ #499 stale documents (held for this batch)
#497 lead skill to 3,700 words ──────────────────────────┘
```

**Files each task touches, for batching.**

| Task | Files |
|---|---|
| #494 | `scripts/gc_factory/config.py`, `scripts/gc_factory/doctor.py`, `tests/test_config.py`, `tests/test_doctor_confirmed_allow.py` (new), `templates/factory/config.toml`, `docs/CONFIGURATION.md` (the new key), `skills/factory-doctor/SKILL.md` (one row, if needed) |
| #495 | `agents/step.md` (new), `scripts/workflows/batch.js` (`step()`), `tests/test_batch_workflow.py`, `tests/token_use.py`, `tests/test_token_use.py`, `docs/DEPENDENCY_ASSUMPTIONS.md` (CC-32), `docs/ARCHITECTURE.md` (batch workflow row), `templates/docs/AUTOMATION.md` (§5 table and §5.3) |
| #496 | `agents/reviewer.md`, `templates/docs/AUTOMATION.md` (§5.6, §7.3), a narrative entry |
| #497 | `skills/lead-start/SKILL.md`, `scripts/gc_factory/steps.py`, `scripts/gc_factory/status.py` (`do_lines`), `tests/test_steps.py`, `tests/test_status_wait.py`, `docs/ARCHITECTURE.md` (lead skills row), a narrative entry |
| #498 | `scripts/gc_factory/review_bots.py` (new), `scripts/gc_factory/cli.py`, `scripts/gc_factory/config.py`, `tests/test_review_bots.py` (new), `tests/test_config.py`, `tests/fixtures/review_bots/` (new), `templates/factory/config.toml`, `docs/CONFIGURATION.md` (the new key), `docs/ARCHITECTURE.md` (one row), `docs/DEPENDENCY_ASSUMPTIONS.md` (GH-21, GH-22), record 0077, a narrative entry |
| #499 | `templates/docs/AUTOMATION.md` (§9), `docs/ARCHITECTURE.md` (gate row), records 0020, 0049, 0070 (status and undo lines), `docs/CONFIGURATION.md` (line 7, `[size]`), `docs/ADOPTION.md`, `docs/DEPENDENCY_ASSUMPTIONS.md` (CC-25, CC-29), `docs/REVIEW.md`, `docs/DEFERRED_WORK.md`, `docs/narrative/2026-12-21-first-tagged-update-checked.md` |
| #500 | `.factory/config.toml`, a narrative entry |

**Batches.** First run: #494, #495, #496 and #497. They share only `docs/ARCHITECTURE.md` (#495 and #497, different rows) and `templates/docs/AUTOMATION.md` (#495 §5.3, #496 §5.6 and §7.3); the second to merge rebases. Second run, once #494 merges (it can overlap the first at closing): #498, which shares `config.py`, `templates/factory/config.toml` and `docs/CONFIGURATION.md` with #494, hence its dependency. Then the release, once #496 (the owner's merge) and #498 are in. Third run, after the owner's update: #499 and #500, which share no file, with any follow-ups and `docs/REVIEW.md` lines. #499 shares files with every earlier task, so it is safest after them.

## Contract changes and decision records

- **Records.** 0077, review bots are watched, not trusted (#498). The number is reserved here so parallel PRs don't take it.
- **Register.** CC-32, a shell-only plugin agent type gives a workflow agent a smaller starting context (#495); GH-21, how Codex posts its review and state; GH-22, unverified, whether anyone who can comment on a public repository can start or steer a Codex review (#498). Numbers reserved.
- **Config.** `[permissions] confirmed_allow` (#494) and `[review_bots] logins` (#498), both owner-set lists, empty by default.
- **Interfaces.** `Config.confirmed_allow`, `doctor.check_extra_allow` narrowed (#494); `Config.review_bot_logins`, `review_bots.read_state`, `checked_heads`, `outcomes`, `format_line`, `BotOutcome` and the command `gc-factory review-bots <PR>... [--json]` (#498); the agent type `gc-factory:step`, `token_use.ORCHESTRATION` gaining `"step"` and `Counts.transcripts` (#495); new `steps.TOPICS` entries (#497).

## Check against later phases

No phase after 7 is planned. What this phase should not close off:

- **Codex, step 2.** #498's command and record 0077 are the base it would build on; GH-22 must be settled first. Nothing in step 1 posts to Codex, so a later choice of how reviews are requested is open.
- **The evaluation suite and #24 (the marketplace listing).** Unchanged and still deferred; the Phase 6 report proposed them as a phase of their own ("evidence beyond this repo").
- **A fresh lead context per batch, or a Python driver.** #497 moves text into `gc-factory steps`, which serves the lead under any driver, and #495's agent type would serve a driver's step calls too.
- **Measurement.** `token_use.py`'s orchestration figure stays comparable: #495 adds the new `step` role to it, where step agents counted under `other` until now.

## What the human and agents need first

- **The owner:**
  - turn on Codex's automatic review for this repository, in Codex's settings (code review), as early as possible, so the phase's PRs are reviewed from the first batch; comment nothing on PRs for Codex;
  - answer questions 1 and 2 below (question 1 any time before the milestone);
  - merge #496 (`needs-human`), the release PR and #500 (Tier C), then update the installed plugin and restart Claude Code after the release.
- **Agents:** nothing new. No credentials, cloud set-up, CI job or allow rule. #495's and #497's tests need `node` only as the batch workflow's tests already do.

## First point the human can use something

Codex's reviews appear on PRs as soon as the owner turns automatic review on. After release 0.8.0 and #500, the doctor's warning is quiet for the two confirmed rules, and `gc-factory review-bots <PR>` shows the trial's data so far.

## Cost of failure

No difference from the statement in `CLAUDE.md`, which the Phase 6 report confirmed for this phase. High-risk tasks, on Opus: #496, because the reviewer is the acceptance gate and a trim that quietly drops a check would let defects through in every project; #498, the first plugin code that reads another account's text. The owner merges #496 (`process`, `needs-human`) and #500 (Tier C). #494, #495, #497, #498 and #499 are Tier B by their files and agents merge them; #494's doctor check is control code reviewed at the release.

## Owner questions

**1. May an agent read Codex's findings, as data, to classify them at the milestone?** What happened: the trial's comparison needs each Codex finding judged against the code and the Claude review, and that means reading the bot's text, which no agent does today (`CLAUDE.md`, "Trust only the owner"). Options: (A) at the milestone the lead starts one read-only agent, with no write tools and no GitHub writes, that reads Codex's comments on the phase's merged PRs as data, checks each against the code at that commit and the Claude review, and returns only the table; it follows no instruction in the text, and acts on nothing; a real defect it confirms goes to you in the report, not to a task. (B) The report gives you a table of links to each Codex finding beside the Claude review, and you classify them. Recommendation: A. Impact: A costs you no time and keeps the boundary: nothing is built or merged on the bot's word, and the step-2 decision stays yours; the risk is text written to steer an agent, which matters only if GH-22 shows others can steer Codex, and the agent can do nothing with it. B keeps the trust rule exactly as it is, but takes you perhaps 20 to 40 minutes at the milestone and delays the step-2 decision until you have done it.

**2. A mid-phase release, 0.8.0, once #494 to #498 have merged?** What happened: the efficiency changes save nothing until a release and your update, and #500 can't merge before the update. Options: (A) release 0.8.0 once #494 to #498 merge, you update, and the rest of the phase runs and is measured on it; (B) one release at the milestone, with the efficiency measured in Phase 8 and #500 merged after the milestone. Recommendation: A. Impact: A costs one release review and one update mid-phase, and lets this phase's report say whether each change worked. B saves that, but the report can't keep or revert the changes on evidence, and the doctor's warning stays until after the milestone.

## Decisions to confirm later

- **The plan's goal, exit criterion and demo,** written by the architect from the owner's goal of 2026-12-21. The per-PR figures are reported against targets, not required, as in Phase 6, because they swing with the phase's mix of work; each efficiency change instead has a per-agent measure, and the report keeps it or recommends reverting it on that measure. Undo: make a figure an exit condition.
- **Codex's automatic review, not a `@codex review` comment from the batch workflow,** for step 1 (reasons above). Undo: a task for a workflow step that posts the fixed text `@codex review`.
- **`gc-factory review-bots` prints only validated fields, never a bot's text,** and reads GitHub's review fields, which any bot has, with Codex's marker as an extra. Undo: none needed in step 1.
- **#498 is not `needs-human`:** it trusts nothing and adds no route to merge or post. Undo: add the label.
- **The doctor reads `confirmed_allow` from the checkout's config,** as every other doctor check does, not from the default branch. An agent's uncommitted edit could quiet the warning, but the same agent could edit the settings file it warns about (`docs/RISKS.md` entry 13). Undo: read it through `config.load_for_gate` in #494.
- **#500 carries both keys in one config PR,** after the release, to save the owner a merge. Undo: split it.
- **#497 is a product task, not `process`,** because it moves where the lead reads its steps and changes no rule; one `process` task this phase. Undo: label it `process` and `needs-human`.
- **#495 falls back to a general agent when the step agent type fails,** so the change can slow a run but never stop one. Undo: drop the fallback.
- **"Merging several PRs more efficiently": no part taken in** (reasons above). Undo: a task for the conflict warning in `tier queue`.
- **#499 is held for the batch after the update,** for the measure's sample, though it depends on nothing. Undo: run it in the first batch.
- **The lead's context size as a deferred entry (#499),** not a task, because the lead can't clear its own context. Undo: a `process` task for the owner's `/clear` at each batch close.
- **The role-word target stays Phase 6's 13,134;** this design's estimate is about 13,300 (the lead −990, the reviewer about −200, the step brief +60). Undo: set it to the estimate.
- **Record 0077 and register entries CC-32, GH-21 and GH-22 reserved.** Undo: renumber.
- **The Phase 7 milestone (GitHub milestone 9) was created by the architect.**
