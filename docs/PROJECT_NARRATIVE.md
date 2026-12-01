# Project narrative

The major stages in the factory's life: what changed, when and why. This is the one place for history. Every other document, except the decision records in [`docs/decisions/`](decisions/), describes the factory as it is now.

Add an entry when something major changes, at the bottom, headed with its date. Say what changed and why, and link its decision record. The agent that makes the change adds the entry in the same PR.

The factory was built inside a single-user product, and ran there for two milestones before it was extracted into this repo. The evidence for each stage below, with that project's PRs and figures, is in [the case study](case-studies/news-bot.md).

## 2026-10-11: a lead with up to three workers

The factory began as one lead session that ran up to three worker agents in parallel, each on its own branch, with a read-only reviewer for each PR. The human reviewed and merged every PR. Parallel work with independent review was the aim: workers to deliver faster, and a reviewer that hadn't written the code to look for what the tests missed.

The parallel limit and the review rule both still stand, in refined form. The lead running workers directly was replaced by the two-gear model on 2026-10-31.

Decision records: [0001](decisions/0001-parallel-work-limited-by-usage.md), [0002](decisions/0002-independent-review-is-the-acceptance-gate.md).

## 2026-10-17: risk tiers from the diff

To spend the human's attention by risk, each PR got a tier worked out from its diff, and the lead could merge a small set of low-risk PRs itself. The first tiers were drawn too narrowly. Over the following two weeks PRs queued for the human, six of them for 11 days, and of 25 tiered PRs only 3 were eligible for the lead to merge. The tiers were redrawn on 2026-10-31.

Decision record: [0003](decisions/0003-risk-tiers-from-the-diff-and-the-merge-gate.md).

## 2026-10-31: rejecting the daemon, and the two-gear model

A background "daemon" that would run agents through the backlog, gated on passing tests, was proposed and rejected. Measuring the queue showed the bottleneck was the rules on what agents could merge, not a shortage of agents doing work, so more supply would have joined a stuck queue. Its test-only gate would also have missed the defects review was catching: more than 40 in work that had passed its tests.

What replaced it was the model the factory still uses. The lead and an architect plan the phase (Gear 1); a delivery manager runs batches of tasks through a test author, a worker, CI and a reviewer (Gear 2). The tiers were redrawn so agents merge most work through a merge gate, and the files that define the checks became human-merged. Reversible decisions are made and recorded for confirmation, and the human's planned touch point became the milestone, with a working demo. The same day settled test-first development, cloud resources inside a limited scope, evaluations, pacing against usage limits rather than a hard stop, and a light loop for improving the method. The model shipped as one human-merged PR, whose four reviews taught much of the factory's practical advice.

Decision records: [0002](decisions/0002-independent-review-is-the-acceptance-gate.md), [0003](decisions/0003-risk-tiers-from-the-diff-and-the-merge-gate.md), [0004](decisions/0004-reject-the-two-gear-factory-daemon.md), [0005](decisions/0005-the-two-gear-model.md), [0006](decisions/0006-milestone-reviews-with-a-working-demo.md), [0007](decisions/0007-decide-and-record-reversible-decisions.md), [0008](decisions/0008-test-first-by-a-separate-test-author.md), [0009](decisions/0009-cloud-resources-in-a-limited-scope.md), [0010](decisions/0010-agents-run-evaluations.md), [0011](decisions/0011-phase-designs-and-milestone-reports-are-files.md), [0012](decisions/0012-fixed-batches-with-overlap-at-closing.md), [0013](decisions/0013-pace-against-usage-limits.md), [0014](decisions/0014-a-light-improvement-loop.md).

## 2026-11-01: the Phase Log and the cost of failure

The pilot batch and the first milestone showed what was missing. Decisions and friction were being lost between sessions, so the lead now keeps a curated Phase Log as it goes and writes the milestone report from it. Reviewers had no sense of stakes, so rare and cheap cases took four and five review rounds; each project now states its cost of failure in `CLAUDE.md`, confirmed at each milestone, and **Defect:** is reserved for failures that justify rework. The two-review limit had been passed twice with no decision, so it became firm.

