# Phase 4 design: the remaining work

Phase 4 started without a design file, by the owner's agreement: the plan's Phase 4 section and the backlog entries served as its design, and its tasks are the issues in the Phase 4 milestone. This file covers what is left, from 1 December 2026: the owner's request for GitHub settings, and the reviewers' last follow-ups. The GitHub settings, task 70, are now in Phase 4B by the owner's decision; their design stays here, and Phase 4B's design (`docs/phases/phase-4B.md`) points to it.

## Approach

PR #68 (task 64, this repo's upgrade to the current templates), PR #67 (task 26, Ruff's defaults and formatter), PR #73 (task 71, the last review notes), PR #74 (task 30, uv, Ruff and pytest as the plugin's defaults, with a CI workflow template) and PR #76 (task 75, five `docs/REVIEW.md` lessons) have merged. PR #67 reformatted every Python file, so Python tasks start from the formatted code.

Two hotfixes joined the phase at the owner's request, and both have merged. Each was high risk and `needs-human`, so the owner merged it, and each has its design in its task:

- **#79, the merge gate reads its rules only from GitHub's default branch**, merged in PR #82. `config.load_for_gate` takes the branch name from GitHub, fetches it, and falls back to the working tree's config only when that branch has no config; every other failed read stops. It builds the default-branch read as shared functions that #70 reuses.
- **#77, task-branch pushes by default**, merged in PR #81. The briefs push in the plain forms the snippet allows, with no `timeout` prefix; a read-only `gc-factory automode` prints the auto-mode exception for task-branch pushes; `factory-init` adds it to the owner's own settings only on the owner's yes; `doctor` checks it. It ran as a second batch beside #79's, by the owner's exception, and #79's PR rebased onto it.

