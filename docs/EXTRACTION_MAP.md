# Extraction map

This document records where each part of the news-bot factory came from, and how it was carried into this plugin. It is the reference for "why does this rule look like this here?" when the answer is "because news-bot did it this way". The source is `4OH4/news-bot` at commit `2833617` (cloned read-only on 2026-11-29).

Each source file, or section of one, is sorted into one of three groups:

- **Generic:** moves almost unchanged.
- **Parameterise:** generic, but with project values pulled out into `.factory/config.toml`.
- **Product-specific:** stays in news-bot, or becomes an example in the case study.

## Summary

The method itself is generic. What ties it to news-bot is a thin layer of values: the repo name and owner login, the board number, document paths, the CI check names, the build and test commands, the size-limit path sets, the evaluation step, and the Terraform and GCP rules. Nearly all of that layer sits in `scripts/tier.py`'s path tables, the `--repo 4OH4/news-bot` arguments in the briefs, and `CLAUDE.md`.

The plugin keeps the method, the briefs, the skills and the scripts. It moves the values into one config file per project. The scripts read the config, and the briefs call the scripts instead of naming values. Three things needed new design rather than extraction, and each is recorded below: the `backlog` tracking mode, reading the merge-gate rules from config (rather than from code that agents could not change), and how the plugin's own files are protected now that they live outside the target repo.

## Files and sections

### `AUTOMATION.md` (651 lines)

The method is the product, so this file becomes `templates/docs/AUTOMATION.md`: the method, written as current guidance for any project. Its dated decisions become this repo's decision records, and its news-bot evidence becomes the case study.