The human's merges had overtaken agents twice, once mid-review and once with a comment unactioned, so human-merged PRs became drafts until agents are done, and the lead reads the owner's comments. The same day settled how the lead copes with a filling context (checkpoint and carry on, with a recovery hook after compaction), that no agent needs the method document in context, and that process steps are defaults the human can waive.

Decision records: [0015](decisions/0015-a-curated-phase-log.md), [0016](decisions/0016-cost-of-failure.md), [0017](decisions/0017-a-firm-review-limit.md), [0018](decisions/0018-tier-c-drafts-and-owner-comment-checks.md), [0019](decisions/0019-lead-context-checkpoint-and-compaction-hook.md), [0020](decisions/0020-briefs-are-complete-by-themselves.md), [0021](decisions/0021-process-steps-are-defaults.md).

## 2026-11-07: status checks and usage-based parallelism

Finished work was going unnoticed. The human merged three PRs and the lead didn't notice until told, because its only check was a single idle check after 45 minutes. Reviewed PRs with green CI waited up to an hour, because no one saw all the open PRs together. The lead now checks GitHub every 15 minutes while its session is open, finishes after three quiet checks, and uses a queue of every open PR's stage and age to prompt the delivery manager.

The fixed limit of three parallel tasks left usage allowance unused, so at the human's decision it now follows 5-hour usage: 10 tasks up to 50%, 5 above, none at 90%. A batch that the lead kept growing had run for over 2 hours with about 12 tasks, so batches became fixed when they start.

Decision records: [0001](decisions/0001-parallel-work-limited-by-usage.md), [0012](decisions/0012-fixed-batches-with-overlap-at-closing.md), [0022](decisions/0022-status-checks-and-the-pr-queue.md).

## 2026-11-15: batch ownership and overlap

Fixed batches ended the queue waits, but left a tail at the end of each batch, when only review, rework and merge remain and agents sat idle. Each delivery manager now works only on its own batch and moves through four stages (Building, Closing, Paused, Ended). When one reaches Closing, the next batch may start from tasks that share no files with it, with ownership set only by the lead's messages rather than shared state. At the same milestone, review notes that matter must be fixed before merge, and a rework that only adds tests needs no second review.

Decision records: [0012](decisions/0012-fixed-batches-with-overlap-at-closing.md), [0017](decisions/0017-a-firm-review-limit.md).

## 2026-11-29: extraction into this repo

The factory was extracted from the project it was built in, into this repo, as a Claude Code plugin called `gc-factory`. It was built by hand from the owner's brief, by one session, not by the factory itself. The method, the briefs, the skills and the scripts came across; the project-specific values moved into one config file per project, and the source project's dated decisions became the records in [`docs/decisions/`](decisions/). [The extraction map](EXTRACTION_MAP.md) says where each part landed.

Three things needed new design rather than extraction: a `backlog` tracking mode that keeps tasks in the repo; a merge gate that reads its rules from config on the default branch, since a branch could carry a looser copy; and protecting the plugin's own code now that it lives outside the project. The owner was not available, so these and the other extraction decisions were taken on the owner's behalf and listed for review.

This repo's own [`docs/AUTOMATION.md`](AUTOMATION.md) describes it as built by hand for now. It will adopt the factory once the plugin can install into its own repo.

Decision records: [0023](decisions/0023-config-in-factory-config-toml.md), [0024](decisions/0024-merge-gate-reads-rules-from-the-default-branch.md), [0025](decisions/0025-plugin-code-protected-outside-the-repo.md), [0026](decisions/0026-one-gc-factory-launcher.md), [0027](decisions/0027-hook-in-the-plugin-permissions-as-a-snippet.md), [0028](decisions/0028-architecture-rules-stay-in-claude-md.md), [0029](decisions/0029-milestone-reports-are-tier-c.md), [0030](decisions/0030-default-required-checks.md), [0031](decisions/0031-the-backlog-tracking-mode.md), [0032](decisions/0032-trust-the-configured-owner-login.md), [0033](decisions/0033-task-branch-names-in-both-modes.md).