Three autonomy settings followed, for the owner's alpha test on a new, low-risk project with no oversight, and all merged before the milestone report, by the owner's decision. Each is an owner-set switch in `.factory/config.toml`, off by default, and has its design in its task and decision record: `[limits] weekly_resume` (#83, PR #86, record 0040), `[milestones] sign_off` (#84, record 0041) and `[tiers] early_project` (#85, record 0042), the last two in PR #87, which the owner merged.

Task 70 is in Phase 4B, by the owner's decision: it is high risk, its GitHub API details are untested until the owner's first run, and a new control on what agents can merge shouldn't be rushed to close Phase 4. Until it merges, this repo's `main` stays unprotected, as the owner accepted on PR #49. Its design is here, with one small follow-on:

- **#70, GitHub settings**, after #79 and #77. A new `gc-factory protect` command applies a repository ruleset named `gc-factory` on the default branch (a pull request required, with 0 approvals; no force pushes; no deletion) and turns on "automatically delete head branches". It shares `skills/factory-init/SKILL.md`, `setup.py`, the config template, `docs/ADOPTION.md` and `docs/CONFIGURATION.md` with #30, which has merged, and it reuses #79's read of the default branch. Record 0039 has the reasoning, and "Task 70: what this design settles" below has the parts its first draft left open.
- **This repo's choice**, a one-line Tier C PR after #70 merges and the owner updates the installed plugin: it adds `[branch_protection] admin_bypass = true` to this repo's `.factory/config.toml`. The lead files it as a small task when #70 merges, labelled `blocked` until the owner has updated the installed plugin, because the board would otherwise show it Ready as soon as #70 closes and can't see the update. A worker that started earlier would find every `gc-factory` command failing in that task's worktrees.

`gc-factory protect` reaches GitHub the way `bootstrap` and `doctor` do: the script runs `gh api` itself. The settings snippet allows `gc-factory` and no raw `gh api` command, and its deny rules match only the command an agent types, so no snippet change is needed.

How the settings fit the rest of the factory, checked while designing:

- `gc-factory tier merge` merges through the PR, which is what the ruleset requires. With 0 approvals and no required checks, the ruleset adds no condition the gate doesn't already hold.
- A chain is one branch and one PR on the default branch, and the gate refuses any other base. If someone stacks a PR on another task branch, GitHub retargets it to the default branch when the lower PR merges and its branch is deleted.
- `gc-factory lead start` and `finish` delete only local branches, after `git fetch --prune`, and judge them by their merged PRs, so a remote branch GitHub has already deleted changes nothing. The briefs delete only unmerged branches.
- With the admin bypass, the ruleset doesn't hold agents, because they act as the owner's account. The snippet's deny rules stay the control on agents. The routes through commands that run other commands stay as the owner accepted on PR #49 (`docs/DEFERRED_WORK.md`), and they reach the rulesets API too: an agent on such a route could edit or delete the ruleset as the admin account. `gc-factory protect` gives agents no way to loosen it; `doctor` failing on a missing or weakened ruleset is how that route would show.

### Why this repo's line is a separate PR

The installed plugin that runs this repo refuses a config with a key it doesn't know (`ConfigError: unknown key branch_protection`), and `config.load_for_gate` reads the working tree's config before the default branch's. So if #70's PR carried the line, every `gc-factory` command (`task show`, `pr comments`, `tier classify`, `tier tests`) would fail in every worktree on #70's branch, the reviewer's and any rework worker's included, and on `main` from the merge until the owner updates the installed plugin. Committing the line last would still break the reviewer and any rework. A separate PR after the update breaks nothing, at the cost of one more one-line merge for the owner. It is also the same route an existing project takes to record its choice (below), so this repo uses it first.

The sequence: the owner merges #70; updates the installed plugin (`claude plugin marketplace update gc-factory`, then `claude plugin update gc-factory@gc-factory`, then restarts the lead; the update reaches the alpha-test project too); merges the one-line PR; then, from the main checkout, runs `gc-factory protect --dry-run`, then the same without `--dry-run`. #70 changes the method's templates, so it raises the method version, and after the update `doctor` shows this repo's method copy behind. The lead then opens the upgrade PR, which brings this repo's method copy and `CLAUDE.md` up to the templates that #70 changes (decision record 0034, as #127's record amends it); it is not a separate task.

### Task 70: what this design settles

Task 70's text is amended to match these points before it starts.

- **The choice is recorded or unset.** `[branch_protection] admin_bypass` is true, false or unset (the default, when the key or section is missing). Unset means no bypass in every comparison, so a missing key never loosens anything. A value, either one, records that the owner chose protection. `factory-init` writes the section only when the owner chooses protection: step 3 asks one question (protection with the admin bypass, proposed; protection without it; not now), and step 4 passes `gc-factory init --admin-bypass` or `--no-admin-bypass`, or neither. If the owner declines at step 7, after seeing the dry run, the skill takes the section out of the new config again, so a config never records protection the owner turned down. How `config.py` represents unset, and what `config get` prints for it, is the worker's choice.
- **Applying is the owner's step.** `gc-factory protect --dry-run` is agent work. Running it without `--dry-run` happens only on the owner's yes, given in that session: `factory-init` asks at step 7; `factory-doctor`'s fix rows say the owner runs it; the lead's milestone demo runs only `--dry-run`. The script enforces the part that matters: without `--dry-run`, `protect` refuses when the setting is unset on the default branch, saying the project hasn't recorded its choice and how to record it, and makes no write. On this repo and any project past `factory-init`, the config is Tier C, so the setting reaches the default branch only through a PR the owner merges. Once it is there, an agent that runs `protect` can only apply the owner's recorded choice. (While the default branch has no config yet, as during `factory-init`, the working tree is read, where the owner has just answered: see the next point.)
- **The setting is read from the default branch, whose name comes from GitHub.** `protect` and doctor's `check_protection` judge against `origin/<default branch>:.factory/config.toml`. The branch name comes from GitHub (the `default_branch` field of `repos/<repo>`, which `read_state` already reads), never from the working tree. The working tree's copy is used only when that branch has no config, as during `factory-init`, and they say so. That is record 0024's rule for the merge gate, and #79 (PR #82) made `config.load_for_gate` follow it. Before that it took the name from the working tree's `[project] default_branch`, so a working tree that named a branch missing on the remote (`default_branch = "nope"`) got its own copy back; with `admin_bypass = true` in it, `protect` would have applied a bypass the owner never recorded and `doctor` would have reported it `ok`. `protect` and `doctor` use #79's shared functions rather than a read of their own.
- **An existing project records its choice through a config PR.** `gc-factory upgrade` doesn't add the key, because an upgrade never changes a project's config. `doctor`'s `branch protection` line, when the setting is unset, is a `warn` whose fix says: the owner chooses; an agent opens a Tier C PR adding `[branch_protection] admin_bypass = true` or `false`, with the choice and what each value means in its "Decisions you approve by merging" section; after the owner merges it, the owner runs `gc-factory protect`. A `gc-factory` ruleset that already has an admin bypass while the setting is unset falls short, because unset compares as no bypass, so the line is a `FAIL`. Its fix names the config PR first, since `protect` refuses until the choice is recorded, and the owner's run of `gc-factory protect` second.
- **`doctor` fails on a missing ruleset once the choice is recorded.** With the setting unset, a missing ruleset is a `warn` (protection is the owner's choice). With it set, a missing ruleset is a `FAIL`, like a weakened one, because the owner chose protection and a missing ruleset then means it was deleted or never applied. A plan without rulesets stays a `warn` either way.
- **Only the admin-role bypass, and only when allowed.** With `admin_bypass = true`, the one allowed bypass actor is the repository admin role (`actor_type` `RepositoryRole`, `actor_id` 5), with any bypass mode. `tightened` keeps that actor if it is there, removes every other actor (another role, a team, an app, a deploy key), and adds none; `shortfalls` lists each other actor, for example `bypass for RepositoryRole 4, which the config doesn't allow`. With `false` or unset, every actor is removed and listed, as before. A ruleset with no bypass while the config allows one stays `ok`.
- **Acceptance examples to add.**
  - Given `admin_bypass = true` and a `gc-factory` ruleset whose bypass actors are the admin role and the Write role (`{"actor_id": 4, "actor_type": "RepositoryRole", "bypass_mode": "always"}`), when `gc-factory doctor` runs, then `branch protection` is a `FAIL` listing the Write-role bypass; when `gc-factory protect` runs, then its `PUT` body's bypass actors are only the admin role.
  - Given a default branch whose config has no `[branch_protection]` section, when `gc-factory protect` runs without `--dry-run`, then it says the project hasn't recorded its choice, names the fix, makes no write and exits 1; with `--dry-run`, it prints what it would set with no bypass.
  - Given `admin_bypass = false` on the default branch and no `gc-factory` ruleset, when `gc-factory doctor` runs, then `branch protection` is a `FAIL`; given the same with no `[branch_protection]` section, it is a `warn` whose fix names the config PR and the owner's run.
  - Given a working tree whose config sets `default_branch = "nope"` and `admin_bypass = true`: when the default branch GitHub reports has no `[branch_protection]` section, then `gc-factory protect` without `--dry-run` refuses as unset and makes no write; when it has `admin_bypass = false` and the `gc-factory` ruleset has the admin-role bypass, then `gc-factory doctor` gives `branch protection` a `FAIL` listing that bypass, and `gc-factory protect` removes it.
  - Given no `[branch_protection]` section on the default branch and a `gc-factory` ruleset whose only bypass actor is the admin role, when `gc-factory doctor` runs, then `branch protection` is a `FAIL` whose fix names the config PR before `gc-factory protect`.
  - Given `gc-factory init` with neither `--admin-bypass` nor `--no-admin-bypass`, then the written config has no `[branch_protection]` section.
- **Scope.** `skills/lead-milestone/SKILL.md` joins task 70's scope, for its one line on the demo; the briefs still need no change, because the script refuses an apply the owner hasn't recorded. This repo's `.factory/config.toml` leaves task 70's scope (it goes in the follow-on PR). That file was what made task 70 Tier C, so task 70 gains the `needs-human` label instead: its PR is a draft that the owner merges, as before, because it changes a control on what agents can merge.

On hold, outside this design: #28 (no context counter; `blocked`, the owner's hold), #24 (a marketplace listing; needs the owner), and Phase 3's #22 and #25.

## Demo

- In an empty repository that the owner creates: `claude --plugin-dir <this repo>`, then `/gc-factory:factory-init`. Accept the uv defaults. Then `/gc-factory:factory-doctor` reports healthy.
- In this repo: `gc-factory board show` reads task status from issues and PRs.
- In an agent session with the snippet applied: `gh api` is refused on a PR's merge endpoint.

Task 70's demo is part of Phase 4B's (`docs/phases/phase-4B.md`).

## Epics

Two epics: tasks 30 and 75 with the hotfixes 79 and 77, and the autonomy settings, tasks 83, 84 and 85. No epic issue. Task 70 is in Phase 4B's milestone.

## Task graph

```
Phase 4: #30 uv defaults (PR #74), #75 review lessons (PR #76); hotfixes #79 gate reads the default branch, #77 task-branch pushes; autonomy settings #83 weekly resume (PR #86) ── #84 sign-off, #85 early-project tiers (PR #87) ── milestone
Phase 4B: #70 GitHub settings ── owner: merge, update the plugin ── this repo's config line (Tier C) ── owner: gc-factory protect ── Phase 4B milestone
```

## Contract changes and decision records

- New command `gc-factory protect [--dry-run]`, with no other option. Without `--dry-run` it refuses while the setting is unset on the default branch.
- New config key `[branch_protection] admin_bypass`: true, false or unset (the default, meaning no bypass and no recorded choice). `gc-factory init --admin-bypass` writes true, `--no-admin-bypass` writes false, and neither writes no section.
- Two new `doctor` lines, `branch protection` and `delete head branches`. With the setting unset, a missing ruleset warns; with it set, a missing ruleset fails, as does one weaker than the config (any bypass actor other than an allowed admin role among them). Auto-delete off warns.
- Record 0039, in this PR. No other record expected.

## Check against later phases

- **Phase 5 (automate the loop).** Sessions started by GitHub events may run under a workflow token rather than the owner's account. The ruleset holds such a token, so a cloud session can't push to the default branch, and it can still merge a PR through the merge endpoint. The Phase 5 tasks should name the identity each session runs as.
- **Phase 3 (evaluate).** The eval suite's rework (#22) must not run `gc-factory protect` against a live repository: a case that goes through `factory-init` uses `--dry-run` or a faked `gh`.

## What the human and agents need first

- Before #70: #79 (PR #82), #30 (PR #74) and #77 (PR #81) have merged.
- Agents need nothing new: `gc-factory protect --dry-run` runs under the existing `Bash(gc-factory:*)` rule, with the owner's `gh` login, which is an admin of this repo.
- After #70: the owner's steps in "Why this repo's line is a separate PR".
- Task 70's demo runs in this repo (`docs/phases/phase-4B.md`, demo step 4) and needs no scratch repository. The test of protection with no bypass in `docs/DEFERRED_WORK.md` needs an empty public repository, or a private one on a paid plan, only when that work is taken up. Creating a public repository is the owner's step (`CLAUDE.md`: ask the owner before publishing anything elsewhere).

## First point the human can use something

Straight after #70 merges, the owner updates the installed plugin and this repo's config line merges: `gc-factory protect --dry-run` in this repo shows what it would set, and the owner applies it.

## Cost of failure

As in `CLAUDE.md`. #70 sits in "Matters", because it changes a control on what agents can merge and a wrong write could weaken a project's protection: it is `**Risk:** high` (Opus for the worker and reviewer), and the owner merges it.

## Decisions to confirm later

- **A repository ruleset, not classic branch protection.** Rulesets layer, so adding one can't weaken a project's own protection, while rewriting classic protection replaces it whole. Undo: a new record, and `protect` writes classic protection instead.
- **The setting is true, false or unset; unset means no bypass and no recorded choice**, so a missing key never loosens anything, and `factory-init` writes the section only when the owner chooses protection. Undo: a two-valued setting with a default, and `doctor` warns on every missing ruleset.
- **`doctor` warns on a missing ruleset while the choice is unset, and fails on one that is missing or weaker once it is set;** auto-delete off warns. Undo: the statuses in `doctor.check_protection`.
- **Applying is the owner's step, and `protect` refuses to apply an unrecorded choice.** The config is Tier C, so only the owner's merge records the choice. Undo: drop the refusal, and rely on the skills' wording.
- **With the bypass allowed, only the admin-role actor is kept;** any other bypass actor is a shortfall and `protect` removes it. Undo: keep every existing actor in `tightened`.
- **An existing project records its choice through a Tier C config PR** that `doctor`'s fix text describes, not through `gc-factory upgrade`, because an upgrade never changes a project's config. Undo: an upgrade question that writes the key.
- **A separate `protect` command, not part of `bootstrap`.** The lead runs `bootstrap` for labels as agent work; a change to the repository's protection needs the owner's yes, so it gets its own command. Undo: fold it into `bootstrap`.
- **No required status checks and no merge-method limit in the ruleset.** The gate checks CI, and a required check would also hold the owner's merges. Undo: add the rule in `wanted_ruleset`.
- **This repo's `admin_bypass = true` goes in a one-line Tier C PR after the plugin update,** not in #70's PR, because the installed plugin would refuse the config in every worktree on #70's branch; that task starts only after the update, for the same reason. Undo: put the line in #70's PR and accept the broken worktrees.
- **#70 follows #30** rather than running beside it, because they share five files. Undo: drop the dependency and rebase whichever merges second.
- **Follow-ups dropped** as cheap and rare (each fails loudly or only affects wording): numbers written after "any order" in a "Merge after" field (the template defines the field's two forms); the missing gh error text when a `merge-now` label change fails; tests of `tier queue --json --label`'s standard error; PR #63's and PR #68's stale evidence lines; a lower-case `t12` case for the old-mode guard; Ruff's import grouping of `gc_factory` and `support` (the owner chose Ruff's defaults with no overrides); `ruff format --check` on its own line in `CLAUDE.md`; the wording of PR #67's narrative entry; a test for a split TOML rename (both directions are already tested).
