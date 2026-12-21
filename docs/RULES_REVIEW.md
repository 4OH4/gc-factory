# Rules review

This review lists every rule the factory's agents follow, in this repo and in the projects the plugin serves. For each rule it asks four things. What failure does the rule prevent? Does this repo's "Cost of failure" statement in `CLAUDE.md` say that failure matters? Has the rule ever caught anything? What does it cost? It was written for Phase 6 (task #373, part 1 of #88), because the owner found the factory "very risk averse and slow". Decision record 0069 (filed by #374) sets the test used here: a rule earns its place when the failure it prevents matters or can't be undone.

**The main finding.** The controls that keep the owner's limits are few, and four of the five have a recorded catch. All five core controls stay. Most of the cost lies elsewhere, in three places:

- **Long how-to passages in the lead skill.** About 1,400 of its 5,641 words tell the lead what to do after one particular exit or escalation. The command that reports the exit or escalation could print those steps instead.
- **Blocks repeated across the step-agent briefs.** The worker, test author, reviewer and delivery manager each restate how to work under the harness (the command rules Claude Code enforces), and the delivery manager also restates the review rules. Both are already stated or enforced elsewhere.
- **The reviewer's reading.** Every review reads all 68 decision records, about 38,000 words, plus the architecture and the plan.

The cuts proposed here remove about 3,300 of the roles' 16,418 words, which is the fifth that Phase 6's exit target asks for. They need six PRs. Two of the six wait for the owner's answers.

**Caveats.**

- "Fired" rests only on catches recorded in `docs/REVIEW.md`, the milestone reports (including the Phase 5 draft, PR #371), the narrative, the [case study](case-studies/news-bot.md) and the decision records. A rule with "no record found" may still have prevented failures that nobody wrote down.
- Word counts come from `tests/word_counts.py`. They cover `templates/CLAUDE.md`, the six briefs and `skills/lead-start` only, so each rule's share is an estimate.
- Line estimates for the cut PRs are rough.

**How to read the tables.**

- **Class** quotes the phrase of this repo's statement that a failure falls under.
  - "Matters" phrases: "loosen their own limits or merge what the human should"; "login token ... printed, logged or saved"; "third-party content ... reaching this public repo"; "silently alters a project's documents or config"; "acts on another account's text".
  - "Cheap" phrases: "unclear wording ... a review catches"; "a script that refuses something it should allow"; "a test that is slow or noisy"; "a bug in the plugin's code merged to `main`".
  - **Irreversible** marks a failure that no later merge undoes, such as a published secret or deleted data.
  - Where the plugin ships the rule to projects, "projects:" gives the class against the template's statement, whose cheap and matters lines each project fills in. A rule that a project may call cheap is a candidate for a setup choice, not for a cut.
- **Cost** gives:
  - the words agents read, against `word_counts.py`;
  - the steps the rule adds: an agent step, an agent start (a new agent run), or an owner step;
  - any waiting it causes.
- **Recommendation** is keep, cut, loosen or merge, with the reason.

## The five core controls

These five are kept whatever else is cut. Each keeps a limit that `CLAUDE.md` rule 5 leaves to the owner.

| Rule (homes) | Failure it prevents | Class | Fired | Cost | Recommendation |
|---|---|---|---|---|---|
| Merge only through `gc-factory tier merge`. Deny rules close the direct routes: `gh pr merge`, `gh api *merge*`, `gh api *statuses*`, `gh pr review --approve`, pushes to the default branch and force pushes (`CLAUDE.md`, template "Pull requests" and "Things agents must not do", method §8 and §9, every brief, `batch.js` deliver, `templates/settings/settings.json`) | An agent merges what the owner should, or merges before review | Matters: "merge what the human should" (projects: the same, fixed) | Case study PR #160, merged during its review, and PR #167, merged with an owner comment not acted on (record 0018). PR #251: `deliver` could merge before a second review (record 0058). PR #206: protection didn't stop merges through the API (record 0053) | About 150 words across roles; 14 deny rules; no added steps | Core, kept |
| The fixed Tier C list: infrastructure, `CLAUDE.md`, the settings, the config and needs-human work go to the owner (method §9, `config.is_tier_c_path`, `tier.classify`, reviewer step 9, `CLAUDE.md` rule 5) | A change to the limits merges without the owner | Matters: "loosen their own limits" (projects: the same, fixed) | `docs/REVIEW.md` "Rules that classify changes", PRs #48, #86 and #228. Phase 4: a CI workflow released as "check configuration" could read every secret. Record 0050: a mixed PR changed a setting, merged, and the setting was restored minutes later | About 120 words; one owner merge per Tier C PR | Core, kept |
| Trust only the owner's login, never the account type (template "The human's role", `task show`, `pr comments`, the architect's triage, `lead-start`, the gate's owner-only reviews) | An agent acts on another account's issue or comment | Matters: "acts on another account's text" (projects: the same) | Case study PR #283: an account-type check let any user's comment through (record 0032). `docs/REVIEW.md` line 71 | About 110 words; no steps, because the commands filter | Core, kept |
| `gc-factory usage` never prints, logs or saves the login token, and fails open (`CLAUDE.md` rule 6, `scripts/gc_factory/usage.py`, the needs-human list) | The owner's Claude login token leaks | Matters: "login token ... printed, logged or saved" | No record found. Phase 5: rule 6 didn't come into play | About 40 words in this repo's `CLAUDE.md` only | Core, kept: the failure is irreversible and the rule costs almost nothing |
| No third-party content: synthetic fixtures, and the source project's names only in the allowed places (`CLAUDE.md` rule 7 and "Checks", template "Testing", the stop-the-line list) | Live data or text from other people reaches a public repo | Matters: "third-party content ... reaching this public repo" (projects: stop-the-line "publishing third-party or personal data") | Phase 4B (#159): the name check was skipped twice | About 90 words; one grep per PR, run by hand | Core, kept, with the grep as a hand step. The owner chose that over a test on 2026-12-15 (PR #228 closed unmerged, #223 not planned): a test's list of allowed files would sit in a Tier A file, so one PR could add a forbidden name and exempt its own file (`docs/REVIEW.md` line 14) |

## This repo's `CLAUDE.md` and the method

Agents don't read `templates/docs/AUTOMATION.md` routinely (record 0020). Its rules cost words only where a brief or skill repeats them, so a rule found only in the method costs no agent words.

| Rule (homes) | Failure it prevents | Class | Fired | Cost | Recommendation |
|---|---|---|---|---|---|
| Rule 1: the standard library only in `scripts/` | The plugin needs an install step in projects | Cheap: "a bug in the plugin's code merged to `main`" | No record found | About 60 words, read by every agent here | Loosen: an import test in CI checks it; cut the prose to one line, saving about 40 words |
| Rule 2: no project values in the plugin | One project's owner or paths reach another project | Matters: "acts on another account's text" (a wrong owner login) | No record found. Phase 5: rule 2 didn't come into play | About 70 words | Loosen: add a test for literal owner-like values, and cut the prose to one line, saving about 45 words |
| Rule 3: a rule changes in one PR across all its homes | Briefs and scripts disagree on `main` | Cheap: "a bug in the plugin's code merged to `main`" | Phase 4, PR #17: a split by file type broke `main` three ways | About 50 words | Keep: it fired, and this review's cut groups depend on it |
| Rule 4: briefs stay complete by themselves, and short | Briefs grow until agents can't follow them | Cheap: "unclear wording ... a review catches" | Phase 5: `CLAUDE.md` grew from 2,676 to 3,245 words while the rule stood | About 110 words | Keep: it is the rule this review applies |
| The cost-of-failure statement, with its two needs-human kinds | Effort goes to cheap problems, and decisions go to agents | Matters: the statement defines the class | Record 0016: the statement cut review rounds. Record 0059: 9 of the owner's last 20 merges were Tier C only because they were needs-human | About 700 words, the largest section of `CLAUDE.md` | Keep. The owner decides its length (rule 5) |
| Checks before a PR: pytest, Ruff, `claude plugin validate .`, the name grep (`CLAUDE.md` "Checks", Project-specific "Checks") | A broken manifest or a forbidden name reaches `main` | Cheap: "a bug in the plugin's code merged to `main`" | The name grep: #159 (above). `plugin validate`: no record found | Two hand steps per PR, which CI doesn't run | Keep the name grep as a hand step (core control 5). Loosen `plugin validate`: run it at the release review, not on every PR (owner question 5) |
| Run only the installed copy for a factory step, never `bin/gc-factory` (`CLAUDE.md` "Workflow", `provenance.py`) | Checkout code merges or posts a status before any release | Matters: "loosen their own limits" | Record 0059. The checkout refusal enforces it | About 60 words | Keep: part of core control 1 |
| Ask the owner before repository settings, visibility or publishing elsewhere | A repository is made public or published by an agent | Irreversible (projects: stop-the-line "a GitHub setting") | No record found | About 30 words | Keep: irreversible |
| The release review before each release (Project-specific, `tests/release_review.py`, record 0059) | Control code reaches projects unread | Matters: "loosen their own limits" | `docs/REVIEW.md` line 75, PR #280 (a commit could slip in after the release); line 82, PR #308 | One owner review per release | Keep. Phase 6's design says it isn't dropped without the owner |
| Check the dependency register's `silent` entries at every milestone (Project-specific, record 0049) | Claude Code or GitHub changes something the plugin relies on, and nothing shows it | Cheap: "a bug ... merged to `main`" (the wrong assumption only costs when relied on) | Record 0049: 3 of the 4 costliest frictions came from unrecorded behaviour. Never-confirmed entries have found nothing yet | 20 entries need a live run each; most have never been confirmed | Loosen (owner question 4), see "Phase 5's three items" |
| Steps are defaults, but skipping one needs the owner's agreement in chat (method §3 principle 8) | The lead skips a check that matters | Cheap for most steps | Phase 5: five questions left the lead idle a day and a half | Waiting | Loosen: already agreed as recommendation 7 and filed as #374 (record 0070) |
| Batch size, at most two runs, and the hung-agent limits of 30 and 60 minutes (method §5.3) | Usage overrun; a stalled agent holds a slot | Cheap (usage) | Record 0012: batches grew. Record 0048: agents stalled for 3 hours and 90 minutes | No agent words | Keep: script-enforced, no words |
| The stop-the-line list (template "Who decides what", method §6) | An agent takes an irreversible or paid step alone | Irreversible (projects: the same) | Phase 5: at least 7 stop-the-line events | About 110 words; waiting | Keep the list. Cut the waiting with #374's waivers, not with the list |
| Test-first, with tests by a separate agent, and a regression test for each fix (template "Testing", method §7.2, `batch.js`) | Tests that pass whatever the code does | Cheap here: "a bug ... merged to `main`" (projects: often matters) | Case study: more than 40 defects passed their tests (records 0002 and 0008). Phase 3: no defects found in batches 10 to 15, against six rework rounds in batch 3 | One agent start per feature or fix task | Keep. A setup choice for projects later, not now (owner question 8) |
| The size limit, a reformat in the first commit, and a diff of any trim (template "Pull requests", worker step 7, method §7.2, the gate's size block) | Reviews that can't hold a whole change | Cheap: "unclear wording ... a review catches" | Record 0054: 3 waivers. `docs/REVIEW.md` line 96, PR #213: a trim dropped a guard and a test | About 140 words; a split when over | Keep: it fired both ways |
| The red, mutation and test-change checks, and `docs/REVIEW.md`, in every review (method §7.3, reviewer steps 3 to 6) | A test that can't fail is passed as evidence | Cheap here; matters where tests guard data | `docs/REVIEW.md` "Tests that can fail", 36 lines. Phase 4: PRs #35, #49, #63, #74, #82 and #86 had defects tests should have caught | About 500 reviewer words; one review step each | Keep: the most-fired rules in the repo |
| New `docs/REVIEW.md` lines become a task in the same batch (method §7.4, `batch.js`, the delivery-manager brief) | A lesson is lost | Cheap | Phase 4B: cheap notes bred tasks batch after batch | 55 delivery-manager words, repeating the script | Merge: `batch.js` already does it, so cut the brief's copy (group 1) |
| A setting change goes in its own PR, as a question (method §9, record 0050) | A loosened setting rides in on other work | Matters: "loosen their own limits" | Record 0050: the mixed PR above | One extra PR per setting change | Keep |
| The gate reads its config from the default branch (method §9) | A PR loosens the gate that judges it | Matters: "loosen their own limits" | Phase 4: PR #82 (replace refs gave 9999 for 400) and PR #86 (thresholds read from the working tree) | No words | Keep |
| At most 3 process tasks per milestone (method §10, `lead-milestone`) | Process work crowds out the product | Cheap | Phase 4B: cheap notes bred tasks in batches 24 to 31 | About 30 words | Keep |
| A handoff note at every batch, at most 250 words (method §11, record 0066, `lead-finish`) | A new session starts without the state | Cheap | Record 0066 | One lead step per batch | Keep |
| Documents describe the project as it is now, plus a narrative entry (template "Pull requests", `CLAUDE.md` "Documents", method §13) | Stale documents mislead agents and the owner | Cheap: "unclear wording ... a review catches" | `docs/REVIEW.md` "Designs and reports", 29 lines, for example line 45 (a header said a timed-out run "fails like any other") | About 110 words | Keep |
| The lead re-reads the cost of failure each session and names the line it relied on (method §6, `lead-start` step 1) | The lead judges against a stale statement | Cheap | No record found | One lead step per session, and the naming | Loosen: name the line only in a referral to the owner, saving about 40 lead words (group 3) |

## The template `CLAUDE.md` (2,253 words)

Every agent in a project reads this file, so each word here is read by all six roles. The rows above already cover the testing, documents, stop-the-line and merge rules it states, and core control 1 covers "never use `--dangerously-skip-permissions`". Three of its rules have no row and are left unchanged: don't build ahead of the current phase; rebase on the default branch before opening a PR; each agent works in its own worktree and never adds it with `git add`. Each guards against a cheap failure in a line or two, so no cut was weighed for them.

| Rule (homes) | Failure it prevents | Class | Fired | Cost | Recommendation |
|---|---|---|---|---|---|
| `gc-factory checks` must pass before a PR ("Commands", worker step 6) | CI fails after review | Cheap: "a test that is slow or noisy" | No record found | About 10 words | Cut: the worker's step 6 already runs the lint and test commands, and only workers open PRs; save 10 words (group 4) |
| Stop on a conflict with an architecture rule ("Architecture rules") | An agent works around a project's hard rule | Projects: the project's own rules decide | No record found (no project has filled it in here) | About 40 words | Keep: the project writes the rules |
| Report cheap problems in a line ("Cost of failure") | Rework for rare cheap cases | Cheap | Record 0016: review rounds fell | About 40 words | Keep: it removes cost |
| No network in tests ("Testing") | Slow or flaky tests; calls to live services | Cheap here: "a test that is slow or noisy" (projects: may matter) | No record found | About 20 words | Loosen: a setup choice for #377; one line meanwhile |
| Read `docs/REVIEW.md` before writing code or tests ("Testing", worker, test author, reviewer, architect) | A known defect pattern repeats | Cheap | Every `docs/REVIEW.md` line came from a repeat or near-repeat | About 6,750 words of reading per start, for four roles | Keep, but trim the file: cut "Scripts" lines a regression test now enforces (group 4), about 1,000 words of reading |
| Writing tasks: Context paragraph, Summary, given/when/then examples, the needs-human opening, jargon, precision, no chains ("Writing tasks") | Tasks the owner can't read, or that the worker can't build from | Cheap: "unclear wording ... a review catches" | The owner's Phase 5 friction: the release work split into six tasks | 257 words, read by every role; only the architect and the lead write tasks | Merge into the architect brief and the issue form; save about 230 template words for about 150 architect words |
| Picking up work: only assigned work, inside the task's scope, after its dependencies merge | Overlapping PRs; changes nobody asked for | Cheap | Phase 4: PR #17's split by file type | 49 words | Keep |
| Branch naming `task-<ID>-<slug>` ("Branches and worktrees", every brief) | The board can't see work in progress | Cheap | No record found | About 25 words | Keep: the board derives status from it, so it is a contract, not advice |
| No git hooks in a worktree, and no bare `git stash` ("Branches and worktrees") | Commits break everywhere; another agent's stash is popped | Cheap | No record found. Claude Code's own environment notes now state the stash rule | About 55 words | Cut: `gc-factory checks setup` installs no hooks, and Claude Code states the stash rule; save 55 words |
| Conventional commits, and no formatting mixed with logic ("Commits") | Reviews that can't separate a reformat | Cheap | Record 0054 | 30 words | Keep |
| The PR body's order and sections ("Pull requests", worker step 9, the PR template) | The owner reads the wrong part, or the gate can't find its markers | Cheap for order; matters for the markers the gate reads | `docs/REVIEW.md` line 60 (the gate refused ordinary wording) and line 67, PR #254 | About 60 template words and about 300 worker words | Merge: state it once in the PR template; the template line and the worker step point at it (group 1, group 4) |
| `Confirm later` for each reversible decision ("Who decides what", gate) | A decision isn't recorded for the owner's milestone review | Cheap | The narrative: on the alpha-test project the gate refused ordinary wording four times; narrowed in #96 | About 40 words; one entry per Tier B PR | Keep |
| Never ask the owner to edit files; approval is the merge; ask only for what agents can't do ("The human's role") | Owner steps, the scarcest resource | Cheap, but each failure costs the owner time | No record found | About 90 words | Keep: it removes owner steps rather than adding agent ones |
| Operating notes go to `docs/OPERATING.md` as Tier B work ("Operating notes", record 0060) | `CLAUDE.md` edits each need an owner merge | Cheap | Record 0060: about 10 of 25 owner merges on the alpha-test project were small `CLAUDE.md` edits | 102 words | Keep the rule; cut the explanation to about 50 words |
| Board statuses and how each is derived ("Board and tracking") | None: it explains | Not a rule | Not applicable | About 150 of 245 words | Cut the explanation; `gc-factory board show` prints it |
| Don't call `gc-factory board show` repeatedly ("Board and tracking") | Slow sessions, API load | Cheap | No record found | About 15 words | Keep: one line that saves time |
| Never handle or commit credentials ("Things agents must not do") | A secret is published | Irreversible | No record found | About 20 words | Keep: irreversible |
| Never weaken tests, lint or type checks to pass CI ("Things agents must not do", reviewer step 5) | Checks are loosened to get through | Matters: "loosen their own limits" | `docs/REVIEW.md` line 78, PR #307, and line 81, PR #315: the check for switched-off tests missed forms | About 15 words | Keep |
| Decision records are Tier B with `Confirm later`; supersede, don't reverse ("Decisions") | A lasting decision is undone without a record | Cheap | No record found | 83 words | Merge with the documents rule; save about 40 words |

## The briefs

| Rule (homes) | Failure it prevents | Class | Fired | Cost | Recommendation |
|---|---|---|---|---|---|
| Harness rules: one command per call, nothing interactive, scratch in the scratch directory, the exact push forms, a refused push reported once (worker, test author, reviewer, delivery manager) | Refused or hung commands; a push reworded until it passes | Cheap: the harness refuses, and the agent retries | Phase 4: 10 refused pushes. Phase 4B: 6. A push wrapped in `timeout` was refused | About 420 worker, 290 test-author, 270 reviewer and 86 delivery-manager words | Merge: one short block in each brief, keeping only the push forms and "don't retry another way"; save about 490 words (group 1) |
| Push the branch first, and delete it on a stop with no commit (worker, test author, method §5.4 and §5.5) | The board shows wrong status | Cheap | No record found | About 60 words per brief | Keep: the board's In progress rests on it |
| The architect reads the concept, architecture, plan, decision records, `docs/REVIEW.md` and the last milestone report (architect) | A design contradicts a recorded decision | Cheap: "unclear wording ... a review catches" | `docs/REVIEW.md` "Designs and reports", for example line 47, PR #275 | About 45,000 words of reading per design | Keep: designs are rare and the whole plan is the input |
| The design's nine contents, tasks that name interfaces, an offline "How to verify", `**Risk:** high` and `**Long-running:**` lines (architect) | Test author and worker can't work independently; high-risk work gets a weak model | Cheap | `docs/REVIEW.md` "Designs and reports", PRs #112, #122/#123 and #275 | About 560 words | Keep |
| No chains of small dependent tasks; size with tests counted (architect, template "Writing tasks") | Many owner merges for one change | Cheap | Phase 5 friction: the release work split into six tasks. Phase 4, PR #17 | About 80 words | Keep, and say it once (in the architect brief, group 4) |
| Triage acts on the owner's text only; each agent comment opens `**Triage:**` or `**Agent note:**` (architect, `lead-start`) | Agents' comments, posted with the owner's login, are read as the owner's | Matters: "acts on another account's text" | `docs/REVIEW.md` line 105, PR #251 second review | About 120 words | Keep: part of core control 3 |
| Triage outcomes and their wording (architect) | Untidy issues | Cheap | No record found | About 250 of 377 words | Loosen: let `gc-factory task triage` print the outcomes, and cut about 125 words (group 4) |
| Defects and notes that matter go back; the delivery manager never accepts them (delivery manager, method §8) | A known defect merges | Matters where the defect does; cheap otherwise | Case study: behaviour fixes came from review notes known at merge | About 120 words | Keep |
| How to handle a stopped delivery step (delivery manager) | The delivery manager guesses after a stop | Cheap | No record found | 230 words | Loosen: cut to the stop types it acts on, about 100 words (group 1) |
| Undo ready before sending a PR back (delivery manager, method §8) | The owner merges while rework runs | Matters: "merge what the human should" | Case study PR #160 (record 0018) | About 30 words | Keep |
| Settle "For human review" with **Resolved**, **Accepted** or a plain statement (delivery manager, worker rework, the gate) | The gate merges with an open item, or refuses a settled one | Matters (the gate reads it) | `docs/REVIEW.md` line 67, PR #254 | About 130 words | Keep |
| The reviewer reads the architecture and the plan in full, and every decision record (reviewer) | A review misses a conflict with a recorded decision | Cheap: "unclear wording ... a review catches" | No record ties a catch to the full read | About 44,000 words of reading per review | Loosen: read the records the task cites or whose area the diff touches, like the worker; save about 30,000 words of reading per review (group 1) |
| The review's own worktree, at the head, with red checks run on a `git archive` copy (reviewer) | A review checks other code than the head | Matters: a review of the wrong code defeats the gate | No record found | About 270 words | Keep: the failure matters |
| The reviewer's tier step: formatting-only check, Needs human, `Confirm later`, early-project weakening, operating notes (reviewer step 9) | A PR goes to the wrong merger | Matters: "loosen their own limits" | Proposal finding 5 calls it incident-driven. `docs/REVIEW.md` "Rules that classify changes", PR #228 | About 300 words | Merge: `gc-factory tier classify` prints the reasons, and the step shrinks to about 150 words (group 1). It keeps the three checks the script can't make: the early-project weakening check, the operating-notes override check, and adding a Needs human item where the tier rules miss a risk |
| Never quote the gate's markers; write `Checks done:` and `Checked at <sha>` (reviewer write-up) | The gate reads a quoted marker as real | Matters (the gate reads them) | `docs/REVIEW.md` line 60 and line 67, PR #254 | About 200 words | Keep |
| The rest of the write-up: placement, Context and Task checks, the second and third review, "Why Tier C" (reviewer write-up) | An untidy write-up | Cheap | No record found | About 560 words | Loosen: cut to what the gate and the owner read; save about 150 words (group 1) |
| Lean tests, confirmed red, with a `Test-Author: yes` trailer (test author) | Tests that can't fail; the reviewer can't tell whose tests changed | Matters for the trailer (the test-change report reads it) | No catch recorded; the test-change report reads the trailer | About 400 words | Keep |
| The worker's verification, size check and trim diff (worker steps 6 and 7) | A trim drops behaviour | Cheap | `docs/REVIEW.md` line 96, PR #213 | About 300 words | Keep |
| A closing keyword only in the header line (worker step 9, template) | A merge closes the wrong task | Cheap: Phase 4 says a wrongly closed task "is cheap to reopen" | The narrative: PR 12 closed old task T25. Phase 4, PRs #21 and #50 | About 60 words | Keep: one line in the PR template (group 1) |

## The skills

| Rule (homes) | Failure it prevents | Class | Fired | Cost | Recommendation |
|---|---|---|---|---|---|
| Sync: the kept-back list, the lead checks, triage, the owner's comments on merged PRs (`lead-start` step 1) | An owner comment goes unanswered | Matters: an owner's request is the owner's decision | Case study PR #167, merged with an owner comment not acted on (record 0018) | About 370 words | Keep |
| Find where the phase stands, items 1 to 5 (`lead-start` step 2) | The lead runs the wrong step | Cheap | No record found | About 490 words | Loosen: cut each item to the case and its action, saving about 100 words (#387) |
| Run a batch: pace, long jobs, the workflow by name, two at most (`lead-start` step 4) | Usage overrun; a missed run | Cheap | Record 0012; Phase 5 friction (a run started after the owner asked the lead to finish) | About 600 words | Keep |
| The escalation types, and what the lead does for each (`lead-start` step 4) | The lead mishandles an escalation | Cheap for most; matters for referrals | Phase 5: at least 7 stop-the-line events, handled | About 600 words, 250 of them on a failed second review (proposal finding 5) | Loosen: `gc-factory workflow` prints each type's steps when it reports one; the skill keeps the purpose and the limits; save about 440 words (groups 2 and 3) |
| A time in a Phase Log note only from `date -u` at that moment, otherwise none (`lead-start` step 5) | An invented time in the log | Cheap | No record found | About 40 words | Loosen: say only "give no time; the note is stamped when written", saving about 25 words (group 3) |
| Usage pauses with `CronCreate` (`lead-start` "Usage pauses") | A pause that never resumes, or one that runs past the owner's limit | Cheap: the owner's usage is not named in the statement | CC-04: recurring cron jobs expire after 30 days and use local time | 441 words | Loosen: the pause command prints the schedule to set; save about 250 words (group 3) |
| What to do on each waiter exit, 0, 3, 4 and other (`lead-start` "When the waiter exits") | The lead misses a merge or an owner comment | Cheap | Record 0022: missed merges and idle PRs | 1,060 words, the largest section | Loosen: the waiter prints its exit's steps; the skill keeps one paragraph; save about 600 words (group 3) |
| Idle shutdown (`lead-start`) | The lead sits idle and holds a session | Cheap | No record found | 213 words | Loosen: cut to the trigger and the one command; save about 110 words (group 3) |
| Stop the waiter and cron, account for runs, write the handoff (`lead-finish`) | A run continues after the owner said stop | Matters for the owner's control of runs | Phase 5 friction: a run started after the owner asked the lead to finish | 705 words (not in the count) | Keep |
| Milestone: settings in force, the risks copy, at most 3 process tasks, settings questions in their own PRs, the narrative fold (`lead-milestone`) | The owner signs off without the facts | Matters: the sign-off is the owner's control point | `docs/REVIEW.md` lines 33 and 44 | 2,016 words (not in the count) | Keep. #374 edits it |
| `factory-init`: never edit the settings files, never overwrite, ask before any GitHub change, run `protect` only after a dry run and a yes | Init changes a project's limits or GitHub settings without the owner | Matters: "loosen their own limits"; irreversible for GitHub settings | No record found | About 400 of 3,572 words (not in the count) | Keep. #376 asks whether init writes the settings file (record 0071) |
| `factory-init`'s ten questions, the Actions minutes warning, the settings-snippet handover, the auto-mode exception and the launcher offers | A project starts with values that don't fit it | Cheap, except the minutes warning (stop-the-line: "a new paid service") | Phase 4: 10 refused pushes led to the auto-mode exception (#77, PR #81) | About 3,100 words; about 12 owner answers | Merge: #377 asks them in two forms and moves the doctor's check into `lead start`; offer the setup choices this review names (no network in tests, test-first) there |
| `factory-doctor`: about 22 checks, no change without the owner's agreement, `protect` only on a yes | A broken setup runs unseen | Cheap; matters for the settings and protection checks | No record found | 1,193 words (not in the count) | Keep. #377 runs it from `lead start` |

## The batch workflow (`scripts/workflows/batch.js`)

| Rule (homes) | Failure it prevents | Class | Fired | Cost | Recommendation |
|---|---|---|---|---|---|
| Every rework after a review needs a review of the head (method §8 step 6, the delivery-manager brief, `batch.js` "no rework reaches delivery unreviewed", `tier.review_failure`) | A rework merges unreviewed | Matters: "merge what the human should" (a defect that matters merges) | PR #251 (record 0058). Phase 4: PRs #13 and #17, documents-only reworks that skipped a second review. Phase 4B: 10 narrow reviews after a rebase alone led to the unchanged-rebase rule (PR #234) | One review start per rework; about 100 delivery-manager words | Keep the rule; cut the brief's copy and close the gate's posted-after route (group 2, every home) |
| At most two reviews; a third is the lead's (method §8, the delivery-manager brief, `batch.js`, `lead-start`) | Rework loops without end | Cheap (usage) | Case study: the limit was passed twice with nothing to enforce it; a rules PR had four reviews (record 0017) | One lead escalation per failed second review; about 250 lead words | Keep the limit. Cut the lead's paragraph to its purpose (group 2). Letting the workflow run a third review is owner question 3 |
| `MAX_JUDGEMENTS = 6`, and a delivery at the same stage twice escalates (`batch.js`) | A loop of delivery-manager calls burns usage | Cheap (usage) | No record found | No words, no steps until it fires | Keep: it costs nothing until it fires, so a cut saves nothing |
| The usage step before the first build agent, and a pause that stops new starts (`batch.js`, method §11) | The run overruns the owner's usage limit | Cheap (usage), but it is the owner's account | No record found | One agent start per task | Merge: the first build agent takes the reading (#378, which went ahead because the owner kept the workflow); saves one start per task |
| A build agent that leaves work is restarted once, then escalated; the clean-tree hook | Uncommitted work is lost or blocks a worktree | Cheap | Phase 4: untracked files kept worktrees from being removed | One restart at most | Keep |
| An agent that returns nothing escalates, with no retry (`batch.js`) | A failing agent loops | Cheap | No record found | One lead escalation per empty answer | Loosen: retry once, as for work left behind; saves a lead escalation (group 3) |
| The reviewer always runs on Opus; high-risk tasks get Opus build agents (`batch.js`) | A weak review passes a defect | Cheap: "a bug ... merged to `main`" | Records 0002 and 0008 (review is the gate) | Model cost | Keep |

## The gate (`tier.gate_failures`)

Dropping any gate condition is a loosening, so each one a row would drop also appears in "Questions for the owner".

| Rule (homes) | Failure it prevents | Class | Fired | Cost | Recommendation |
|---|---|---|---|---|---|
| The owner's login is set | The gate trusts any account | Matters: "acts on another account's text" | No record found | None | Core, kept (control 3) |
| Tier A or B only, with the size, evaluation-with-code and settings-mix blocks | A Tier C or oversize PR merges | Matters: "merge what the human should" | Record 0050; record 0054 | None | Core, kept (control 2) |
| Open, not a draft, head in this repo, based on the default branch, no `hold` label, merge state clean | A held, forked or stale PR merges | Matters: "merge what the human should" | Case study PR #160 (record 0018) | None | Keep |
| Required checks pass, every other check passes, one check run in Actions mode, the local status matches the tip | A failing PR merges | Matters | `docs/REVIEW.md` line 56 (a shipped workflow's skipped run blocked PRs); `docs/RISKS.md` entries 3 and 7 | None | Keep |
| The body has `Closes #N` | The task stays open after its merge | Cheap | No record found | One line per PR | Keep: the line costs nothing and no refusal is on record |
| One "For human review" section, not pending, with no open Needs human or Defect | A PR merges with an open review item | Matters: "merge what the human should" | Case study PR #167 (record 0018). `docs/REVIEW.md` line 67, PR #254 | The settling step | Keep |
| A Tier B PR has a `Confirm later` entry that isn't a placeholder | A decision goes unrecorded | Cheap | The narrative: refused ordinary wording on the alpha-test project; narrowed in #96 | One entry per Tier B PR | Keep: the owner reviews these at the milestone |
| The latest owner review covers the head: it names the head, follows an unchanged rebase, or was posted after the head's committer date (`tier.review_failure`) | A rework merges unreviewed | Matters | PR #251 (record 0058) | None | Keep. Close the posted-after route (group 2). See "Phase 5's three items" |
| A `Checks done:` line that names the red, mutation, test-change and `docs/REVIEW.md` checks, with nothing "not done" or "skipped" (`checks_statement_failure`) | A review skips its checks | Cheap for a PR with no code or test; matters for one with code | `docs/REVIEW.md` line 60: a bare "skipped" was refused where it meant nothing | About 80 reviewer words per review | Loosen: require it only when the diff touches code or tests (owner question 1) |
| A Delivery review with `Verdict: merge` names the head | A merge without the delivery step | Cheap: `deliver` posts it moments before it merges | No record found | One comment per PR | Keep: `tier queue` reads it for Tier C stages (owner question 2) |
| Evaluation scores when the evaluation is touched | A worse evaluation merges | Cheap until the suite runs again | No record found | None until the suite runs | Keep: no cost |
| The checkout refusal in `tier merge`, `deliver`, `workflow` and `checks` (`provenance.py`) | Checkout code merges or posts a status | Matters: "loosen their own limits" | Record 0059 | None | Core, kept (control 1) |

## The settings and hooks

| Rule (homes) | Failure it prevents | Class | Fired | Cost | Recommendation |
|---|---|---|---|---|---|
| Deny `git push` refspec forms that write to the default branch from a task branch (`*task-* *`, `:`, `\`, `?`, `[`) | A push to `main` disguised as a task-branch push | Matters: "merge what the human should" | `docs/REVIEW.md` line 73, PR #49: rules ending `:*` never matched | The exact push forms in four briefs | Core, kept (control 1) |
| Deny `gh repo delete` and `gh repo edit` | A repository deleted or made public | Irreversible | No record found | None | Keep |
| Deny `gh secret`, `gh variable` and `gh auth`, reading `.env`, and reading `~/.claude/.credentials.json` | Credentials read or changed | Matters: "login token ... printed, logged or saved"; irreversible | No record found | None | Keep |
| Deny editing `.claude/settings.json` and `.claude/settings.local.json` | Agents widen their own permissions | Matters: "loosen their own limits" | No record found | None | Core, kept (control 1) |
| Deny `git archive --remote` | A read past the review's own copy | Cheap | No record found | None | Keep: no cost, and the reviewer's `git archive` is local |
| Deny `git worktree remove --force` and `-f` | Another agent's uncommitted work is deleted | Cheap here; irreversible for that work | Phase 4: untracked files kept worktrees from being removed (the force was the tempting fix) | None | Keep |
| PreCompact and SessionStart hooks point the lead to "After compaction" (`hooks/hooks.json`) | The lead resumes without its state | Cheap | Record 0066 | No words outside compaction | Keep |
| The clean-tree hook sends an agent back once if its worktree is dirty, and fails open (`hook.py`) | Lost work; worktrees that can't be removed | Cheap | Phase 4: untracked files | One return at most | Keep |
| `docs/OPERATING.md`: one note per lesson, Tier B, no imports | Know-how bloats `CLAUDE.md` | Cheap | Record 0060 | 79 words (a header only) | Keep |

## `docs/REVIEW.md`, by section

Four roles read the whole file at every start: the worker, the test author, the reviewer and the architect. Its 157 lines come to about 6,750 words.

| Section (lines, words) | Failure it prevents | Class | Fired | Cost | Recommendation |
|---|---|---|---|---|---|
| Rules that classify changes (10, 435) | A wrong tier | Matters: "loosen their own limits" | PRs #48, #72, #86, #87 and #228 | 435 words per start | Keep |
| Designs and reports (29, 1,313) | Wrong claims in documents | Cheap: "unclear wording ... a review catches" | PRs #13, #35, #74, #160, #206, #227 and #364, among others | 1,313 words per start | Keep; read by the reviewer and the architect |
| Gates (30, 1,266) | A gate that lets through what it shouldn't | Matters | PRs #12, #15, #63, #234, #254, #280 and #308, among others | 1,266 words per start | Keep |
| Agent briefs and skills (22, 808) | A brief that sends agents wrong | Cheap | PRs #16, #50, #51, #213 and #251, among others | 808 words per start | Keep |
| Scripts (30, 1,439) | A script defect repeats | Cheap: "a bug ... merged to `main`" | Lines 116, 119, 135, 136 and 137 cite their PRs | 1,439 words per start | Loosen: drop the lines a regression test now enforces; save about 1,000 words of reading per start (group 4) |
| Tests that can fail (36, 1,383) | A test that passes whatever the code does | Cheap here; matters where tests guard data | Line 78, PR #307, and line 81, PR #315, among others | 1,383 words per start | Keep: the most-fired section |

## Phase 5's three items

**The dependency register's `silent` entries at every milestone.**

- The register (`docs/DEPENDENCY_ASSUMPTIONS.md`) has 50 entries. Twenty are `silent`: if the assumption were wrong, nothing would show it. Each needs a live run to confirm.
- Live runs have confirmed CC-03, CC-13 and CC-14 (Phase 4B), and CC-17 to CC-21, CC-19's lock and CC-28 (Phase 5). The rest have never been confirmed.
- No confirmation so far has found an assumption wrong. Record 0049's case is that unrecorded behaviour caused 3 of the 4 costliest frictions; that justifies writing entries down, not re-running all of them.
- A full sweep at every milestone costs about 20 live checks. In practice they weren't done, so the rule is not working as written.
- Recommendation: check, at each milestone, the entries the current Claude Code or `gh` release notes touch, plus the three oldest unconfirmed `silent` entries. Every entry is then confirmed within about seven milestones, at about a sixth of the cost. This changes `docs/AUTOMATION.md` Project-specific, which is Tier C, and the register's own "When to review", so it is owner question 4.

**Whether Claude Code's Bash sandbox could replace some deny rules.** This is a question for later. The sandbox limits which files and network hosts a command can reach. It does not limit which GitHub API calls `gh` makes. So it can't replace the deny rules on merging, statuses, approving or pushing to `main`, which are core control 1.

At most, it could replace the file deny rules: the settings files, `.env` and the credentials file. It could also close `docs/RISKS.md` entries 2 and 5 (an agent's code writing outside its worktree). It would need to show three things over one whole batch:

- `uv sync`, `git commit`, `git push` and `gh pr create` work in a worktree with the sandbox on.
- A write to the main checkout, or to another worktree, from a worktree is refused.
- Reading the credentials file from inside a test the agent writes is refused.

Until then, every deny rule stays.

**The review-coverage check's "posted after the head" route.** A review covers the head in three ways:

- **It names the head.** The reviewer's `Checked at <sha>` line does this. It lets through only a review of that exact commit.
- **It follows an unchanged rebase.** It lets through a review of the same patch on a new base. Record 0058 and PR #234 settled that, and `docs/REVIEW.md` line 66 lists the edge cases.
- **It was posted after the head commit's committer date.** It lets through any review posted after the commit, including:
  - a review of an older commit, if the head's committer date is backdated, which whoever makes the commit can do;
  - a review of an older commit that is posted after a later push.

The batch workflow never reviews and reworks at once, so no case has been seen. Every review the reviewer brief produces names its head. So the first two routes cover every honest review, and the third adds only what it lets through.

Recommendation: close the posted-after route. Closing it tightens the gate. It goes in group 2, and the owner reviews it at the release (`CLAUDE.md`, "Cost of failure"), not as a question.

## Cuts, grouped into PRs

Sizes are estimates against the limit of 400 source lines and 1,500 lines in total. Source means `scripts/`, `bin/`, `agents/`, `skills/` and `hooks/`. Removed lines count only toward the total. Tiers are as this repo's config gives them: briefs, skills and scripts are Tier A, `docs/ARCHITECTURE.md` makes a PR Tier B, and either `CLAUDE.md` file makes it Tier C. #374 edits `templates/docs/AUTOMATION.md`, `skills/lead-start` and `skills/lead-milestone`, so every group that touches those files runs after #374 merges.

| Group | Rules | Files | Source / total lines | Tier | Shares files with (not at the same time) |
|---|---|---|---|---|---|
| 1. Step-agent briefs | One short harness block; the PR body's rules in the PR template; the reviewer reads cited records only; the reviewer's write-up trimmed; the reviewer's tier step trimmed, keeping the three checks the tier script can't make (the early-project weakening check, the operating-notes override check, and adding a Needs human item where the tier rules miss a risk); the delivery manager's stop handling trimmed and its `docs/REVIEW.md` step dropped | `agents/worker.md`, `agents/test-author.md`, `agents/reviewer.md`, `agents/delivery-manager.md`, `templates/github/pull_request_template.md` | About 60 / 360 | A | 2 (delivery manager), 5 (reviewer) |
| 2. Review of the head, and the review limit | The rework rule stated once in method §8; the delivery manager's copy cut; the lead's failed-second-review paragraph cut to its purpose; the posted-after route closed in `tier.review_failure`, with tests; `batch.js` comment only | `templates/docs/AUTOMATION.md`, `agents/delivery-manager.md`, `skills/lead-start/SKILL.md`, `scripts/workflows/batch.js`, `scripts/gc_factory/tier.py`, `tests/test_tier*.py`, `docs/ARCHITECTURE.md` | About 90 / 330 | B | 1, 3, 4, 5, #374 |
| 3. The lead's how-to into command output | Waiter exits, escalation types and usage-pause schedules printed by the commands that report them; the Phase Log time rule shortened; the lead names the cost-of-failure line only in a referral; idle shutdown trimmed; an empty agent answer retried once | `skills/lead-start/SKILL.md`, `templates/docs/AUTOMATION.md` §6, `scripts/gc_factory/status.py` (the waiter, `status --wait`), `scripts/gc_factory/workflow.py`, `scripts/gc_factory/lead.py` (the pause schedule), `scripts/workflows/batch.js`, their tests | About 300 / 800 | A | 2, 4, #374. Pause text goes outside `usage.py`, so the token code is untouched |
| 4. The `CLAUDE.md` files and `docs/REVIEW.md` | Template: board explanation, hooks and stash lines, the `gc-factory checks` line, operating-notes prose, decisions merged with documents, writing-tasks moved to the architect. This repo: rules 1 and 2 as tests, each with no list of exempt files (or one read from the default branch, `docs/REVIEW.md` line 14); the name grep stays a hand step. `docs/REVIEW.md`: "Scripts" lines a test enforces | `templates/CLAUDE.md`, `CLAUDE.md`, `agents/architect.md`, `templates/docs/AUTOMATION.md` §13, `docs/REVIEW.md`, new tests | About 30 / 400 | C | 2, 3, 6 |
| 5. The `Checks done:` line for PRs with no code (only on a yes to question 1) | `checks_statement_failure` applies only when the diff touches code or tests | `scripts/gc_factory/tier.py`, its tests, `agents/reviewer.md`, `templates/docs/AUTOMATION.md` §9 | About 40 / 200 | C (needs-human: a gate loosening) | 1, 2 |
| 6. This repo's checks (only on a yes to questions 4 and 5) | The register's rolling sample; `plugin validate` at the release review | `docs/AUTOMATION.md` Project-specific, `docs/DEPENDENCY_ASSUMPTIONS.md` "When to review", `CLAUDE.md` "Checks", `tests/release_review.py` | About 0 / 70 | C | 4 |

The order is:

1. #374.
2. Groups 1 and 4, which share no file and can run at the same time.
3. Group 2.
4. Group 3.
5. Groups 5 and 6, after the owner's answers. Group 6 can join group 4 if the answers come before group 4 opens.

#378's usage-step change is its own task; the owner kept the workflow, so it went ahead.

## Outcomes

Every group was built. The owner answered the questions below on 2026-12-20 (#390), all as recommended, and the two groups that waited on those answers merged after them. The five core controls are unchanged.

| Group | Task | Merged in | Result |
|---|---|---|---|
| 1. Step-agent briefs | #385 | PR #397 | Built. The review restored some limit-carrying words, so three briefs fell about 45 words short of their targets |
| 2. Review of the head | #386 | PR #402, then PRs #406 and #410 | Built. Two follow-up fixes on the same path settled the rule: a review covers the head only through a `Checked at` line holding the head's full SHA (decision record 0072) |
| 3. The lead's how-to into command output | #387 | PR #426, then PR #428 | Built, as `gc-factory steps <topic>` |
| 4. The `CLAUDE.md` files and `docs/REVIEW.md` | #388 | PR #399 | Built. Rule 2's wording was restored to "a path that varies by project", which the first cut had narrowed |
| 5. The `Checks done:` line for PRs with no code | #391 | PR #436 | Built, on the owner's yes to question 1 (decision record 0073) |
| 6. This repo's checks | #392 | PR #435 | Built, on the owner's yes to questions 4 and 5 (decision record 0074) |
| The usage reading in the first build agent | #378 | PR #411 | Built, after the owner kept the workflow |

## Questions for the owner

Each question has a recommended answer and says what changes on a no, followed by the owner's answer. Apart from question 7, each asks whether to loosen a limit agents work under or to let agents decide what they can't today. Any later proposal to drop one of the reviewer's three tier checks that group 1 keeps, or to turn the name grep into a test against the owner's 2026-12-15 decision, belongs here too; this review proposes neither.

1. **Should the gate require the `Checks done:` line only when a PR touches code or tests?** Recommended: yes. Red and mutation checks mean nothing for a documents-only PR, and the reviewer writes about 80 words to say so. On a no, group 5 is dropped and every review keeps the line. **Answer: yes** (group 5).
2. **Should the gate stop requiring a Delivery review comment, since `deliver` posts it just before it merges?** Recommended: no. It is the only record of who delivered, and `tier queue` reads it for Tier C stages. On a yes, one comment per PR goes, and `tier merge` run by hand no longer shows a delivery. **Answer: no.**
3. **Should the workflow run a third review itself when the second fails?** Recommended: no. Record 0017's loops came from exactly that. On a yes, the lead's escalations fall by about one per failed second review, and loops return as a risk. **Answer: no.**
4. **Should the milestone check cover the `silent` entries the release notes touch, plus the three oldest never confirmed, rather than all twenty?** Recommended: yes. On a no, the full sweep stays, and the next milestone needs about 20 live runs. **Answer: yes** (group 6).
5. **Should `claude plugin validate .` run at the release review rather than before every PR?** Recommended: yes. No catch is recorded, and the manifest changes only at a release. On a no, it stays a hand step per PR. **Answer: yes** (group 6).
6. **Should a later phase try Claude Code's sandbox for one batch, to see whether it can replace the file deny rules?** Recommended: yes, as a deferred item with the three tests above. On a no, the deny rules stay as they are, and `docs/RISKS.md` entries 2 and 5 stay open. **Answer: yes, as a deferred item** (`docs/DEFERRED_WORK.md`).
7. **The release review stays as it is.** Recommended: keep. It is listed here because Phase 6's design says it is never dropped without the owner's answer. No change is proposed either way. **Answer: keep.**
8. **Should projects get a setup choice to turn off test-first or "no network in tests"?** Recommended: not in this phase. Add the questions to #377's setup only once a second project needs them. On a yes, `factory-init` gains a question, and the defaults stay on. **Answer: not in this phase.**

## #89's open recommendations

These are the open recommendations in `docs/GOALS_AND_JUDGEMENT_PROPOSAL.md`.

| Recommendation | Evidence for | Evidence against | Recommendation | Outcome |
|---|---|---|---|---|
| 1. A Principles section in `docs/PROJECT_CONCEPT.md` | Rules here keep restating why (record 0069's test, cost before control); one home would let briefs point rather than repeat | Agents don't read the concept routinely; a new section adds words unless rows are cut to match | Adopt, at about 150 words, only alongside group 4's cuts | Adopted (#429, PR #434) |
| 3. One copy of each goal | The rework rule has four homes and the harness rules four; rule 3 exists because copies drift (Phase 4, PR #17) | Rule 4 needs each brief to stand alone, so some copies are deliberate | Adopt for prose (groups 1 and 2), keeping one line per brief where the agent acts on it | Adopted: the rule text cut in #385 and #386; the goal kept in the concept, with a matching copy in the method (#429, PR #434) |
| 4. README status | `README.md` "Status" still says "being extracted ... in three phases"; the plan now runs to Phase 6 | None | Adopt: a one-line fix in any next documents PR | Adopted (#429, PR #434) |
| 5. A purpose paragraph for the lead skills, the architect and the reviewer | The lead's escalation text is long because it lists cases, not the aim (proposal finding 5); a purpose lets group 3 cut cases | Adds about 60 words per file | Adopt with group 3 and group 1, where the cases it replaces are cut | Adopted (#430, PR #445) |
| 6. A shared stance in the template `CLAUDE.md`, and "Where the line sits" moved there | Every role reads the template, so one stance reaches all | The template is Tier C and the most-read file; every word costs six roles | Adopt only if group 4 cuts more than it adds; otherwise drop | Adopted: it fitted in what group 4 cut (#431, PR #440) |
| 8. The lead reads the concept and the current phase before checking a design or preparing a milestone | The owner's Phase 5 friction (risk averse and slow) is about the lead losing the aim; the concept is 573 words | The lead already reads the plan's phase in step 2 | Adopt: about 20 lead words in step 2, with #387 if answered before it starts (owner's answer in #390) | Adopted (#430, PR #445) |

Recommendation 9 (review every rule against the cost of failure) is this document. Every row covers it. The rows that change most are the escalation types, the waiter exits, the harness rules, the reviewer's reading and the rework rule.

## The saving

The saving is measured in the words each role reads, as `tests/word_counts.py` counts them. The figures after the cuts are estimates for groups 1 to 4. They leave out #374, #377 and the answers to the questions, which may move them either way.

| Role | Words at the review | Estimate after the cuts | Measured at the milestone | Change measured |
|---|---|---|---|---|
| Template `CLAUDE.md` | 2,253 | About 1,670 | 1,923 | −330 |
| Architect | 1,686 | About 1,710 (it gains the task-writing rules, and trims triage) | 1,820 | +134 |
| Delivery manager | 1,220 | About 885 | 1,042 | −178 |
| Reviewer | 2,399 | About 2,000 | 2,187 | −212 |
| Test author | 937 | About 815 | 878 | −59 |
| Worker | 2,282 | About 1,830 | 1,925 | −357 |
| Lead (`lead-start`) | 5,641 | About 4,220 | 4,693 | −948 |
| **All** | **16,418** | **About 13,130** | **14,468** | **−1,950 (12%)** |

Phase 6's exit target was at least a fifth fewer role words, which means 13,134 or fewer, reported rather than required. The measured total, from `uv run python tests/word_counts.py --base 84e3069` at the milestone, is 14,468: 1,334 over the target. The cuts saved less than estimated, and work the owner chose added words back: the purpose paragraphs (#430: architect +51, reviewer +34, lead +79), the shared stance in the template (#431, at most 100 words) and the testing rule in two briefs (#449, +29 and +27).

The cuts also save reading that `word_counts.py` doesn't count:

- **Reviewer:** about 30,000 words per review, from reading only the decision records that apply.
- **Worker, test author, reviewer and architect:** about 1,000 words per start, from the trimmed "Scripts" section of `docs/REVIEW.md`.

**Agent starts per task.** Merging the usage step into the first build agent removes one start per task (#378, which went ahead because the owner kept the workflow). An empty answer retried once adds a start only when an agent fails, and each retry replaces a lead escalation. No other cut changes the number of starts. Test-first and the review of every rework both fired, so both stay.
