# 0042: Early-project tiers, so agents merge check configuration, .gitignore, Dockerfile and CI changes

- **Status:** Accepted
- **Date:** 2026-12-01
- **Related:** supersedes in part [0003](0003-risk-tiers-from-the-diff-and-the-merge-gate.md); [0024](0024-merge-gate-reads-rules-from-the-default-branch.md), [0036](0036-every-infrastructure-file-is-tier-c.md), [0037](0037-one-list-of-ci-checks.md), [0040](0040-resume-after-the-weekly-reset.md), [0041](0041-milestone-sign-off-can-be-turned-off.md); task 85; the Phase 4 log (issue 36), the owner's notes of 2026-12-01; `CLAUDE.md` rule 5

## Context

Record 0003 sends every change to the files that define the checks (the test and lint settings, `Makefile`, the `[tool.*]` tables in `pyproject.toml`), to `.gitignore`, to `Dockerfile` and `.dockerignore`, and to everything under `.github/`, including the CI workflows, to the owner to merge, because an agent could otherwise weaken the checks it is judged by. That is right once a project's checks are settled. Early in a new project these files change often and matter little, and each change waits for the owner. The owner wants to alpha-test the plugin on a new, low-risk project with no oversight, where those waits would stall the work.

## Decision

We will add `[tiers] early_project`, a boolean, false by default. When it is true, `gc-factory tier classify` puts these in Tier B rather than Tier C, each reason naming the setting (`touches .github/workflows/ci.yml (Tier B: [tiers] early_project)`):

- the files that define the checks: names in `[tiers] check_config_names` in any folder, and a `[tool.*]` change, header change or rename of a `[tiers] split_toml` file;
- `.gitignore` in any folder;
- the entries of the project's `[tiers] tier_c` that are in the plugin's default list (`Dockerfile`, `.dockerignore`), recognised by value, because `factory-init` writes that list into each project's config;
- the workflows under `.github/workflows/`, except those whose name starts with `claude`, in any case.

Everything else stays Tier C whatever the setting: `.factory/`, `.claude/`, the rest of `.github/`, `CLAUDE.md` in any folder, the method, the concept, the milestone reports (unless record 0041's sign-off is off), every infrastructure file, every other `[tiers] tier_c` entry (including one that names the same file in a folder, such as `backend/Dockerfile`), and any `needs-human` PR or task. A file that any pattern the setting leaves in place matches stays Tier C, so `.github/` stays Tier C apart from the workflows carved out of it, and a rename counts both paths.

**The risk the owner accepts.** An agent could weaken CI, or a check's configuration, with only the independent reviewer to catch it. A released workflow can also do more than run checks. GitHub runs it with the repository's credentials: it can read every repository secret, including the token the Claude Code GitHub Action uses, and can ask for write access to the repository's contents and pull requests. So a workflow an agent merges could push to the default branch, or merge a Tier C PR, without going through `gc-factory tier merge`; only branch protection would stop it. The setting releases those powers along with the checks. The lead recommended keeping CI Tier C; the owner chose to release it too.

**Why it is still bounded.**

- The key is in `.factory/config.toml`, which is fixed Tier C and which the gate reads from the default branch, so agents can't turn it on.
- `[checks] required` is in that config too, and the gate refuses a PR unless each required check ran and passed, so an agent can't drop a required job without the gate noticing, though it can change what a job does. This protects only the jobs on that list: a project whose `required` list is empty has none protected.
- The factory's own files are untouched. The Claude Code GitHub Action's workflow (`claude.yml`, and `claude-code-review.yml` from Claude Code's own install) runs Claude on GitHub with the factory's instructions, so it is part of the factory's own controls, and the `claude*` prefix keeps it Tier C. That keeps this one workflow as it is; it doesn't keep secrets or write access from the other workflows, which can ask for them the same way. A project that wants another workflow kept Tier C adds it to `[tiers] tier_c`, which the setting doesn't release.
- Released files are Tier B, not A, so each merge carries a `Confirm later` entry, and the reviewer checks each such change for a weakened check (a removed or skipped job, a narrowed trigger, `continue-on-error`, a test path or rule turned off, a lowered threshold).
- The reviewer sends to the owner, as a **Needs human:** item, any released workflow change that adds or widens `permissions:`, uses `secrets.`, adds a `pull_request_target` or `workflow_run` trigger, or pushes, merges or calls the GitHub API. The merge gate refuses a PR with such an item, so that change waits for the owner. This rests on the reviewer spotting it: the gate doesn't read workflow contents.
- `doctor` warns while it is on, and every milestone report says so and recommends turning it off once the checks have settled.

Record 0036 is unchanged: every infrastructure file stays Tier C.

Alternatives considered:

- **Keep CI workflows Tier C, releasing only the check configuration, `.gitignore` and `Dockerfile`.** The lead recommended it, as CI is where a weakened check is hardest to see. The owner preferred fewer waits for a project with no oversight.
- **A per-path list the owner fills in.** More precise, but every project must work out the list itself, and it is easy to release too much by accident.

## Consequences

An early project's agents merge routine changes to its checks and build files without waiting. The independent review is the only check on whether such a change weakens the checks, apart from `[checks] required`, and on whether a workflow change uses secrets or write access, until the project has branch protection. Turning the setting off is a config PR the owner merges; the next PR is classified by the stricter rules.

**Confirm later:** the Claude Action stays Tier C by the name prefix `.github/workflows/claude*`, matched in any case; the default `tier_c` entries are recognised by value; released files are Tier B, not A; the reviewer checks released changes for a weakened check, and sends released workflow changes that use secrets, write permissions, a `pull_request_target` or `workflow_run` trigger or the GitHub API to the owner. To undo, remove the key; the default restores every Tier C rule.
