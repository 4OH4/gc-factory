# Phase 7 milestone report

**Settings in force:** none. `[limits] weekly_resume`, `[milestones] sign_off`, `[tiers] early_project` and `[release] at_milestone` are all at their defaults (`false`, `owner`, `false`, `false`), so the owner signs off this report by merging it. That merge is also release 0.8.0, by this repo's own rule in `docs/AUTOMATION.md`.

Phase 7, "Refinement and efficiency", ran from its design on 21 December to 22 December 2026. You asked for operational feedback to be worked in and for the factory to use fewer tokens. The phase therefore took the three items Phase 6 marked to address, trimmed the three parts of the factory that cost most to run, built your requests from the phase, and tried OpenAI's Codex as a second reviewer on five pull requests (PRs). The exit criterion asked for those tasks to be merged and for the Codex result and the token figures to be reported.

**Takeaways.** Every task that could be built is merged. The words the agent roles read on every start fell by 7% during the phase, to 13,493, still 359 above the 13,134 target. Codex completed all five reviews and found nothing, on work Claude had already cleared. You have extended the trial so that Codex is asked first.

**Caveats.** None of the savings has been measured. The three efficiency changes take effect only once you install this release, so the lower token figures below were reached without them, over 87 minutes of small tasks. Task 500, which records your two confirmed permission rules, waits for the same update and carries forward.

## Try it

1. Read "The Codex trial" below and open any of its links.
2. Run `uv run python tests/word_counts.py --base 03b65d4`. It prints the words each role reads, against the start of the phase.
3. After the update, run `gc-factory steps`. It should list six new topics: `kept-back`, `triage`, `long-task`, `carried`, `chain` and `pause-override`.
4. After the update, type `/gc-factory:lead-start` in a new session. Its title should become "gc-factory lead".
5. After task 500 merges, run `gc-factory doctor`. It should no longer warn about extra allow rules.

| Step | Result on `main` at d4743c3, in a clean checkout |
|---|---|
| 2. Role words | Lead −1,100 (3,694), reviewer −22 (2,165), the new step agent +46, the others unchanged. Total 13,493, from 14,569 |
| 3 to 5 | Not run: they need the update, or task 500. Tests cover the topics, the title hook and the confirmed-rule list |
| Tests and lint | 2,579 tests passed; `ruff check` and `ruff format --check` clean |
| Token figures | See "Process measures" |

## Goal check

| Part of the exit criterion | Evidence | Met? |
|---|---|---|
| #494 to #497, #499, #504 and #506 are merged | PRs #512, #514, #513, #515, #518, #505, #507 | Yes |
| #500 and #508 are merged or carried forward | #508 merged (PR #511); #500 carries forward until you install this release | Yes |
| The Codex trial's result is reported | Five of five PRs reviewed, no findings (below) | Yes |
| The extension's note (#523) is merged or carried forward | PR #525 is reviewed and ready for you. If you merge this report first, #523 carries forward | Yes, either way |
| Each efficiency change is reported with its estimate, and measured if installed | Estimates below; none is installed yet | Yes |
| Tests and CI pass | As above; CI passed on every merge to `main` it had finished when this was written | Yes |

Also merged, outside the criterion: your requests #502 (PR #517) and #503 (PR #516), and #519 (PR #520).

## The Codex trial

Codex was asked to review five PRs after they had merged. A separate read-only agent read its comments; no agent that builds, reviews or merges did.

