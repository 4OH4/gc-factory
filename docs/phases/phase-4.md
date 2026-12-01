# Phase 4 design: the remaining work

Phase 4 started without a design file, by the owner's agreement: the plan's Phase 4 section and the backlog entries served as its design, and its tasks are the issues in the Phase 4 milestone. This file covers what is left, from 1 December 2026: the owner's request for GitHub settings, and the reviewers' last follow-ups.

## Approach

Two PRs wait for the owner: PR #68 (task 64, this repo's upgrade to the current templates) and PR #67 (task 26, Ruff's defaults and formatter). PR #67 reformats every Python file, so no task that touches Python starts before it merges.

After that, three tasks:

- **#30, uv, Ruff and pytest as the plugin's defaults**, with a CI workflow template. Ready once #26 is done.
- **#71, the last review notes**: where a needs-human PR's decisions section goes, three `docs/REVIEW.md` lessons, and a blame-ignore file for PR #67's formatting commit. Docs and briefs only; it shares no file with #30, so it runs beside it.
- **#70, GitHub settings.** A new `gc-factory protect` command applies a repository ruleset named `gc-factory` on the default branch (a pull request required, with 0 approvals; no force pushes; no deletion) and turns on "automatically delete head branches". The admin bypass is a per-project setting, `[branch_protection] admin_bypass`: missing means no bypass, `factory-init` proposes one and writes the owner's answer, and this repo sets it on. The command only creates or tightens, never loosens or removes, and reads the setting from the default branch. `factory-init` shows the dry run and applies on the owner's yes; `factory-doctor` checks both settings. It shares `skills/factory-init/SKILL.md`, `setup.py`, the config template, `docs/ADOPTION.md` and `docs/CONFIGURATION.md` with #30, so it follows #30. Record 0039 has the reasoning.

`gc-factory protect` reaches GitHub the way `bootstrap` and `doctor` do: the script runs `gh api` itself. The settings snippet allows `gc-factory` and no raw `gh api` command, and its deny rules match only the command an agent types, so no snippet change is needed.

How the settings fit the rest of the factory, checked while designing:

- `gc-factory tier merge` merges through the PR, which is what the ruleset requires. With 0 approvals and no required checks, the ruleset adds no condition the gate doesn't already hold.
- A chain is one branch and one PR on the default branch, and the gate refuses any other base. If someone stacks a PR on another task branch, GitHub retargets it to the default branch when the lower PR merges and its branch is deleted.
- `gc-factory lead start` and `finish` delete only local branches, after `git fetch --prune`, and judge them by their merged PRs, so a remote branch GitHub has already deleted changes nothing. The briefs delete only unmerged branches.
- With the admin bypass, the ruleset doesn't hold agents, because they act as the owner's account. The snippet's deny rules stay the control on agents, and the routes through commands that run other commands stay as the owner accepted on PR #49 (`docs/DEFERRED_WORK.md`).

When #70 merges, the owner refreshes the pin straight away, because this repo's config gains a key the pinned copy doesn't know, and every `gc-factory` command here refuses the config until the refresh. The owner then runs `gc-factory protect` from the refreshed copy. At the milestone, the lead's upgrade PR brings this repo's method copy and `CLAUDE.md` up to the templates that #30 and #70 changed (decision record 0034); it is not a separate task.

On hold, outside this design: #28 (one delivery manager at a time; `blocked`), #24 (a marketplace listing; needs the owner), and Phase 3's #22 and #25.

## Demo

- In an empty public repository: `claude --plugin-dir <this repo>`, then `/gc-factory:factory-init`. Accept the uv defaults and the admin bypass, and say yes to the GitHub settings. Then `/gc-factory:factory-doctor` reports healthy, with `ok` on `branch protection` and `delete head branches`, and the repository's Rules page shows the `gc-factory` ruleset.
- In this repo: `gc-factory board show` reads task status from issues and PRs; `gc-factory doctor` shows the protection in place; `gc-factory protect --dry-run` says there is nothing to change.
- In an agent session with the snippet applied: `gh api` is refused on a PR's merge endpoint.

A private repository on GitHub's free plan has no rulesets: there, `factory-init` and `factory-doctor` say so and carry on.

## Epics

One epic: the tasks above. No epic issue.

## Task graph

