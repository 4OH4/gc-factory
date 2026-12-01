# 0037: One list of CI checks

- **Status:** Accepted
- **Date:** 2026-11-30
- **Related:** supersedes the named-checks part of [0030](0030-default-required-checks.md); [0003](0003-risk-tiers-from-the-diff-and-the-merge-gate.md); task T30; [the simplicity review](../PROJECT_NARRATIVE.md#2026-11-30-a-simplicity-review-and-phases-4-and-5)

## Context

The merge gate refuses a PR unless CI is green. Record 0030 set what green means. With no checks named in `.factory/config.toml`, every check reported on the head commit must have passed, and there must be at least one. Once a project named its checks in `[checks] required`, the gate read only those, and ignored every other check, even a failing one. A second list, `[checks] conditional`, named checks that had to pass when present and could be absent, because a check that runs only for some changes would otherwise block or be ignored.

So naming checks made the gate looser: a new security scan, or any job added after the names were set, could fail and the gate would still merge. The second list existed only to patch that. The simplicity review on 2026-11-30 found the two lists harder to explain than the rule they were for, and the owner decided on one list.

## Decision

We will keep one list. The checks named in `[checks] required` must have run and passed, and every other check reported on the head commit must have passed too. With none named, the rule is 0030's: every reported check must pass, and there must be at least one. `[checks] conditional` goes, and a config that still sets it is refused, with a message that names it as removed and says to delete the line. `gc-factory tier queue` reads CI by the same rule.

A check that runs only for some changes needs no list: when it doesn't run, it reports nothing. A job skipped by an `if:` condition does report, as `skipped`, and blocks like any other check that didn't pass. So a project puts a condition on paths in the workflow's `paths` filter, and moves a job conditioned on the event or anything else (such as a deploy job that runs only on push) into a workflow that doesn't run on pull requests.

Alternatives considered: keeping both lists (the gate stays looser than it looks once checks are named); dropping the named list and relying on "every reported check" alone (a required check that never started would not be noticed).

## Consequences

- The gate is stricter: a failing check blocks the merge whether or not it is named.
- Naming checks now only adds a guarantee that they ran; it never hides a failure.
- A flaky check of any name blocks merges until it is fixed or removed from CI. Removing it is a change to `.github/`, which is Tier C, so the owner decides.
- A project with a job-level `if:` condition sees that job block as `skipped` until the condition moves to the workflow's `paths` filter or the job moves to a workflow of its own.