| Section | Group | Where it lands |
|---|---|---|
| Opening paragraphs (the goal, "cost of failure", the document's role) | Generic | Template §0; the goal paragraph also opens this repo's `docs/PROJECT_CONCEPT.md` |
| §1 The model in brief | Generic | Template §1 |
| §2 Why it works this way | Parameterise | Template §2, as general statements. The figures (six PRs waiting 11 days; 3 of 25 eligible; more than 40 defects) move to `docs/case-studies/news-bot.md` and `PROJECT_CONCEPT.md` |
| §3 Principles | Generic | Template §3, unchanged |
| §4 Phases, epics, milestones, the milestone report, triage, the Phase Log | Parameterise | Template §4. GitHub milestones, the triage form and the Phase Log issue become mode-specific; `docs/phase1-review.md` as the report pattern becomes `templates/docs/milestones/phase-N.md` |
| §5 The agents | Generic | Template §5. "The lead runs `make eval`" becomes "the lead runs the evaluation command in config" |
| §6 Who decides what, stop the line | Parameterise | Template §6. The stop-the-line list keeps its generic items; robots.txt, paywalls and third-party article content become an example of a project-specific item, which each project adds in its `CLAUDE.md` |
| §6 Example: where the line sits (PR #148) | Product-specific | Case study |
| §6 Cost of failure | Generic | Template §6 |
| §6 Cloud resources (ADR-0007, ADR-0008) | Product-specific, with a generic core | Template keeps an optional "Cloud resources" section stating the pattern (a limited scope set up by the human, apply only after merge, no access to secret values, roles enforce it). The GCP detail goes to the case study |
| §6 Evaluations | Parameterise | Template §6, driven by `[evaluation]` in config. Off by default |
| §7 Test-first development and review | Generic | Template §7. The five `REVIEW.md` examples stay |
| §8 The life of an issue | Parameterise | Template §8. "Issue" becomes "task"; test infrastructure paths and the evaluation step come from config |
| §9 Risk tiers and the merge gate | Parameterise | Template §9 describes the tiers by role. The path tables move to config, with defaults in `docs/CONFIGURATION.md`. The Terraform rules become an optional rule set. The "19 of 25 PRs" analysis goes to the case study |
| §10 Measuring it, the improvement loop | Generic | Template §10 |
| §11 Operating limits, the compaction hook, usage limits | Parameterise | Template §11. Thresholds (parallelism, the 150k checkpoint, 15-minute checks, the 90% pause) move to config. The hook now ships inside the plugin |
| §12 Moving to this model | Product-specific | The migration story goes to `docs/PROJECT_NARRATIVE.md` and the case study. The general part (adopting the factory) becomes `docs/ADOPTION.md` |
| §13 Where things live | Parameterise | Template §13, rewritten to the documentation convention, with paths from config |
| §14 Decisions | Generic content, dated form | One record per lasting decision in `docs/decisions/`, with superseded entries merged into the record that stands. The story goes into `docs/PROJECT_NARRATIVE.md` |
| §15 Learnings | Generic | Template §15, with PR numbers replaced by the general lesson. The PR evidence goes to the case study |
| §16 Open questions (the lead's context) | Generic | Template §16, kept as an open question. The news-bot evidence goes to the case study |
| Appendix A: the compaction hook | Generic | `hooks/hooks.json` in the plugin, explained in `docs/ARCHITECTURE.md` |

### `CLAUDE.md` (186 lines)

It becomes `templates/CLAUDE.md`, whose sections are marked either **factory** (the plugin owns the wording, and an upgrade may replace it) or **project** (filled in by the project).

| Section | Group | Where it lands |
|---|---|---|
| Opening paragraph | Parameterise | Template, pointing at the `docs/` convention |
| Project summary | Product-specific | Template placeholder, filled from `PROJECT_CONCEPT.md` |
| Commands (`make`, `uv`, the `newsfeed` CLI, the client in Docker) | Product-specific | Template placeholder with named roles: setup, lint, test, the worktree setup command, evaluation. The worktree warning ("never `make setup` in a worktree") becomes a generic rule: the worktree setup command must not touch shared state |
| Architecture rules (ports and adapters, contracts, stages, local adapters, config, polite fetching) | Product-specific | Template placeholder. Rule 2 (contracts change only in their own PR, Tier B) is kept as an example. The rules live in `CLAUDE.md`, because every agent has it in context and it is Tier C; `docs/ARCHITECTURE.md` describes the blocks and links to the rules rather than repeating them |
| Cost of failure | Generic form, product content | Template section with prompts for stage, cheap and matters, confirmed at each milestone |
| Code conventions | Product-specific | Template placeholder |
| Testing (no network, synthetic fixtures, test-first, `REVIEW.md`) | Mostly generic | Template keeps no network, synthetic fixtures and test-first. Evaluation snapshots and `NEWSFEED_FIXTURES_DIR` go to the case study |
| Workflow: writing issues, picking up work, branches, commits, PRs, who decides, the human's role | Generic | Template, factory section. "Issue" becomes "task"; branch names come from the task ID; the PR rules name `gc-factory tier`. Adds the current-state rule and the narrative step |
| Workflow: board and GitHub | Parameterise | Template, with one short section per tracking mode. There is no board: status is worked out from GitHub (record 0035). The owner login and the REST examples come from config |
| Workflow: shared files | Product-specific | Template placeholder |
| Things agents must not do | Mixed | Generic items stay in the factory section (credentials, weakening checks, `--dangerously-skip-permissions`, merging other than through the gate, editing settings). Product items (IAM, production, eval files, article content, client tracking) become examples |
| Decisions | Parameterise | `docs/adr/` becomes `docs/decisions/` from config |
| Key references | Parameterise | Template, listing the convention's documents |

### Other documents

| Source | Group | Where it lands |
|---|---|---|
| `PROJECT_PLAN.md` §1–§4 (aim, motivations, scope, requirements) | Product-specific | Its shape becomes `templates/docs/PROJECT_CONCEPT.md` (aim, motivations, scope) and the requirements part of `templates/docs/PROJECT_PLAN.md` |
| `PROJECT_PLAN.md` §5 and §8 (architecture, repository structure) | Product-specific | Its shape becomes `templates/docs/ARCHITECTURE.md` (blocks, data flow, design principles, layout) |
| `PROJECT_PLAN.md` §6 (phased delivery, with Exit, Milestone demo and Status lines) | Generic form | `templates/docs/PROJECT_PLAN.md`. The `Status: done` word is kept, because the lead finds the current phase from it |
| `PROJECT_PLAN.md` §7, §10, §11 | Product-specific | Stay behind |
| `PROJECT_PLAN.md` §9 (workflow and multi-agent strategy) | Superseded | Already points to `AUTOMATION.md`; nothing extra to carry |
| `REVIEW.md` (83 lines) | Mixed | The generic seed (`templates/docs/REVIEW.md`) keeps: real data, robust code, the generic safety lines, cross-task checks, rules that classify changes, agent briefs, tests that can fail, workflows. Polite fetching, Terraform, the client's page-load rule, Playwright and the outbox go to the case study as examples. This repo's own `docs/REVIEW.md` takes the lines about rules, briefs, gates and tests |
| `DEFERRED_WORK.md` (21 lines) | Generic form | `templates/docs/DEFERRED_WORK.md` keeps the intro and the table. The entries stay behind, except the machine-user item, which is generic and is copied into this repo's `docs/DEFERRED_WORK.md` |
| `docs/adr/0000-template.md` | Generic | `templates/docs/decisions/0000-template.md`, with "ADR" renamed "decision record" and the path from config |
| `docs/adr/0001`–`0016` | Product-specific | Stay behind. ADR-0007 is cited from the case study |
| `docs/phases/phase-3.md`, `phase-4.md` | Generic form | `templates/docs/phases/phase-N.md`, a skeleton with the architect's sections |
| `docs/milestones/phase-2.md`, `phase-3.md`, `docs/phase1-review.md` | Generic form | `templates/docs/milestones/phase-N.md`, a skeleton with the report's sections. The reports themselves are linked from the case study |

### Agents and skills

All five briefs and three skills are generic in structure and parameterised in detail. Each keeps its wording discipline and its "this brief is complete by itself" property.

| Source | What changes |
|---|---|
| `.claude/agents/architect.md` | `--repo 4OH4/news-bot` and `gh issue list` become `gc-factory task` commands; `docs/adr/` and `PROJECT_PLAN.md` come from the convention; the client screenshot rule becomes an example in the project's `CLAUDE.md`; adds the current-state rule and the narrative step, and the rule that a change at a higher level flows down. Triage gets a mode-specific section |
| `delivery-manager.md` | `scripts/*.py` become `gc-factory` commands; `uv --directory backend sync` and `make lint`/`make test` become "the worktree setup, lint and test commands in `CLAUDE.md`"; `backend/src/newsfeed/extract/` becomes "the evaluation trigger paths" (`gc-factory tier classify` reports it); the owner-only comment filter moves into `gc-factory pr comments` |
| `test-author.md`, `worker.md`, `reviewer.md` | As above, plus `docs/decisions/`; the worker's screenshot section becomes "a `needs-human` change that alters how something looks" with the detail left to the project; the worker and reviewer get the current-state rule and the narrative step for design changes |
| `.claude/skills/lead-start` | Deploy alert check (news-bot's deploy workflow) becomes a project-specific example; the six legacy PRs are dropped; the evaluation request uses config; triage, the Phase Log and status checks get mode-specific parts |
| `lead-finish` | Generic; the handoff note keeps its memory-folder home |
| `lead-milestone` | Generic; adds a check that `docs/PROJECT_NARRATIVE.md` records the phase's major changes; `DEFERRED_WORK.md` and the report path come from the convention |

### Settings, hooks and templates

| Source | Group | Where it lands |
|---|---|---|
| `.claude/settings.json` allow list | Parameterise | `templates/settings/settings.json`, the snippet the human applies. `python3 scripts/*.py` becomes `gc-factory`; `gh api repos/4OH4/news-bot/` becomes `gh api repos/{owner}/{repo}/` (gh fills those in); `make`, `uv`, `docker` stay as examples to adjust |
| `.claude/settings.json` deny list | Mixed | Generic denies (merging with `gh pr merge`, approving, pushing to the default branch, force pushes, forced worktree removal, secrets, editing settings and `.env`, reading credentials) go in the snippet. The `gcloud` denies become an example block in `docs/CONFIGURATION.md` |
| `SessionStart` `compact` hook | Generic | Ships in the plugin's `hooks/hooks.json`, not in the snippet. Plugins can ship hooks; they can't ship permission rules |
| `.github/ISSUE_TEMPLATE/agent-task.yml`, `needs-human.yml`, `idea-or-bug.yml`, `config.yml` | Parameterise | `templates/github/ISSUE_TEMPLATE/`. The area list comes from config; news-bot placeholders are replaced with neutral examples |
| `.github/pull_request_template.md` | Parameterise | `templates/github/pull_request_template.md`. The `models.py`/`ports.py` and `adapters/` checkboxes become a project placeholder |
| `.github/workflows/claude.yml` | Generic | `templates/github/workflows/claude.yml`, optional, without the `uv` step |
| `.github/workflows/ci.yml`, `deploy.yml`, `infra.yml`, `dependabot.yml` | Product-specific | Stay behind |

### Scripts

All stay standard-library Python, and run through one launcher, `bin/gc-factory`, which the plugin puts on the agents' `PATH`. One launcher means one allow rule (`Bash(gc-factory:*)`), and a short, unusual name that can't be shadowed by a user's own `tier` or `board` command.

| Source | Group | What changes |
|---|---|---|
| `scripts/tier.py` (1013) | Parameterise | `REPO`, the required and conditional checks, every path table (Tier B, Tier C, check configuration names, the split `pyproject.toml`, test, source and generated paths, test infrastructure), the size limits, the evaluation paths and the base branch move to config. The Terraform rules are dropped: every file in `[tiers.infra] paths` is Tier C ([0036](decisions/0036-every-infrastructure-file-is-tier-c.md)). The owner check uses the configured login. The merge commit names the task, so `backlog` mode can tell a task is done from git. The legacy-PR note in the docstring is dropped |
| `scripts/board.py` (412) | Parameterise | Repo and owner from config. Reads status from GitHub on each call, over REST only, and stores nothing (record 0035). Keeps a file backend for tasks in `backlog` mode behind the same commands |
| `scripts/lead.py` (257) | Parameterise | `uv sync` and the pre-commit hook check become the optional `[lead] setup_command`; the rest is generic |
| `scripts/context.py` (80) | Generic | The 150k threshold moves to config |
| `scripts/usage.py` (126) | Generic | The thresholds move to config. The token handling is unchanged: never printed or saved, fail-open |
| `scripts/bootstrap_github.py` (795) | Mostly product-specific | Keeps labels and milestones; drops the board and the 21 seed issues. Milestones come from the phases in `docs/PROJECT_PLAN.md`; area labels from config |
| `backend/tests/scripts/test_{tier,tier_queue,board,lead,context,usage}.py` | Parameterise | Ported to `tests/`, made to run against the config-driven scripts, with news-bot paths replaced by a test config |
| `test_deploy_image.py`, `test_client_makefile.py` | Product-specific | Stay behind |

## Where each piece lands in the documentation convention

| news-bot | Convention | Made from scratch? |
|---|---|---|
| `README.md` | `README.md` | No |
| `CLAUDE.md` | `CLAUDE.md` | No |
| `PROJECT_PLAN.md` §1–§3 | `docs/PROJECT_CONCEPT.md` | Yes: news-bot has no concept file |
| `PROJECT_PLAN.md` §5, §8 | `docs/ARCHITECTURE.md` | Yes: carved out of the plan |
| `PROJECT_PLAN.md` §4, §6 | `docs/PROJECT_PLAN.md` | No |
| `AUTOMATION.md` | `docs/AUTOMATION.md` | No |
| `REVIEW.md` | `docs/REVIEW.md` | No |
| (none: news-bot uses `github` mode) | `docs/BACKLOG.md` | Yes |
| `DEFERRED_WORK.md` | `docs/DEFERRED_WORK.md` | No |
| (none) | `docs/PROJECT_NARRATIVE.md` | Yes |
| `docs/adr/` | `docs/decisions/` | No: renamed |
| `docs/phases/`, `docs/milestones/`, `docs/phase1-review.md` | `docs/phases/`, `docs/milestones/` | No |
| (none) | `docs/CONFIGURATION.md`, `docs/ADOPTION.md`, `docs/case-studies/news-bot.md` | Yes: plugin repo only |

**Does the phase design fit the hierarchy?** Yes, with one clarification. The hierarchy runs concept, architecture, plan, tasks. A phase design sits between the plan and the tasks: it turns one phase of the plan into its epics and tasks. The brief says each phase holds one or more epics, while news-bot uses epics only when a phase has more than about ten issues. The two agree if a phase without named epics is read as one epic. So the plan lists phases (goal, exit, demo, status, and candidate epics where known), and the phase design settles the epics. No change to the levels is needed.

## Tiers for the documents

The brief's defaults are confirmed, with two adjustments:

- **Tier C:** `CLAUDE.md`, `docs/AUTOMATION.md`, `docs/PROJECT_CONCEPT.md`, the config file, `.claude/`, `.github/`, the files that define the checks, and **also `docs/milestones/`**. A milestone report is the human's sign-off and confirms the cost of failure, so agents must never merge one. news-bot already has it in Tier C.
- **Tier B:** `docs/PROJECT_PLAN.md`, `docs/ARCHITECTURE.md`, `docs/REVIEW.md`, `docs/decisions/`.
- **Tier A:** `docs/BACKLOG.md`, `docs/DEFERRED_WORK.md`, `docs/PROJECT_NARRATIVE.md`, `docs/phases/` and the rest of `docs/`.

Adjustment two: **`docs/BACKLOG.md` is Tier A only for status and new tasks.** That can't be told from the path, so the file stays Tier A, and the reviewer checks that no task's acceptance examples were loosened (an existing `REVIEW.md` line covers this: a deleted or loosened assertion needs a reason).

## Every hard-coded project value found

| Value | Where | Becomes |
|---|---|---|
| `4OH4/news-bot` | every brief, `lead-start`, `tier.py`, `board.py`, `lead.py`, `settings.json` | `[project] repo` in config, or gh's `{owner}/{repo}` placeholders |
| `4OH4` (the trusted login) | every brief's `--jq` filters, `lead-start`, `tier.py` (as `author_association == "OWNER"`) | `[project] owner`. The gate now compares the login, which also works for organisation repos, where the owner's association is `MEMBER` |
| Board `https://github.com/users/4OH4/projects/1`, `gh project item-add 1 --owner 4OH4` | `CLAUDE.md`, `board.py`, `architect.md` | Nothing: the board does not exist, and status is worked out from GitHub (record 0035) |
| `docs/adr/`, root-level `PROJECT_PLAN.md`, `REVIEW.md`, `DEFERRED_WORK.md`, `AUTOMATION.md`, `docs/phase1-review.md` | briefs, skills, `tier.py` | `[docs]` paths, defaulting to the convention |
| `REQUIRED_CHECKS = ("lint", "test", "docker")`, `CONDITIONAL_CHECKS = ("terraform", "client")` | `tier.py` | `[checks] required`; no conditional list, because every other reported check must pass too ([0037](decisions/0037-one-list-of-ci-checks.md)). With none named, there must be at least one |
| `backend/src/*`, `client/*` (source), `backend/tests/*` and client test globs (tests), `eval/results/*`, `uv.lock`, `package-lock.json` (generated), 400 and 1,500 lines | `tier.py`, briefs | `[size]` |
| `backend/pyproject.toml` (Tier B except `[tool.*]`), `backend/tests/` conftest and fakes, `test_network_guard.py`, `backend/tests/contract/*` | `tier.py`, `AUTOMATION.md` §8 | `[tiers] split_toml`, `[tiers] tier_b` (test infrastructure) |
| `models.py`, `ports.py`, `feed.schema.json`, `config/interests.yaml`, `config/sources.yaml` (Tier B) | `tier.py` | Examples in `docs/CONFIGURATION.md` for `[tiers] tier_b` |
| `fetching/*`, `backend/Dockerfile`, `.dockerignore` (Tier C) | `tier.py` | Examples; `Dockerfile` and `.dockerignore` by name anywhere stay in the strict default |
| `make eval`, `extract/` trigger, `eval/urls.yaml`, `eval/boilerplate.txt`, the scorer, "Headline clean" | `tier.py`, `lead-start`, briefs, `CLAUDE.md` | `[evaluation]`: command, trigger paths, expectation paths, the score's name. Off by default |
| `make lint`, `make test`, `make setup`, `uv --directory backend sync`, `make client-*` | briefs, skills, `CLAUDE.md` | "The lint, test and worktree setup commands in `CLAUDE.md`", a template section |
| `uv sync` and the pre-commit hook check | `lead.py` | `[lead] setup_command`, optional |
| Terraform/IAM/retention detection, `google_storage_bucket`, `google_firestore_*`, `google_project` | `tier.py` | Dropped: every file in `[tiers.infra] paths` is Tier C ([0036](decisions/0036-every-infrastructure-file-is-tier-c.md)) |
| `gcloud`/`terraform` allow and deny rules, `CLOUDSDK_CONFIG`, GCP reads for triage | `settings.json`, `architect.md`, `CLAUDE.md` | Example settings block in `docs/CONFIGURATION.md` |
| robots.txt, paywalls, third-party article content | `AUTOMATION.md` §6, `CLAUDE.md`, `REVIEW.md` | A project-specific stop-the-line example |
| The deploy-alert issue title | `lead-start` | A project-specific example |
| Six legacy PRs (#123 … #130), the `lead-merged` label | `lead-start`, `tier.py`, `bootstrap_github.py` | Dropped |
| `AREAS = ingest, extract, …` | `bootstrap_github.py`, `agent-task.yml` | `[project] areas` |
| Phase 0–6 milestone names | `bootstrap_github.py` | Read from `docs/PROJECT_PLAN.md` |
| Thresholds: parallel 10/5/0/3 at 50% and 90%, 150k context, 15-minute check, 20-minute queue prompt, three quiet checks, batches of 5–8 issues | `usage.py`, `context.py`, skills, briefs | `[limits]` for what scripts read; the skill-only numbers stay in the skills as defaults the lead may change |
| Model choices (Opus for lead, architect, reviewer; Sonnet for the rest) | agent frontmatter, `AUTOMATION.md` §5 | Kept as the agents' defaults |

## The `backlog` tracking mode

`github` mode is news-bot's setup, unchanged. `backlog` mode keeps tasks in the repo. What each part of the factory needs:

| Part | `github` mode | `backlog` mode |
|---|---|---|
| A task | An issue in the agent-task shape; ID `#12` | A section `## T12: Title` in `docs/BACKLOG.md` with the same fields; ID `T12` |
| Reading a task | `gc-factory task show 12` (the body and the owner's comments only) | `gc-factory task show T12` (the section) |
| Branches, commits, PRs | `task-12-<slug>`, `Closes #12` | `task-T12-<slug>`, `Closes T12` (GitHub ignores it; the gate reads it) |
| Status | The Project board, through `gc-factory board` | Worked out from GitHub on each `gc-factory board show`, and stored nowhere, in both modes (record 0035). **Done:** the issue is closed (in `backlog` mode, its Status is `done` or `dropped`, or a merge closes it). **Human review** and **Agent review:** an open PR closes it, by its `tier queue` stage. **In progress:** a branch `task-<ID>-*` is pushed. **Ready:** `agent-ready`, not `blocked`, every dependency Done. No status change needs a commit or a per-machine file, so parallel PRs don't conflict on it |
| Promotion | `board promote`: closed issues to Done, unblocked `agent-ready` to Ready | None: closing a task makes it Done and its dependants Ready on the next `board show` |
| The Phase Log | An issue, "Phase N log" | A file `phase-N.md` on a branch `factory-log`, which only the lead writes, pushed straight to that branch through `gc-factory log`. Updates need no PR and can't conflict with work branches. The human reads it on GitHub or with `gc-factory log show` |
| Triage | The "Idea or bug report" form | The owner adds a task with `Status: triage` (a rough request; the architect rewrites it in the task shape, keeping the original text) |
| Phase milestones | GitHub milestones | The `Phase:` field on each task |
| `bootstrap` | Labels, milestones, the board | Labels and milestones, with no board |
| PRs, CI and the merge gate | GitHub | **Still GitHub.** `backlog` mode keeps PRs, CI, `gc-factory tier merge` and its labels. A deeper "no GitHub" mode with local branches and a local merge gate is recorded in `docs/DEFERRED_WORK.md`, not built |

The scripts keep both modes behind one set of commands (`task`, `board`, `log`), so the briefs say "the task" and "the task's status" and call the same commands either way.

## Decisions made on the owner's behalf

The owner was not available, so these were taken on the owner's behalf as the most reasonable reading of the brief. Each is recorded as a decision record or noted here, and the owner accepted them by merging the extraction.

1. **Config file: `.factory/config.toml`.** TOML has comments and is easy to read, and Python reads it with the standard library (`tomllib`, Python 3.11 or later). A separate `.factory/` folder keeps it out of `.claude/`, which agents can't write, so `factory-init` can create it, and it can later hold other factory files. It is Tier C.
2. **The merge gate reads its rules from the default branch.** In news-bot the rules were code in `scripts/tier.py`, itself Tier C. In the plugin the rules are config in the target repo, so a branch could carry a looser copy. `gc-factory tier` therefore reads `.factory/config.toml` from `origin/<default branch>`, and falls back to the working tree only when there is no remote branch yet (a new repo), saying so. Tier rules stay a safety net, not a security boundary.
3. **The plugin's own code is protected by being outside the repo.** news-bot made `scripts/` and its tests Tier C. Here the scripts live in the plugin, which agents don't edit from a project, so the project's Tier C list covers the config and the documents instead. A project that pins a plugin version controls when the gate's code changes; `lead-milestone` notes any plugin upgrade.
4. **One launcher, `gc-factory`,** with subcommands `tier`, `board`, `task`, `log`, `pr`, `lead`, `context`, `usage`, `bootstrap`, `config` and `doctor`.
5. **The compaction hook ships in the plugin.** The brief expected it in the settings snippet; the docs show a plugin can ship hooks, so it does, and the snippet carries only permissions.
6. **Architecture rules stay in `CLAUDE.md`.** `docs/ARCHITECTURE.md` describes the blocks and links to the rules.
7. **`docs/milestones/` is Tier C** (above).
8. **Default required checks.** With no checks named in config, every check run on the head commit must have passed, and there must be at least one. A project names its checks once it has a ruleset.
9. **Branches are `task-<ID>-<slug>` in both modes** (news-bot used `issue-<N>-<slug>`), so one push rule in the settings snippet covers both modes.
10. **The infrastructure rule applies by default** rather than "when `*.tf` files exist": it only ever matches infrastructure files, so in a repo with none it never fires, which is the same outcome without a repo scan.
11. **Stacked PRs.** Each phase of this brief is one PR, based on the previous phase's branch, so each diff reads on its own. They merge in order.

## Open questions for the owner

1. **Labels and a Project board for this repo.** The brief asks me to ask first. Until you agree, this repo's tasks stay in `docs/BACKLOG.md`. Recommendation: agree, once Phase 2 can run `gc-factory bootstrap` on it; it then doubles as the first test of the bootstrap.
2. **A plugin marketplace.** Installing by name needs a marketplace listing, which can be a `.claude-plugin/marketplace.json` in this repo. It counts as publishing, so it waits for you. Until then, the plugin installs from a local path or with `--plugin-dir`.
3. **Licence.** news-bot is MIT and this repo is Apache 2.0, both yours. The extracted text is credited to news-bot in the README. Confirm that's what you want.
