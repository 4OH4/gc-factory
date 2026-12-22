# Project narrative

The major stages in the factory's life: what changed, when and why. This is the one place for history. Every other document, except the decision records in [`docs/decisions/`](decisions/), describes the factory as it is now.

Add an entry when something major changes, as a new file `docs/narrative/<YYYY-MM-DD>-<slug>.md` holding one entry exactly as it will read here: a `## <date>: <title>` heading, then what changed and why, linking its decision record. The agent that makes the change adds the file in the same PR, so parallel PRs never edit the same file. At each milestone the lead runs `gc-factory narrative fold`, which appends the files to this document in name order and deletes them. Between milestones, the newest entries are in `docs/narrative/`.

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

## 2026-12-01: uv, Ruff and pytest as the plugin's defaults

`factory-init` asked for every command and shipped no CI, so the merge gate's "CI must pass" check depended on whatever CI a project happened to have. For a Python project or an empty repository, `gc-factory init` now fills in this repo's own toolchain (uv, Ruff, pytest), installs a CI workflow whose `lint` and `test` jobs match it, and, only when it writes that workflow itself, names those checks in `[checks] required`. The template config still leaves `required` empty, as record [0030](decisions/0030-default-required-checks.md) says: a project that already has a `ci.yml` keeps it and gets no required names, because init cannot know what that file reports. The workflow sets no Python version, so uv picks one that meets the project's `requires-python`. The settings snippet allows `uv sync`, `uv run pytest` and `uv run ruff` by name, never bare `uv run`, which would allow any command. A repository counts as empty only if it holds nothing but a README, a licence and `.gitignore`-style files; any other file, such as another language's build file, opts the project out of all of this, and it is asked for its commands as before.

## 2026-12-01: factory-init will set up branch protection, with the admin bypass as each project's choice

Branch protection on the default branch had been deferred on PR #49, on the reasoning that it was only worth turning on with no bypass: agents act as the owner's account, an admin, so any admin bypass covers them too. The owner then asked for `factory-init` to set up GitHub for every project, with branch protection and GitHub's automatic deletion of merged branches, and chose to allow an admin bypass, knowing agents get it too, so the owner can still push to the default branch directly. Record [0039](decisions/0039-branch-protection-with-an-admin-bypass.md) settles the design, and task 70 builds it in Phase 4: a `gc-factory protect` command applies a repository ruleset named `gc-factory` (a pull request with 0 approvals, no force pushes, no deletion) and the deletion setting, `factory-init` runs it once the owner agrees, and `factory-doctor` checks both. The bypass is a per-project setting, `[branch_protection] admin_bypass`, true, false or unset; unset means no bypass, so a missing key never loosens anything, and a value records that the owner chose protection. `factory-init` proposes protection with the bypass and writes the section only when the owner chooses it; an existing project records its choice in a config PR the owner merges, and this repo does the same after task 70 merges, because the pinned copy refuses a key it doesn't know. Applying is the owner's step: without `--dry-run`, the command refuses while the choice is unset on the default branch. It can only create or tighten the ruleset, keeps no bypass actor but the admin role, and reads the setting from the default branch, so it gives agents no way to loosen the protection. Agents acting as the admin account can still reach the rulesets API through the routes accepted on PR #49; once the choice is recorded, `doctor` fails on a missing or weakened ruleset, which shows such a change but doesn't stop it. A ruleset was chosen over classic branch protection because rulesets layer, so adding one can't weaken protection a project already has.

With the bypass, the ruleset holds every account except admins, and the settings snippet's deny rules remain the control on agents. So the deferred entry became "Branch protection with no bypass for agents", due when agents get an account of their own without admin rights, since the same ruleset would then hold them. `docs/phases/phase-4.md` now holds the design for the rest of the phase, and the plan's Phase 4 exit criterion and demo include the new settings. The reviewers' last follow-ups went into task 71, into issues 22 and 24, or were dropped as cheap.

## 2026-12-01: agents push task branches in the allowed forms, and the owner holds the auto-mode exception

Auto mode's classifier refused eight of the agents' task-branch pushes in Phase 4, and each waited for the owner to push by hand. The briefs wrote pushes as `timeout 120 git push ...`, a form the settings snippet's allow rules were expected to match once Claude Code dropped the prefix, and a delivery manager saw that form refused where a plain push went through. Claude Code's documentation says allow rules resolve before the classifier, so the cause is unknown, and the change covers both sides: the plain push forms the allow rules' side, and an auto-mode exception the classifier's. The briefs now write each push in one of the snippet's four task-branch forms, with no prefix, and a test checks every push in the briefs, skills and method template against the rendered snippet. The Bash tool's own two-minute limit stops a hanging push.

The classifier's exceptions are read only from the user's own settings, never from a project or a plugin, so the plugin can't ship one. It keeps the wording in `gc-factory automode`, which prints the fragment and reports whether `~/.claude/settings.json` has it; `factory-init` adds it there only on the owner's yes, and `doctor` warns when it is missing. The entry leaves out the default branch (also as a refspec target), pushes that don't name their task branch (such as `git push origin HEAD`, which on the default branch pushes it without naming it), other force pushes, and settings, rulesets, protection and Claude Code's permission settings. No command writes the file, because every agent can run `gc-factory`, and a command that wrote it would let agents widen their own limits (`CLAUDE.md` rule 5).

## 2026-12-01: the merge gate reads its rules only from GitHub's default branch

Record [0024](decisions/0024-merge-gate-reads-rules-from-the-default-branch.md) says the gate judges every PR by the rules on the default branch, but the code could be made to judge by an agent's own copy. It took the branch's name from the working tree's `[project] default_branch`, and fell back to the working tree's config whenever reading that branch failed, for any reason. An agent that named a branch that doesn't exist (`default_branch = "nope"`) in its uncommitted config, and loosened the rules there, had its PR judged and merged under those rules; a failed fetch or a clone with no copy of the branch did the same. The gate now asks GitHub for the default branch's name, for the `origin` remote's repository, fetches that branch with a fetch that must succeed in time, and reads the full remote-tracking ref with the checkout's replace refs ignored (`git --no-replace-objects`, with `core.useReplaceRefs` set to false so the checkout's own setting can't turn them back on), so neither a moved ref, a local branch named `origin/main`, nor a `git replace` of the branch's commit or config file decides. The review found the replace-ref route after the rest was closed: a replace ref changes what a commit id reads as in that one checkout, and the forced fetch leaves it alone. It falls back to the working tree only when the branch resolves to a commit with no config, as for a new repository's first PRs. Anything else it can't read stops `gc-factory tier`, `board show`, `status` and `config show --gate` with a one-line error, so these commands no longer work offline. The read is two shared functions in `config.py`, which `gc-factory protect` (task 70) reuses.

## 2026-12-01: branch protection moves to Phase 5

