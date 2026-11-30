# Case study: the factory on news-bot

This is how the factory ran on [news-bot](https://github.com/4OH4/news-bot), the project it was built in and then extracted from. It is the one document in this repo where news-bot's names, PR numbers and figures belong. The decision records in [`docs/decisions/`](../decisions/) state each rule in general terms and link here for the evidence. Everything below comes from news-bot's [`AUTOMATION.md`](https://github.com/4OH4/news-bot/blob/main/AUTOMATION.md), its milestone reports and its PRs, read at commit `2833617` on 2026-11-29.

**What was expected.** The factory was meant to remove the owner's code review as the bottleneck, by letting agents merge work whose risk the diff shows to be low, without quality falling. **What happened**, over two milestones under the full model: in Phase 3, agents merged 27 of the 35 product code PRs (77%, against a target of 80%). Rework fell from six reworked PRs in one early batch to none in the last four batches. Independent review kept finding defects in work that had passed its tests, which is the main reason review, not tests, is the acceptance gate. **The caveats:** this is one project, with one owner who was also the only user, over two milestones. The share of agent-merged PRs that later needed a behaviour fix was 4 of 27 in Phase 3, over its target of 1 in 10. Usage per issue was never measured.

## The product

news-bot is a self-hosted, personalised news feed for one person, built to replace the Google Discover widget on an Android phone. A Python pipeline runs hourly on Google Cloud. It reads articles from RSS feeds and aggregators, extracts the readable text of each article, ranks the articles against the owner's interests, and publishes a feed. A reader app, an installable web app on the phone, shows the feed with likes, dismissals and an offline cache, and sends the owner's feedback back to the cloud. The repo is public, so no third-party article text may be committed to it, and the pipeline must fetch politely: it obeys robots.txt and never bypasses a paywall.

## Timeline

| Date | What happened |
|---|---|
| 2026-10-11 | A lead session runs up to three workers in parallel, with a read-only reviewer for each PR. The owner reviews and merges everything |
| 2026-10-17 | Risk tiers from the diff ([issue #67](https://github.com/4OH4/news-bot/issues/67), [issue #70](https://github.com/4OH4/news-bot/issues/70)). The lead may merge a small set of low-risk PRs |
| October 2026 | PRs queue for the owner: six wait 11 days |
| 2026-10-31 | The phase-based model is designed ([issue #132](https://github.com/4OH4/news-bot/issues/132)) and ships as one human-merged PR, [PR #133](https://github.com/4OH4/news-bot/pull/133), after four reviews. A proposed daemon is rejected. The first batch is a pilot |
| 2026-11-01 | The Phase Log and the cost-of-failure statement ([PR #151](https://github.com/4OH4/news-bot/pull/151)); process steps become defaults ([PR #167](https://github.com/4OH4/news-bot/pull/167)). The owner closes Phase 2 early. [Phase 2 milestone report](https://github.com/4OH4/news-bot/blob/main/docs/milestones/phase-2.md) |
| 2026-11-07 | A recurring 15-minute status check; parallelism scales with usage ([issue #213](https://github.com/4OH4/news-bot/issues/213), [PR #214](https://github.com/4OH4/news-bot/pull/214)); fixed batches; a queue of open PRs ([issue #228](https://github.com/4OH4/news-bot/issues/228)). The reader app reaches the owner's phone |
| 2026-11-15 | Delivery managers own only their own batch, and the next batch may start while one is closing ([issue #309](https://github.com/4OH4/news-bot/issues/309), [PR #310](https://github.com/4OH4/news-bot/pull/310)). The owner closes Phase 3 after 9 of its 14 days. [Phase 3 milestone report](https://github.com/4OH4/news-bot/blob/main/docs/milestones/phase-3.md) |
| 2026-11-29 | news-bot is in Phase 4 (personalisation). The factory is extracted into this repo |

Phase 1 ran before the model. Its review, [`docs/phase1-review.md`](https://github.com/4OH4/news-bot/blob/main/docs/phase1-review.md), is the pattern the milestone report follows.

## What the measures showed

The lead reports these measures at each milestone. Phase 2 counts from PR #133 onwards, when the model began. A "batch" is the group of issues one delivery manager runs, a few hours of work at most.

| Measure | What it counts, and which way is better | Target | Phase 2 | Phase 3 |
|---|---|---|---|---|
| PRs merged by agents | The share of product code PRs that agents merged through the merge gate, rather than the owner. Higher is better: it is owner time not spent on review | At least 80% | 3 of 18 PRs (17%), but the other 15 changed the automation, CI or infrastructure, which the owner merges by rule. All 3 pipeline code PRs were agent-merged | 27 of 35 (77%). Of the 8 the owner merged, 4 were look-and-feel changes the owner chose to see first; without them, 27 of 31 (87%) |
| Agent-merged PRs reverted or needing a behaviour fix | How often an agent merge was wrong. Lower is better | At most 1 in 10 | 0 of 3 (1 of 3 on a strict reading: [PR #146](https://github.com/4OH4/news-bot/pull/146)'s design needed [PR #148](https://github.com/4OH4/news-bot/pull/148) as a planned follow-up) | 4 of 27 (15%), over target. Three were found by review and fixed in the next batch, within a day; one was a redesign on the owner's correction |
| Rework rounds per PR | How many times a PR went back for fixes after review. Lower is better | Falling | Falling: four and five rounds on the first two pipeline PRs, two on the third, then one each | Six PRs reworked in batch 3, one round each in batches 4 to 11, none in batches 12 to 15 |
| Defects found by review that tests should have caught | Defects in work that had passed its tests. Lower is better, because it means the tests are getting closer to the real behaviour | Falling | At least 5 PRs ([#146](https://github.com/4OH4/news-bot/pull/146), [#148](https://github.com/4OH4/news-bot/pull/148), [#153](https://github.com/4OH4/news-bot/pull/153), [#154](https://github.com/4OH4/news-bot/pull/154), [#160](https://github.com/4OH4/news-bot/pull/160)) | Batch 3 only (test helpers writing the field the code read); none in batches 10 to 15 |
| Stop-the-line events | Work paused because it needed something only the owner can do, such as a permission or a credential. Fewer is better, and each needs a reason | As few as possible | 1: permissions only the owner could apply ([issue #134](https://github.com/4OH4/news-bot/issues/134)) | 3, all cloud setup only the owner could do, plus 5 residual risks referred to the owner and accepted |
| Issues reworked because the plan was wrong | Issues whose design, not their code, had to change. Reported, no target | Reported | 2: both issues named a symptom rather than the rule | 4: two too big and split mid-flight, one wrong premise, one redesign |
| Usage | Pauses at the usage limits, and how much of the allowance was used | Reported | No pauses recorded | No pauses. The 5-hour window peaked at 61%, the weekly one at 24%. Usage per issue had no source |

What the reports concluded from them:

- **Count agent merges on product code only.** In Phase 2 the factory was mostly building itself, and that work is human-merged by rule, so the overall share said nothing about trust in agents' code. From Phase 4, look-and-feel PRs that the owner chooses to see are counted separately too.
- **The behaviour-fix rate tightened the merge, not the tiers.** All three Phase 3 fixes came from review notes known at merge time. The rule that followed is that a review note that matters is fixed before merge, not in a follow-up issue.
- **Review depth followed the stated stakes.** Rework rounds fell after the cost-of-failure statement and the firm review limit arrived (both 2026-11-01).

## Evidence behind the rules

### The review bottleneck

In October 2026, six PRs waited 11 days for the owner. Of 25 PRs classified by the tier rules then in force, only 3 were eligible for the lead to merge. The 12 Tier B PRs (the middle tier) were all held back by path rules, because each touched a file outside the low-risk list; only one was also over a size limit. So work was stuck on rules about what agents could merge, not on a shortage of agents doing it.

A "Two-Gear Factory" daemon, a background process that would run agents through the work, had been proposed. It was rejected for three reasons: it adds supply to a queue that was already stuck; its gate was passing tests only, which misses the defects review was catching here (see [Defects that passed their tests](#defects-that-passed-their-tests)); and it conflicted with the ruleset protecting news-bot's `main` branch. The lesson recorded was to measure the bottleneck before designing a fix. Records: [0003](../decisions/0003-risk-tiers-from-the-diff-and-the-merge-gate.md), [0004](../decisions/0004-reject-the-two-gear-factory-daemon.md).

### The 25 tiered PRs

When the tier rules were redrawn on 2026-10-31, they were tested against the same 25 PRs. The new rules would have allowed 19 agent merges (76%) and left 6 for the owner:

- three that set up the workflow itself;
- [PR #125](https://github.com/4OH4/news-bot/pull/125), which includes billing and access control;
- [PR #109](https://github.com/4OH4/news-bot/pull/109), which added a type-checker override (a check's configuration, so human-merged);
- [PR #103](https://github.com/4OH4/news-bot/pull/103), which edited a comment in one.

Two assumptions sit in the 19: [PR #108](https://github.com/4OH4/news-bot/pull/108) counts as an agent merge on the assumption that it would have been split under the size limit, and [PR #110](https://github.com/4OH4/news-bot/pull/110), [PR #117](https://github.com/4OH4/news-bot/pull/117) and [PR #124](https://github.com/4OH4/news-bot/pull/124), which carried the old `needs-human` label, count as agent merges because their files are now decide-and-record. Record: [0003](../decisions/0003-risk-tiers-from-the-diff-and-the-merge-gate.md).

### Defects that passed their tests

Reviewers found more than 40 distinct defects in work that had already passed its tests. Three kinds recur:

- **A field only the unit tests set.** In [PR #123](https://github.com/4OH4/news-bot/pull/123), a report section was always empty on real data, because only the unit tests set the field it read. The pipeline never did. In Phase 3's batch 3 the same pattern returned, as test helpers that wrote the field the code read.
- **Rules that missed a case.** Redirects that bypassed the robots.txt check, which is why every hop of a redirect must now pass it.
- **Tests that could not fail.** A mutation spot-check (break the changed line, and see whether a test fails) found tests of a delete-rule pattern in PR #133 that passed either way.

This is why review stays the acceptance gate with test results as evidence for it, why tests are written by a separate agent from the issue alone, and why the first line of news-bot's `REVIEW.md` says a field a feature reads must be set by the real pipeline, shown by a test that runs it. Records: [0002](../decisions/0002-independent-review-is-the-acceptance-gate.md), [0008](../decisions/0008-test-first-by-a-separate-test-author.md).

### Four reviews of the rules PR

[PR #133](https://github.com/4OH4/news-bot/pull/133) shipped the whole model, including the new merge gate, in one human-merged PR. It had four reviews, against a limit of two, and each later review found narrower gaps. What they found became much of the factory's practical advice:

- A retention-rule fix passed a test whose input wasn't in the real file. Write check rules against real data shapes.
- Access-control changes were matched on changed lines only, so a one-line `member` change inside an access resource passed as routine. Read the whole patch when the surrounding lines decide what a line means.
- Only the top-level `conftest.py` was covered, though each test tool takes the nearest configuration file it finds. Match the whole class of change, not one example.
- A line-based check used `\W` and `\s`, which match a newline, so an empty `Reason:` field took its text from the next line and passed the gate.
- Briefs ran git against a sibling worktree, which the harness refuses for an isolated agent, so the hand-off between agents could not have worked.
- A "Resolved" marker in the fourth review overclaimed. A marker is a claim to verify.
- A reviewer caught an earlier architecture decision being overturned without a new record.

The lessons drawn: agree a stopping rule for review; treat tier rules as a safety net against mistakes, not a security boundary; and split a large process PR into its rule changes and its document changes. Records: [0003](../decisions/0003-risk-tiers-from-the-diff-and-the-merge-gate.md), [0017](../decisions/0017-a-firm-review-limit.md).

### Settling the rule before rework

The first pipeline issues under the model took far too many rounds. [Issue #131](https://github.com/4OH4/news-bot/issues/131) (built in [PR #141](https://github.com/4OH4/news-bot/pull/141)) had four reviews and [PR #146](https://github.com/4OH4/news-bot/pull/146) five rounds, because their issues named a symptom rather than the rule the code should follow. Each review found another case of the symptom. [Issue #147](https://github.com/4OH4/news-bot/issues/147) (built in [PR #148](https://github.com/4OH4/news-bot/pull/148)) had its design settled first and took two. Rare and cheap cases were also being treated as defects, because reviewers had no sense of what failure cost. The two-review limit was passed twice in this pilot with no decision recorded, because nothing enforced it. Records: [0016](../decisions/0016-cost-of-failure.md), [0017](../decisions/0017-a-firm-review-limit.md).

### Merges that overtook agents

[PR #160](https://github.com/4OH4/news-bot/pull/160) was merged by the owner while its review was still running. Its late review found a defect, fixed by [issue #162](https://github.com/4OH4/news-bot/issues/162): the gate could wrongly refuse a clean PR, though it let nothing unsafe through. [PR #167](https://github.com/4OH4/news-bot/pull/167) was merged with an owner comment that nobody had actioned. The fix ([PR #194](https://github.com/4OH4/news-bot/pull/194)) keeps human-merged PRs as drafts until agents are done, and has the lead read the owner's comments before a PR is marked ready and again after merges. In Phase 3 no review was overtaken by a merge. The lesson: a draft shows the status of a review, but it doesn't stop a comment being missed, so the lead checks for comments too. Record: [0018](../decisions/0018-tier-c-drafts-and-owner-comment-checks.md).

### Missed merges and idle PRs

On 2026-11-07 the owner merged [PR #200](https://github.com/4OH4/news-bot/pull/200), [PR #202](https://github.com/4OH4/news-bot/pull/202) and [PR #203](https://github.com/4OH4/news-bot/pull/203), and the lead didn't notice until told, so [issue #175](https://github.com/4OH4/news-bot/issues/175) waited on a merge that had already happened. The only check then was a single idle check after 45 minutes, which was too slow and ran only when the lead was idle. In the same week [PR #214](https://github.com/4OH4/news-bot/pull/214) waited about an hour, and PRs #221 to #223 waited 15 minutes or more, with clean reviews and green CI, because one coordinator working from notifications never saw all the open PRs together. A later miss showed the status check must read whole comments: one that read only comment headings missed a **Needs human:** item until the owner asked ([PR #237](https://github.com/4OH4/news-bot/pull/237)). Record: [0022](../decisions/0022-status-checks-and-the-pr-queue.md).

### Growing batches and the batch tail

Early in Phase 3 the lead kept adding issues to a running delivery manager. One batch grew from 3 to about 12 issues, ran for over 2 hours, and its delivery manager's context grew until it lost track of reviewed PRs. Fixed batches ([PR #214](https://github.com/4OH4/news-bot/pull/214)) and the PR queue ([issue #228](https://github.com/4OH4/news-bot/issues/228)) ended the queue waits: batches 8 to 15 ran one or two issues each, with none.

That left the tail of each batch, when only review, rework and merge remain and nothing new starts. Approved PRs waited up to 17 minutes in batch 4. The owner chose not to coordinate through GitHub state. The design in [issue #309](https://github.com/4OH4/news-bot/issues/309) ([PR #310](https://github.com/4OH4/news-bot/pull/310)) limits each delivery manager to its own batch and lets the next batch start, from issues that share no files, once the current one is closing. Rejected along the way: labels or a state file for ownership, two standing lanes, a separate builder and closer, an extra "closer" agent per PR, and a stage that widens a delivery manager's scope once it is the only one running. Record: [0012](../decisions/0012-fixed-batches-with-overlap-at-closing.md).

### Usage and parallelism

Until 2026-11-07, at most three issues ran at once. That left allowance unused, and the owner decided ([issue #213](https://github.com/4OH4/news-bot/issues/213)) that the number should follow 5-hour usage: 10 issues while use is 50% or less, 5 above that, none at 90%, and 3 if usage can't be read. Earlier, on 2026-10-31, a local usage hook that stopped work hard at the limit had been retired, because reaching the 5-hour limit costs only some repeated work. Phase 3 ran with no usage pauses, peaking at 61% of the 5-hour window and 24% of the weekly one. Records: [0001](../decisions/0001-parallel-work-limited-by-usage.md), [0013](../decisions/0013-pace-against-usage-limits.md).

### The lead's context

Measured from the session transcript, the lead's context grew from 44k to 210k tokens over three batches, about 55k a batch, and most of that was its own work rather than file reads. Reading `AUTOMATION.md` cost the lead about 12k tokens a session, which is why no agent needs it in context. The compaction hook passed on a manual `/compact` in Phase 2. In Phase 3, a manual `/compact` in the middle of a batch (2026-11-07) left the delivery manager, its workers and the recurring status check running. No automatic compaction had happened by the Phase 3 milestone, so recovery from one is still unproven. Records: [0019](../decisions/0019-lead-context-checkpoint-and-compaction-hook.md), [0020](../decisions/0020-briefs-are-complete-by-themselves.md).

### The test author's cost

At the Phase 2 milestone the test author's cost couldn't be measured, because nothing recorded usage per issue, and its benefit was unproven: PR #146's first two tests expected a design that was later dropped, and the defects that mattered were caught by review. It was kept for Phase 3, which had real feature work. There, every feature and fix ran test-first, reviews in batches 10 to 15 found no defects (against six rework rounds in batch 3), and no usage pause happened. Its cost showed as PR size instead: its tests pushed [issue #216](https://github.com/4OH4/news-bot/issues/216) into a split after review (1,020 lines of tests), and [PR #292](https://github.com/4OH4/news-bot/pull/292) reached 1,482 of the 1,500-line limit, 887 of them tests. The response was to size issues with their tests counted and keep tests lean. Record: [0008](../decisions/0008-test-first-by-a-separate-test-author.md).

### Where the line sits

In [PR #148](https://github.com/4OH4/news-bot/pull/148), a story's main page was paywalled, but an openly served copy existed at another address. The feed keeps the copy's text. That was decide and record, not stop the line, because the test is whether anything was bypassed: the copy was served openly, through the polite fetcher, at its own address. The agent recorded its reasoning and how to undo it, and the owner confirmed it at the milestone. Record: [0007](../decisions/0007-decide-and-record-reversible-decisions.md).

### Trusting the owner's login

news-bot is public, so anyone can open an issue or comment on a PR. [PR #283](https://github.com/4OH4/news-bot/pull/283) added a form for the owner's rough requests and a route for triaging them. Its review found that a check on the account type let any GitHub user's comment through, because `.user.type` is `User` for every person. [Issue #284](https://github.com/4OH4/news-bot/issues/284), [PR #285](https://github.com/4OH4/news-bot/pull/285) and [PR #287](https://github.com/4OH4/news-bot/pull/287) narrowed every comment read to the owner's account. news-bot's merge gate compared `author_association` with `OWNER`; the plugin compares the configured login instead. Record: [0032](../decisions/0032-trust-the-configured-owner-login.md).

### Stating the cost of failure

[PR #151](https://github.com/4OH4/news-bot/pull/151) added the statement to news-bot's `CLAUDE.md`, after rare and cheap cases had taken four and five review rounds and warnings had outgrown the project's stage. It then changed at each milestone. The Phase 2 report noted that the owner would become a user once the reader worked, and that the owner's feedback was the first stored data that couldn't be recreated. The Phase 3 report added the owner's personal history and a bill for embeddings, which grows with use, as new things that matter. Poor ranking stayed cheap throughout. Record: [0016](../decisions/0016-cost-of-failure.md).

### The Phase Log

The [Phase 3 log](https://github.com/4OH4/news-bot/issues/187) is an example. Before it existed, the milestone review read friction notes that existed in no file, issue or comment ([PR #138](https://github.com/4OH4/news-bot/pull/138)), and a slip the lead told the owner would go into the friction notes was only in its handoff note, which the next session overwrote. Record: [0015](../decisions/0015-a-curated-phase-log.md).

## Rules that stayed behind

These rules were news-bot's own. The plugin keeps the general pattern, where there is one, and leaves the detail here as an example.

### Polite fetching

news-bot's architecture rule 6: all HTTP goes through one shared fetcher, which checks robots.txt, limits the rate per domain, sends an identifiable user agent, uses conditional requests and retries, and never bypasses a paywall or access control. Anything that could breach robots.txt, a paywall or another site's limits stops the line. In the plugin, this is the example of a project-specific stop-the-line item, which each project adds to its own `CLAUDE.md`.

### Third-party article content

Because the repo is public, no page snapshot, extracted article text or full feed dump may be committed, and publishing article content in the repo stops the line. Test fixtures are hand-written imitations of real page structures. The real-page snapshots the evaluation uses live outside the repo, shared by every worktree, and agents never paste text from the live store into issues, PRs or commits. The plugin keeps the generic part: no network in tests, and synthetic fixtures.

### The evaluation step

news-bot scores its article extraction against a fixed set of saved pages (`make eval`). Subagents can't run it, so the lead runs it for each PR that touches the extraction code, commits the metrics file to the branch and posts the scores before and after. The merge gate refuses a drop in the overall score unless the lead gives a reason. Because an agent could raise a score by changing the expected answer, a change to the expectations or the scorer goes in its own PR, never with extraction code, and the milestone report shows the score before and after it. The plugin keeps this as an optional `[evaluation]` section in config, off by default. Record: [0010](../decisions/0010-agents-run-evaluations.md).

### Cloud scope

[ADR-0007](https://github.com/4OH4/news-bot/blob/main/docs/adr/0007-agent-infrastructure-scope.md) let agents run `terraform apply`, `terraform destroy` and resource-changing `gcloud` commands inside a limited development scope on Google Cloud. The owner set the scope up once, with a service account reached by short-lived impersonation and no key files, and did the first apply, because it creates access-control members, budgets and secrets that the service account can't. Agents apply only after a change is merged. The service account's roles, not instructions, stop agents changing access, billing or budgets: permission deny rules are prefixes a reordered command can get past, so they are only a second line. Read-only roles, including one that shows secret names but never values, let `terraform apply` refresh what it can't change. Production starts when someone other than a developer uses the product, and is out of scope until then.

[ADR-0008](https://github.com/4OH4/news-bot/blob/main/docs/adr/0008-development-scope-is-the-existing-project.md) then made the existing project the development scope rather than a separate one. That weakened the limit: the account can run code as the runtime account, which reaches the stored data and secrets, and no quotas bound spending. The owner accepted that risk on the record. The plugin's template keeps an optional "Cloud resources" section with the general pattern (a limited scope the human sets up, apply only after merge, no access to secret values, roles that enforce it). Record: [0009](../decisions/0009-cloud-resources-in-a-limited-scope.md).

### Terraform rules

news-bot's merge gate reads Terraform changes closely. A change to `infra/` or any Terraform file is human-merged if its whole patch, surrounding lines included, mentions access control, service accounts, billing or budgets, or a delete or retention rule; if a changed line turns on forced destruction, changes a deletion-protection setting or adds a `removed` block; if it removes or relabels a storage bucket, a database, the project or a module, or changes how many of one exist; or if it renames a Terraform file, because Terraform reads files by name. Other infrastructure changes are decide-and-record. The plugin doesn't carry these rules: they read one cloud's syntax, and each gap a review found became another pattern. Every infrastructure file is Tier C instead. Records: [0003](../decisions/0003-risk-tiers-from-the-diff-and-the-merge-gate.md), [0036](../decisions/0036-every-infrastructure-file-is-tier-c.md).

### The client screenshot rule

After the owner noted that look-and-feel changes could merge without being seen ([issue #271](https://github.com/4OH4/news-bot/issues/271)), news-bot's architect gives any issue that changes how the reader app looks (layout, colour, type, spacing, icons, motion) the `needs-human` label and the criterion "PR shows before and after screenshots at phone size, light and dark". The owner merges it. The worker takes the before shots from `main` first, because the end-to-end test run wipes earlier screenshots, uses a browser test at 390 by 844 pixels with the API stubbed from the example feed, commits the images, and links them in the PR pinned to a commit. It uses synthetic data only. The plugin's briefs say only "a `needs-human` change that alters how something looks", and leave the detail to the project.

## Product-specific review lines

news-bot's [`REVIEW.md`](https://github.com/4OH4/news-bot/blob/main/REVIEW.md) lists failure patterns from its own defects. The plugin's seed keeps the generic lines. These stayed behind, and show the kind of line a project adds for itself:

- **Polite fetching:** "Every hop of a redirect must pass the robots.txt check."
- **Terraform:** "A Terraform map or variable holding sensitive values must be marked `sensitive`, or the values show in plan output."
- **The client's page-load rule:** in the reader app every screen is a full page load, so a component's clean-up code never runs when the owner leaves a screen. Work that must survive leaving (a reading-time event, a feedback write) must finish before navigating, be handed to the next page by a synchronous `localStorage` write, or be sent by a request that survives the page closing. Test it by navigating away in the browser test, not by unmounting the component.
- **Playwright:** a locator by role leaves out elements hidden from screen readers, so a "hidden" assertion on it passes whether or not the element shows, and the test cannot fail. Check the hidden state another way, and confirm the test fails when the element is forced visible.
- **The outbox:** a queue that sends its pending feedback events in one batch must drop or set aside an event the server rejects for good, or that one event blocks every later one. Test it with one bad event queued ahead of a good one.

## Sources

- [`AUTOMATION.md`](https://github.com/4OH4/news-bot/blob/main/AUTOMATION.md): §2 (why), §9 (tiers and the 25-PR analysis), §14 (dated decisions), §15 (learnings), §16 (the lead's context)
- [Phase 2 milestone report](https://github.com/4OH4/news-bot/blob/main/docs/milestones/phase-2.md) and [Phase 3 milestone report](https://github.com/4OH4/news-bot/blob/main/docs/milestones/phase-3.md)
- [Phase 1 review](https://github.com/4OH4/news-bot/blob/main/docs/phase1-review.md), the pattern for the milestone report
- [`REVIEW.md`](https://github.com/4OH4/news-bot/blob/main/REVIEW.md), [`CLAUDE.md`](https://github.com/4OH4/news-bot/blob/main/CLAUDE.md), [`DEFERRED_WORK.md`](https://github.com/4OH4/news-bot/blob/main/DEFERRED_WORK.md)
- [ADR-0007](https://github.com/4OH4/news-bot/blob/main/docs/adr/0007-agent-infrastructure-scope.md) and [ADR-0008](https://github.com/4OH4/news-bot/blob/main/docs/adr/0008-development-scope-is-the-existing-project.md)
- This repo's [extraction map](../EXTRACTION_MAP.md), for where each part of news-bot's factory landed
