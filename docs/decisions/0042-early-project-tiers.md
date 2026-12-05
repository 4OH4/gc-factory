# 0042: Early-project tiers, so agents merge check configuration, .gitignore and Dockerfile changes

- **Status:** Accepted
- **Date:** 2026-12-01
- **Related:** supersedes in part [0003](0003-risk-tiers-from-the-diff-and-the-merge-gate.md); [0024](0024-merge-gate-reads-rules-from-the-default-branch.md), [0036](0036-every-infrastructure-file-is-tier-c.md), [0037](0037-one-list-of-ci-checks.md), [0039](0039-branch-protection-with-an-admin-bypass.md), [0040](0040-resume-after-the-weekly-reset.md), [0041](0041-milestone-sign-off-can-be-turned-off.md); task 85; the Phase 4 log (issue 36), the owner's notes of 2026-12-01; `CLAUDE.md` rule 5

## Context

Record 0003 sends every change to the files that define the checks (the test and lint settings, `Makefile`, the `[tool.*]` tables in `pyproject.toml`), to `.gitignore`, to `Dockerfile` and `.dockerignore`, and to everything under `.github/`, including the CI workflows, to the owner to merge, because an agent could otherwise weaken the checks it is judged by. That is right once a project's checks are settled. Early in a new project these files change often and matter little, and each change waits for the owner. The owner wants to alpha-test the plugin on a new, low-risk project with no oversight, where those waits would stall the work.

## Decision

We will add `[tiers] early_project`, a boolean, false by default. When it is true, `gc-factory tier classify` puts these in Tier B rather than Tier C, each reason naming the setting (`touches Makefile (Tier B: [tiers] early_project)`):

- the files that define the checks: names in `[tiers] check_config_names` in any folder, and a `[tool.*]` change, header change or rename of a `[tiers] split_toml` file;
- `.gitignore` in any folder;
- the entries of the project's `[tiers] tier_c` that are in the plugin's default list (`Dockerfile`, `.dockerignore`), recognised by value, because `factory-init` writes that list into each project's config.

Everything else stays Tier C whatever the setting: `.factory/`, `.claude/`, everything under `.github/` (the CI workflows included), `CLAUDE.md` in any folder, the method, the concept, the milestone reports (unless record 0041's sign-off is off), every infrastructure file, every other `[tiers] tier_c` entry (including one that names the same file in a folder, such as `backend/Dockerfile`), and any `needs-human` PR or task. A file that any pattern the setting leaves in place matches stays Tier C, so `.github/.gitignore` and `infra/Dockerfile` stay Tier C, and a rename counts both paths.

**Why the CI workflows stay Tier C.** A workflow does more than run checks. GitHub runs it with the repository's credentials: it can read every repository secret, including the token the Claude Code GitHub Action uses, and can ask for write access to the repository's contents and pull requests. So a workflow an agent merged could push to the default branch, or merge a Tier C PR through the API, without going through `gc-factory tier merge`. Branch protection as record 0039 plans it would block the direct push but not the merge: its ruleset requires a PR and no approvals, which a workflow merging a Tier C PR through the API satisfies. The only control left would be the independent reviewer spotting the change, and the gate doesn't read workflow contents. Releasing a workflow would release those powers along with its checks, so the setting releases none.

**The risk the owner accepts.** An agent could weaken a check's configuration (a lint rule turned off, a test path dropped, a lowered threshold) with only the independent reviewer to catch it.

**Why it is still bounded.**

- The key is in `.factory/config.toml`, which is fixed Tier C and which the gate reads from the default branch, so agents can't turn it on.
- The workflows that define the CI jobs stay Tier C, so an agent can't remove or skip a job, though a released configuration file can change what a job runs (a `Makefile` target, a `[tool.pytest]` table). `[checks] required` is in the Tier C config too, and the gate refuses a PR unless each required check ran and passed.
- The factory's own files and the CI workflows are untouched, so the setting gives no file more access than the code CI already runs (a released `conftest.py` runs inside CI with whatever that job is given).
- Released files are Tier B, not A, so each merge carries a `Confirm later` entry, and the reviewer checks each such change for a weakened check (a test path or rule turned off, a lowered threshold, a check skipped).
- `doctor` warns while it is on, and every milestone report says so and recommends turning it off once the checks have settled.

Record 0036 is unchanged: every infrastructure file stays Tier C.

Alternatives considered:

- **Release the CI workflows too, other than the Claude Code GitHub Action's (`claude*`).** Task 85 asked for it, for fewer waits on a project with no oversight. The owner rejected it on review of PR #87, for the reason above: a released workflow can merge or push around the merge gate, and only the reviewer would stand in the way. A reviewer rule sending any workflow change that uses secrets, write permissions or the GitHub API to the owner would narrow the risk, but rests on the reviewer spotting every form of it.
- **A per-path list the owner fills in.** More precise, but every project must work out the list itself, and it is easy to release too much by accident.

## Consequences

An early project's agents merge routine changes to its check configuration and build files without waiting. A CI workflow change still waits for the owner, so early CI work is best batched into few PRs. The independent review is the only check on whether a released change weakens the checks. Turning the setting off is a config PR the owner merges; the next PR is classified by the stricter rules.

**Confirm later:** the default `tier_c` entries are recognised by value; released files are Tier B, not A; the reviewer checks released changes for a weakened check. To undo, remove the key; the default restores every Tier C rule.