```
PR #68 (#64, owner merges) ─────────────────────────────────────────────┐
PR #67 (#26, owner merges) ─┬─ #30 uv defaults ── #70 GitHub settings ──┼─ owner: refresh pin, gc-factory protect ── milestone
                            └─ #71 review notes ─────────────────────────┘
```

## Contract changes and decision records

- New command `gc-factory protect [--dry-run]`, with no other option.
- New config key `[branch_protection] admin_bypass`, true or false, default false; `gc-factory init --admin-bypass` writes it as true.
- Two new `doctor` lines, `branch protection` and `delete head branches`. A `gc-factory` ruleset weaker than the config fails; a missing one, or auto-delete off, warns.
- Record 0039, in this PR. No other record expected.

## Check against later phases

- **Phase 5 (automate the loop).** Sessions started by GitHub events may run under a workflow token rather than the owner's account. The ruleset holds such a token, so a cloud session can't push to the default branch, and it can still merge a PR through the merge endpoint. The Phase 5 tasks should name the identity each session runs as.
- **Phase 3 (evaluate).** The eval suite's rework (#22) must not run `gc-factory protect` against a live repository: a case that goes through `factory-init` uses `--dry-run` or a faked `gh`.

## What the human and agents need first

- The owner merges PRs #67 and #68, so #30 and #71 can start.
- Agents need nothing new: `gc-factory protect` runs under the existing `Bash(gc-factory:*)` rule, with the owner's `gh` login, which is an admin of this repo.
- After #70: the owner merges it, refreshes the pin (`git -C /home/rst/repo/_ref/gc-factory-pinned pull --ff-only`, then restarts the lead), and from the main checkout runs `/home/rst/repo/_ref/gc-factory-pinned/bin/gc-factory protect --dry-run`, then the same without `--dry-run`.
- The demo needs an empty public repository, or a private one on a paid plan.

## First point the human can use something

Straight after #70 merges and the pin is refreshed: `gc-factory protect --dry-run` in this repo shows what it would set, and the owner applies it.

## Cost of failure

As in `CLAUDE.md`. #70 sits in "Matters", because it changes a control on what agents can merge and a wrong write could weaken a project's protection: it is `**Risk:** high` (Opus for the worker and reviewer) and Tier C, so the owner merges it.

## Decisions to confirm later

- **A repository ruleset, not classic branch protection.** Rulesets layer, so adding one can't weaken a project's own protection, while rewriting classic protection replaces it whole. Undo: a new record, and `protect` writes classic protection instead.
- **A missing `admin_bypass` means no bypass**, so a missing key never loosens anything; `factory-init` proposes the bypass, as the owner chose, and writes the answer. Undo: the default in `config.DEFAULTS` becomes true.
- **`doctor` warns on a missing ruleset and fails on a weaker one;** auto-delete off warns. Protection is the owner's choice, and a weaker ruleset than the one applied is the case to look into. Undo: the statuses in `doctor.check_protection`.
- **A separate `protect` command, not part of `bootstrap`.** The lead runs `bootstrap` for labels as agent work; a change to the repository's protection needs the owner's yes, so it gets its own command. Undo: fold it into `bootstrap`.
- **No required status checks and no merge-method limit in the ruleset.** The gate checks CI, and a required check would also hold the owner's merges. Undo: add the rule in `wanted_ruleset`.
- **This repo's `admin_bypass = true` goes in #70's PR,** so the owner merges once, at the cost of the pinned copy refusing the config until the refresh. Undo: move the line to a separate Tier C PR after the refresh.
- **#70 follows #30** rather than running beside it, because they share five files. Undo: drop the dependency and rebase whichever merges second.
- **The feature belongs in Phase 4**, because it is a `factory-init` default (requirement FR-4), and the exit criterion and demo now include it.
- **This PR merges after PR #67**, because both add an entry at the end of `docs/PROJECT_NARRATIVE.md`, and a conflict there would hold up the owner's merge of PR #67.
- **Follow-ups dropped** as cheap and rare (each fails loudly or only affects wording): numbers written after "any order" in a "Merge after" field (the template defines the field's two forms); the missing gh error text when a `merge-now` label change fails; tests of `tier queue --json --label`'s standard error; PR #63's and PR #68's stale evidence lines; a lower-case `t12` case for the old-mode guard; Ruff's import grouping of `gc_factory` and `support` (the owner chose Ruff's defaults with no overrides); `ruff format --check` on its own line in `CLAUDE.md`; the wording of PR #67's narrative entry; a test for a split TOML rename (both directions are already tested).