## 2026-11-29: packaged as a plugin, and adopted here

The extracted factory became a Claude Code plugin, `gc-factory`: a manifest, the five agents and five skills, the compaction hook, and the `gc-factory` launcher on the agents' path. Two skills were added for projects: `factory-init`, which installs the convention through a deterministic `gc-factory init` and fills in the prose from the owner's answers, and `factory-doctor`, which checks a setup. A fresh empty repository went from `factory-init` to a healthy setup in each tracking mode, with one skill run plus the human's settings step.

Loading the plugin in a real session showed that `Write(...)` deny rules are never matched (only `Edit(...)` rules cover file-editing tools), so the settings snippet dropped them; and that a project's allow rules apply only once its folder is trusted, which `docs/ADOPTION.md` now says. The plugin was loaded with `--plugin-dir` rather than installed from a marketplace, because installing would have changed the owner's own Claude Code settings and a marketplace listing counts as publishing.

This repo then adopted the factory in `backlog` mode: `.factory/config.toml`, the method installed as `docs/AUTOMATION.md` with a "Project-specific" section saying the repo is still built by hand from the owner's brief, and the factory's sections in `CLAUDE.md`. The plugin's own scripts, briefs, skills and templates are Tier C here. The settings snippet waits for the owner.

## 2026-11-29: the first eval run

An eval suite was added for `claude plugin eval`: a small fixture project in `backlog` mode with five tasks carrying the traps the source project's reviewers caught, and seven cases, each run with the plugin and without it. The first run, one run per case, found both arms passing nearly everything, because the fixture's `CLAUDE.md` already carries the method; the plugin's agents were used only once the prompts asked for a hand-over; and delegating to them cost about 1.5 to 2 times the tokens. The full suite, at three runs per case, waits for the owner's agreement to its cost. Results are in [`evals/RESULTS.md`](../evals/RESULTS.md).

## 2026-11-30: the extraction accepted

The owner merged the four extraction PRs, which accepted the decisions taken on the owner's behalf during extraction ([0023](decisions/0023-config-in-factory-config-toml.md) to [0033](decisions/0033-task-branch-names-in-both-modes.md)); their records now say Accepted. The owner also installed `socat`, so the eval sandbox can grant a shell and the case showing that the test author's tests fail first can run with the full suite.

## 2026-11-30: uv, Ruff and pytest, and CI

The owner set a direction for the plugin: simple and opinionated, covering what most projects need rather than every case, with uv, Ruff and pytest as the default Python toolchain. This repo now follows it. `pyproject.toml` and `uv.lock` pin pytest and Ruff as development tools only, so the plugin itself still needs no install step, and a CI workflow runs `lint` and `test` on every PR, on Python 3.11. Those two checks are the ones the merge gate requires here. Ruff stays below 0.16 for now, because later versions turn on more rules by default; adopting them and the formatter is a separate change (T27). Making the same toolchain the plugin's default for projects is part of Phase 4.

## 2026-11-30: a simplicity review, and Phases 4 and 5

The owner asked for the plugin to be simple and opinionated: a working approach to what most projects need, not every case. A review measured each feature against that. Most of the plugin came from the first project, where each piece answered a real incident, and the review found the complexity in three places: the merge gate (half of all script and test code), the two tracking modes, and the lead's coordination instructions.

The owner decided:

