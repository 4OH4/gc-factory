# Phase 4 design: the remaining work

Phase 4 started without a design file, by the owner's agreement: the plan's Phase 4 section and the backlog entries served as its design, and its tasks are the issues in the Phase 4 milestone. This file covers what is left, from 1 December 2026: the owner's request for GitHub settings, and the reviewers' last follow-ups.

## Approach

PR #68 (task 64, this repo's upgrade to the current templates), PR #67 (task 26, Ruff's defaults and formatter) and PR #73 (task 71, the last review notes) have merged. PR #67 reformatted every Python file, so Python tasks start from the formatted code.

Two tasks remain, and one small follow-on:

- **#30, uv, Ruff and pytest as the plugin's defaults**, with a CI workflow template. In review as PR #74.
- **#70, GitHub settings**, after #30. A new `gc-factory protect` command applies a repository ruleset named `gc-factory` on the default branch (a pull request required, with 0 approvals; no force pushes; no deletion) and turns on "automatically delete head branches". It shares `skills/factory-init/SKILL.md`, `setup.py`, the config template, `docs/ADOPTION.md` and `docs/CONFIGURATION.md` with #30, so it follows #30. Record 0039 has the reasoning, and "Task 70: what this design settles" below has the parts its first draft left open.
- **This repo's choice**, a one-line Tier C PR after #70 merges and the owner refreshes the pin: it adds `[branch_protection] admin_bypass = true` to this repo's `.factory/config.toml`. The lead files it as a small task when #70 merges, and its text says it starts only after the owner has refreshed the pin. The board shows it Ready as soon as #70 closes and can't see the refresh, and a worker that started earlier would find every `gc-factory` command failing in that task's worktrees.

`gc-factory protect` reaches GitHub the way `bootstrap` and `doctor` do: the script runs `gh api` itself. The settings snippet allows `gc-factory` and no raw `gh api` command, and its deny rules match only the command an agent types, so no snippet change is needed.

How the settings fit the rest of the factory, checked while designing:

- `gc-factory tier merge` merges through the PR, which is what the ruleset requires. With 0 approvals and no required checks, the ruleset adds no condition the gate doesn't already hold.
- A chain is one branch and one PR on the default branch, and the gate refuses any other base. If someone stacks a PR on another task branch, GitHub retargets it to the default branch when the lower PR merges and its branch is deleted.
- `gc-factory lead start` and `finish` delete only local branches, after `git fetch --prune`, and judge them by their merged PRs, so a remote branch GitHub has already deleted changes nothing. The briefs delete only unmerged branches.
- With the admin bypass, the ruleset doesn't hold agents, because they act as the owner's account. The snippet's deny rules stay the control on agents. The routes through commands that run other commands stay as the owner accepted on PR #49 (`docs/DEFERRED_WORK.md`), and they reach the rulesets API too: an agent on such a route could edit or delete the ruleset as the admin account. `gc-factory protect` gives agents no way to loosen it; `doctor` failing on a missing or weakened ruleset is how that route would show.

### Why this repo's line is a separate PR

The pinned copy of the plugin that runs this repo refuses a config with a key it doesn't know (`ConfigError: unknown key branch_protection`), and `config.load_for_gate` reads the working tree's config before the default branch's. So if #70's PR carried the line, every `gc-factory` command (`task show`, `pr comments`, `tier classify`, `tier tests`) would fail in every worktree on #70's branch, the reviewer's and any rework worker's included, and on `main` from the merge until the owner refreshes the pin. Committing the line last would still break the reviewer and any rework. A separate PR after the refresh breaks nothing, at the cost of one more one-line merge for the owner. It is also the same route an existing project takes to record its choice (below), so this repo uses it first.

The sequence: the owner merges #70; refreshes the pin (`git -C /home/rst/repo/_ref/gc-factory-pinned pull --ff-only`, then restarts the lead); merges the one-line PR; then, from the main checkout, runs `/home/rst/repo/_ref/gc-factory-pinned/bin/gc-factory protect --dry-run`, then the same without `--dry-run`. At the milestone, the lead's upgrade PR brings this repo's method copy and `CLAUDE.md` up to the templates that #30 and #70 changed (decision record 0034); it is not a separate task.

### Task 70: what this design settles

Task 70's text is amended to match these points before it starts.