| PR | Codex's result | Claude's last review |
|---|---|---|
| [#505](https://github.com/4OH4/gc-factory/pull/505#issuecomment-7960525463), weekly usage threshold | No major issues | Clean, twice. The first review noted a real problem without calling it a defect, and the lead had it fixed |
| [#512](https://github.com/4OH4/gc-factory/pull/512#issuecomment-7960898601), confirmed permission rules | No major issues | Clean |
| [#514](https://github.com/4OH4/gc-factory/pull/514#issuecomment-7960888741), shell-only step agents | No major issues | Clean |
| [#515](https://github.com/4OH4/gc-factory/pull/515#issuecomment-7960876257), shorter lead instructions | No major issues | Clean |
| [#513](https://github.com/4OH4/gc-factory/pull/513#issuecomment-7962737775), less reading for the reviewer | No major issues | Clean |

It answered within about two minutes each time, and nothing showed it doing more than comment. The result says little about how well Codex finds defects, because Claude's review had already removed the known ones. Nobody reviewed the five afresh, so a defect both missed can't be ruled out.

**Recommendation:** don't let Codex's findings into the reviews on this evidence. The extension is the better test: in the next phase Codex is asked before Claude reviews, on up to fifteen new features and fixes, and #522 compares the two.

## Decisions to confirm

Made by agents, or by you in the chat where it says so. The undo is in brackets.

**One process step was skipped:** the dependency register wasn't sampled again before release 0.7.1, because it had been sampled the day before for 0.7.0. [Sample before every release, however recent the last.]

**Your decisions, recorded here:** the temporary weekly threshold instead of a "carry on" mode; #504 built alone, ahead of the batches; a backwards-compatible release in the middle of a phase raises the patch number and needs a reason; Codex's automatic review stays off; work carried on to 100% of this week's allowance; the Codex trial finishes and is then extended, with its comments kept from Claude's agents.

**The design:**
- The per-PR token figures are reported, not required; each efficiency change is kept or reverted on its own measure, in the next phase's report. [Make a figure an exit condition.]
- The first Codex trial's shape: five named PRs, asked after they merged, so that nothing waited and its text couldn't influence a review. [Change the list or the timing; the extension already does.]
- The late rise to 98%, in the last five hours before the weekly reset, is on by default, set only in the config file and not asked about at setup (you agreed this in the chat). [Set `[limits] weekly_final_pause_at` to the value of `pause_at`.]
- #498, a command to record a review bot's results, is closed. [Reopen it.]
- The doctor reads the confirmed-rule list from the checkout, so an uncommitted edit could quiet its warning. [Read it from the default branch.]
- #497 was a product task, with its target kept at 3,700 words. [Label it `process`.]
- The role-word target stayed at 13,134. [Set it to the design's estimate, about 13,300.]

**The confirmed-rule list and release permissions:**
- A confirmed rule is left out of the warning whichever settings file holds it (PR #512). [Make entries name a file.]
- The release rules are printed only when `[release] at_milestone` is on (PR #517). [Put them in the standard snippet.]
- A missing release rule is a warning, not a failure, so `gc-factory lead start` doesn't show it. [Add the rules to the required lists.]
- The rules stay while early-project tiers are on. [Check both settings.]

**The batch workflow and the lead:**
- A step agent that fails, the delivery step included, is retried once as a general agent (PR #514). [Leave the delivery step out of the retry.]
- The waiter prints `do: gc-factory steps triage` for a triage request (PR #515). [Drop the pair from `status.DO_TOPICS`.]
- "Two at most" stays in the lead's skill, because it applies to every batch (PR #515). [Move it to a topic.]
- The six topics' names (PR #515). [Rename them in `steps.TOPICS`.]
- Only the typed `/gc-factory:lead-start` names the session (PR #516). [Widen the match.]
- PRs #514 and #516 each updated a document their task didn't list. [Revert those lines.]

**Documents:**
- What a review checked is read from its first `Checked at` line that holds a full SHA, which is what the code does (PR #518). [Reword it.]
- A clearer sentence in the method template reaches this repo's copy at its next upgrade (PR #520). [Edit `docs/AUTOMATION.md`.]
- #502 and #503 were placed in this phase. [Move the milestone.]

**The Codex extension** (PR #524):
- The worker asks, told by an operating note. [Remove the note.]
- Nothing waits for the answer. [Hold the review, which needs a release.]
- Up to fifteen `feat` and `fix` PRs that change the plugin's code, in the next phase. [Change the number in #522.] There is about a one in three chance that fifteen hold too few real defects to conclude.
- A next step is worth proposing only with at least ten PRs compared, two defects that matter that Claude's first review missed, and two in three findings correct. [Change it in the design.]
- A comment that is exactly the request counts as an agent's. [Remove that line from the note.]
- No decision record, because the trial is temporary. [Write one.]

**In this PR:** version 0.8.0, the minor number, as the milestone rule says. [Set another number in the five places before merging.]

## What was built

Release 0.8.0 (this PR). Agents merged 8 PRs and you merged 5 ([agent-merged](https://github.com/4OH4/gc-factory/pulls?q=label%3Aagent-merged)); two of those, PRs #505 and #507, already reached you in release 0.7.1.

- **Usage:** you can let work run past the 90% weekly pause by saying so, and the threshold rises to 98% by itself in the last five hours before the reset (PR #505, record 0078).
- **Fewer tokens:** the reviewer reads by section (PR #513); step agents get only a shell (PR #514); the lead's start instructions are 1,100 words shorter, with rare steps printed by `gc-factory steps` (PR #515).
- **Permissions:** the doctor stops warning about allow rules you have confirmed (PR #512); a project that releases at each milestone gets the two release rules in its settings (PR #517, record 0077).
- **Your sessions:** the lead's session is named after its repository (PR #516).
- **Documents:** the lines Phase 6 left stale, and this phase's own small corrections (PRs #518, #520); this repo's method at 0.7.1, with your rule on releases in the middle of a phase (PR #511).

## Deferred work

- **The register's unconfirmed `silent` entries** are sampled at each milestone. This time on Claude Code 2.1.355 and `gh` 2.102.0: ten sampled, eight checked and none of those broken. GH-05 and GH-18 hold; CC-02, CC-04, CC-11, CC-12 and CC-19 hold in part, and so does CC-22, whose wording was wrong (built-in `Explore` agents get no `CLAUDE.md`, and an agent in its own worktree gets the main checkout's copy). CC-07 and CC-09 were not run: no session had compacted, and CC-09 means trying forbidden pushes. CC-06 and AN-02 were confirmed besides. **Stays deferred,** to each milestone.
- **New entry:** one command that sets up a review's scratch copies (PR #513's follow-up).
- **New entry:** send back a workflow agent that leaves uncommitted work, with the hook Claude Code 2.1.354's release notes now recommend for this.
- **Merging several PRs more efficiently** (due now): **accept, and removed.** The design said to remove it if the phase had two clashes or fewer; it had none.

The rest name a later date or event.

## Risks and parked work

- **Risk entries:** added entry 14, an agent can raise the weekly usage threshold unasked, which you accepted by merging PR #505. None was closed. Entry 13 (agents can rewrite the permission settings files with a shell write) stays open: its closing check, CC-30's agent-session check, is still due and is proposed for the next phase below.
- **Carried forward:** #500 (this repo's confirmed rules, after the update), #522 (the Codex comparison), and #523 (the Codex note, PR #525) if you haven't merged it yet.
- **Parked:** #24 (list the plugin in a marketplace), your decision.
- No cloud resources.

## Process measures

The numbers in `docs/AUTOMATION.md` §10, from the Phase Log and GitHub. Tokens are weighted by price relative to fresh input. The token window runs from the design's merge to the last agent merge, 16:58 to 18:25 UTC on 22 December, with 7 agent merges after the design's own.

| Measure | What it counts, and which way is better | Target | Phase 7 | Phase 6 |
|---|---|---|---|---|
| Orchestration tokens per agent-merged PR | The lead's, delivery manager's and other agents' tokens. Lower is better | 450,000 | **406,032: met,** without the changes installed | 557,331 |
| Reviewer tokens per agent-merged PR | Lower is better | 730,000 | **401,660: met,** without the changes installed | 970,535 |
| Tokens per review | Lower is better | 420,000, once PR #513 is installed | **281,162** over 10 reviews, with the old brief | About 527,200 over 81 |
| Tokens per step-agent call | Lower is better | 30,000, once PR #514 is installed | **About 55,150** over 16 agents, a count that may include a few that aren't step agents | About 46,900 over 155 |
| Role words | Words all roles read on every start. Lower is better | 13,134 | **13,493: not met,** 359 over | 14,468 |
| PRs merged by agents | Higher is better | At least 80% | **8 of 13 (62%): not met.** You merged #505, #507, #511, #513 and #517, each Tier C by rule or `needs-human` | 75% |
| Stop-the-line events | Work paused for what only you could decide. Fewer is better | As few as possible | **1:** the residual risk on PR #505, which you accepted by merging it | 4 |
| Agent merges reverted or needing a behaviour fix | Lower is better | At most 1 in 10 | **0 of 8 so far** | At least 6 of 44 |
| Decisions you overturned | Lower is better | At most 1 in 5 | **0.** You extended the Codex trial, where the lead recommended stopping it | At least 2 |
| Rework rounds per PR | Lower is better | Falling | **1 of 13 PRs reworked** (#505), after a review's plain note | At least 12 of 59 |
| Defects review found that tests should have caught | Lower is better | Falling | **0.** The problem found on #505 was in the lead's instructions | At least 5 |
| Tasks reworked because the plan was wrong | Lower is better | Reported | **1** (#504's text, below) | At least 4 |
| Usage pauses | Times work stopped at the usage limit. Fewer is better | Reported | **1,** the weekly limit at 90%, lifted on your word. Weekly use was 94% when last read | 0 |

**Read the token figures with care.** They fell before any of the changes was installed, so they are not this phase's saving. The likely causes are smaller, simpler tasks and the move from Opus and Sonnet 5.5 to 5.6, which came between the two phases' measurements. A review cost 281,162 with the old brief, already under the 420,000 target, so meeting that target next phase would prove nothing by itself.

**The estimates for the three changes:** the reviewer, 78,000 to 114,000 fewer tokens a review; step agents, from about 46,900 to at most 30,000 a call; the lead, 1,100 fewer words. The lead's cost follows its context, which averaged about 140,000 tokens a turn over 71 turns, so shorter instructions save it little.

## Process review

**Against the last milestone.** One PR of 13 was reworked, against at least 12 of 59, and no first review called anything a defect. The share agents merged fell because five of thirteen PRs were yours by rule, not because reviews failed. `CLAUDE.md` is 2,917 words in all, from 2,857 (`gc-factory doctor`: 1,576 in this project's own sections, from 1,608).

**How the last milestone's changes turned out.** All three addressed items merged: the reviewer's cost (PR #513), the doctor's warning (PR #512, finished by #500) and the stale documents (PR #518). The first two take effect with this release.

**The plugin was upgraded during the phase,** from 0.7.0 to 0.7.1. It brought the weekly threshold, which you used the same day.

| Item | Status | Evidence and recommendation |
|---|---|---|
| **The reviewer's check that tests catch a break can report an untested break as caught** (Python reuses cached bytecode: 7 of 8 times in a small trial, 0 of 8 with caching off), **may be skipped by a code change that adds no tests, and proposes `docs/REVIEW.md` lines without searching the whole file** | **Address (process task)** | Three small changes to the reviewer's brief. In the same task, move the lines in `docs/REVIEW.md` that apply to any PR into a general section, now that reviewers read by section. **Measure:** the same trial reports 0 of 8 |
| **The token targets can be met without a saving** (281,162 a review before the change), **and the per-review and per-PR reviewer targets don't agree** (420,000 a review gives about 773,000 a merged PR at Phase 6's rate, not 730,000) | **Address (in the next design)** | Take a fresh baseline on the current models, compare PRs of similar size, and keep the per-review figure only. **Measure:** the next report states the size of the PRs behind each figure |
| **One command to set up a review's scratch copies** (PR #513's follow-up; an estimated 18,000 tokens saved on each review that needs them) | Defer | `docs/DEFERRED_WORK.md`, at the Phase 8 milestone, once the reviewer's new cost is measured |
| **A merge refused just after its review comment was posted** (PR #516; probably GitHub hadn't shown the comment yet) | Accept | Once; the second try merged. File a task to read the comments again before refusing if it recurs |
| **Task #504's text caused a rework**, and **an instruction no longer worked** (nothing passed your "carry on" to the batch workflow) | Accept (fixed) | Both fixed in PR #505 |
| **The lead told you the milestone carried no release** | Accept | Corrected in the chat before you acted on it. The rule is in "Project-specific", which the lead reads at the milestone |
| **Two Phase Log issues created seconds apart**; **a narrative entry's first line is stated only by a test**; **`gc-factory checks` refuses here, though the `CLAUDE.md` template names it** | Accept | Once each this phase, cheap, and caught at once |
| **The step agent has no wait tool, so an extra turn may eat into its saving** | Accept | Its register entry's check (CC-32) after the update looks at this |
| **No test covers which folder the session title comes from**; **decision record 0075 doesn't point to the new release rule**; **`docs/phases/phase-7.md` places three late tasks in no batch** | Accept | A slip costs a wrong title; the other two are history |
| **`CLAUDE.md` rule 7 (no third-party content) didn't come into play** | Accept | It guards a failure "Cost of failure" says matters |

Statuses: 2 address (1 process task, 1 in the next design); 1 defer; 7 accept.

**What this phase taught about the method** is in `docs/AUTOMATION.md`, "Project-specific".

## Next phase

**The plan has no Phase 8; you set its goal.** Proposed: **show that the factory works, and that this phase's savings are real.** It would measure the three efficiency changes and keep or revert each; run the Codex comparison (#522), which needs up to fifteen new features and fixes to review; run the setup in a fresh repository, untested since Phase 6; run CC-30's agent-session check, which would settle part of risk entry 13; and rework the evaluation suite so that it runs again (`docs/DEFERRED_WORK.md`). You could then decide #24, listing the plugin, on that evidence.

**One thing to weigh:** measuring and Codex both need real feature work to run on. If you have features in mind, they should lead the phase and the measuring should follow them.

No settings question is recommended.

## Cost of failure

**Unchanged for the next phase.** The stage is still development, with you as the only user and two projects on your installed copy. This PR doesn't change `CLAUDE.md`.