- **Tasks are GitHub issues only, with no Project board.** Status is worked out from labels, branches and PRs instead of stored. Most of the "less setup" that the `backlog` mode offered came from avoiding the board, and sessions started by GitHub events, planned for Phase 5, can't see a status file on one machine. The `backlog` mode was the owner's own request in the extraction brief; this reverses it.
- **Usage pacing stays.** The review suggested a fixed number of tasks at once, to remove the one script that reads the Claude Code login token. The owner kept pacing, which follows the decision on the first project that the number of tasks should follow usage.
- **Every infrastructure file is Tier C.** Infrastructure as code stays part of the method, but the gate no longer reads Terraform diffs to let agents merge "safe" changes, and the rules name no cloud provider's resources.
- **Five smaller cuts:** one list of CI checks, which is stricter, because an unnamed failing check now blocks; the handoff note every three batches instead of a context counter that read an undocumented file; one delivery manager at a time instead of overlapping batches; no size or area labels, which nothing read; and two sections about the plugin itself moved out of the method document projects install.

The work is planned as two phases. Phase 4, "Simplify and set defaults", makes these cuts, then makes uv, Ruff and pytest the plugin's defaults with a CI workflow template, and tightens the permission rules so that agents have no route to merge except the gate. Phase 5, "Automate the loop", starts with an investigation of dynamic workflows and routines, because both features are new and may not fit; its tasks are planned from what it finds. The owner put the eval suite and the marketplace listing on hold. The suite's fixture uses the `backlog` mode, so it needs reworking before its next run.

Each reversal gets its decision record in the PR that implements it (records 0035 to 0039), so no record describes a rule the code doesn't yet follow.

## 2026-11-30: the factory builds this repo

When the owner asked to build Phase 4 with the factory, three rules stood in the way. The plugin's own code was Tier C here; this repo's copy of the method, itself Tier C, had to change with every change to the method's template; and a rule from the hand-built extraction said the owner merges every PR. Together they made every Phase 4 PR wait for the owner, on a project in development with a low cost of failure. The owner named the problem: the controls had outgrown the risk.

The factory now runs this repo from a pinned clone of the plugin. A change merged to `main` reaches no agent until the owner refreshes that copy, so the plugin's code needs no tier here, as decision record 0025 already said for every project ([0034](decisions/0034-this-repo-runs-from-a-pinned-plugin.md)). Refreshing the pin, with an upgrade PR that shows what changed in the gate, `usage` and the settings snippet, is the owner's control point. The limits that matter at every stage stay: merging only through the gate, the fixed Tier C list, trusting only the owner's login, and the rules on the login token and third-party content. Creating labels, milestones and issues became agent work. The six labels the gate uses were created on this repo.

## 2026-11-30: every infrastructure file is Tier C, and one list of CI checks

Two of the simplicity review's cuts are in the merge gate, and both make it stricter. The gate no longer reads Terraform diffs: every file matching `[tiers.infra] paths` is Tier C, so the owner merges every infrastructure change. The pattern rules had come from one project on one cloud, and a project on another provider would have got weaker protection without knowing it ([0036](decisions/0036-every-infrastructure-file-is-tier-c.md)). For CI, naming the required checks used to make the gate ignore every other check, even a failing one, and a second list covered checks that run only sometimes. Now the named checks must have run and passed, and every other check that reports must have passed too, so the second list is gone ([0037](decisions/0037-one-list-of-ci-checks.md)). The removed settings (`[tiers.infra] enabled` and `store_resources`, `[checks] conditional`) are refused rather than ignored, with a message that names each as removed and says to delete the line, so a project learns its config is out of date and knows how to fix it before `gc-factory upgrade` will run. This repo's own config drops `enabled` and `conditional` in the upgrade PR at the next pin refresh.

## 2026-12-01: task status is worked out, not stored

The first cut from the simplicity review. A task's status used to be stored, on a GitHub Project board or in a file on one machine, and agents moved the card at each step. Now `gc-factory board show` works it out on every call from what GitHub already holds: whether the task is closed, its labels and dependencies, whether a `task-<ID>-*` branch is pushed, and the `tier queue` stage of the PR that closes it. The board, its config section, the `project` token scope, the scripts' GraphQL calls and the eleven card-moving steps in the briefs and skills are gone, and a status can no longer go stale because an agent skipped a step ([0035](decisions/0035-tasks-are-issues-with-status-worked-out.md)). In both tracking modes, closing a task is enough to make it Done and its dependants Ready, with nothing run after the merge. Record 0035 supersedes record 0031, the `backlog` mode, whose per-machine status file is gone; the rest of that mode keeps working until T29 removes it. A config that still has the board's `[github]` section is refused with a message to delete it, as T30's removed keys are. This repo's own copy of the method, `CLAUDE.md` and config still describe the board until the next pin refresh, as record 0034 allows, and the upgrade PR then drops the section.