- **The choice is recorded or unset.** `[branch_protection] admin_bypass` is true, false or unset (the default, when the key or section is missing). Unset means no bypass in every comparison, so a missing key never loosens anything. A value, either one, records that the owner chose protection. `factory-init` writes the section only when the owner chooses protection: step 3 asks one question (protection with the admin bypass, proposed; protection without it; not now), and step 4 passes `gc-factory init --admin-bypass` or `--no-admin-bypass`, or neither. If the owner declines at step 7, after seeing the dry run, the skill takes the section out of the new config again, so a config never records protection the owner turned down. How `config.py` represents unset, and what `config get` prints for it, is the worker's choice.
- **Applying is the owner's step.** `gc-factory protect --dry-run` is agent work. Running it without `--dry-run` happens only on the owner's yes, given in that session: `factory-init` asks at step 7; `factory-doctor`'s fix rows say the owner runs it; the lead's milestone demo runs only `--dry-run`. The script enforces the part that matters: without `--dry-run`, `protect` refuses when the setting is unset on the default branch, saying the project hasn't recorded its choice and how to record it, and makes no write. On this repo and any project past `factory-init`, the config is Tier C, so the setting reaches the default branch only through a PR the owner merges. Once it is there, an agent that runs `protect` can only apply the owner's recorded choice. (While the default branch has no config yet, as during `factory-init`, the working tree is read, where the owner has just answered: see the next point.)
- **The setting is read from the default branch, whose name comes from GitHub.** `protect` and doctor's `check_protection` judge against `origin/<default branch>:.factory/config.toml`. The branch name comes from GitHub (the `default_branch` field of `repos/<repo>`, which `read_state` already reads), never from the working tree. The working tree's copy is used only when that branch has no config, as during `factory-init`, and they say so. That is record 0024's rule for the merge gate. It is stricter than the gate's code in one way: `config.load_for_gate` takes the name from the working tree's `[project] default_branch`, so a working tree that names a branch missing on the remote (`default_branch = "nope"`) gets its own copy back, and with `admin_bypass = true` in it `protect` would apply a bypass the owner never recorded and `doctor` would report it `ok`. Whether `load_for_gate` itself changes, for the merge gate, is the worker's choice within `config.py`. The gate isn't open to this today: a PR that edits the config is Tier C through `.factory/*`, and the delivery manager runs `tier merge` from its own checkout.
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

On hold, outside this design: #28 (no context counter; overlap between batches now stays, and Phase 4B's #107 makes it a setup choice), #24 (a marketplace listing; needs the owner), and Phase 3's #22 and #25.

## Demo

- In an empty public repository that the owner creates: `claude --plugin-dir <this repo>`, then `/gc-factory:factory-init`. Accept the uv defaults and protection with the admin bypass, and say yes to the GitHub settings. Then `/gc-factory:factory-doctor` reports healthy, with `ok` on `branch protection` and `delete head branches`, and the repository's Rules page shows the `gc-factory` ruleset.
- In this repo: `gc-factory board show` reads task status from issues and PRs; `gc-factory doctor` shows the protection in place; `gc-factory protect --dry-run` says there is nothing to change.
- In an agent session with the snippet applied: `gh api` is refused on a PR's merge endpoint.

A private repository on GitHub's free plan has no rulesets: there, `factory-init` and `factory-doctor` say so and carry on.

## Epics

One epic: the tasks above. No epic issue.

## Task graph

```
#30 uv defaults (PR #74) ── #70 GitHub settings ── owner: merge, refresh pin ── this repo's config line (Tier C) ── owner: gc-factory protect ── milestone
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

- Nothing before #70 but #30's merge (PR #74).
- Agents need nothing new: `gc-factory protect --dry-run` runs under the existing `Bash(gc-factory:*)` rule, with the owner's `gh` login, which is an admin of this repo.
- After #70: the owner's steps in "Why this repo's line is a separate PR".
- The demo, and the deferred entry's test of protection with no bypass, each need an empty public repository. Creating a public repository is the owner's step (`CLAUDE.md`: ask the owner before publishing anything elsewhere), so the owner creates it before the milestone and gives the lead its name; until then the milestone report lists that part of the demo as untested. A private repository on a paid plan also works.

## First point the human can use something

Straight after #70 merges, the pin is refreshed and this repo's config line merges: `gc-factory protect --dry-run` in this repo shows what it would set, and the owner applies it.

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
- **This repo's `admin_bypass = true` goes in a one-line Tier C PR after the pin refresh,** not in #70's PR, because the pinned copy would refuse the config in every worktree on #70's branch; that task starts only after the refresh, for the same reason. Undo: put the line in #70's PR and accept the broken worktrees.
- **#70 follows #30** rather than running beside it, because they share five files. Undo: drop the dependency and rebase whichever merges second.
- **The feature belongs in Phase 4**, because it is a `factory-init` default (requirement FR-4), and the exit criterion and demo now include it. Undo: move #70 and the exit and demo lines to Phase 5.
- **Follow-ups dropped** as cheap and rare (each fails loudly or only affects wording): numbers written after "any order" in a "Merge after" field (the template defines the field's two forms); the missing gh error text when a `merge-now` label change fails; tests of `tier queue --json --label`'s standard error; PR #63's and PR #68's stale evidence lines; a lower-case `t12` case for the old-mode guard; Ruff's import grouping of `gc_factory` and `support` (the owner chose Ruff's defaults with no overrides); `ruff format --check` on its own line in `CLAUDE.md`; the wording of PR #67's narrative entry; a test for a split TOML rename (both directions are already tested).