The Phase 4 design had put task 70, `gc-factory protect` with branch protection and the deletion of merged branches, into Phase 4's exit criterion and demo. The owner moved it to Phase 5 as that phase's first task, so that Phase 4 could close once the uv defaults (PR #74) and the last review lessons (PR #76) merged. The reasons: the task is high risk, its GitHub API details stay untested until the owner's first run, and a new control on what agents can merge shouldn't be rushed to close a phase. Record [0039](decisions/0039-branch-protection-with-an-admin-bypass.md) stands unchanged, and the design of task 70 stays in `docs/phases/phase-4.md`. The plan's Phase 4 exit criterion and demo no longer include the GitHub settings, and Phase 5's epics start with them. Until task 70 merges, this repo's `main` stays unprotected, with the settings snippet's deny rules as the only control on agents' pushes, as the owner accepted on PR #49.

## 2026-12-01: issue 28 on hold

The owner put issue 28 on hold, labelled `blocked`. It held two of the simplicity review's cuts: one delivery manager at a time instead of overlapping batches, and the handoff note every three batches instead of the context counter. Both stay as they are, overlap and counter included, until the owner releases it. It isn't in progress and has no PR, and it carries forward from Phase 4.

## 2026-12-01: two hotfixes join Phase 4

At the owner's request, two tasks joined Phase 4 as hotfixes, and both have merged: task 79 (PR #82), the merge gate reading its rules only from GitHub's default branch, after PR #76's reviewer found that it could judge a PR by the working tree's copy; and task 77 (PR #81), task-branch pushes by default, after the auto-mode classifier refused agents' pushes through the phase. Each PR's own entry describes its design. Task 70 now depends on both: it reuses task 79's read of the default branch, and shares files with task 77, which goes first. Task 78 follows task 70 in Phase 5. By the owner's exception to one delivery manager at a time, task 77 runs as a second batch beside task 79's.

## 2026-12-01: the lead can resume after the weekly usage reset, when the owner turns it on

Record [0013](decisions/0013-pace-against-usage-limits.md) made the weekly usage limit the owner's: after a weekly pause the lead waited for the owner's word, even once the allowance had reset. The owner wants to alpha-test the plugin on a new, low-risk project with no oversight, where that wait would leave the project idle for days. A new setting, `[limits] weekly_resume` (false by default), lets the lead schedule a check for just after the weekly reset and resume the paused batch, as it does after a 5-hour pause. The key sits in fixed Tier C config, so only the owner turns it on. `gc-factory usage` prints which case applies, reading the key from the default branch as the merge gate does, so an uncommitted edit or a checked-out branch can't turn it on either (until a new repository's default branch has a config file, it falls back to the working tree's, as the gate does), and a failed read means the lead waits. `doctor`, `factory-init` and the milestone report know about it as the first of the autonomy settings. See [0040](decisions/0040-resume-after-the-weekly-reset.md).

## 2026-12-01: milestone sign-off can be turned off

Records [0006](decisions/0006-milestone-reviews-with-a-working-demo.md) and [0029](decisions/0029-milestone-reports-are-tier-c.md) made every phase wait until the owner merged its milestone report, and [0016](decisions/0016-cost-of-failure.md) had that merge confirm the cost of failure. For the owner's alpha test on a new, low-risk project with no oversight, that wait would leave the project idle at every milestone. A second autonomy setting, `[milestones] sign_off` (`"owner"` by default, or `"none"`), moves the reports folder to Tier B when it is `"none"`: the lead merges the report through the gate after the independent review, with a `Confirm later` entry, and starts the next phase. The report's Tier C parts, the cost of failure in `CLAUDE.md` and the method notes in `docs/AUTOMATION.md`, go to the owner in a separate PR that blocks nothing. Every other Tier C path, `needs-human` and the stop-the-line list are unchanged, and the key sits in the fixed Tier C config read from the default branch. See [0041](decisions/0041-milestone-sign-off-can-be-turned-off.md).

## 2026-12-01: early-project tiers release check configuration to agents, but not CI

Record [0003](decisions/0003-risk-tiers-from-the-diff-and-the-merge-gate.md) sends every change to the files that define the checks, `.gitignore`, `Dockerfile` and the CI workflows to the owner. Early in a new project these change often and matter little, and for the owner's unattended alpha test each would wait. The third autonomy setting, `[tiers] early_project` (off by default), makes the check configuration, `.gitignore`, `Dockerfile` and `.dockerignore` Tier B, with reasons that name the setting, so agents merge them after the independent review with a `Confirm later` entry, and the reviewer checks each for a weakened check. Task 85 asked for the CI workflows other than the Claude Code Action's to be released too, and the first version of PR #87 did that, with a reviewer rule sending workflow changes that use secrets or write access to the owner. Its review showed that a released workflow can read every repository secret and ask for write access, so one an agent merged could push, or merge a Tier C PR through the API, around the merge gate, and that branch protection with no required approvals would not stop the merge. The owner kept every workflow Tier C, which made the reviewer rule unnecessary. The rest of `.github/`, the factory's own files, infrastructure and every entry a project added to `[tiers] tier_c` stay Tier C too, and every milestone report reminds the owner to turn the setting off as the project matures. See [0042](decisions/0042-early-project-tiers.md).

## 2026-12-01: three autonomy settings join Phase 4

For an alpha test on a new, low-risk project with no oversight, the owner asked for two switches: milestone sign-off that can be turned off, and tiers that let agents merge a new project's setup files. The lead added a third, resuming after the weekly usage reset, and proposed keeping every switch in `.factory/config.toml`, which is fixed Tier C and which the gate reads from the default branch, so that only the owner can turn one on. The owner had all three built before Phase 5 and before the Phase 4 report merged, an exception to building waiting for sign-off, so that the alpha test need not wait for the phase to close, and had tasks 84 and 85 built on task 83's branch before it merged, to save time. The owner first released the CI workflows under early-project tiers, against the lead's recommendation, and then kept them Tier C after PR #87's review, as the entry above says. The three entries above describe each setting's design. This repo keeps all three at their defaults.

## 2026-12-01: Phase 4 closes

Phase 4 removed the machinery the plugin brought from its first project that most projects don't need: tasks are GitHub issues with status worked out from GitHub, there is one tracking mode, every infrastructure file is Tier C, agents have no direct route to merge except the gate, and `factory-init` sets up uv, Ruff and pytest with CI for a new Python project. Agents merged 26 of the 33 PRs that changed the plugin, one short of the target of 80%. None was reverted, but 4 needed a later fix to their behaviour, over the target of 1 in 10. At the owner's request, the phase also gained three autonomy settings, off by default, for an alpha test on a new project with no oversight. The [milestone report](milestones/phase-4.md) has the measures and the decisions to confirm.

Two costs stood out, and neither was review. Claude Code's auto-mode classifier refused ten agent pushes to task branches, some in forms the settings allow, and each waited for the owner to push by hand; the hotfix in task 77 (PR #81) addresses it. And the size limit had to be waived three times, for two removals and a reformat that couldn't be split without breaking `main`, which is proposed as a process change for Phase 5. The two hotfixes the owner added at the end (PR #81 and PR #82) and the autonomy settings (PRs #86 and #87) merged before the report. The method's version stayed at 0.1.0 through the phase's two pin refreshes, so the report proposes raising it to 0.2.0 and adding a line to `CLAUDE.md` "Checks": a PR that changes `templates/docs/AUTOMATION.md` raises the method version. The statement of the cost of failure for Phase 4B and Phase 5 names the alpha-test project, which runs the installed plugin, beside this repo, which runs a pinned copy, and adds one thing that matters: a session started by a GitHub event, a schedule or a workflow script that acts on another account's text, or holds a token that can push to `main` or merge other than through the gate.

## 2026-12-05: a guide for analysing a project the factory has built

The factory has now run several hundred PRs on a live project, and the owner wants to review how it did there and draw out learnings for the plugin. The aim is to make that a repeatable review that can be done again on other projects, without overfitting to one project's specifics or edge cases. The milestone process review (record [0014](decisions/0014-a-light-improvement-loop.md)) works inside one project, one phase at a time, so it doesn't cover this. [`FACTORY_ANALYSIS.md`](FACTORY_ANALYSIS.md) sets out the questions every review answers, five tests a learning must pass (it recurs, it's stated about a class of change, its cause is the factory rather than the project, it goes on the lowest rung that solves it, it beats doing nothing), a check of each learning against the factory's goals, and the shape of the report. It judges the factory on the project it ran on and doesn't compare projects: the owner wants to know how well the plugin worked there, and the test of cause, not a second project, is the guard against overfitting. The owner chose a document over a skill, kept it light, and made it freestanding so it can be copied into another repository and used to prompt Claude there. A report is written to `docs/` in the repository where the analysis starts, and the user decides whether it is committed; if that repository is public and isn't the project's own, the session asks where to write it, so a private project's details don't reach this public repo. The guide will be tested on a project next and changed from what that run teaches.

## 2026-12-05: Phase 4B, lessons from the first project

The first analysis with `FACTORY_ANALYSIS.md` looked at the first alpha-test project, which ran the factory for several days with every autonomy setting on. Agents merged almost all of its PRs and none was reverted, but four frictions came from the plugin's own defaults. CI on GitHub Actions for every push used up the account's included minutes within days and stopped every merge, while the same checks had already run locally. Agents' worktrees were left behind every session for the owner to clear by hand. Agents a delivery manager starts run in the foreground, whatever the brief asks, so one long task stalls the batch. And every PR's narrative entry collided with every other's.

The owner decided the changes the same day, and they form Phase 4B, before Phase 5 automates the delivery manager's loop. Where checks run becomes a setup choice, with local checks and a nightly GitHub run as the recommended default, because running the same checks locally and on GitHub for every PR is duplicate work; the gate trusts a local result only when it was tested against the default branch's current tip, and agents may not post commit statuses. Every new option goes first to a setup question and a command, not into briefs that agents read on every dispatch, and each role's word count is committed so growth shows in the diff. A change to a setting the owner chose becomes a question in its own PR, because a setting change bundled into a larger PR was merged without the owner meaning to.

The owner also kept the overlap between batches, with up to two delivery managers, as the default, and made it a setup choice with overlapping phases as the opt-in. That reverses the 2026-11-30 decision to run one delivery manager at a time, which #28 was to build; #28 now only removes the context counter. #28 stays on hold at the owner's request, so the setup choice for parallel work (#107), which follows it, waits too.

The phase keeps the name "Phase 4B", by the owner's choice, rather than becoming Phase 5 and renumbering the rest. The scripts read only whole-number phase names, so after Phase 4 was marked done `gc-factory phase` would have printed 5 and the lead would have started on Phase 5. The phase's first task (#114) teaches the scripts a name with one letter, ordered between the whole numbers, and it merges before the Phase 4 report; every other task in the phase waits for it. Two tasks joined from Phase 5, GitHub settings (#70) and `factory-init` on an existing project (#78), because the new CI templates and setup question build on them and the phase couldn't finish without them. So did the register of the plugin's assumptions about Claude Code, GitHub and the Anthropic account (#94), which came out of the same analysis. Requirement NFR-5 now says when a setup choice earns its place: where common projects differ in what a fixed way would cost them or risk, with one recommended default. The phase's design is [`phases/phase-4B.md`](phases/phase-4B.md).

## 2026-12-05: Phase 4B design corrected after the reviews of its first two PRs

The reviews of the design (PR #112) and of its first task (PR #116) found that the design file gave the owner a wrong picture of the phase. It listed four tasks the owner must merge. Worked out from the tier rules (the fixed Tier C list, the human-owned documents and the `needs-human` label), the list is ten of the phase's open tasks: #70, #94, #95, #97, #98, #99, #104, #106, #110 and #113, plus #108 if its result needs a PR. The design now derives that list from the tier rules, so it can be checked again as tasks change.

Two other corrections follow. Task #70 (GitHub settings) now waits for #106 through a dependency, because the two change four of the same code files and would conflict if run in the same batch; the board now shows the order the batches need. Task #96 is marked high risk, with Opus for its worker and reviewer, because it widens what the merge gate accepts. The design also lists every file that two tasks change, and says #114 was built during PR #80's sign-off on the owner's word. The reviews' three new failure patterns went into `docs/REVIEW.md`.

## 2026-12-05: Agents leave their worktrees clean, and the owner gets one command for leftovers

On the first alpha-test project, agents' worktrees piled up every session because each held an uncommitted PR-description draft or an abandoned conflict fix, and the tidy step never forces a removal. One left a branch mid-rebase, which kept a Tier C change from the owner overnight. The worker brief had told workers to keep scratch files under their worktree, which left it dirty for ever, and nothing checked the tree when an agent finished.

A new plugin hook, `gc-factory hook clean-tree`, now runs when a factory agent is about to report or stop. If its worktree has uncommitted or untracked files, or a rebase, merge or cherry-pick in progress, it sends the agent back once with the one instruction that applies; a second attempt always goes through, and any error lets the agent finish. A hook was chosen over a sentence in every brief because it adds no words to any dispatch and acts every time. The worker brief no longer allows scratch files in the worktree, and the test-author brief's request to leave it clean is gone. For what is still left, for example after a usage cut-off, `lead start` and `lead finish` print one command for the owner that removes the leftovers whose committed work is already merged. The tidy step itself still never forces, as the owner decided.

## 2026-12-05: the merge gate accepts the common wordings of its three free-text fields

On the first alpha-test project the merge gate refused ordinary wording four times for a `**Confirm later:**` entry written on the lines below its marker, refused a `Checks done:` line whose "skipped" described the tests' own output, and kept a Tier C PR's `merge-now` label off without a word because its "Merge after" field named task numbers (task #96). The gate now reads an entry below a marker that stands alone on its line, refuses "skipped" only in the same clause as a check's name ("mutation was deliberately skipped", but not "red 8 GPU tests skipped"), and quotes the refused text with what to write instead. `gc-factory tier queue` prints a `!` line under a PR held by its wording, and the lead and delivery manager act on one even at `awaiting-owner`. Narrowing "skipped" first used a list of the words that may join it to a check's name, and two reviews in turn found ordinary wordings the list missed, which the old rule had refused. So the rule now says what ends a clause instead: every refusal the old rule made stands unless a comma, semicolon, parenthesis, number or "n/a" separates "skipped" from every check's name, as the task intended, because a review that skipped a check must not merge.

## 2026-12-05: the Phase 4 milestone's tasks join Phase 4B, and this repo runs from the installed plugin

The Phase 4 milestone report, which the owner signed off, marked several items "address". They are now tasks. In Phase 4B: the plugin's version is raised to 0.2.0, with a rule for raising it whenever the method's templates change, because it stayed at 0.1.0 through a phase of changes and `doctor` could never tell a project to upgrade (#127); `tier classify` prints every PR's size, because workers counted lines by hand (#128); and three process changes, each with the measure that will show whether it worked. The size limit counts what a reviewer reads, so removed lines count only towards the total and a reformat the reviewer confirms isn't counted, because the owner waived the limit three times in Phase 4 for removals and a reformat (#129). One short block on working under the harness replaces scattered lines in four briefs, because refused and hung commands cost time in every batch (#130). A rework that applies the reviewer's own wording to a plain document needs no second review, because two such reworks skipped it and were accepted after the fact (#131). Reading the usage thresholds from the default branch, so an uncommitted edit can't turn pacing off, was filed in Phase 5, and the owner moved it into Phase 4B (#132, high risk). The late review follow-ups stay in Phase 5 (#133).

The owner also decided that this repo runs the factory from the plugin installed in the owner's user scope, the same copy the alpha-test project uses, rather than from a pinned clone. The lead had found its sessions already running the installed copy. One copy is simpler, and the cost is that one update reaches both projects at once. #127 records the decision and corrects `CLAUDE.md` and the method's "Project-specific" section; the Phase 4B and Phase 4 designs and the plan now describe the owner's update in place of the pin refresh. The release rule makes every later PR that changes the method's templates also change the version files, so the design treats those files as a shared overlap that holds no task back: the PR that merges second rebases and takes the next version step. The design's order and shared files are in [`phases/phase-4B.md`](phases/phase-4B.md).

## 2026-12-05: Version 0.2.0, and this repo runs from the installed plugin

The plugin's version had stayed at 0.1.0 through two refreshes of the copy this repo ran and a phase of changes to the method, so `doctor`, which warns only when a project's method version differs from the plugin's, never told a project to upgrade. The version is now 0.2.0 in its four places (the manifest, `__version__`, `pyproject.toml` with `uv.lock`, and the template's method version line), a test fails when they disagree, and `CLAUDE.md` "Checks" says a PR that changes the method raises it by a patch step.

The lead also found that this repo's sessions had been running the copy installed from this repository's marketplace, the one the alpha-test project uses, not the pinned clone the documents described. The owner made that the rule: one installed copy serves both projects, and updating it is the owner's control point. It is simpler, and there is no question which copy runs. The cost is that an update reaches both projects at once, including the unattended alpha-test project. Record [0045](decisions/0045-this-repo-runs-from-the-installed-plugin.md) supersedes the pinned-copy part of [0034](decisions/0034-this-repo-runs-from-a-pinned-plugin.md); `CLAUDE.md`, `docs/AUTOMATION.md` "Project-specific", the config comment and `docs/REVIEW.md` now describe the installed copy.

## 2026-12-05: Options go in config and commands, and each role's word count is committed

The first analysis of a factory-built project found its own `CLAUDE.md` grown to over 200 lines, with agents seeing project rules that contradicted the briefs. The plugin has the same risk: an option written as prose costs words in every brief that mentions it, in every project. [Record 0043](decisions/0043-options-go-in-config-and-commands-not-briefs.md) sets an order for where a new option goes (a setup question in config, then a command, then a rarely run skill, with prose in a brief the exception) and narrows rule 4 so a brief may leave a case-specific instruction to a command that prints it when it applies. `tests/word_counts.toml` records what each role reads on every dispatch, and a test fails when it drifts, so a PR that adds words shows it in its diff. `gc-factory doctor` now reports a project's own `CLAUDE.md` size, and the milestone review asks which project rules haven't come into play.

## 2026-12-05: the merge check is part of the concept, and runs locally by default

The first alpha-test project used up its included GitHub Actions minutes in three days. GitHub then refused every job and nothing merged until the owner switched to a local check that posts a commit status. The same lint and tests had already run several times on the agents' machine for every PR, so the Actions run was mostly duplicate work. The concept listed CI for the project as out of scope; it now includes the merge check, run locally or on GitHub Actions as the project chooses (`[checks] where`: `"local"` is recommended, and a missing key means `"actions"`, so an upgrade changes nothing).

A local check moves trust from GitHub to a script on the agents' machine, so the decision comes with four safeguards: the settings snippet denies agents' `gh api` calls that name commit statuses (a rule `gc-factory doctor` requires); the status records the default branch commit it was tested against, and the gate accepts it only while that is still the tip; the gate takes a required check from GitHub's check runs unless the config names it as a status; and a nightly GitHub run is the independent check. The record also fixes the status's name and run record, which the gate change and `gc-factory checks` build on. See [0044](decisions/0044-where-checks-run.md).

## 2026-12-05: The per-PR version step is removed

Removed the rule, added with the 0.2.0 release (#127), that every PR changing the method templates raises the plugin's version by a patch step. The owner decided the version isn't raised for each change. It went from `CLAUDE.md` "Checks", the Phase 4 lessons in `docs/AUTOMATION.md`, the Phase 4B design and the plan (#138).

## 2026-12-05: A PreCompact hook guides the compaction summary

The plugin already sent the lead back to its handoff note after compaction, but a compaction in the middle of a batch could lose what the lead had learned since it last wrote the note, because the summary was written without guidance. A second hook, `PreCompact`, now tells the summariser what the lead's open work is (running delivery managers, unanswered questions, scheduled checks and usage pauses, waiting PRs, recent decisions), and does nothing for other sessions. It never blocks compaction, because Claude Code doesn't retry a blocked one and unattended work would stop. The handoff note, the board and GitHub still decide after compaction. See [0046](decisions/0046-guide-the-compaction-summary.md).

## 2026-12-05: Agents started by a delivery manager run in the foreground

[Record 0005](decisions/0005-the-two-gear-model.md)'s pilot found that a delivery manager could start its agents in the background. The first alpha-test project then ran several hundred such agents in the foreground, and two long stalls followed. A test in a lead session on Claude Code 2.1.334 settled it: a first-level agent's Agent tool has no `run_in_background` parameter, and the second-level agent it started ran in the foreground (`requestShape: "foreground"`, `spawnDepth: 2`), so its starter waited about 110 seconds for it. Only the lead's own starts run in the background. `docs/ARCHITECTURE.md` now records the result, the version and date, and how to check it again. Task 105 changes the delivery manager's brief and the method to fit (#104).

## 2026-12-05: Commands from the config are read from the default branch

`gc-factory lead start` and `finish` ran `[lead] setup_command` from the main checkout's working copy of the config, which can hold uncommitted edits, unpushed commits or another branch, and they ran it even when the checkout wasn't brought up to date. The command runs without a permission prompt, so anyone who could change that copy could choose a command to run past the settings snippet's deny rules (#113). They now read it from the default branch, as the merge gate reads its rules, and run nothing when that read fails or the default branch has no config yet. They warn when the working copy names a different command. One rule now covers every command the scripts run from the config, and `gc-factory checks` (#99) and `gc-factory watch` (#109), not yet built, are to follow it.

## 2026-12-05: a failed read of the usage thresholds falls back to the strictest known values

Task #132 makes `gc-factory usage` read its thresholds from the default branch, so an uncommitted edit can't turn pacing off. As first designed, a failed read gave the plugin's defaults, so a project whose merged config is stricter (say `pause_at = 70`) would pace at 90 until the read worked again, and an agent can make the read fail with one edit to its own working tree. That would let agents loosen their own limits. A failed read now uses, for each threshold, the lowest of the plugin's default, the working tree's value and the value in the copy of the default branch the clone last fetched, which no file edit changes, with `weekly_resume` off. Pausing on a failed read was set aside: it would change how the delivery manager and the lead read a pause, and stop all work on a passing network fault. `usage` still carries on when it can't read usage itself. The design's decision is in [`phases/phase-4B.md`](phases/phase-4B.md).

## 2026-12-05: Late Phase 4 review follow-ups

Reviews at the end of Phase 4 left small corrections that no task had picked up. Decision record 0042 said that nothing its early-project setting releases can read a secret or write to the repository. That overstated it: a released `conftest.py` runs inside CI with whatever that job is given. The record now says the setting gives no file more access than the code CI already runs. The decision stands. `docs/REVIEW.md` lost a duplicated line and gained three. `gc-factory lead start` and `lead finish` now say when the board couldn't be read, instead of stopping at the board step. The lead's skills say where a note's time comes from, because notes had been logged up to 30 minutes ahead of the clock, and how to handle an earlier owner-notes PR still open when sign-off is off (#133).

## 2026-12-05: This repo's copy of the method is brought up to 0.2.0

After the owner updated the installed plugin to 0.2.0, `gc-factory upgrade` replaced `docs/AUTOMATION.md` above "Project-specific" with the 0.2.0 method, so `doctor` no longer reports this repo's copy as behind. The new text adds the option to turn milestone sign-off off, the early-project tier setting and the files that define the checks, and the hook that sends an agent back to leave its worktree clean. The "Project-specific" section is unchanged.

## 2026-12-05: narrative entries become files, folded at each milestone

Every PR that changed the design added its entry at the bottom of the narrative, so parallel PRs conflicted there on every rebase. An entry is now a new file in `docs/narrative/`, and `gc-factory narrative fold` appends the files to the narrative at each milestone, in the report's PR. The narrative is in pieces between milestones. See [decision record 0047](decisions/0047-narrative-entries-are-files-folded-at-milestones.md).

## 2026-12-05: A wording-only rework needs no second review

After a review, a rework that only pasted in the reviewer's own suggested sentence still went to a second reviewer, or was skipped on judgement and accepted as cheap afterwards (two cases in Phase 4). The method now names the case: a rework that only applies the reviewer's wording, word for word, to documents that state no rule (a README, the narrative, a guide) needs no second review. The delivery manager checks the diff and says so, as for a test-only rework. Documents that agents follow or that record a rule (briefs, skills, templates, `CLAUDE.md`, `AUTOMATION.md`, `REVIEW.md`, the architecture, the plan, decision records) are excluded, and the fix for a defect that matters is still always reviewed. See #131.

## 2026-12-05: One "Working under the harness" block in four briefs

Every Phase 4 batch had commands the harness refused (compounds, heredocs joined to `git`, `gh` or `uv`, process substitution, `VAR=value` prefixes) and shells that hung on interactive commands, and each brief covered them in a sentence or two worded differently. The worker, test author, reviewer and delivery manager briefs now each have one block in "Environment" with four rules: one command per call, nothing interactive, files written into the agent's own scratch directory under a name with the task number and nothing left untracked, and one final report that ends the run (the delivery manager sends other news by SendMessage). The reviewer's and delivery manager's versions write files through a quoted `cat` heredoc, as they have no Write tool. The block replaces the lines it covers: no brief grew by more than 40 words. The measure is fewer refused commands and hung shells in later batch reports' Friction sections (#130).

## 2026-12-09: projects get the known-risks document, and accepted risks are noted at the referral

`docs/RISKS.md` began as this repo's own list of the residual risks the owner has accepted. The owner asked for projects to have it too. The plugin now installs it with `gc-factory init`, and `gc-factory upgrade` adds it to a project set up before it existed, never changing one that is there; `gc-factory doctor` warns until it is added. At the referral, the lead notes an accepted risk in the Phase Log with `gc-factory log note --risk`, which refuses a note without the entry's six parts, and at each milestone it copies the phase's notes into the document and removes entries a merged change has closed. The document is Tier B, so an agent can't remove an accepted risk without a `Confirm later` entry. The lead doesn't commit documents outside the milestone report, which is why the entry is noted at the referral and written at the milestone. This repo's own `CLAUDE.md` rule for the step went, because the plugin now carries it. See [decision record 0051](decisions/0051-accepted-risks-noted-at-referral-gathered-at-milestone.md).

## 2026-12-09: A register of what the plugin assumes about its dependencies

A factory analysis of a project the factory had built found that three of its four costliest frictions came from Claude Code or GitHub behaving differently from what the plugin assumed: nested agents ran in the foreground, agent worktrees stayed locked, and the template CI used up the account's Actions minutes. None was reported by the plugin. `docs/DEPENDENCY_ASSUMPTIONS.md` now lists these assumptions, with what relies on each, what happens if it is wrong and how to check it, ranked by how quietly it would fail. It is reviewed at each factory analysis, each milestone of this repo and each update of the installed plugin, not on a calendar. Scripts carry `# relies on <ID>` comments; briefs and skills do not, so no agent's context grows. Automated checks (in `factory-doctor`, or a changelog scan) were left until the register shows which entries matter. See [0049](decisions/0049-dependency-assumptions-register.md) and #94.

## 2026-12-09: `init` counts a workflow as CI only if it runs on pull requests

Since #78, `gc-factory init` treated any workflow in `.github/workflows/` other than `claude.yml` as the project's own CI: it kept the file, installed no `ci.yml` and left `[checks] required` empty. The independent review of PR #164 showed that this guess fails for workflows with another purpose. A project whose only pull-request workflow was CodeQL or a docs build got a merge gate that passed any PR whose reported checks passed, with no lint or tests run; a project with only a release workflow reported no checks on PRs, so the gate held every PR.

`init` now reads each kept workflow's top-level `on:` triggers, without a YAML parser, and only one that includes `pull_request` stops it installing `ci.yml`. `pull_request_target` doesn't count, because it isn't the project's PR CI and counting fewer workflows errs towards installing `ci.yml`. A new `--with-ci` flag installs `ci.yml` and its `required` names beside the project's own workflows, and `factory-init` proposes it when the kept pull-request workflows don't run the lint and tests. The skill's setup steps also changed: it adds the development dependencies to the init PR itself, once, and Ruff's automatic lint fixes go in a commit of their own, tested before and after and not hidden from blame, because they can change behaviour. See #165.

## 2026-12-09: a document lists the residual risks the owner has accepted

When a review found a risk that rework could only reduce, the owner's decision to accept it was recorded in that PR's body and the Phase Log, and nowhere a later reader would look. After accepting the residuals on PR #145 and PR #147, the owner asked for one place to see which risks the plugin knowingly carries, why each was accepted and what would close it. `docs/RISKS.md` is that list, seeded from the accepted residuals on PRs #38, #49, #123, #136, #145 and #147. A risk that a later change closes leaves the list, and the narrative records it. Dependency assumptions (task #94) stay a separate document.

## 2026-12-09: Long work stays out of a delivery manager's rounds

A delivery manager's agents run in the foreground, so one long agent or one hung test stalled a whole batch, up to about 3 hours on the first alpha-test project. The architect now marks a task whose agent would wait over about 10 minutes with a `**Long-running:**` line, `gc-factory board show` flags it `long`, and the lead starts that task's agents itself, outside any batch. The default Python test command carries `--timeout=300` (`pytest-timeout`). A delivery manager silent for 50 minutes on a finished PR is treated as stalled for it, and the lead takes the PR over. The delivery manager's brief plans in rounds. See [0048](decisions/0048-long-work-and-delivery-manager-rounds.md) and #104, #105.

## 2026-12-09: A setting change is a question in a PR of its own

On a project the factory built, a milestone recommended turning off an autonomy setting and put the change in a larger PR. The owner merged it, then asked for the setting back minutes later. Merging a mixed PR agrees to everything in it. `gc-factory tier classify` now blocks a PR that changes `.factory/config.toml` beside anything but the narrative and decision records, and `gc-factory tier queue` sends it to `rework`; a settings PR with only its history is marked `question`, and the lead doesn't count it as unfinished while it waits only for the owner. See [0050](decisions/0050-setting-changes-are-questions.md) and #110.

## 2026-12-09: Usage thresholds are read from the default branch

`gc-factory usage` took its thresholds from the working tree's config, so an uncommitted `pause_at = 100` turned pacing off, although the gate already protected the merged values. It now reads `[limits]` once per run as the gate does, from the default branch, together with `weekly_resume`. If that read fails, pacing still answers and is never looser than the project's merged limits: per threshold, the lowest of the plugin's default, the working tree's value and the last fetched copy of the default branch, with `weekly_resume` off and one line saying so. Pausing outright on a failed read was rejected because it would stop all work on a passing network fault. See #132.

## 2026-12-11: The lint and test commands move into config, and the delivery manager's run becomes the gate run

A project's lint and test commands lived only in its `CLAUDE.md`, and every PR ran them three times on the owner's machine (worker, reviewer, delivery manager) and again on GitHub Actions, which used up the alpha-test project's Actions minutes within three days. `gc-factory checks` is now the one command for both places the merge check can run ([decision record 0044](decisions/0044-where-checks-run.md)): with no argument it runs `[checks] lint` and `test` in the current checkout, `checks setup` runs the worktree setup command, and `checks <PR>` either merges the PR with the default branch in a throwaway worktree, runs the commands and posts the `gc-factory/checks` status with its run record (`where = "local"`), or waits for GitHub's checks (`"actions"`, the default). The commands are config keys read from the default branch, so only a change the owner merged can change what runs, and the `CLAUDE.md` template names the command instead of the tools. The delivery manager's re-run of lint and tests in a detached checkout became its run of `gc-factory checks <P>`, the run the gate counts, and its separate wait for CI went, since the queue's `ci-failing` stage already catches a failure on GitHub. See #99.

## 2026-12-11: The word-count change is computed, not committed

Record 0043 committed each role's word count to `tests/word_counts.toml` so that every PR showed what it added to what agents read. The file conflicted in 14 of about 22 PRs in a week, for a number the files already hold. `tests/word_counts.py` now compares each counted file with the merge base with the default branch and prints, for example, `lead +9 (5486 -> 5495)`. CI prints the lines on every PR and the reviewer runs it. Nothing is committed, so counts can't conflict; the aim of 0043 stands. See [0052](decisions/0052-word-count-change-computed-not-committed.md) and #167.

## 2026-12-12: The CI templates: one `checks` job, one template per mode

The CI workflow `factory-init` installs ran lint and test as two jobs on every PR event and again on each push to the default branch. On a private repository that was about 15 billed minutes per merged PR, and the account's minutes ran out in three days. The workflow is now one job, `checks`, that reads the setup, lint and test commands from `[checks]` in `.factory/config.toml`, so the commands have one home and the nightly run checks what `gc-factory checks` runs. Two templates ship: `ci.yml` for Actions mode (PRs, nightly and on request, older runs of a PR cancelled, no run on pushes to the default branch) and `ci-local.yml` for local mode (nightly and on request only). `setup.file_map` picks one from `[checks] where`, and `[checks] required` is `["checks"]` beside the Actions-mode one. The nightly run replaces the rerun after each merge, trading a same-day catch of two PRs that break together for about one run a day.

## 2026-12-12: The lead's checkout keeps level with the remote

The lead works in the repository's main checkout, but nothing merges there: the delivery manager and the owner merge on GitHub. The checkout's default branch moved only when `gc-factory lead start` or `finish` fast-forwarded it, so during a session it fell behind (20 commits, in one case). The lead reads the plan, the design and the settings from that checkout, so after a merge it could see a finished phase as current or a design as missing. Agents are not affected: their worktrees start at the remote default branch. `gc-factory lead sync` now fast-forwards the checkout and does nothing else, and the lead-start skill runs it before working out where the phase stands and whenever a status check sees a merge. A diverged default branch is now a warning rather than a fatal error, and `lead start` reads `[checks] where` after the fast-forward, not before. It is a separate command, not part of `gc-factory status`, because `status` is read-only and runs on every check. See #184.

## 2026-12-12: The last nightly result reaches the lead

In local mode the nightly GitHub run is the only check that agents can't influence, but nothing told the lead about it. A nightly failure there means the clean machine and the local merge check disagree, so the method now treats it as stop-the-line (§6); in Actions mode it is a fix task. A run that didn't happen (a spending limit reached, a workflow disabled, a schedule gone quiet) is for the owner. `gc-factory lead start` prints the result every time and `gc-factory status --since` prints it when it changed, each with the one instruction that applies, so the lead-start skill needs only a pointer. `[checks] nightly_workflow` names the workflow file to read. A latest run reported as `cancelled` or `timed_out` is reported as that, with no earlier result substituted, because GitHub may report a job that hit its time limit as cancelled. See #102.

## 2026-12-12: The plugin's version becomes 0.3.0

Phase 4B had merged a great deal since the 0.2.0 release, most recently `gc-factory checks` (PR #170), but an update of the installed plugin would have brought none of it: `claude plugin update` installs a new copy only when the version in the plugin's manifest has risen, and the manifest still said 0.2.0. The owner called a 0.3.0 release on 2026-12-12, so the version is raised in the four places `tests/test_version.py` keeps in step (the manifest, `gc-factory version`, `pyproject.toml` and the method template's version line). The behaviour is recorded as CC-13 in `docs/DEPENDENCY_ASSUMPTIONS.md`, with a check to run after the update, because task #127 had read Claude Code's code and concluded the opposite. This repo's `docs/AUTOMATION.md` says that a release comes before an update. See #175.

## 2026-12-13: Branch protection is on in this repo

The owner ran `gc-factory protect` on 2026-12-13, once the admin bypass had been built (task 70, PR #160) and this repo had chosen it in its config (task 162, PR #186). `main` now has the `gc-factory` ruleset: a change needs a pull request (with no approvals required), and force pushes and deleting the branch are blocked. GitHub also deletes a PR's branch once it merges. Repository admins may bypass the ruleset (decision record 0039), and agents act as the owner's account, which is an admin, so the ruleset doesn't stop an agent's push: the settings snippet's deny rules are still the only control on that, and `docs/RISKS.md` entry 5 now says so. The same correction removes "once task 98 merges" from entry 3, since task 98's safeguards are in place. See #203.

## 2026-12-13: Cheap review notes carry to the milestone

From batch 24 on, every batch filed one or more tasks from the previous batch's review notes, and each of those tasks' reviews left notes of their own. Each round was smaller, but the chain didn't end: PR #204's notes became task 205, and PR #206's became task 207. The lead proposed stopping it after batch 27. On 13 December the owner decided that a review note which is merely cheap, by "Cost of failure" in `CLAUDE.md`, no longer becomes a task: it is noted in the Phase Log and carried to the milestone, where the report gives it a status. A note that matters is still fixed or referred as before.

## 2026-12-13: The size count starts after a confirmed first-commit reformat

Task 129 makes the size limit count what a reviewer has to read: removed lines towards the total only, and not a reformat the reviewer has confirmed by re-running the formatter. Its first build (PR #150) took the confirmed commit's lines off the PR's overall diff. The review showed that this hides later edits to the same lines: reformat 450 lines, rewrite 300 of them in a later commit, and the file's diff from base to head is one change the size of the reformat, so the PR counted 0. On 2026-12-13 the owner chose the fix: a confirmed reformat must be the PR's first commit, and the size is then counted from GitHub's compare of that commit with the head, which includes every later edit. The PR's commits must form one line from the reformat to the head, so a merge commit or a reformat anywhere else leaves nothing out. Task 129 was rewritten to say so, with the review's other notes folded in (a placeholder such as `n/a (abc1234 ...)` or a quoted line must confirm nothing) and PR #143's note that the size was counted twice in `classify`. In a test-first task the reformat goes in its own reformat-only PR rather than as the branch's first commit, because `gc-factory tier tests` treats only the test author's commits at the start of the branch as theirs, and a leading reformat would hide edits to their tests. Its decision record takes number 0054.

The same day the owner asked for a known-risks entry for a passing check run that a workflow, pushed by an agent on any branch, could post with its job token (dependency entries GH-01 and GH-09, raised in PR #169's review). Task 210 adds it as `docs/RISKS.md` entry 7. See `docs/phases/phase-4B.md`, #209.

## 2026-12-13: The size limit counts what a reviewer reads

The owner waived the size limit three times in Phase 4, for two PRs that removed features and one that was nearly all formatting, and a split by file type had broken `main` three ways. None needed the reading the limit protects. A removed line now counts towards the total limit but not the source limit. A reformat that is the PR's first commit, once the independent reviewer confirms it by re-running the formatter on its parent and names it on a `Formatting only:` line, is left out: the size is counted from GitHub's compare of that commit with the head. PR #150's first version subtracted the reformat's lines from the PR's diff instead, and its review found that this hid later edits to the reformatted lines; the owner chose the first-commit rule. After PR #211's review the lead kept reformats out of test-first branches, which put them in a reformat-only PR of their own, so `gc-factory tier tests` still finds the test author's commits at the start of the branch. `tier classify`, `tier merge` and `tier queue` work the count out once, so the size line and the gate agree. See [0054](decisions/0054-the-size-limit-counts-what-a-reviewer-reads.md).

## 2026-12-13: Protection with no bypass stops pushes, not a merge through the API

Several documents said branch protection with no bypass would close every route past the settings snippet's deny rules. That holds for direct pushes. It doesn't hold for merges: the `gc-factory` ruleset asks for no approvals, so any account with write access can merge a pull request through GitHub's API, a Tier C one included. The review of PR #206 found the claim in five documents. Decision record [0053](decisions/0053-what-protection-without-a-bypass-closes.md) corrects it and supersedes that part of record 0039, whose decision (protection as a per-project choice) stands. The risks register, deferred work, plan, architecture, configuration and method template now say what protection does and doesn't stop. Configuration and the method template say that, for merges, the only controls on agents are the rule to merge through `gc-factory tier merge` and the deny rules behind it; the risks register says what would close each route. The dependency register only gains evidence on the bypass.

## 2026-12-14: Long jobs are watched by `gc-factory watch`, not by model turns

On the first alpha-test project the lead stayed open all day to watch a training run of about a day, checking it every 15 minutes, and overnight nothing watched at all. Task 108 tested Claude Code: a background command's exit wakes an idle session (also after `/compact`), and a command can run for over eight hours. Task 109 therefore added `gc-factory watch`: the lead records a job with `plan`, runs `watch run` in the background, and takes two scheduled looks only, at the job's first health check and a little after its expected finish. The status command lives in a new `[watch]` config section and is read from the default branch only, because it runs through the shell. `lead start` lists recorded jobs with no watcher. Decision record [0055](decisions/0055-watch-long-jobs-with-a-script.md) has the reasoning.

## 2026-12-14: Phase 4B closes

Phase 4B fixed what the owner's analysis of the first alpha-test project found in the plugin's own defaults. A project can now run its merge check locally instead of on GitHub Actions, whose cost had stopped the alpha-test project's merges. Agents leave their worktrees clean. Long work stays out of a delivery manager's rounds, and `gc-factory watch` watches it with a script. Narrative entries are files, and settings changes are questions in PRs of their own. The plugin reached 0.3.0, both projects run it from the owner's installed copy, and this repo's `main` is protected. Agents merged 39 of the 58 plugin PRs (67%), below the target of 80%, because most of the phase changed the gate and the method, which go to the owner by rule. No PR needed a size waiver.

The known-risks document grew to eight entries as each new control was checked for what it really stops. Task 107, the amount of parallel work as a setup choice, carries forward with task 28, which the owner holds. The [milestone report](milestones/phase-4B.md) has the measures, a status for every friction item and follow-up, and a proposal of two process tasks for Phase 5's start. The cost of failure is unchanged.

## 2026-12-15: A rebase that leaves a PR's commits unchanged keeps its review

In Phase 4B, 10 PRs (#122, #123, #140, #141, #146, #147, #155, #157, #160, #170) went back to `needs-review` after a rebase onto a newer `main`, because a rebase gives each commit a new SHA and committer date, and those are what the queue's test of a review read. Each cost a reviewer's run or the lead's acceptance by hand, though most rebases changed none of the PR's own lines. `gc-factory tier queue` now keeps the review when its `Checked at` line names the earlier head and `git range-diff` pairs each of the PR's commits, in order, with `=`. Anything else (a changed, added, dropped or reordered commit, a merge commit, a commit it can't read or fetch, or a commit that changes a file whose content or mode `range-diff` can't compare) sends the PR to review as before. The independent reviews of PR #234 found three such cases, each of which lets two different versions compare equal. `range-diff` shows every change to a binary file, or to a text file that `.gitattributes` marks `-diff` such as many lock files, as "Binary files differ". For a file whose `diff` attribute names a driver it compares the driver's text conversion, which may drop content; any named driver is excluded, built-in ones such as `diff=python` included, because what a driver does is set in each checkout's git config. And it doesn't show the mode of a file a commit adds, so a new file swapped for a symlink, or given the executable bit, during a rebase still pairs; a new file whose mode isn't 100644 is excluded. A rebase onto changes near the PR's lines shows as changed too, because `range-diff` compares context lines: that fails towards a review. The Delivery review must still name the new head, and the merge gate is unchanged. GitHub serving the old head by its SHA after the force push is register entry GH-19 in `docs/DEPENDENCY_ASSUMPTIONS.md`.

## 2026-12-15: The rule 7 name check stays a hand-run check

Rule 7 in `CLAUDE.md` keeps the source project's names out of this public repo except in a
few listed places, and `CLAUDE.md` "Checks" has a `grep` to run before each PR. The Phase 4B
milestone report found that delivery reviews had skipped that `grep` twice, and Phase 5's
first batch planned task #223 to turn it into a test, so CI would run it on every PR
(PR #228).

The owner dropped the task. A test run on every PR is more machinery than this risk needs,
and the owner accepts the risk that a name gets through when nobody runs the `grep`; the
acceptance is in the Phase 5 Phase Log (#215). PR #228 closed unmerged, #223 closed as not
planned, and the Phase 5 design and the plan no longer list it. The `grep` in `CLAUDE.md`
"Checks" stays the check.

## 2026-12-15: The lead waits on a local poller

The lead no longer runs a status check every 15 minutes. It starts `gc-factory status --since <T> --wait` as a background command, which reads GitHub every 5 minutes without a model turn and exits only when the owner's account has done something the lead acts on: merged a PR, commented, let a PR conflict or stall, filed a triage request, or the nightly result changed. The exit wakes the lead with `news:` lines, the usual report and a `next:` line to start it again. Another account's activity never wakes it, because on a public repository anyone can comment or open a PR ([0056](decisions/0056-the-driver-stays-on-the-owners-machine.md)). Nor do the lead's own Phase Log notes, which post as the owner's account: `gc-factory log note` now ends each with a hidden marker line that the waiter skips. Idle shutdown is now the waiter's `--idle-after 45m` exit rather than three quiet checks.

The reasons: no model turn while nothing changes (the old check could take 96 turns a day), a merge noticed within 5 minutes rather than 15, and only the owner's account waking a model ([0057](decisions/0057-the-lead-waits-on-a-local-poller.md), which supersedes that part of [0022](decisions/0022-status-checks-and-the-pr-queue.md)). The PR queue and the 20- and 50-minute rules for stalled PRs stay; a stalled PR is reported again at 40 and 60 minutes so the take-over still has a line to act on, and then no more until its head commit or stage changes, so a PR held for a good reason doesn't wake the lead every 20 minutes. A waiter records the Claude Code session that started it and ends once that session has gone, so a waiter left behind can't block the next session's; the register gains CC-16 for the environment variable this reads.

## 2026-12-15: The owner's own terminal can run gc-factory

Claude Code puts the plugin's `bin/` on the PATH only in its own shell, so in the owner's
terminal every instruction to run `gc-factory doctor`, `protect` or `automode` failed with
"command not found". On 14 December the lead hand-installed a small launcher on the owner's
machine; the owner asked for it to ship with the plugin (task #224).

`gc-factory launcher` now says whether the owner's terminal can run `gc-factory` and prints the
launcher; `--install` writes it to `~/.local/bin/gc-factory`, never over a file it didn't write.
The launcher finds the installed plugin through `installed_plugins.json` on each run, so it
survives updates. `doctor` warns (never fails) when the terminal can't run the command, and
`factory-init` and `factory-doctor` offer the install. The dependency on Claude Code's record
is entry CC-15 in `docs/DEPENDENCY_ASSUMPTIONS.md`.

## 2026-12-15: Phase 5 scripts the batch loop and keeps the driver local

Phase 5 was planned as two changes: the delivery manager's batch loop as a workflow script, and lead sessions started by GitHub events or schedules through cloud routines. On 2026-12-15 the owner kept the first and dropped the second. The repository is public, so any account could start an event-driven session, and the owner won't let outside accounts drive sessions that act with the owner's access ([0056](decisions/0056-the-driver-stays-on-the-owners-machine.md)).

The design (`docs/phases/phase-5.md`) follows that direction. The lead runs each batch as a workflow script that takes every task through the same steps and calls a model only for the work and for the delivery manager's judgement calls, whose brief shrinks to those rules. Delivery becomes one command, `gc-factory deliver`. The lead's 15-minute check gives way to `gc-factory status --wait`, a local poller that wakes the lead only when the owner's account acts. A live run of the Workflow tool comes first, because the design rests on behaviour nobody has seen. Success is measured in tokens: the exit batch should cost a third fewer orchestration tokens per merged PR than Phase 4B's last batches, read from session transcripts.

The plan's Phase 5 entry, its risk line about cloud sessions, the findings document and the deferred-work entry that waited on routines were updated to match.

## 2026-12-16: delivery becomes one command, `gc-factory deliver`

Until now the delivery manager took each reviewed PR through about ten commands by hand: the merge check, the classification, writing and posting the Delivery review, the gate's dry run and merge, or for Tier C the comment read, the ready mark and the `merge-now` refresh. Nearly all of it was mechanical, and it cost the delivery manager tokens on every PR.

`gc-factory deliver <P>` now does the mechanical part in order and stops, saying why, at each point that needs judgement: a failed merge check (the PR's code or the machine), a merge block or gate refusal, a missing evaluation, a head that moved, a missing independent review or an open "For human review" item, and for Tier C a `hold` label or the owner's comments still to read. It merges only by calling the gate's own merge (`tier.cmd_merge`), and posts at most one Delivery review per head, and only once the independent review is in and "For human review" is settled, as the gate reads them, so `Verdict: merge` never stands ahead of the review. Because the Delivery review now has a fixed form, the delivery manager's "test-only rework, no second review" and "wording-only rework, no second review" statements, which used to go in it, become PR comments of their own, posted before the command runs under the `**Triage:**` heading, an agent heading the lead's waiter skips and no gate check reads. The delivery manager's steps 7 and 8 became one step that runs it and acts on its last line, and its brief fell by 64 words. The judgement stays with a model, which is what the owner asked to keep; the batch workflow planned for this phase calls the same command.

## 2026-12-16: fewer owner merges, without loosening a limit

The owner had become the merge bottleneck: lead sessions ended waiting for a merge, and most of what the owner merged was sensible. Two sources stood out. In this repo, 9 of the owner's last 20 merges were Tier C only through `needs-human`, mostly changes to the merge gate's own code. In the owner's alpha-test project, about 10 of the owner's 25 merges were small `CLAUDE.md` edits adding know-how about how work runs. The owner rejected a Tier D with a threshold that would let agents merge Tier C, and an "owner at hand" label, and chose two changes instead.

In this repo, the code that enforces the limits will be reviewed once per release, in the release PR, rather than one PR at a time. That rests on agents running only the installed plugin: in Phase 5 a delivery manager had run `bin/gc-factory deliver` from the checkout, because the installed copy lacked it, so `gc-factory` will refuse to merge or post a status from a checkout of the repo it acts on (#263). A development script gives the owner every change to control code since the last release (#264), and the cost of failure says so (#266). Changes that widen what agents may merge or decide still go to the owner per PR, as do changes to code that does its harm when run from a checkout, such as how `usage` handles the login token. See [decision record 0059](decisions/0059-control-code-reviewed-at-each-release.md).

In the plugin, know-how moves out of `CLAUDE.md` into the operating notes, `docs/OPERATING.md`, which `CLAUDE.md` imports so every agent still reads it, and which agents change as Tier B work (#265). `CLAUDE.md` keeps the limits and says the notes can't override it; the reviewer checks every change to the notes, and the gate sends any import inside them to the owner. Existing projects get the file only through their upgrade PR, and their leads propose moving their own text. See [decision record 0060](decisions/0060-operating-notes-in-a-tier-b-file.md).

Both are a Phase 5 epic. The Phase 5 design and plan gain it in #267.

## 2026-12-16: the merge gate requires a review of the head

The merge gate used to accept any "Independent review" from the owner's account, even one written before a rework changed the PR. `gc-factory tier queue` already knew better and showed such a PR at `needs-review`, but the gate and `gc-factory deliver` didn't ask. PR #251 showed the gap on itself: after its first review's fix, `deliver --dry-run` said it would merge, though the queue said it needed a second review. Only the delivery manager's judgement held it back, and the batch workflow planned for this phase takes that judgement out of the step.

The gate now refuses a PR whose latest review doesn't cover the head, by the queue's own test, so the gate and the queue agree on when a review still counts. `deliver` stops on the same check before it posts a Delivery review, and its dry run stops where a real run would. The check sits in the gate rather than only in `deliver` because every agent merge passes the gate. The second-review exemptions (test-only and wording-only rework, the lead accepting what is left, a rebase that keeps the review) still pass. A rework followed by a rebase is refused until a second review, as the queue already showed. The delivery manager's "no second review" statement moved from the borrowed `**Triage:**` heading to its own, `**No second review:**`, and the lead-milestone skill now merges its report PR with `gc-factory deliver`. See [decision record 0058](decisions/0058-the-gate-requires-a-review-of-the-head.md).

## 2026-12-16: Phase 5 design revised after the live Workflow run

The live run of the Workflow tool (#217) confirmed the batch-workflow route but broke one thing the batch workflow (#229) relied on: the plugin's clean-tree hook can't send an agent given a schema back, because it fires only after the agent has returned its answer. It also found that a workflow agent's worktree is kept, still holding its branch, when the agent commits or leaves files, which stops the next agent from checking that branch out. And each agent start costs about 35,000 to 40,000 tokens of context.

The design now has each test author and worker end by running a new command, `gc-factory workflow release`. It reports anything left in the worktree, saves it as a commit other agents can read, and frees the branch. The script restarts an agent that left work, once. The delivery step settles the task's worktrees as well. A separate checking agent after every agent was the alternative; it was rejected because it would add two or three agent starts per task, a large share of the phase's token target. The commands, and `lead start` treating `worktree-wf_*` branches as agent placeholders, are a new task (#256), ahead of #229.

The switch-over (#230) loses its fallback, a background delivery manager running the workflow, because a background subagent has no Workflow tool. Since a workflow stops with its session, a cut-off run is not resumed: the next session starts a new run with the open work as carried items.

The owner also decided to narrow the merge gate's rework route: a rework skips a second review only when every commit since the review is a `test:` commit (#257). That removes the wording-only exemption, and #230's judgement brief starts from the narrower rule.

The batch workflow stays a JavaScript file under `scripts/`, and #229 extends rule 1 to say so, which the owner had held until the live run showed the route works.

## 2026-12-16: Release 0.4.0

The plugin's version is raised to 0.4.0 in the manifest, `gc-factory version`, `pyproject.toml` with `uv.lock`, and the method template's version line. Claude Code installs an update only when the manifest's version has risen (CC-13), so this is what carries the work merged since 0.3.0 to the installed copy, including `gc-factory deliver` and `gc-factory status --wait`.

The owner called the release on 2026-12-16. It comes before task #263, which makes `gc-factory` refuse to merge when its code runs from a checkout of the repository it acts on. After #263, this repo can merge only with the installed copy, so that copy needs `deliver` first. Release PR: task #269.

## 2026-12-16: a rework skips a second review only when it is test commits

The merge gate let a rework through without a second review when a **Resolved** line named the head and no commit since the review was a `feat` commit. A `fix:`, `refactor:` or `docs:` rework could then merge on the delivery manager's word that it changed no behaviour. The batch workflow planned for this phase runs delivery with no model in the loop, so that word would come from a short judgement call and the gate would be the only fixed check left.

The owner chose to narrow the route: it now holds only when every commit after the reviewed one is a `test:` commit (a `test` type, with an optional scope or `!`, at the start of the message). Any other commit, a wording change included, needs a review that covers the head, so `gc-factory tier queue` shows it at `needs-review` and `tier merge` and `deliver` refuse it. The wording-only exemption from a second review is gone from the briefs, the lead's start skill and the method template. Workers commit tests added in a rework as `test:` commits of their own, and the delivery manager still reads the diff, because a commit type can be wrong. The owner weighed leaving the route as it was, and also requiring a `**No second review:**` comment naming the head, which would have written the same judgement down without narrowing it. See [decision record 0061](decisions/0061-a-rework-skips-a-second-review-only-when-it-is-test-commits.md).

## 2026-12-16: Every triage comment carries the heading

The lead's waiter ([0057](decisions/0057-the-lead-waits-on-a-local-poller.md)) skips a comment whose first line is an agent heading, because agents post as the owner's account. Its list now has four headings: `Independent review`, `Delivery review`, `Evaluation scores` and `Triage:` (the last added in PR #248). Only the architect's "became a task" comment began with `**Triage:**`, so its other comments on a triaged request (moved to a later phase, a `needs-human` question, closed) still woke the lead for a turn that found nothing to do.

The architect brief now says that every comment on a request it triages starts with `**Triage:**`, whatever the outcome, so a triage request wakes the lead once. This extends record 0057's list and reverses nothing, so there is no new record. The same PR corrects `docs/REVIEW.md` lines that described an unmerged check as present and adds four failure patterns from PRs #247, #249 and #251.

## 2026-12-16: The Workflow tool, tried live

Task #217 ran Claude Code's Workflow tool from the lead's session, with no-op agents and the owner at hand, to test what the batch workflow (#229) and the switch-over (#230) assume before either is built. The results are in `docs/PHASE_5_FINDINGS.md`, "What a live run showed", and five new entries in `docs/DEPENDENCY_ASSUMPTIONS.md` (CC-17 to CC-21).

The six assumptions held, with three limits: a start without a prompt held in auto mode only, `gc-factory` commands without a prompt held in auto mode only, and the script path held for the session's scratch folder only. The list:
- the lead stays free and is woken when a workflow ends;
- a start needs no prompt or rule in auto mode;
- the plugin's agents run in worktrees and return structured results (for agents given a schema);
- they run `gc-factory` without a prompt (in auto mode);
- a script runs by path from outside the project;
- a headless `claude -p` run can start a plugin agent.

The route goes ahead as designed.

Two results change what #229 must do. The plugin's clean-tree hook can't send back a workflow agent that was given a schema: it fires, but only after the agent has returned its result. An agent with no schema returns through `SubagentHandback`, and the hand-back hook for it was not tried. So the workflow checks each agent's tree itself. And a workflow's worktrees are `wf_<run id>-<n>`, with `worktree-wf_*` branches, which `lead start` lists but doesn't yet treat as agent leftovers. A background subagent has no Workflow tool, which closes the design's first fallback; it isn't needed. Closing the session stops a running workflow, and `resumeFromRunId` in the resumed conversation restarts any agent that hadn't finished.

## 2026-12-16: Workflow worktree commands

The live run of the Workflow tool (task 217) showed that a workflow agent's worktree outlives it when the agent commits or leaves files, and that the clean-tree hook cannot send back an agent that has already returned its answer. A kept worktree holds its branch, so the next agent cannot check that branch out.

`gc-factory workflow` now gives the batch workflow's agents commands for this. `release` is a build agent's last step: it reports whether its tree is clean and pushed, saves anything left as a commit under `refs/gc-factory/leftover/<folder>` (which any worktree can read) and detaches the worktree from its branch. `step` is the mechanical agent's call between stages: a usage reading, settling or freeing worktrees, and delivery of a PR only when the queue says it is ready. Nothing here removes a dirty or locked worktree, uses `--force` or changes a file. `lead start` treats `worktree-wf_*` branches as placeholders and deletes leftover refs whose worktree is gone.

Relies on CC-19 in `docs/DEPENDENCY_ASSUMPTIONS.md`.

## 2026-12-16: Workflow worktree follow-ups

Reviews of the workflow worktree commands (task 271) changed four behaviours. `step --free` now also finds a worktree stopped mid-rebase on the branch, saves its files as a leftover and ends the rebase with `git rebase --quit`, so the branch can be checked out again; it skips registered worktrees whose folder is gone. A removed worktree whose placeholder branch can't be deleted, or whose check timed out, reports `removed` with a `branch_error`.

`lead start` no longer deletes a leftover ref that holds commits no remote branch has, or whose commits can't be checked: it lists the ref under "Kept back". This replaces the earlier rule that deleted every leftover ref whose worktree was gone. Leftover refs the scripts write always hold such a commit, so they stay listed until someone deletes them; a way to clear them is a follow-up.

## 2026-12-17: batch 11's follow-ups join Phase 5 before the exit batch

Batch 11's reviews of the batch workflow (#229, PR #279) and the switch-over (#230, PR #281) found no defect, but found gaps that matter once the workflow runs batches unattended: a `rework` answered after a review went straight to delivery, so only the delivery manager's brief kept a "test-only" rework from merging unread; there was no way to ask for a review alone; a refused delivery was labelled as a queue stage; six routing rules had no test; and an agent that hangs before its PR is ready for delivery gave the lead no signal at all. PR #276's reviews added that leftover refs the scripts write are never deleted, and the phase's reviews had seen the waiter wake the lead on a mere mention of the **Needs human:** marker four times.

The architect filed five tasks and put all of them before the exit batch, the first batch the workflow runs: #287 (the script's routing), #288 (the waiter reports a hung workflow agent and the lead restarts its run), #286 (leftover refs; the workflow command tests outside a git checkout), #285 (the marker) and #289 (text that still describes the old batch flow). The exit batch needs a release in any case, and briefs and hooks reach both projects only through one. The reviewers had asked for a per-agent time limit in the script; a workflow script has no clock and `agent()` takes no time limit, so the limit sits with the lead's waiter, which reads the run's records on the owner's machine. Size counting for a stacked PR was carried forward rather than filed: the count corrects itself once the lower PR merges, and stacking was a one-off. The design also corrects its statement of #265's `@` rule, redraws #263's line to #266, and adds #252, #256, #257, #272 and #277 where the design or the plan left them out (`docs/phases/phase-5.md`, `docs/PROJECT_PLAN.md`).

## 2026-12-17: The briefs and method describe batches run as the batch workflow

Task 230 (PR #281) made every batch a run of the batch workflow: the lead starts the run, the script starts the test authors, workers and reviewers, and the delivery manager only makes judgement calls. PR #281 changed the lead's skill, the delivery manager's brief and the method's description of the loop. Task 289 brings the text elsewhere into line:

- The test author, worker and reviewer briefs say the batch workflow starts them (the lead, for a one-off), and a test author reports instead of "giving the delivery manager" its result.
- A chain's tasks run as separate tasks, in order, each with its own branch and PR, once the one before has merged. The one-PR chain instructions are gone from the worker and reviewer briefs, `templates/CLAUDE.md` and the method (§5.6, §8 step 2). The `gc-factory` commands' own support for a chain stays for when the workflow takes one, and `docs/DEFERRED_WORK.md` records it.
- The compaction hook asks the summary to keep each running workflow run (its run ID and items), not each running delivery manager. The method (§11) and `docs/LEAD_CONTEXT.md` quote the same text, and after compaction the lead checks the runs listed in its handoff note.
- The milestone skill sends a fix requested during the owner's review to a one-off worker and then into a run `from: "needs-review"`.
- `templates/CLAUDE.md` names the batch workflow's delivery step as what merges Tier A and B, through `gc-factory tier merge`.

Task 288's scope grows. PR #291 narrowed the waiter's match of a **Needs human:** marker to a line start, which cut six false wake-ups but missed both real items: a reviewer states a real item in its comment only in a sentence, because the item itself goes in the PR body (PRs #214 and #280). The waiter will therefore also report, once per head commit, an owner's open PR whose "For human review" section holds an unresolved item, matched as the gate matches it. Comments keep the line-start rule. `docs/REVIEW.md` gains the lesson, and the reviewer brief now says not to quote the bold markers in prose in that section, because the gate matches them anywhere on a line and a mention blocks the merge as an item does.

The phase design also takes #293, and notes that #272 follows #230. The deferred-work list gains the batch workflow taking a chain as one item, and the owner's request to investigate merging several PRs more efficiently, and loses the cross-session messaging row, whose `Closing:` and `Yours now:` hand-overs no longer exist. The decision is in record 0063; the one-PR chain removal is a `Confirm later` entry on PR #295.

## 2026-12-17: Each batch runs as the batch workflow

The lead now runs every batch as a run of the batch workflow script, started with Claude Code's Workflow tool from its own session, and starts no delivery-manager session for a batch. The script takes each task through its stages in code, and calls the delivery manager only where a stage doesn't come back clean. The delivery manager's brief is now one judgement call: it reads one PR, settles what it can (review defects, failed merge checks, "For human review" items, the owner's comments) and answers with the next action. It went from about 2,600 words to about 1,200, and the messages that kept two batches apart (`Closing:`, `Not yours:`, `Yours now:`) are gone, because each run holds only its own items.

Escalations now reach the lead in the run's result, when the run ends, rather than mid-batch. A run stops when the lead's session ends, so a new session starts a new run with the open PRs and branches carried, instead of resuming the old one. Every rework after a review goes to a second review, even one of only test commits, because the script has no step that reads such a rework's diff as decision record 0061 asks.

The reasons, and what stays from the two-gear model, fixed batches and the rule on long tasks, are in [decision record 0063](decisions/0063-a-batch-runs-as-a-workflow-script.md).

## 2026-12-17: The batch workflow script

The delivery manager runs every step of every task in its batch as a model session, in rounds, so the slowest agent in a round holds the rest back. Phase 5 makes that loop a script. `scripts/workflows/batch.js` is a Workflow tool script that takes each task through a usage step, the test author for test-first work, the worker, the reviewer and a delivery step, with each task moving on its own. A model is called only for the work and, where a stage doesn't come back clean, for one judgement call by the delivery-manager agent. The routing between stages is code: at most two reviews, a restart for a build agent that leaves work in its worktree, delivery only when the queue says the PR is ready for it, and an escalation for anything the script can't settle.

The script changes nothing in how batches run until the switch-over (task #230) has the lead use it. `CLAUDE.md` rule 1 now covers JavaScript under `scripts/workflows/`, because the Workflow tool runs only JavaScript; the reasons and the alternative the live run measured are in [decision record 0062](decisions/0062-the-batch-workflow-is-javascript-under-scripts.md). Its tests run under Node.js, and skip without it except in CI.

## 2026-12-17: this repo reviews control code at each release

This repo's cost of failure said that a bug in the plugin's code merged to `main` is cheap, because it reaches no project until the owner updates the installed plugin, and also that a gate or tier rule letting a Tier C change through matters. Architects read the second line as a reason to mark every task that changed the merge gate's code `needs-human`, so 9 of the owner's last 20 merges were Tier C only through that label.

With `gc-factory` refusing to merge or post a status from a checkout of this repo (#263), and `tests/release_review.py` listing every change to control code since the last release (#264), `CLAUDE.md` now says that a bug in control code merged to `main` is cheap and reviewed in the release PR. Two kinds of change still go to the owner one PR at a time: one whose purpose is to let agents merge or decide what they can't today, because that is a decision rather than a bug; and any change to code that does its harm when it runs from a checkout, before any release (the checkout check, how `usage` handles the login token, and what `protect` writes to GitHub). "Workflow (this repo)" says agents run only the installed plugin, and that a command missing from it is a reason to ask the owner for a release, not to run `bin/gc-factory`.

The release step in `docs/AUTOMATION.md` changes with it. The release PR carries the release review's output, run after a fetch and run again if anything merges before the owner does, with each removed or changed rule test as its own item and the commands for the code's and the tests' diffs. Nothing merges between the review's last run and the owner's update, or the review is run again before the update: the update installs `main` as it then stands, not the release commit, so a merge in that window would otherwise reach both projects unreviewed. Its list of what the release brings is written from each PR's diff, because the 0.4.0 release PR's list, written from commit titles, had five errors. See [decision record 0059](decisions/0059-control-code-reviewed-at-each-release.md).

## 2026-12-17: The batch workflow itself sends every rework to a review

The batch workflow script now sends every rework after a review to a second review. Before, only the delivery manager's brief said so: a judgement call that answered `rework` after a review sent the reworked PR straight to delivery, and the merge gate lets a rework of only `test:` commits through with no new review, so a test change nobody had read could have merged. A rule that a brief states and the script contradicts is a rule nothing enforces.

A judgement call can also ask for a review alone. A PR that only needed reviewing used to get a worker first, told there was nothing to change. Both answers count towards the limit of two reviews in a run, and a third is still the lead's.

A delivery that stopped before it ran, as when `gc-factory` refuses to merge from a checkout of this repo, now reaches the judgement call as a stop with its message, not as a PR ready for delivery, and the brief sends it to the lead. The release review lists the script and its tests under the merge gate, because the script decides which steps a task skips.

The action is an addition within [decision record 0063](decisions/0063-a-batch-runs-as-a-workflow-script.md), point 2; the rule is its point 6.

## 2026-12-17: Leftover refs are deleted once their work is safe, and print their commit

When an agent finishes with uncommitted work in its worktree, the factory saves it as a commit under `refs/gc-factory/leftover/<worktree name>`. Task 271 (PR #276) made `gc-factory lead start` keep a leftover ref whose commits no remote branch has, and delete one whose worktree folder is gone only when every commit is on a remote branch. Task 286 (PR #292) added two more ways a leftover is deleted once its work is safe: `lead start` also deletes one whose branch commit has merged into the default branch, and a clean `gc-factory workflow release` deletes its own worktree's earlier leftover. Task 286's change added no narrative entry, so this one records it.

Task 293 closes the gaps its review left:

- The line for a deleted ref now gives the full commit, so in the rare case where the files are nowhere else (an agent started on another task's branch, committed nothing, and that branch merged) the owner can still recover them with `git show <sha>` until git cleans up.
- The line for a kept ref no longer claims the branch commit "has not merged". That was untrue when the agent committed nothing, or after a squash or rebase merge. It now says it can't be shown that the branch work has merged.
- Tests now cover the folder `workflow step --settle` and `--free` work from (the main checkout, not the current folder) and a project whose default branch is not `main`.
- The checkout check's test builds its own repository, so the suite passes in a `git archive` copy, as reviewers run it.

Which refs are deleted did not change. The rare wrong deletion is accepted because the commit is printed.

## 2026-12-17: gc-factory refuses to merge or post a status from a checkout

The plugin's code in this repo is protected by where it runs: agents run the copy installed in the owner's user scope, so code merged to `main` reaches them only once the owner merges a release and updates that copy. In Phase 5 that stopped holding for a while. The installed 0.3.0 had no `gc-factory deliver`, so a delivery manager ran `bin/gc-factory` from the checkout, and merges went through gate code that agents alone had reviewed hours earlier.

`gc-factory tier merge`, `gc-factory deliver` and the merge check's status post now refuse, with exit 2, when the running code sits in a git checkout of the repository they act on: a checkout that shares its git folder with the current directory's (the main checkout or any worktree of it), or one whose remote names the project's repository (a separate clone). The installed plugin is not in a git work tree, so it never matches, and in other projects the check never fires. Dry runs, read-only commands and the tests still run a checkout's code, so a change can be tried by hand. There is no setting or variable that turns the check off, because agents could set it. It stops the routine route, not a determined one: an agent can still run code it wrote through the tests.

This is the first of the three things [decision record 0059](decisions/0059-control-code-reviewed-at-each-release.md) needs before the owner reviews control code at each release instead of in each PR.

## 2026-12-17: operating notes get a Tier B file of their own

Every agent reads `CLAUDE.md` on every dispatch, and only the owner can change it, because it holds the limits. Leads also put know-how about how work runs into it, such as how to resume a stopped run, because agents don't read the other places a lesson can go. In the owner's alpha-test project about 10 of the owner's 25 merges were short `CLAUDE.md` edits of that kind, and none changed a limit.

That know-how now has its own file at a fixed path, `docs/OPERATING.md`, the operating notes. `CLAUDE.md` imports it in the factory's `workflow` section, so every agent still reads it, and agents change it as Tier B work. The limits stay in `CLAUDE.md`, which says the notes can't override or relax it, or send agents to another file to follow. Because text in every agent's context acts as instructions, the gate holds the path at Tier B in every project, whatever `[tiers] tier_b` says, and sends a change to the owner when it adds an `@` import, renames a file onto or off the path, deletes the file, or leaves it as anything but a regular file at the head. The reviewer checks each change to the notes against `CLAUDE.md`. `gc-factory upgrade` adds the file to existing projects and prints a reminder to propose moving know-how into it, or, where a project already has a file at that path, names it for the owner to read, since the upgrade PR's diff shows only the import line; and `doctor` counts its words in `CLAUDE.md`'s size, so moving text out doesn't hide it.

`CLAUDE.local.md` and `.mcp.json` joined the fixed Tier C list at the same time. Claude Code loads the first into every session as it does `CLAUDE.md`, and reads the project's MCP servers from the second, yet either would have merged as Tier A. See [decision record 0060](decisions/0060-operating-notes-in-a-tier-b-file.md), and register entry CC-22 for what this relies on in Claude Code.

## 2026-12-17: the gate reads the diff of a test-only rework

A rework after the independent review could skip a second review when every commit since was a `test:` commit and a **Resolved** line named the head. The merge gate judged "test-only" by the commit's type alone, so a commit labelled `test:` that also changed source code, or rewrote an existing test, would have passed. Only the delivery manager's brief stood in the way. PR #261's reviewer recommended closing that gap, and the owner agreed.

The gate now also compares the reviewed commit with the head. Every changed file must match the project's test patterns, and the change may only add lines, none of them a skip, `xfail` or `live` marker, or a `return` outside a function the rework adds. Anything else, including a compare that can't be read, needs a second review, and both the refusal and `gc-factory tier queue` name the file or the reason. A check of lines can't tell a new test from an added line in shared test infrastructure, or judge whether a new test proves anything, so the batch workflow still sends every rework after a review to a second one. See [decision record 0061](decisions/0061-a-rework-skips-a-second-review-only-when-it-is-test-commits.md).

## 2026-12-17: The waiter reports hung workflow agents and a PR's Needs-human item

Once batches run as a workflow, an agent that hangs keeps its run going for ever and nothing told the lead. A workflow script has no clock and `agent()` has no time limit, so the limit sits with the lead's waiter. `gc-factory status --wait --run <run id>` now reads the run's records on the owner's machine (`scripts/gc_factory/runs.py`) and reports an agent with no activity for `--hung-minutes` (30 by default), once at that and once at twice that. When a line shows twice that many minutes or more, the lead stops the run with `TaskStop` and starts a new one with the unfinished items carried; a task that hangs twice is held for the owner. The records' layout and two behaviours the rule relies on are register entries CC-25 to CC-27.

The waiter also reports, once per head commit, an owner's open PR whose "For human review" section holds an unresolved **Needs human:** item, matched as the merge gate matches it. Reviewers put the item in the PR body and only mention it in a sentence in their comment, so the line-start rule on comments missed both real items seen so far.

## 2026-12-18: Any other agent comment starts with Agent note

The lead's waiter ([0057](decisions/0057-the-lead-waits-on-a-local-poller.md)) skips a comment whose first line is an agent heading, because agents post as the owner's account. On the alpha-test project under 0.4.0 the waiter woke the lead three times in about half an hour on the lead's own comments, such as a note on a task that a training run was left stopped on purpose. Those comments had no heading, so the waiter took them for the owner's. Each wake was a short lead turn that found nothing to do, but it re-read the lead's whole context and added to it.

The list of headings gains `**Agent note:**`, so it now has six: `Independent review`, `Delivery review`, `Evaluation scores`, `Triage:`, `No second review:` and `Agent note:`. The lead's skill and the method (§6 and §11) tell an agent to start every comment that has no other heading with it. A comment with the heading still wakes the lead if it holds a **Needs human:** item. The heading also shows the owner on GitHub which comments are an agent's. Record 0057 is history and is not edited. The same PR adds the missing test that a `hung:` line names the right run when two runs are watched.

## 2026-12-18: batch 15's review notes on the gate, before the 0.5.0 release

The merge gate lets a rework skip a second review when every commit since the review is a `test:` commit and the diff only adds lines to test files. PR #297's review found three small ways past that check, and the owner asked for batch 15's notes to be fixed before the 0.5.0 release, which the exit batch runs on. Task 300 tightens the check in each place:

- An early `return` added to an existing test passed when the same rework also added a nested function above it, because the check took the nearest indented `def` without noticing that the code had stepped back out of it. The check now follows the block the `return` sits in, so only the function that encloses it counts.
- `self.skipTest(...)`, `raise SkipTest` and `pytest.exit(...)` switch a test off as a `pytest.skip` does, and now fail the route. The test change report (`gc-factory tier tests`) uses the same pattern, so it lists them too.
- The check compared only removed lines with GitHub's count, so a patch cut short would have hidden the added lines past the cut. It now also compares the added lines, and a mismatch sends the rework to a second review. GitHub isn't known to cut a patch; register entry GH-18 now states the assumption.

Five notes were left out, each for its reason:

- The test patterns also match tools such as `tests/release_review.py`: the route only adds lines, the release review lists that file first, and narrowing the patterns would change every PR's size count.
- A new test that reuses an existing test's name replaces it: a line check can't see the rest of the file, so [decision record 0061](decisions/0061-a-rework-skips-a-second-review-only-when-it-is-test-commits.md) lists it for the reviewer.
- A chain costs the owner one merge per task: the owner accepted that by merging PR #295, and `docs/DEFERRED_WORK.md` records the alternative.
- The PR template's "for a chain" comments apply only to a chain, which no brief now produces, so they are revisited with the deferred chain row.
- This repo's `docs/AUTOMATION.md` §11 is brought up by the upgrade PR after the release.

The same task brought `docs/phases/phase-5.md` and `docs/PROJECT_PLAN.md` up to date with what has merged, and corrected the leftover-refs entry of 2026-12-17, which credited task 286 with a rule that came from task 271.

## 2026-12-18: Batch 15's notes on the batch workflow and the waiter

The reviews of the batch workflow and the waiter's `hung:` report (PRs #296 and #298) left small notes. This change closes them before the release whose first real use is the exit batch.

- A `hung:` line now says what to do: note it and start the waiter again on the first report, stop and restart the run on the second, and tell the owner when a run has no records. The lead's skill keeps only what the line cannot say (what it means, and the advice to raise `--hung-minutes` when merge checks are slow). This follows `CLAUDE.md` rule 4: instructions for a rare case belong in the command's output. The lead's start skill fell by well over 100 words.
- The delivery manager answers a pending, missing or doubled "For human review" section with `review`, not `second-review`, because only the reviewer writes that section.
- Tests now pin two routing lines in the batch workflow, two guards in the run-record reader and the `--hung-minutes` minimum.
- Register entry CC-25 now states what Claude Code's records are known to do, and records that an agent held on a usage limit looks hung.

## 2026-12-18: batch 19's follow-ups join Phase 5 before the milestone

Batch 19, the exit batch and the batch workflow's first real run, merged its three PRs (#313, #315, #317) and showed three problems. Every build agent's last step, `gc-factory workflow release`, exited 2, because Claude Code locks a workflow agent's worktree while the agent runs and `release` refused any lock; register entry CC-19 had said these worktrees aren't locked. The script's fallback, a step agent that settles the worktree once the agent has ended, removed all 13 worktrees, so nothing was lost, but each fallback costs an agent start. PR #315's review found ways past the merge gate's test-only rework route that `main` also passes: import aliases in a comma list or a bracketed import, an alias by assignment, a multi-line decorator with its arguments at column 0, a bracket opened mid-line, and two JavaScript run-on forms; and gaps in the test change report. And the Workflow tool refused the batch script's path in the installed plugin's folder; the lead ran a copy from its scratch folder. Claude Code's documentation says a script path must be one the session can already read, and that a plugin can ship a named workflow, which task 217 had found registers nothing on an older CLI.

The architect folded the lock into #312, which already changes `release` and `settle` and fits the size limit with it: `release` now accepts the lock whose reason names its own worktree's folder, because it never removes a worktree, and still refuses any other lock. #318 closes the rework route's gaps and the report's, each change refusing or reporting more than `main`, before the next release as the reviewer recommended. #319 puts the script's route to the owner, recommending a named plugin workflow after a live check, with the copy to the scratch folder as the fallback and the interim route; it also carries the waiter's comma-separated `--batch` example. Two notes were left out: the word count's "template" is `templates/CLAUDE.md`, so +0 was right, and the delivery manager's brief mistaking an `**Agent note:**` for the owner's comment costs one escalation and waits until it is seen (`docs/phases/phase-5.md`).

## 2026-12-18: Release 0.5.0

The plugin's version is raised to 0.5.0 in the manifest, `gc-factory version`, `pyproject.toml` with `uv.lock`, and the method template's version line. Claude Code installs an update only when the manifest's version has risen (CC-13), so this is what carries the work merged since 0.4.0 to the installed copy: the batch workflow and the switch-over that runs every batch as it, `gc-factory` refusing to merge from a checkout of the repository it acts on, the operating notes, and batch 11's, 15's and 16's follow-ups. This repo's agents run only the installed copy, so the exit batch, the batch workflow's first real run, can use it only after this release and the owner's update.

The owner called the release on 2026-12-18, after batch 15's and 16's review notes. It is the first release whose control code (the merge gate and tiers, permissions, hooks and upgrades, whose text agents act on, and the login token) the owner reviews at the release rather than PR by PR, as decision record 0059 sets; `tests/release_review.py` gives the list. Release PR: task #301.

## 2026-12-18: review patterns from PRs #322 and #323

`docs/REVIEW.md` gains one line from PR #322: a rule that walks a log while a condition holds needs a test where the condition breaks and later holds again, such as a commit followed by a reset back, or "stop at the first break" and "skip the breaks" pass the same tests. The line about matching an alias in every syntax also names a list continued with a backslash, which PR #323 found. Both are wording only, so a later docs change can reword or remove them.

## 2026-12-18: two review patterns from PR #315 added to REVIEW.md

The reviews of PR #315, which made the test-only rework route refuse aliases, decorators and open brackets, found two kinds of defect that apply to any code that reads Python source line by line. A check that spots an alias must match every syntax the aliasing line can take, not only `import x as y`. A look-ahead keyed on indentation is fooled by lines inside brackets, which Python lets sit at any indent. Both are now lines in the Gates section of `docs/REVIEW.md`, so the next worker who writes such a parser checks for them before a reviewer has to.

## 2026-12-18: the test-only rework route refuses alias, decorator and bracket forms it missed

A rework after the independent review may skip a second review when every commit since is a `test:` commit and the diff only adds lines to test files (the test-only rework route). PR #315's review (task 311) built added lines that still switched an existing test off and ran them: pytest exited 0 with the failing test skipped, and under Node an `expect` never ran, yet the route passed the rework. The gaps were an alias in a comma list (`import json, pytest as p`) or a bracketed import (`from pytest import (` then `exit as stop,`), an alias made by assignment (`m = pytest.mark`, then `pytestmark = m.skip`), a multi-line `@pytest.mark.parametrize(` whose argument line sat at column 0 above an existing test, a bracket opened in the middle of a Python line (`x = (lambda:`), and two JavaScript lines that run on into the next (`true ? 0 :` and `run(); if (false)`). Decision record 0061 also claimed two of these were refused. The same review found that the test change report (`gc-factory tier tests`) missed a change more than three lines below an assertion's first line, where the hunk starts below it, and a change to a column-0 line of a triple-quoted expected value. Each was already on `main`, so the fix is in task 318, before the next release carries them to the alpha-test project.

The route now refuses each form, with new checks added beside the old ones and none removed. The skip pattern also refuses an alias in a comma list, any bracketed import from `pytest`, `_pytest`, `unittest`, `os`, `posix` or `sys`, a `skip` or `exit` name followed by `as`, a name bound to one of those modules or an attribute of one, and any `pytestmark`. The check for added lines that change the existing lines below them also refuses a line with more opening brackets than closing ones above an existing line, a Python decorator that no added `def` or `class` follows before an existing line, and the two JavaScript run-on forms. The test change report now walks on through the head's file above a hunk (fetched once per file, and only when needed), starts from the line that opened a triple-quoted string, and walks past a `def` or `class` nested inside an assertion's block, so a change inside a function defined in a `with pytest.raises(...)` block is listed under that block.

The new refusals cost an extra review for a few harmless reworks, such as an `import numpy as np, os` or an `argv = sys.argv`; record 0061 lists them, and the forms still left to a second review, such as `getattr(pytest, "skip")`. A replay over this repo's last 600 commits refused nothing the old route passed. See [decision record 0061](decisions/0061-a-rework-skips-a-second-review-only-when-it-is-test-commits.md).

## 2026-12-18: the test-only rework route sees decorators, open brackets and aliases

A rework after the independent review may skip a second review when every commit since is a `test:` commit and the diff only adds lines to test files (the test-only rework route). The reviews of batch 17 (PRs #306, #307 and #308) found more added lines that still switch an existing test off. An alias made by an import, such as `import unittest as u` followed by `@u.skipIf(True, "later")`, hid the skip from the pattern. So did `raise pytest.exit.Exception(...)`, `_pytest.outcomes.Skipped`, `posix._exit(0)`, Vitest's `test.skipIf(true)` and an empty `@pytest.mark.parametrize("tmp_path", [])`. An `@lambda f: None` decorator above an existing test replaced it. A JavaScript `if (false) {`, `false &&` or `const later = () =>` above an existing `expect(...)` kept it from running, as did a brace-less `if (false)` with a trailing comment. One `addopts` line in a `tests/pytest.ini` deselected any test. Every one of these was already in the installed 0.4.0, so the notes were carried past the 0.5.0 release to task #311 rather than delay it.

The route now refuses each in code. The skip pattern refuses the alias at the line that makes it: any `as` in an import of `pytest`, `_pytest`, `unittest`, `os`, `posix` or `sys`, anything from `_pytest`, an exit imported under its own name, and any call whose name starts `skip`. It also lists the new forms. The check for added lines that change the existing lines below them now also refuses a decorator over existing code and a line that ends in an open bracket above an existing line, and a trailing comment no longer hides a continuation. Any change to a file that defines how the checks run, such as `tests/pytest.ini`, now needs a second review. The test change report (`gc-factory tier tests`) now lists a change inside an existing assertion that spans several lines, or inside a `with pytest.raises(...)` block, under the assertion's first line. Before, it listed only a changed first line.

Decision record 0061 still leaves some cases to a second review: an alias of any other module (a JavaScript `const { skip } = test`), an alias made in a line the patch doesn't change, an empty `parametrize` list written over several lines on a new test, and what needs the rest of the file. The new refusals cost an extra review for a few harmless reworks, such as an `import os.path as osp` or a call such as `skip_header(`. See [decision record 0061](decisions/0061-a-rework-skips-a-second-review-only-when-it-is-test-commits.md).

## 2026-12-18: the test-only rework route sees new blocks over existing lines

A rework after the independent review may skip a second review when every commit since is a `test:` commit and the diff only adds lines to test files. The idea is that adding lines to tests can only add tests. PR #303's review showed that was not so: an added line can switch existing tests off without removing anything. An `if False:` or a `def helper():` at column 0 inside an existing test makes the test's remaining lines the body of the new block, so pytest runs the test with its assertions skipped. Opening a `"""` above existing lines and closing it below turns them into a string. `__test__ = False`, `del test_x`, a bare `skip(...)` after `from pytest import skip`, `@unittest.expectedFailure`, `collect_ignore_glob` in a `conftest.py`, and Jest's `xtest(`, `fit(` and `test.failing(` all passed the route too, as did an added `yield`, an `os._exit(0)` and a trailing `\`.

The route now refuses each of these in code, where one line, or a short look ahead in the same hunk, shows it. A new check, `changes_lines_below`, finds an added line that is less indented than the existing code below it, that an existing line continues, or that opens a string or comment over existing lines. The skip-marker pattern covers the new forms, which the test change report (`gc-factory tier tests`) lists too. Any change to a `conftest.py` needs a second review, and `yield` is treated like `return`. The shape #303 let through, an added column-0 `def` inside an existing test followed by a `return` under an `if`, is now refused.

What needs the rest of the file or the meaning of the code stays with a second review, and decision record 0061 now lists it: a test switched off through a name the line doesn't show, a new test that reuses an existing test's name, other test infrastructure, a bracket or JavaScript template literal left open over existing lines, a quote inside another string, and whether a new test proves anything. The batch workflow already sends every rework after a review to a second review; the route is the fixed check behind it. See [decision record 0061](decisions/0061-a-rework-skips-a-second-review-only-when-it-is-test-commits.md).

## 2026-12-18: copies of rebased branches are tidied, and `release` works inside its agent

`gc-factory lead start` kept about 65 agent worktrees (560 MB), 46 of them reviewers' copies of PRs that had merged days before, and called them "not merged yet". A reviewer reads a PR in a worktree detached at `origin/<branch>`. When the branch is rebased before it merges, as a stale base, a conflict or a rework often makes it, the merged PR holds the new commits and the reviewer's worktree points at an old one that no branch holds. `tidy_worktrees` judged a detached worktree by whether its commit is on the default branch, so the answer stayed no for ever. The batch workflow's settle step had the same gap: it called such a commit "unpushed", saved a leftover ref and kept the worktree.

Both now read the worktree's HEAD reflog. `lead.pushed_copy` returns the branch a worktree copied when HEAD has not moved since it checked out `origin/<branch>`, or since `gc-factory workflow release` detached it with nothing unpushed; `release` marks that detach with the reflog message `gc-factory release: pushed <branch>`. `lead start` counts such a copy as merged once that branch is a merged PR's head, and settle counts it as clean. A copy with a commit of its own, one detached at a commit by its ID, and a locked one are still kept; one with files left in it still goes to the owner's command. Nothing is removed with `--force`. The tests had missed this because every detached worktree in them sat at `origin/main` and none rebased a branch after copying it, so `docs/REVIEW.md` now names that pattern.

The first real batch run (batch 19, run `wf_f0084d37-e2f`) showed a second gap. Claude Code locks a workflow agent's worktree while the agent runs, with the reason `claude agent <folder name> (pid <pid> start <n>)`, and `release` refused every locked worktree, so it never ran inside an agent; the script's settle fallback cleaned up instead, at an extra agent start each time. `release` only saves a commit and detaches a branch, which a lock does not guard against, so it now accepts the lock whose reason names its own worktree's folder (`workflow.own_agent_lock`) and refuses any other. `settle`, `free` and `lead start` still leave every locked worktree alone, since they run from outside and a lock then may mean its agent is still running. Register entry CC-19 in `docs/DEPENDENCY_ASSUMPTIONS.md`, which said these worktrees aren't locked, now says what the run showed.

## 2026-12-19: The batch workflow runs by name

The first real batch run showed that Claude Code refuses a `scriptPath` inside the installed plugin's folder. The lead had to copy the script to its scratch folder. Claude Code's documentation offers a better route: a plugin registers workflows through its manifest's `workflows` field and the lead runs one by name. Task #217 had found the opposite, but on a CLI 13 releases older, and without running a named workflow. A live check on 2.1.353 showed a named plugin workflow starting with no refusal.

The plugin now registers `scripts/workflows`, the script is named `batch`, and the lead-start skill calls `gc-factory:batch`, with the copy route as a fallback. The skill's waiter examples also show `--batch` IDs comma-separated, since the waiter rejects spaces. See [record 0064](decisions/0064-the-batch-workflow-is-a-named-plugin-workflow.md).

## 2026-12-19: The handoff note is rewritten at every batch start and close

The lead used to rewrite its handoff note only at a checkpoint, decided by `gc-factory lead context` from the size of Claude Code's session transcript. Between checkpoints the note went stale, and it grew into about 600 words of history that the Phase Log already holds.

On 2026-12-19 the owner decided to make the note simple and always current. The lead now rewrites it at every batch start and close, as a statement of the work in flight of at most 250 words, with no history. The counter, the command, `[limits] checkpoint_tokens` (now a refused removed key) and the restart suggestion are gone, and one undocumented dependency, the transcript format, no longer serves the lead. The compaction hooks stay.

Decision record: [0066](decisions/0066-handoff-note-at-every-batch.md), which supersedes the checkpoint in [0019](decisions/0019-lead-context-checkpoint-and-compaction-hook.md).

## 2026-12-19: The owner settles the backlog outside Phase 5's batches

Seven tasks had sat outside Phase 5's batches, most of them held since Phase 4 or 4B. On 2026-12-19 the owner decided each one in chat, and the plan now says where each stands.

- **The context counter (#28)** is released from its hold with a new scope. The lead rewrites its handoff note at every batch start and close, not every three batches, and the note becomes a short statement of the work in flight, with the history left to the Phase Log. `gc-factory lead context`, which read Claude Code's undocumented session transcripts to count the lead's tokens, goes, and so does the suggestion that the owner restart a session to save usage. A new decision record will supersede record 0019's checkpoint.
- **Parallel work as a setup choice (#107)** was written for delivery managers that no longer run batches. It is now a question on the project's priority: more parallel work, today's behaviour and the default, or more regular milestone check-ins, with one batch run at a time, smaller batches and smaller phases. A new command, `gc-factory pace`, prints what the choice means at the moments the lead and the architect need it, so no brief carries both versions. It no longer waits for #28: the two share files but neither needs the other.
- **A simpler first-time setup (#88) and how goals and agent judgement reach agents (#89)** are each bigger than what Phase 5 has left, so they open Phase 6, which is not yet designed. That phase also starts from an open question: whether batches keep running as the batch workflow or move to a Python driver, because the lead's first count of orchestration tokens over the workflow batches came out above Phase 4B's baseline rather than a third below it.
- **The evaluation suite's next run (#22) and a fixture without the convention (#25)** close, and move to `docs/DEFERRED_WORK.md` with what resuming them needs: a reworked fixture, a new smoke run and a fresh cost estimate. Phase 3 stays stopped after its first run.
- **The marketplace listing (#24)** stays parked, outside any phase's exit, until the owner takes it up.

## 2026-12-19: What the project favours is a setup choice

Every project had the same trade-off between how much runs at once and how often the owner reviews a milestone: two batch runs at once, batches of about 5 to 8 tasks, phases as large as the design made them. `factory-init` now asks which the project favours, stored as `[pace] priority`: more parallel work (the default, today's behaviour) or more regular check-ins (one run at a time, batches of about 3 to 4 tasks, phases of about ten tasks). The new command `gc-factory pace` prints what the answer means, so the lead-start skill and the architect's brief name the command instead of carrying a fixed size, and the waiter prints no `closing:` line when only one run is allowed. The key is read from the default branch, as `[limits]` is. See [0067](decisions/0067-pace-is-a-setup-choice.md).

## 2026-12-19: Phase 5 design: retiring the test-only rework route, and batch 22's notes

The owner decided on 2026-12-19 to retire the merge gate's test-only rework route, by which a rework made only of `test:` commits merged on its first review if its diff only added lines to test files. The route's pattern list had needed hardening five times in four days, and the lead found a shape it seems to miss: an added autouse fixture that stubs the code under test. The owner weighed comparing the tests that pass before and after a rework and rejected it, because it would not catch the stub and needs plumbing for each test runner.

The design adds three tasks before the milestone. #332 changes the rule in the gate's code and in every document that states it, with a decision record superseding 0061; it is Tier C and the owner merges it. #333 deletes the line checker #332 leaves unused, keeping the test change report's skip pattern; the work is two tasks only because one PR would pass the size limit. #334 records in register entry CC-18 that batch 22's launch from the terminal showed no warning and asked for no approval, and corrects three phrases PR #328's reviews found stale. The release the milestone waits on should carry #332 and #333.

## 2026-12-19: Release 0.5.1 now, the rework-route retirement later

The Phase 5 design had one release left before the milestone, to carry the worktree fixes (#312), the tightened rework route (#318), the named batch workflow (#319) and the retirement of the test-only rework route (#332, #333). On 2026-12-19 the owner decided to release 0.5.1 now, from `main` as it stands, so that both projects get what has merged since 0.5.0 without waiting for #332 and #333. Those two go in a later release, which the milestone waits on.

The same change records the owner's first terminal observation of a workflow launch (batch 22, auto mode, no warning and no approval asked) in register entries CC-18 and CC-21, and corrects phrases that still called #319 the owner's choice and awaiting the owner's merge (PR #326 has merged) or tied the lead to the VS Code extension.

## 2026-12-19: Release 0.5.1

The plugin's version is raised to 0.5.1 in the manifest, `gc-factory version`, `pyproject.toml` with `uv.lock`, and the method template's version line. Claude Code installs an update only when the manifest's version has risen (CC-13), so this carries batch 19's follow-ups and the named batch workflow to the installed copy in both projects: worktree copies of rebased, merged branches are removed and `gc-factory workflow release` works in its own agent's locked worktree (#312), the test-only rework route refuses more forms (#311, #318), the waiter skips a comment headed **Agent note:** (#309), and the batch workflow runs by name, `gc-factory:batch` (#319).

The owner called the release on 2026-12-19, before #332 and #333, so both projects get these now. #332 and #333 retire the test-only rework route and go in a later release, the one the phase's milestone waits on. Until then 0.5.1 still carries the route, with its known gap. Release PR: task #336.

## 2026-12-19: Every rework after a review needs a review of the head

The merge gate no longer lets a rework made only of `test:` commits merge on its first review. Until now, a review of an earlier commit covered the head when every commit since was a `test:` commit, a **Resolved** line named the head, and the diff only added lines to test files that matched none of a list of forms that switch a test off. That list was hardened five times in four days, and an added autouse fixture that stubs the code under test passed it. The owner decided to retire the route rather than harden it again, and rejected comparing the tests that pass before and after a rework, which would not catch a stub and needs plumbing for each test runner.

A review now covers the head only when it names the head, was posted after the head commit, or checked a head of which the current head is a rebase with every commit unchanged. The batch workflow already sent every rework to a second review, so the change costs at most one review for a test-only rework made outside a workflow run. The line checker the route used is left unused, for task #333 to delete; the test change report keeps its skip pattern. See [decision record 0065](decisions/0065-every-rework-after-a-review-needs-a-review-of-the-head.md), which supersedes 0061 (task #332).

## 2026-12-19: Review register names two more trust-the-settled-thing patterns

Reviews in the latest batch found two defects the register did not name. In PR #348, a design copied a `[pace] priority` decision from task #340's body, but a later owner note on task #107, where the decision belongs, had overtaken it. In PR #349, a consumer of a pattern was removed, which left an alternative in the pattern that only a test of the matched text had kept distinct, so the claim that every alternative was still tested was wrong. `docs/REVIEW.md` now lists both: the first under "Designs and reports", the second under "Tests that can fail". The lines can be reworded or removed at the milestone.

## 2026-12-19: Review register names two defects from PR #343

Reviews of the release PR #343 found two defects the register did not name. Its "For human review" section described the Needs-human marker inside backticks, and the merge gate matched it all the same, so the waiter reported an open item. Its list of register entries covered only the Claude Code section and called an entry silent that the register says fails loud. `docs/REVIEW.md` now carries both: a PR body writes the marker without the bold, and a release PR lists every section of the register and takes "silent" from each entry's "If wrong" line.

## 2026-12-19: Review register names the stale-status pattern

Reviews in batch 24 found a defect the register did not name. PR #337 (task #334) corrected the Tier C merges bullet in the Phase 5 design and left #319 marked `needs-human` in the epic list and the task graph. `docs/REVIEW.md` now says that when a task's status changes, every mention of the task in the design is searched, not only the place the task's details name. It sits beside the PR #80 entry, which covers figures, not statuses and labels.

## 2026-12-20: The owner's decisions for Phase 6: tagged releases, and a review of the rules

On 2026-12-20 the owner decided how versions and releases work from now on. A version rises at the end of a phase, or mid-phase when there is a clear need, and not at all while a project has `[tiers] early_project` on. Each release gets a `v<version>` tag and a GitHub release. For this repo the marketplace entry will point at the tag, so an update installs exactly the commit the owner reviewed in the release PR, and merges to `main` no longer have to wait for the owner's update. The architect first filed this as six tasks (#357 to #362); the owner found that too many for the work, and it was consolidated into two, #358 for this repo and #359 for projects, both in the Phase 6 milestone and filed only, until the owner says build. #358 would close the risk that the installed plugin is not the reviewed commit (`docs/RISKS.md` entry 11).

The same day the owner found that the factory had become very risk averse and slow. #88, which was a review of the owner's first-time setup, became a review of the whole factory in two parts: first every rule agents follow, each weighed against the failure it prevents and "Cost of failure", then the first-time setup. Part 1 comes first because its cuts may change what the rest of Phase 6 builds.

## 2026-12-20: Phase 5 closes: batches run as a workflow, short of the token target

Phase 5 set out to script the delivery manager's batch loop and stop the lead waking on a timer. It closes with every task merged ([milestone report](milestones/phase-5.md)). Batches run as the named workflow `gc-factory:batch`, the delivery manager makes only judgement calls, the lead waits on `gc-factory status --wait`, and `gc-factory deliver` takes a reviewed PR through delivery. The plugin went from 0.3.0 to 0.6.0 in four releases, and this repo's method copy followed it to 0.6.0 (PR #367).

The exit aimed for a third fewer orchestration tokens per merged PR than Phase 4B's last batches (591,836; lower is better). The first four workflow batches came to 748,268 and batches 23 to 30 to 451,750, so the target of about 394,600 was missed. The delivery manager's share fell as designed, but the other agents, mostly the workflow's step agents, added about as much back, and the lead's share rose with long sessions. Whether batches stay a workflow or move to a Python driver is for the owner's answer at the milestone's sign-off.

Agents merged 53 of 71 plugin PRs (75%, against 67% in Phase 4B), helped by moving the owner's review of control code from each PR to each release (record [0059](decisions/0059-control-code-reviewed-at-each-release.md)). At least 6 of those 53 needed a later fix (11%, 7 counting PR #291), over the target of 1 in 10 again, so Phase 4B's condition puts option A, sending PRs that add a command or CI template to the owner, to the owner's decision. Four residual risks were accepted and added to `docs/RISKS.md`. The cost of failure is unchanged for Phase 6.

## 2026-12-20: Release 0.6.0, so both projects get the rest of Phase 5

Release 0.5.1 carried Phase 5 as far as 2026-12-19. Since then `main` has gained the rest of it: every rework after a review needs a review of the head and the old rework route is gone (#346, #349), the lead's handoff note is rewritten at each batch start and close and `lead context` is gone (#347), and the project's priority is a setup choice read by `gc-factory pace` (#355), with documents and a narrative fold check besides. On 2026-12-20 the owner decided to release now, so the milestone demo runs on what is installed.

The version is 0.6.0, not 0.5.2, because the update refuses a config key that 0.5.1 accepted (`[limits] checkpoint_tokens`), so projects have to change their config before updating.

## 2026-12-20: A task the owner merges needs the `needs-human` label

The release task for 0.6.0 (PR #364) said in its notes that the owner merges it, but it carried no `needs-human` label. The tier comes from the diff and the labels, not from the text, so the PR stayed at Tier B. The delivery step's `gc-factory tier merge` could have merged it before the owner read the release review.

`docs/REVIEW.md` now says that any task the owner merges, such as a release, needs the label. The review pattern about the tidy step already matches decision record 0068 (merged worktrees are removed with their leftover files; unmerged or uncommitted-in-unmerged work is never deleted), after PR #365, so it needed no further change.

## 2026-12-20: The tidy step removes merged worktrees with their leftover files

`lead start` and `lead finish` could not remove a merged worktree that still held uncommitted files, because the tidy step never forced a removal and the settings deny `--force` to agents. They printed a command for the owner to paste, and worktrees piled up between pastes. The owner decided that an agent must commit its work at the end of a task, so files left in a merged worktree are not needed, and that saving them first would only build up a different kind of junk. The tidy step now removes each unlocked, merged worktree with no rebase, merge or cherry-pick in progress, using one `--force` when it holds leftover files, which still refuses a locked worktree. Unmerged, locked and mid-operation worktrees are kept and listed as before, and the owner's command appears only when a removal fails. This replaces the owner's rule of 2026-12-05 that the tidy step never forces. See [0068](decisions/0068-the-tidy-step-removes-merged-worktrees-with-their-leftover-files.md).

## 2026-12-20: A review's Checked at line decides which commit it covers

The merge gate counted a review as covering a PR's head if the head's short SHA appeared anywhere in the review's text. A review of an older commit, with a `Checked at <older sha>` line, still counted for the head when it mentioned the head in passing, such as "a push to <head> landed while I reviewed". PR #402's reviewer showed this. Now a review with a `Checked at` line covers only what that line names: the head, or an earlier head of which the head is an unchanged rebase. A review without the line still covers the head by naming it in its text. This tightens the gate, so the owner reviews it at the release, with the rest of decision record [0072](decisions/0072-a-review-covers-the-head-only-by-naming-it.md)'s rule.

## 2026-12-20: The Checks done line only for code or tests

The merge gate refused any PR whose latest independent review had no `Checks done:` line naming the red check, the mutation check, the test change report and `docs/REVIEW.md`. For a PR of documents or briefs alone, the red and mutation checks have nothing to test, so reviewers wrote "n/a" against each, about 80 words a review, and a missing or malformed line refused such PRs for no gain. The gate and the queue now require the line only when the PR changes a file the project's size rules count as source or as a test, by its new or old path, leaving out generated files. A line that is present is still read, so a check it says was not done still stops the merge. The reviewer brief and the method's §7.3 and §9 say the same. This loosens a gate condition, so it waited for the owner's yes to question 1 of the rules review (#390), and the owner merges it. It is group 5 of the rules review's cuts. See [0073](decisions/0073-the-checks-done-line-only-for-code-or-tests.md) (task #391).

## 2026-12-20: A finish starts nothing new

On 2026-12-20 the owner asked the lead to finish its session, and the lead started a batch run anyway. The finish skill told the lead to wait for a running run and then handle its result as the start skill does, and that includes starting the next batch, a one-off worker or the architect. A run started during a finish stops when the session ends, which cuts off its agents' work.

The finish skill now says a finish starts nothing: no run, one-off agent or architect, even for Ready tasks, an orphan PR that needs work, or a result that arrives during the finish. A run's result is recorded in the Phase Log and the handoff note, and the handoff note's next step names what would have started. The same holds when the idle shutdown starts the finish. A later, explicit request from the owner in the same chat still wins.

The measure is runs or agents started after the owner asked the lead to finish: one in Phase 5, with a target of none flagged by the owner in Phase 6.

## 2026-12-20: a fresh task's first build agent takes the usage reading

A task that starts fresh in the batch workflow no longer has a usage step agent of its own. Its first build agent (the test author, or the worker when there are no tests to write) runs `gc-factory workflow step --usage` as its first command, returns the reading in its answer and stops with status `paused` when the reading says to pause. Pacing rules are unchanged. A task carried in with a branch keeps its usage step, which also frees the branch.

Why: each step agent start costs about 35,000 to 40,000 tokens of context, and Phase 5's step agents took a larger share of the orchestration tokens per merged PR than its target allowed. A build agent runs commands anyway, so the reading costs it almost nothing. The owner kept the batch workflow (option A of the driver question) at Phase 5's sign-off.

One consequence: a reading that lowers the limit arrives while its own agent is already running. That agent carries on, and the lower limit holds later starts.

## 2026-12-20: the lead files a task before it opens any PR

In Phase 5 three PRs the lead opened itself (method upgrades #274 and #310, and #367) reached the owner with no independent review. The batch workflow, which runs every review, takes only items tied to a task, so a PR opened with no task never meets a reviewer or the delivery step.

The rule is now stated in each of its homes: the lead's list in `templates/docs/AUTOMATION.md` §5.1, step 4 of `skills/lead-start/SKILL.md`, and the `new documents` and `method version` rows of `skills/factory-doctor/SKILL.md`. Before the lead opens a PR itself, it files a task (or names an open one), the PR's header closes it, and the lead puts the PR into a run as an item `from: "needs-review"`. A method upgrade runs on a branch `task-<ID>-factory-upgrade` in place of the fixed `task-factory-upgrade`. The milestone report PR is the one exception: `/gc-factory:lead-milestone` starts its reviewer.

The text can't be a command's output, because no `gc-factory` command opens these PRs; the lead does it by hand. The target is 0 such unreviewed PRs in Phase 6, counted at the milestone.

## 2026-12-20: the lead's how-to for rare cases moves into `gc-factory steps`

The rules review (`docs/RULES_REVIEW.md`, group 3) found that about 1,400 of the lead start skill's words describe one particular case: an escalation of a given type, a rare waiter exit, or a usage pause. Most sessions meet none of them, yet each session reads them all.

- A new command, `gc-factory steps <topic>`, prints the steps for one case. For a usage pause, `--reset` takes the reset time and the output includes the one-shot check's `CronCreate` call, with the minute worked out and kept off :00 and :30.
- The waiter ends its output with a `do:` line for each rare kind of line it printed (`stalled:`, `hung:`, `needs-human:`, `unreachable:`), so the lead is told which topic to read.
- The skill keeps each case's purpose and every limit that guards a failure that matters, and names the topic. The lead's count falls from 5,532 to 4,527 words.
- Four smaller cuts: the Phase Log note carries no time; the lead names its cost-of-failure line only when it refers something to the owner; idle shutdown is one paragraph; and step 2 is shorter. Each `Waived:` note goes under "Decisions to confirm".
- The batch workflow retries once, with a fresh agent, when a usage, settle or reviewer step or a judgement call returns nothing, and escalates on a second empty answer. A test author, worker or delivery step that returns nothing still escalates at once, because its partial work or half-finished merge needs the lead's look. A retried usage reading keeps its first sequence number, so a first build agent started in between can outrank it; the next reading corrects that.

## 2026-12-20: A rule earns its place by the cost of failure, and the lead waives a step itself

Until now a factory step could be skipped only when the owner agreed in the chat (record 0021). The factory runs unattended for hours, so in practice the lead either followed a step that added nothing, such as starting the architect for a one-task follow-up, or stopped and waited, which was part of the slowness the owner reported. The owner agreed two recommendations from the goals and judgement proposal on 2026-12-05, and both are now in place. Record [0069](decisions/0069-a-rule-earns-its-place-by-the-cost-of-failure.md) states the judgement principle: a rule earns its place only when the failure it prevents matters by the cost-of-failure statement or can't be undone, and the Phase 6 rules review (task #373) uses it as its yardstick. Record [0070](decisions/0070-the-lead-waives-a-process-step-itself.md) supersedes 0021: the lead skips or reorders a step that doesn't fit, records it with a `Waived: <step>: <reason>` note in the Phase Log, and the milestone report lists every waiver under "Decisions to confirm" for the owner to reverse. The stop-the-line items, the tiers, the architecture rules, merging only through `gc-factory tier merge` and any step that waits for the human's word still can never be waived. The method's principle 8 and the lead's start and milestone skills changed together; this repo's own copy of the method follows at the next method upgrade.

## 2026-12-20: A malformed Checked at line covers nothing

The merge gate read a review's `Checked at` line only when a full 40-character SHA followed "Checked at" directly. A line it couldn't read, such as `Checked at e1a2136` or `Checked at commit <sha>`, counted as no line, so the gate fell back to the older rule, under which a mention of the head anywhere in the text counts. PR #406's reviewer showed a review of another commit covering the head that way. Now a review with an unquoted line starting "Checked at" covers the head only through a full SHA on such a line; without one it covers nothing. Only a review with no such line covers the head by naming it in its text. This tightens the gate, so the owner reviews it at the release, with the rest of decision record [0072](decisions/0072-a-review-covers-the-head-only-by-naming-it.md)'s rule. The test fixtures' head SHAs are now full 40-character SHAs, as the reviewer brief writes them.

## 2026-12-20: No tests of a document's wording

On PR #434 the owner rejected tests that check the wording of documents, briefs or skills as "well meaning but dumb tests that cause bloat". Agents wrote them because nothing said not to, and because some acceptance examples were phrased as "Given the skill text, when ..., then it says ...", which a test author turns into a string check.

The rule is now in all its homes: the "Testing" sections of this repo's and the template's `CLAUDE.md`, the method's §7, the architect brief (a change to documents, briefs or skills gets examples marked "No automated tests", checked by the reviewer) and the test-author brief (an example about wording gets no test, and the report says so). Each carries the same exception: checks that enforce a rule in `CLAUDE.md` stay.

Task 448 removes the existing tests of this kind. It keeps the rule 1 and 2 scans in `tests/test_plugin_rules.py`, the scan that no brief or skill calls `gh api`, and tests of code that reads documents.

## 2026-12-20: The owner's answers on the rules review and #89

The owner answered #390 in one line, "go with the recommendations on all items", and answered A on #376 the same day. So the gate will ask for a review's `Checks done:` line only when a PR changes code or tests (#391), the dependency register is checked by a rolling sample at each milestone, `claude plugin validate .` moves to the release review, and a trial of Claude Code's Bash sandbox is recorded as deferred work (#392). The Delivery review comment stays, the lead still decides a third review, and test-first and "no network in tests" get no setup choice until a second project needs one.

#89's six open recommendations were all agreed, and became three tasks grouped by file: the plugin's principles in the concept, one copy of each goal and the README's status (#429); a purpose paragraph for the lead, the architect and the reviewer, and the lead reading the concept and the current phase (#430); and a short stance on judgement in the template `CLAUDE.md` (#431). The stance was conditional on fitting in what #388 cut from the template. It does: #388 cut 456 words, and #431 is capped at 100. Recommendations 5 and 6 add words the roles read, so Phase 6 will report about 1,200 words over its word target; the target is reported, not required.

The Phase 6 design (`docs/phases/phase-6.md`) and `docs/GOALS_AND_JUDGEMENT_PROPOSAL.md` record the answers and the order.

## 2026-12-20: Phase 6 design: a simpler factory

Phase 6 was designed before Phase 5's milestone report was signed off, by the owner's decision of 2026-12-20 (Phase Log #370), after the owner found the factory had become very risk averse and slow. Its proposed goal is a simpler factory: fewer rules, weighed against the cost of failure, and fewer steps for the owner when setting up a new project (`docs/phases/phase-6.md`).

The phase starts with a review of every rule agents follow (#373), because its cuts decide most of the rest; the cut PRs and the owner's questions are filed from it once it merges. Beside it run the judgement principle and the lead's own waivers of process steps (#374, two recommendations of #89 the owner agreed on 2026-12-05) and a first test written at setup, so a new project's merge check passes from the start (#375). The owner is asked whether `factory-init` may write the permission settings into the setup PR (#376), and the setup handover follows the review (#377). One task, one step agent fewer per task in the batch workflow (#378), waits on the owner's answer to whether batches stay a workflow or move to a Python driver. Tagged releases (#358, #359) stay on hold. The plan's Phase 6 entry is left to Phase 5's report PR, which rewrites it; the design file holds the entry it proposes.

## 2026-12-20: Phase 5 signed off; Phase 6 in the plan

On 20 December the owner chose to design and build Phase 6 before signing off Phase 5, rather than leave the agents idle while the milestone report waited. Only the work that depended on the open driver question, whether batches stay a workflow script or move to a Python driver, waited for the sign-off. The rules review and two of its cuts (#385, #386) merged in that time.

The owner then merged the Phase 5 report (PR #371) with no comment, which takes both of its recommendations. Batches stay the batch workflow, and orchestration tokens per merged PR are measured again over Phase 6's batches, because a driver would remove only the step agents' share and whether a headless run can use the plugin's agents is untested. The rate of agent merges needing a later fix, over its target again, is accepted again rather than sending PRs that add a command to the owner, because every such fix merged before a project ran the code. The one task that waited on the driver question, one step agent fewer per task (#378), went into a run the same day.

The plan's Phase 6 entry now carries the design's goal, epics, exit criterion and demo, which the design had proposed while the report was open. The report's three addressed items were filed: the lead files a task before it opens any PR, so a batch run reviews it (#413); a finish starts no run or agent (#414); and the batch workflow tells its reviewer what a `docs/REVIEW.md` line is, with "no new pattern" a note rather than an escalation (#412). The first two are `process` tasks the owner merges. The deferred entry on the review-coverage check's "posted after the head" route is gone, because PRs #402, #406 and #410 closed that route ([0072](decisions/0072-a-review-covers-the-head-only-by-naming-it.md)).

## 2026-12-20: The principles have one home, in the concept

The plugin's guiding principles were spread over four documents, and two of them ("controls in proportion to the cost of failure" and "agents are trusted with judgement") were in none of the lists. The concept's Purpose also restated the method's goal in slightly different words from the method itself, so the two copies had drifted. This follows recommendations 1, 3 and 4 of #89, which the owner accepted in #390.

`docs/PROJECT_CONCEPT.md` now has a short Principles section, one line each, linking decision records 0016 and 0069. Its Purpose keeps the goal as its opening paragraph and adds a sentence on the plugin's own purpose. The method's opening bold paragraph now carries the same words, kept in step by hand: the owner wants the goal stated in the concept, and the method ships to other projects, so it can't link back to the concept. A test that compared the two texts was dropped as bloat. `docs/ARCHITECTURE.md` keeps its technical design principles and points to the concept for the guiding ones. `README.md`'s Status no longer says the plugin is being extracted in three phases. It says the plugin is in development and links the plan for the current phase, so it doesn't go stale at each milestone.

## 2026-12-20: Purpose paragraphs for the judgement roles

The lead, the architect and the reviewer make the calls rules can't anticipate, but none of their briefs said what the role is for. A rule was then applied literally, which fed the Phase 5 finding that the factory had become risk averse and slow. Each of the three now opens with a short paragraph saying what the role is for, with the cost of failure in `CLAUDE.md` as the measure of how much a problem matters. This is recommendations 5 and 8 of #89, chosen by the owner in #390.

The lead also had no step that read the project's goals. It now reads `docs/PROJECT_CONCEPT.md` and the plan's current phase before it checks a design (step 3) and before it prepares a milestone (step 6). `templates/docs/AUTOMATION.md` §5.1 already said the lead keeps the work aligned with the goals, so the method is unchanged. The worker, test author and delivery manager briefs are untouched.

## 2026-12-20: A rolling sample of the register, and the manifest check at the release

Two of this repo's own checks cost more than they returned. The milestone check of every `silent` entry in the dependency register was not being done, and `claude plugin validate .` before every PR had caught nothing on record. On the owner's answers to questions 4, 5 and 6 in #390 (rules review, group 6), each review point (each factory analysis, each milestone, and before every plugin release or update) now confirms a sample: the entries the Claude Code or `gh` release notes touch, plus the three confirmed longest ago or never ([0074](decisions/0074-the-milestone-checks-a-sample-of-the-register.md), superseding the cadence of 0049, including the full sweep before a release). `claude plugin validate .` runs at the release review instead of before each PR. The Bash sandbox trial is recorded in `docs/DEFERRED_WORK.md` with the three results it must show; every deny rule stays until then.

## 2026-12-20: A review covers the head only by naming it

The merge gate accepted a review as covering a PR's head commit if it was posted after that commit's committer date. That let through a review of an older commit: a commit's date is whatever its maker set, and a review of an older commit can post after a later push. Every review the reviewer brief writes names its head on a `Checked at` line, so the route covered no honest review the other two missed. A review now covers the head only by naming it, or by naming an earlier head of which the head is a rebase with every commit unchanged. Closing the route tightens the gate, so the owner reviews it at the release rather than as a question.

The rule that any change after a review needs a review of the head is now stated once, in the method's §8. The delivery-manager brief keeps only the actions it takes, and the lead's skill only its choices after a failed second review and the limits that guard a failure that matters. This is group 2 of the rules review's cuts. See [0072](decisions/0072-a-review-covers-the-head-only-by-naming-it.md) (task #386).

## 2026-12-20: The rules review's cuts filed as tasks

With the rules review merged (`docs/RULES_REVIEW.md`, PR #382), its cuts became tasks, one per group of rules so that each rule changes in one PR across all its homes: the step-agent briefs (#385), the review of the head, including closing the gate's "posted after the head" route (#386), the lead's case-by-case steps moved into a new `gc-factory steps` command (#387), and the `CLAUDE.md` files, with this repo's rules 1 and 2 turned into tests (#388). The cuts that loosen a limit the owner holds (#391, #392) are filed without `agent-ready`, and their questions, with #89's six open recommendations, are in one issue for the owner (#390), which points to the settings-file question (#376). The setup handover (#377) was revised from the review, which cut no setup question or doctor check: its offers are asked in one form only after every dry run has been shown. A flaky queue test that failed three full runs that day was filed as #389. The trim of the lead's step 2, which the review had expected of #374, went to #387 with the Phase Log's handling of #374's `Waived:` notes, and the review's three lines that named #374 for it were corrected.

The design's exit now reports the word count against its target of a fifth fewer, rather than requiring it, as it already did the token figure: the review's estimate meets the target with no slack, and a required count would reward cutting words over cutting rules. Record numbers 0072 to 0074 are reserved for #386, #391 and #392 (`docs/phases/phase-6.md`).

## 2026-12-20: Every rule reviewed against the cost of failure

Phase 6 set out to make the factory simpler and quicker, after the owner found it "very risk averse and slow". [`RULES_REVIEW.md`](RULES_REVIEW.md) is the first step (task #373, part 1 of #88). It lists every rule agents follow. For each rule it records the failure the rule prevents, and whether this repo's cost-of-failure statement calls that failure cheap or one that matters. It also records whether the rule has ever caught anything, what it costs, and whether to keep, cut, loosen or merge it.

**The finding.** The five core controls stay, and four of the five have a recorded catch (the login token's handling has none, but a leak can't be undone):

- merging only through `gc-factory tier merge`;
- the fixed Tier C list;
- trusting only the owner's login;
- the login token's handling;
- no third-party content.

The cost lies elsewhere:

- the lead skill's step-by-step handling of each waiter exit and escalation;
- harness rules repeated in four briefs;
- the reviewer reading every decision record for each review.

Six PRs would cut about a fifth of the roles' words, which is Phase 6's target. Two of the six wait for the owner's answers to eight questions. Each answer would loosen a limit or a check the owner set. The review also recommends closing the review-coverage check's "posted after the head" route. Every honest review already names the commit it checked, so closing the route tightens the gate and loses nothing.

**Why it was done this way.** "Fired" counts only catches written down in the repo's records, because issue and PR comments are not a record anyone curates. So a rule with no record may still have earned its place. Cheap rules with no record are recommended for a cut or a loosening. The exceptions are rules that cost nothing until they fire, such as the workflow's limit of six judgement calls per task: cutting them saves nothing.

## 2026-12-20: Two routes to the permission settings accepted as risk 13

The reviews of PRs #437 and #457 found that an agent can change the permission settings without an edit the snippet denies. A shell write can replace `.claude/settings.json`, including `gc-factory settings > .claude/settings.json`, which the snippet allows; and a test run through the allowed `uv run pytest` can add allow rules to the git-ignored `.claude/settings.local.json`, where no merge applies. The owner accepted both as residual risks in the lead's chat, relying on the "Matters" line about agents loosening their own limits: each needs a deliberate act, predates the PRs, and has not been seen. `docs/RISKS.md` entry 13 names both files (PRs #444 and #457), and record [0071](decisions/0071-factory-init-writes-a-new-settings-file-on-the-owners-yes.md) states the route plainly instead of claiming there is none. The doctor now warns about allow rules beyond the snippet in either file (PRs #459, #463 and #467), which shows an added rule at its next run, after the fact.

## 2026-12-20: First-time setup in two forms, the setup check at the first session, and a two-step handover

Setting up the factory asked the owner about ten questions one at a time, then four separate yes-or-no offers, and left several steps after it: apply the permission settings, merge the setup PR, run `/gc-factory:factory-doctor`, then `/gc-factory:lead-start`. On the first alpha-test project the owner found it felt like a checklist done by hand (#88), and the first batch then surprised the owner with Claude Code's warning that the workflow is expensive. The rules review (`docs/RULES_REVIEW.md`) found no setup question or doctor check to cut, so this change keeps them all and changes how they are asked (#377).

`factory-init` now asks its free-text questions in the chat and its four setting questions in one form, and asks about another infrastructure tool only when it found one. It then shows everything its offers would change in one message (the bootstrap's and protection's dry runs, the auto-mode fragment, what the launcher reports, and the settings snippet) and asks which to take in one more form; nothing is applied before it has been shown. On the owner's answer A to #376, when `.claude/settings.json` doesn't exist, it writes the snippet into the setup PR on the owner's yes, with `gc-factory settings > .claude/settings.json` so that the model never retypes it ([0071](decisions/0071-factory-init-writes-a-new-settings-file-on-the-owners-yes.md), amending 0027); agents still never edit the file afterwards. `gc-factory lead start` runs the doctor's offline checks and prints a `setup:` line for each failure, and the lead starts no agent until none is left, so the owner runs one command after the merge rather than two. The handover lists only the owner's steps, merge the setup PR and run `/gc-factory:lead-start`, and says the workflow warning is expected. The forms rely on `AskUserQuestion` taking four questions and `multiSelect`, now register entry CC-29, and the write on Claude Code allowing it, CC-30; if it is refused, the handover gives the owner the commands. A project-scope install creates `.claude/settings.json` before `factory-init` runs, which would leave the owner merging the snippet by hand, so `docs/ADOPTION.md` now recommends the user-scope install first and keeps the project-scope one as the alternative with its third step (the lead's choice, for the owner to confirm). Record 0071 also says plainly that a later agent still has a route to the file, since the snippet allows any `gc-factory` command and a shell redirect, and CC-30 now asks for a check that Claude Code refuses or asks about that write. The test-first and "no network in tests" questions were not added: the owner answered no to #390 question 8.

## 2026-12-20: A shared stance on judgement in the template CLAUDE.md

Every agent in a project reads the template `CLAUDE.md`, but it did not say that agents are trusted with judgement, or which limits never bend. Only the lead's start skill and the method (which no agent reads) said so. The owner chose recommendation 6 of #89 in #390, on condition that it fit within what #388 cut from the template.

"Who decides what" now ends with a short "Judgement" paragraph: act on a rule's purpose where it doesn't fit and say why; a fixed list of limits never bends; and the "Where the line sits" test, judging an action by what it does, not what it resembles. The method's section 6 keeps a one-sentence pointer instead of the example, so the example appears once.

Word count (`tests/word_counts.py`): the template goes from 1,797 to 1,891 words (+94, under the 100-word cap). No role brief changes. Decision records 0020, 0069 and 0007 are the basis.

## 2026-12-20: Shorter CLAUDE.md files, and rules 1 and 2 as tests

The rules review (`docs/RULES_REVIEW.md`, group 4) found that the template `CLAUDE.md`, which every role reads at every start, carried text that explains rather than rules. The template is now 456 words shorter (2,253 to 1,797). It drops how the board works out each status, the git-hooks and stash lines, the "checks must pass" line (the worker's brief says it) and most of the operating-notes prose, and its decisions rule joins the documents rule. The task-writing rules moved to the architect brief, who writes nearly all tasks, so the template keeps one line; the architect grew by 54 words after its triage section was tightened.

This repo's rules 1 (standard library only) and 2 (no project values) are now one line each and are checked by `tests/test_plugin_rules.py`, with no list of exempt files, so a PR cannot exempt its own file (`docs/REVIEW.md`, "Rules that classify changes"). Nine lines of `docs/REVIEW.md` "Scripts" were removed because a regression test in `tests/` now fails on the defect. No limit was loosened: each rule removed from the template either moved or is enforced elsewhere.

## 2026-12-20: the step-agent briefs lose their copies of other rules

The rules review (`docs/RULES_REVIEW.md`, group 1) found that the worker, test author, reviewer and delivery manager briefs repeated what is stated or enforced elsewhere, and that every agent start pays for those words. This change cuts the copies and keeps every rule an agent acts on.

- Each brief has one short block on working under the harness (the command rules Claude Code enforces) in place of its own long account. The push forms are unchanged, because the settings snippet's allow rules and the auto-mode exception match them.
- The worker's PR step points at `.github/pull_request_template.md`, whose comments give each section's rules, and keeps one line for each thing the gate reads. Step 6 now says the lint and test commands must pass before the PR is opened, which takes over a line of the project `CLAUDE.md` template that task 388 removes.
- The reviewer reads only the decision records the task cites or the diff touches, instead of all of them. Its write-up and tier steps are shorter; the five tier checks that `gc-factory tier classify` can't make (formatting only, early-project weakening, operating-notes override, a Needs-human item, the Tier B `Confirm later` entry) are kept.
- The delivery manager keeps one line for each stop it acts on, and one line for new `docs/REVIEW.md` lines.

Words read per dispatch: worker 2282 to 1911, test author 937 to 832, reviewer 2399 to 2076, delivery manager 1220 to 1068.

## 2026-12-21: Phase 6 milestone

Phase 6, "A simpler factory", is done ([milestone report](milestones/phase-6.md)). Every rule agents follow was reviewed against the cost of failure (`docs/RULES_REVIEW.md`), and all six groups of cuts were built; the owner answered the review's questions as recommended. The roles' words fell 12%, short of the 20% target, and orchestration tokens per agent-merged PR rose 23% to about 557,331, against a target of about 394,600; both were reported rather than required. Release 0.7.0 is the first installed from its tag. The setup demo in an empty repository is untested: merging the report accepts the phase as done without it, and the owner's own run tests it. The plan has no further phase, so the owner sets Phase 7's goal; the report proposes evidence beyond this repo, starting with the evaluation suite.

## 2026-12-21: Projects can release at each milestone

A project can now choose to make each milestone a release. The owner sets `[release] at_milestone = true` (off by default); the milestone report PR then raises the version, and once it merges the lead tags the merge commit and publishes a GitHub release. The steps are printed by `gc-factory steps release`, which reads the setting from the default branch and treats an unreadable read as no release. The choice is offered as a fourth option in `factory-init`'s optional-settings question. The reasoning is in decision record [0076](decisions/0076-projects-can-release-at-each-milestone.md).

## 2026-12-21: Release 0.7.0, the first release installed from a tag

Release 0.6.0 carried Phase 5 to 2026-12-20. Since then `main` has gained most of Phase 6: the merge gate's review-coverage rule, the batch workflow's usage and reviewer changes, `gc-factory steps`, two-form setup, leftover-worktree removal, releases at each milestone as a setup choice, tagged releases, the doctor's settings-file warnings and the testing rule. On 2026-12-20 the owner called the release once the last two tasks it waited for were built.

The version is 0.7.0, not 0.6.1, because the release adds a config key (`[release] at_milestone`), a command (`gc-factory steps`) and a changed install source (the tag). It is the first release installed from a tag, so the one-off hold in `docs/AUTOMATION.md` applies: nothing merges to `main` between the release review and the owner's update until the update-step check passes.

## 2026-12-21: Releases are tagged, and an update installs the tag

Until now a release of the plugin left no mark in git or on GitHub, the release review found the last release by searching history for a version change, and an update installed `main` as it stood when the owner ran it, so nothing could merge between the release review and the owner's update. On the owner's decision of 2026-12-20, each release now gets a `v<version>` tag on its merge commit and a GitHub release whose notes are the release PR's change list, which the lead creates once the owner merges. The release review starts from the newest such tag. The marketplace entry names the tag, so an update installs exactly the reviewed commit, and the "nothing merges before the update" rule is kept for the first update from a tag only, then dropped once the update's check passes; `tests/test_version.py` checks the tag as a fifth place the version lives. Because Claude Code reads the marketplace file from `main` rather than from the installed copy, that one file is Tier C in this repo, the exception to record 0034. The version now rises by default at each phase's end, in the milestone report PR, and mid-phase only on a clear need the lead states to the owner. The first update from a tag, release 0.7.0, checks that the installed commit is the tag's, with a recorded way back to `"./"` if it isn't. See [0075](decisions/0075-releases-are-tagged-and-installed-from-the-tag.md) and #358.

## 2026-12-21: Risk entry 11 removed: the update installs the reviewed commit

Entry 11 of `docs/RISKS.md` said the installed plugin might not be the commit the owner reviewed at the release: control code merged after the release review could reach both projects unread. Tagged releases (record [0075](decisions/0075-releases-are-tagged-and-installed-from-the-tag.md)) point the marketplace entry at the release's tag, and the check after the 0.7.0 update confirmed that the installed commit is the tag's (register entry CC-31). So the entry is closed and removed at the Phase 6 milestone. The remaining entries keep their numbers, so references to entries 12 and 13 stay true.

## 2026-12-21: Tagged releases join Phase 6's exit

On 2026-12-20 the owner said to build #358, this repo's tagged releases, before release 0.7.0, and chose the shape of #359. Both had been filed on hold, outside the phase's exit. They are now in the exit and the design.

#358 was revised against what had merged since it was written. Release 0.6.0 (PR #364) had merged since. #358 now asks for no more process than its purpose needs, so four parts of the first draft went: the lead tags only 0.6.0, not every past release; the check that an update installed the tag runs at the first such update and is then left to the register's rolling sample; the owner adds one permission rule, not two; and the release review's header doesn't name the tag. The release steps it rewrites now keep the manifest check that #392 added. Its check that the "nothing merges" sentence has gone would have matched an unrelated line, so it became a reviewer check. And it now makes `.claude-plugin/marketplace.json` Tier C in this repo's config. Claude Code reads that file from `main` at each update, not from the installed copy, so without the entry a change to the pin merged after a release would reach the next update unreviewed. That is the gap the "nothing merges before the update" rule closes today.

#359 changed shape. It had made a release at each milestone a rule for every project. The owner decided it should be a setup choice, off by default (`[release] at_milestone`), because a rule every project must follow is the rigid process the owner wants to avoid: a research repository or a continuously deployed service gains nothing from a version raise and a release page each phase. Following `CLAUDE.md` rule 4, the steps are printed by a new `gc-factory steps release` topic, so the milestone skill gains two short lines, and `factory-init` offers the choice as a fourth option in its existing optional-settings question.

## 2026-12-21: The first update from a tag passed its check

On 2026-12-21 the owner updated the installed plugin to release 0.7.0, the first release installed from its tag, and restarted Claude Code. The lead ran the one-off check that the update installs the tag and not `main`. It passed on Claude Code 2.1.353: `gc-factory version` printed `0.7.0`, the installed commit was the tag's commit, and the install folder is not a git clone. The result is in `docs/DEPENDENCY_ASSUMPTIONS.md` (CC-31).

The hold on merges between a release review and the owner's update has therefore ended, as decision record 0075 said it would. What merges to `main` after the release review no longer reaches the installed plugin, so the review still covers exactly what runs. The hold's text is removed from `CLAUDE.md` ("Cost of failure") and from `docs/AUTOMATION.md` ("Project-specific"), along with the one-off check's steps.

The same PR upgrades this repo's method to 0.7.0 with `gc-factory upgrade`, so that `gc-factory doctor` no longer shows `docs/AUTOMATION.md` behind. Both changes touch Tier C files, so they share one PR for the owner to merge.

See [0075](decisions/0075-releases-are-tagged-and-installed-from-the-tag.md).

## 2026-12-21: Phase 7 designed: refinement and efficiency

The owner set Phase 7's goal on 2026-12-21: refinement and incorporation of operational feedback to improve performance and efficiency, with the plugin largely stable. The plan gains a Phase 7 entry and the design is in [phases/phase-7.md](phases/phase-7.md).

The design started from where Phase 6's tokens went. The reviewer spent about 527,000 weighted tokens a review, mostly rereading a context that grew to about 115,000 tokens over some 33 turns. Step agents spent about 47,000 each, almost all of it starting context for a single command. The lead averaged about 167,000 tokens of context a turn. So the phase trims the reviewer's reading and turns (a `process` task the owner merges), gives step agents a shell-only agent type, cuts the lead's start skill to 3,700 words, and records the larger lever, a fresh lead context per batch, as deferred work, because the lead can't clear its own context. Each change has its own measure, taken once a release has brought it to the installed plugin, and is kept or reverted on it.

The phase also takes the Phase 6 report's other two items, the doctor's warning on allow rules the owner has already confirmed and the stale documents.

It tries Codex, OpenAI's GitHub reviewer, as a second reviewer. The owner decided on 2026-12-22 to keep Codex's automatic review off, because it would review all of their public repositories, and to have Claude ask for a review on a few PRs instead. The lead asks on five, after each merges, so that no batch waits and Codex can't influence the Claude review. At the milestone one read-only agent reads the findings as data and sorts them; nobody acts on them. The first draft had a new command to record the results. For five PRs it wasn't worth its upkeep, so its task (#498) was closed. `CLAUDE.md` stays as it is, with no `AGENTS.md`.

The first draft also planned a release, 0.8.0, partway through, so that later batches could measure the changes. The owner preferred to keep building and to release only for a reason. A mid-phase release now raises the patch number if it is backwards compatible. The first is 0.7.1 (#506): it brings the temporary weekly usage threshold (#504) to the installed plugin, so work can go on above the weekly pause.

"Merging several PRs more efficiently", due at this milestone, isn't taken in: Phase 6's two clashes cost about one review each, less than any option would cost to build.

## 2026-12-22: the Codex trial extends to first drafts

Codex reviewed four merged PRs (#505, #512, #514 and #515) and found nothing. Claude's reviews had already cleared all four, so the result says little about how well Codex finds defects. The owner decided to finish the trial with PR #513 and then extend it: ask Codex to review ahead of Claude, and keep its comments away from Claude's agents.

The design ([phases/phase-7.md](phases/phase-7.md)) puts the extension in one operating note in this repository (#523). The worker posts the request just before it hands over, because the batch workflow starts Claude's review straight after, sooner than the lead could act. Nothing waits for the answer. The note also says that a comment that is exactly the request isn't the owner's, and that no agent reads what Codex writes. Nothing goes into the plugin, so no release is needed.

It runs on up to fifteen `feat` and `fix` PRs in the next phase, because Phase 7 has none left, and Phase 7's milestone doesn't wait for it. One read-only agent then compares the two reviewers' findings for the owner (#522). Whether Codex's findings may ever reach Claude's reviews stays the owner's decision.

## 2026-12-22: The owner can record confirmed allow rules

The setup check (`gc-factory doctor`) warns about every allow rule in a project's Claude Code settings files that the plugin's settings snippet doesn't have, because an agent could add one with a shell write. It could not tell which extra rules the owner had already confirmed, so in this repository it repeated the same warning on every run. A project can now list those rules in `[permissions] confirmed_allow` in `.factory/config.toml`, which is Tier C, so the owner's merge is the confirmation. The list is empty by default and rules match exactly, so nothing changes until the owner sets it.

## 2026-12-22: the lead's session is named after its repository

The owner runs the factory in more than one project at a time, and the lead sessions were hard to tell apart in Claude Code's session list, because Claude Code makes up each title from the conversation. A new `UserPromptSubmit` hook, `gc-factory hook session-title`, names the session "<repository> lead" when `/gc-factory:lead-start` is typed. It leaves every other prompt alone, including a lead started in plain words, as the owner asked.

The hook runs on every prompt in every project where the plugin is enabled, so no failure of it may block one: it swallows every error, and its command ends in `|| true`, because exit status 2 would block the prompt. What it assumes about Claude Code is register entry CC-33, not yet confirmed by a live run.

## 2026-12-22: The lead's start skill cut to under 3,700 words

The lead keeps its start skill in context for the whole session, and it was about a third of all the words the roles read. It went from 4,794 words to under 3,700. Steps that apply only in some cases are now `gc-factory steps` topics, printed when they arise: work an earlier agent left behind, triage, long tasks, carried items, chains and the owner's override of a usage pause. The waiter's `triage:` line names its topic. Repeated and explanatory text was cut. The rules that guard a limit stay in the skill, as does what the lead does at most wakes and every batch, because printing that each time would cost more than reading it once (decision record [0043](decisions/0043-options-go-in-config-and-commands-not-briefs.md)).

After a compaction the lead now schedules a missing usage check again only when the handoff note lists that check. Before, a recorded pause was enough, so a check deleted on the owner's word could come back and restart work the owner had stopped.

## 2026-12-22: the rule for releases in the middle of a phase

Release 0.7.1 came in the middle of Phase 7, and the repo's method document said only that a mid-phase release needs a clear need. It did not say how such a release is numbered. The owner decided on 2026-12-22 that a release in the middle of a phase raises the patch number, as long as it is backwards compatible, while the milestone's release raises the minor number. It needs a stated reason, such as something the owner has to test or something agents here need from the installed copy. Without one the changes wait for the milestone, and a phase isn't organised around a release. The rule is now in `docs/AUTOMATION.md` "Project-specific", "When the version rises". The same change upgrades this repo's copy of the method to 0.7.1 (#508).

## 2026-12-22: Phase 7 milestone and release 0.8.0

Phase 7, "Refinement and efficiency", is done ([milestone report](milestones/phase-7.md)). The three largest token costs were trimmed: the reviewer's reading, the step agents' starting context and the lead's instructions. None of the savings is measured yet, because the changes take effect only in the installed plugin. The report's PR therefore carries release 0.8.0, and the next phase measures each change and keeps or reverts it.

Codex reviewed five merged PRs and found nothing. Claude's reviews had already cleared them, so the owner extended the trial to first drafts.

The deferred entry on merging several PRs more efficiently is removed: the phase had no clash between PRs that shared a file, and the design set two as the most that would leave it not worth building. Risk entry 14 is added: an agent can raise the weekly usage threshold without the owner's word, which the owner accepted with PR #505 ([record 0078](decisions/0078-a-temporary-weekly-threshold-and-a-late-rise.md)).

## 2026-12-22: Release 0.7.1, the temporary weekly usage threshold

Release 0.7.0 went out on 2026-12-21. The owner now wants factory work to carry on past the 90% weekly pause and use the rest of the allowance before the reset on 2026-12-23. The change that lets the lead do that on the owner's word, and raises the weekly threshold to 98% in the last five hours before the reset, has merged to `main`. The pause is enforced by the installed plugin, so it takes effect only through a release and the owner's update. That is the clear need for a release in the middle of a phase. It is the only change to the plugin's code since 0.7.0.

The version is 0.7.1: the owner decided on 2026-12-22 that a release in the middle of a phase raises the patch number when it is backwards compatible.

See `docs/decisions/0078-*.md`.

## 2026-12-22: A project that releases can let the lead publish

A project can choose to make each milestone a release, but the permission rules the plugin prints did not allow `gh release create`, so the lead could be refused and hand the owner the command. With `[release] at_milestone` on, `gc-factory settings` now adds that allow rule, and a deny rule for `gh release delete`. The setup check warns, and does not fail, when a project with the option on lacks either. The allow rule covers every `gh release create` by any agent in the project, which is why the owner merged the change ([record 0077](decisions/0077-the-settings-snippet-carries-release-permissions.md)).

## 2026-12-22: The reviewer reads by section and takes fewer turns

The independent reviewer is the factory's largest single cost: in Phase 6 it used about 43% of all agents' tokens. Each review cost about 527,200 tokens, weighted by price relative to fresh input (lower is better). More than half of that was the reviewer rereading its own context, because everything it has read is read again on each later turn, and a review took about 33 turns.

So the reviewer's brief now cuts reading and turns, and keeps every check:

- It reads the sections of `docs/REVIEW.md`, the plan and the architecture that the change touches, not the whole documents. Its review comment names the `docs/REVIEW.md` sections it read, so that a wrongly skipped one can be seen.
- It sends calls that don't depend on each other together, and sets up the scratch copies for the red check and the mutation spot-check in three messages.
- When a PR changes no code, no tests and nothing that decides how tests run, it marks those checks and the test change report as not applicable, with the reason, and skips their set-up.
- It writes only its own section of the PR body, instead of retyping the body.

The target is at most 420,000 weighted tokens a review, measured over the reviews run after the owner installs a release with this change. The risk is a missed failure pattern in a section the reviewer didn't open. The alternative, a cheaper model or fewer reviews, would have weakened the review itself, which is the acceptance gate (`docs/decisions/0002-independent-review-is-the-acceptance-gate.md`).

## 2026-12-22: step agents have their own agent type

The batch workflow's step agents, which each run one `gc-factory workflow step` command, are now the plugin's `gc-factory:step` type, with the shell as their only tool. In Phase 6 they were general agents, and each cost about 46,900 weighted tokens (weighted by price relative to fresh input; lower is better), mostly the context a general agent loads before doing anything. The aim is at most 30,000 a call. It is not yet measured: `tests/token_use.py` now counts agents per role for that.

A step call that fails or returns nothing is retried once as a general agent, the delivery step included, so a Claude Code that doesn't honour the type costs a call per step and never stops a run. The assumption is register entry CC-32.

## 2026-12-22: The weekly usage threshold can be changed on the owner's word

Factory work pauses when 90% of the weekly usage allowance is spent. The owner wanted to use the rest when they had nothing else planned, but asking the lead to carry on led it to start a config PR, because the batch workflow's agents read the threshold from the default branch. The lead can now run `gc-factory usage --threshold 98` on the owner's word: every agent's reading uses it, and it expires at the weekly reset.

The owner also asked for the threshold to rise by itself shortly before the reset, so that a forgotten allowance is mostly used. It goes to 98% in the last five hours (`[limits] weekly_final_pause_at`), and a lead paused earlier schedules a check for that time. This is on by default, so projects get it when they update the plugin.

See `docs/decisions/0078-*.md`.