The change went as one PR over the size limit, by the owner's one-off waiver. Every way of splitting it left `main` with a removed command that briefs still called, or a mode with nothing to move its tasks to Ready, which broke the rule that a rule changes in one PR across all its homes; and every part was Tier C anyway.

## 2026-12-01: the merge gate reads every CI result

Record 0037 said every check reported on a PR's head commit must have passed, but the gate read only the first 100 check runs and no commit statuses, the older way some CI services, deployment previews and coverage tools post a result. A failing status, or a failing check run after the hundredth, didn't block a merge. Now `gc-factory tier merge` and `gc-factory tier queue` read every page of check runs and every commit status, named by its context, and judge them alike; a name reported both ways counts as the worse of the two. No new decision record, because this makes the gate do what record 0037 already says. The cost falls on projects with an optional tool that posts a failing or pending status, a coverage report say: their merges are blocked until the tool passes or stops posting. `docs/CONFIGURATION.md` says so, and its advice on jobs that report `skipped` now says to put them in a workflow that runs only on pushes to the default branch or on a schedule, because a workflow run by any push also runs on the PR's branch.

## 2026-12-01: this repo's tasks are GitHub issues

The owner chose GitHub issues as the plugin's only way of tracking tasks, and this repo now uses it, as the plugin's first project. Now that task status is worked out from GitHub, the move needed only labels, one milestone for each phase, and an issue for each open task. The thirteen open tasks in `docs/BACKLOG.md` became issues 22 to 34, each ending with a line naming its old ID (`Was T29 in docs/BACKLOG.md`), and the file is deleted; done and dropped tasks stay in git history. The plan and the other documents name the issue numbers.

One task needed care. `gc-factory board show` listed T25 as done, because PR 12 named it after a closing keyword and its merge commit says "Closes T25". Its status in the file was `blocked` (on hold with the full eval run), so it is an open issue labelled `blocked`. The nine tasks that were merged but still said `agent-ready` in the file (T26, T28, T30, T35, T36, T39, T41, T42 and T45) had their work on `main`, so they were left out. Closing keywords stay in the PR header line only, because GitHub closes any issue named after a keyword anywhere in a PR body and the merge copies every such phrase into the commit message, so a stray mention in prose now closes a real issue ([REVIEW.md](REVIEW.md)). The lead's Phase 4 log was moved too: issue 36, "Phase 4 log", has the summary as its body and each of the twenty notes as a comment, so `gc-factory log show --phase 4` reads it; the `factory-log` branch keeps the original file as the record. The four issue forms `factory-init` installs in `github` mode were added under `.github/ISSUE_TEMPLATE/`. Removing the `backlog` mode from the plugin follows in issue 27.

## 2026-12-01: the default infrastructure paths

Since record 0036 every file matching `[tiers.infra] paths` is Tier C, so the list decides which changes the owner merges. The default was missing Terraform's JSON variables file, `*.tfvars.json`, so a change to one went through as Tier A or B; it is now in the list, which is `infra/*`, `*.tf`, `*.tf.json`, `*.tfvars` and `*.tfvars.json`. Other tools (OpenTofu, Terragrunt, Packer, Bicep, Pulumi, CDK, CloudFormation) stay out of the default. The owner named Terraform and an `infra/` folder, the gate matches names only, and patterns for every tool would make files Tier C in projects that don't use them, such as any `*.yaml` or `*.ts` a tool might read. A project that uses another tool adds its files to its own `paths`, and `docs/CONFIGURATION.md` now says so, with an example. The config template no longer copies the list: a copied default went stale in every project when the plugin's changed, so a new project now follows the plugin's default, and the template's comment points to `gc-factory config get tiers.infra.paths`. Existing projects' configs are not changed. Record 0009's status line now says which part of it record 0036 superseded.

## 2026-12-01: task status and the PR queue count only the owner's account

Working out each task's status from GitHub (record 0035) left a gap in the rule that agents act only on what the owner's account wrote ([0032](decisions/0032-trust-the-configured-owner-login.md)). `gc-factory board show` and `gc-factory tier queue` read every open PR, whoever opened it. On a public repo, anyone could open a PR whose body said `Closes #12` and move task 12 out of Ready, so agents never picked it up, and the queue listed that stranger's PR for the lead to hand to a delivery manager, as if it were the factory's own. The board also listed other accounts' issues with their titles, and the lead's session summary printed every open PR's title. The merge gate already refused a PR from a fork, so nothing could merge, but agents could have read and acted on a stranger's text.

Now an open PR counts only when the owner's account opened it; agents open PRs as that account, so every factory PR still counts. `tier queue` ends with one line naming the other PRs by number, marked as not the owner's, with none of their text, and the lead's summary only counts them. The board lists only the owner's issues. A `Depends on #N` is done when #N is the owner's closed issue or a merged PR, whoever opened it, because only an account with write access can merge; another account's issue never counts, even closed, because whoever opens an issue can close it, and the board says so on standard error by number. A pushed branch, and a merged PR's `Closes T<n>` in `backlog` mode, still count whoever made them, for the same reason. Both commands stop when no owner login is configured, rather than counting everyone or no one. The Phase Log issue, which carries no label, is known by its title (`Phase <n> log`) and is no longer listed as a task by `board show` or `gc-factory task list`.

## 2026-12-01: the repository is its own plugin marketplace

The owner wanted to install the plugin rather than load it from a local clone with `--plugin-dir` each session. `.claude-plugin/marketplace.json` now lists the plugin, with the repository root as its source, so `/plugin install gc-factory --marketplace 4OH4/gc-factory` installs it. `README.md` and `docs/ADOPTION.md` give that as the install step, with the two-step form for older Claude Code and `--plugin-dir` for trying a local clone. A project that installs from the marketplace gets whatever is on `main`, so pinning a version for the merge gate (ADOPTION, step 1) still applies. Publishing the plugin in any other marketplace is a separate decision for the owner. The owner asked for this as a direct commit to `main`, outside the PR route.

## 2026-12-01: infrastructure defaults gain template files, the provider lock is Tier B, and factory-init asks about other tools

Review of the infrastructure rule found three gaps. Terraform's template files (`*.tftpl`, read by `templatefile()`) often hold access policies or start-up scripts, but sat outside the default list, so one outside `infra/` could merge without the owner; they are now in it, so the default covers `infra/`, `*.tf`, `*.tf.json`, `*.tfvars`, `*.tfvars.json` and `*.tftpl`. Terraform's provider lock file, `.terraform.lock.hcl`, pins provider versions like any dependency lock but matched no rule; it is now in the default Tier B list, in the config template's copy of that list, and in the default `[size] generated` list, so a lock-file change is not counted towards the size limit. It is Tier B rather than Tier C because a provider upgrade is a dependency change, and holding every routine upgrade for the owner would cost more than it protects.

The default stays limited to Terraform and `infra/`, as the owner set it. Instead, `factory-init` now asks whether the project uses another infrastructure tool and, if so, writes that tool's patterns into the project's `[tiers.infra] paths` beside the default entries; otherwise it leaves the section out. A `gc-factory doctor` check was not chosen, because it needs a list of other tools' file names kept current in the plugin. Section 9 of the method and the config template no longer say that `config get tiers.infra.paths` prints the default: it prints the list in force. `docs/CONFIGURATION.md` says that files Terraform reads with `file()` belong under `infra/` or in the list, since a name can't show it.

## 2026-12-01: no route to merge except the gate

The settings snippet denied `gh pr merge`, but it allowed any `gh api` call on the repository, and that reaches GitHub's REST merge endpoint. So "merge only through `gc-factory tier merge`" was a rule agents followed, with nothing behind it. The broad rule was there for the lead's status check (merged PRs, new comments and reviews, open PRs' merge state), the delivery manager's merge-state reads, and removing `triage` from strangers' requests. Those now go through `gc-factory`: a new `gc-factory status --since <time>` prints what the status check needs, and `gc-factory task triage` removes the label itself. `status` lists merged and open PRs only when the owner's account opened them, numbers or counts the rest, and prints the owner's comments by first line only, so it carries none of another account's text.

The snippet now allows no `gh api` or `gh project` command (the two `gh project` rules had been unused since the Project board went), and denies any `gh api` call that names a merge. Claude Code 2.1.333, read from the text it ships because agents make no outbound requests, supports wildcard rules that match a `*` anywhere, so the deny catches the endpoint whatever order the arguments come in. Its hard-deny rules are for auto mode's classifier and can't be set in a project's settings, so they aren't used. Deny rules still match only a command's text, so they back up the rule rather than replace it; `docs/CONFIGURATION.md` names each deny rule's kind and what gets past.

Reading the rules that way showed that the snippet's task branch push rules never worked. A rule ending `:*` matches only up to a whole word, so `Bash(git push origin task-:*)` never matched `git push origin task-31-x`, and every push prompted; `Bash(git archive --output=:*)` had the same fault. The allow rules are now wildcards (`Bash(git push origin task-*)`), with a new one for deleting a task branch. A wildcard also matches `git push origin task-31-x:main`, which pushes a task branch onto the default branch, so new deny rules refuse a push whose refspec targets the default branch or that names it as a word, and any colon, second word or shell pattern after an allowed task branch; `git archive --remote` is denied, because it can run a command. The tests now read each rule as Claude Code 2.1.333 does and check every allowed push form both ways. Branch protection on the default branch, as a layer behind these rules, is in `docs/DEFERRED_WORK.md`: the owner chose to rely on the rules for now, because agents act as the owner's account, so only a setting with no bypass would hold them, and it would stop the owner pushing too.

## 2026-12-01: the `backlog` tracking mode is removed

The owner chose GitHub issues as the only way to track tasks, and once status was worked out from GitHub ([0035](decisions/0035-tasks-are-issues-with-status-worked-out.md)) the second mode, with tasks in `docs/BACKLOG.md` and the Phase Log on a `factory-log` branch, had no reason left. Every task, status and log command carried a version for each mode, and nine briefs and skills said which mode a step was for. Now the scripts, briefs, method and documents describe issues alone, and `factory-init` asks no tracking question.

There is no migration, because no project uses the plugin yet: a config that still has `[project] tracking` or `[docs] backlog` is refused with a message that says to delete the line ([0038](decisions/0038-tasks-are-always-github-issues.md)). The eval suite's fixture was left in `backlog` mode, so the suite needs reworking before its next run. This repo's own config, `CLAUDE.md` and method copy change at the next pin refresh. The deferred "no GitHub at all" mode left the deferred list, since its starting point is gone.

## 2026-12-01: no size or area labels, a shorter method document, and issue forms checked by `doctor`

The architect labelled each issue with a size and an area, but nothing in the plugin read them; they only let a person filter issues on GitHub. The owner decided to drop them. `bootstrap` no longer creates `size:` or `area:` labels, the architect no longer applies them, and the issue forms lose their Area dropdown (the size stays as a field in the task text). `[project] areas` is removed, and a config that still sets it is refused with a message that says to delete the line. `gc-factory init` has no `--areas` option.

The method document every project installs also lost two parts that describe the plugin, not the project: the open question about the lead's context (old section 16) and the compaction hook's internals (old Appendix A). They now live in the plugin's `docs/LEAD_CONTEXT.md`, and the Learnings section stays.

`doctor` now checks the four issue forms: it warns for a missing one and fails for one with an unfilled placeholder, because GitHub rejects such a form and a project had been reported healthy with two of them broken (PR #35).

## 2026-12-01: what the settings' deny rules can't stop

PR #49's second review found that allowed commands that run other commands, such as `git rebase -x` or a test an agent writes and runs, can still reach `main`, whatever the deny rules say. The owner merged PR #49 accepting that at the development stage, with branch protection on the default branch deferred (PR #54, `docs/DEFERRED_WORK.md`). The plan (NFR-4), the architecture, the method's section 9 and section 11, and the configuration reference now say what the deny rules stop and what gets past them.

`doctor` now checks every deny rule of the current settings snippet, not a fixed three. A project that had applied the snippet before PR #49 kept the route that pushes a task branch onto the default branch (`git push origin task-x:main`), and doctor reported the settings as applied. The owner now re-applies the snippet after any pin refresh that changes it.

## 2026-12-01: a `merge-now` label on every PR the owner can merge now

The owner learned that a Tier C PR was ready only when the lead said so in the chat, so a ready PR could sit unnoticed, and with several waiting the owner had to work out which could go first. A `merge-now` label now marks each open PR the owner can merge right away: agents are done with it (stage `awaiting-owner`) and every PR in its "Merge after" field is merged. One GitHub filter on the label shows them, and they can be merged in any order. A number in "Merge after" that isn't a merged PR keeps the label off.

A script owns the label, not agents: `gc-factory tier queue --label` adds and removes it, run by the lead's status check and by the delivery manager. An agent setting it by hand could leave it on a PR that has since gone back to draft, which is the staleness the label exists to remove. The limit is that it updates only while a lead session or delivery manager runs. `bootstrap` creates the label.

## 2026-12-01: this repo adopts Ruff's current defaults and formatter

Ruff 0.17 flags more than 0.15 did, and the code had never been formatted, so this repo's lint was pinned to an old release. It now pins Ruff 0.17, uses Ruff's default rules and default formatter settings with no overrides, and CI runs `ruff format --check` beside `ruff check`. The reformat and the lint fixes were kept in separate commits from the upgrade, so the formatting-only commit can be skipped when reading the history. The plugin's Python defaults for projects (task 30) follow what this repo settled on.

## 2026-12-01: factory-init will set up branch protection, with the admin bypass as each project's choice

Branch protection on the default branch had been deferred on PR #49, on the reasoning that it was only worth turning on with no bypass: agents act as the owner's account, an admin, so any admin bypass covers them too. The owner then asked for `factory-init` to set up GitHub for every project, with branch protection and GitHub's automatic deletion of merged branches, and chose to allow an admin bypass, knowing agents get it too, so the owner can still push to the default branch directly. Record [0039](decisions/0039-branch-protection-with-an-admin-bypass.md) settles the design, and task 70 builds it in Phase 4: a `gc-factory protect` command applies a repository ruleset named `gc-factory` (a pull request with 0 approvals, no force pushes, no deletion) and the deletion setting, `factory-init` runs it once the owner agrees, and `factory-doctor` checks both. The bypass is a per-project setting, `[branch_protection] admin_bypass`; a missing key means no bypass, so it never loosens anything, and `factory-init` proposes the bypass and writes the answer. The command can only create or tighten the ruleset, and reads the setting from the default branch, so agents have no way to loosen it. A ruleset was chosen over classic branch protection because rulesets layer, so adding one can't weaken protection a project already has.

With the bypass, the ruleset holds every account except admins, and the settings snippet's deny rules remain the control on agents. So the deferred entry became "Branch protection with no bypass for agents", due when agents get an account of their own without admin rights, since the same ruleset would then hold them. `docs/phases/phase-4.md` now holds the design for the rest of the phase, and the plan's Phase 4 exit criterion and demo include the new settings. The reviewers' last follow-ups went into task 71, into issues 22 and 24, or were dropped as cheap.
