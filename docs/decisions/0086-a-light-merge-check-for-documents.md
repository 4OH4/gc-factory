# 0086: The local merge check skips the full tests when a PR changes only documents

- **Status:** Accepted
- **Date:** 2026-12-31
- **Related:** refines [0044](0044-where-checks-run.md) (the local status's contract); builds on [0084](0084-merge-check-says-why-and-keeps-its-output.md); task 567

## Context

In local mode the merge check runs a project's full tests on every PR, even one that changes only text, and runs them again whenever another PR merges first. Several projects share the owner's machine, and full test suites for text-only PRs have kept it close to fully busy. In most projects no test reads the documents, so those runs can't fail because of the change.

The merge gate reads only the status's state and the commit it was tested against, not which steps ran. So whatever decides to skip the tests is the only place that rule is enforced.

## Decision

In local mode, a PR whose every changed path is a document gets a light check: setup and lint, without `[checks] test`. A document is a `*.md` file that matches none of `[size] tests`, because a Markdown file there may be a test's input.

- **On by default,** in every project that runs its merge check locally. The owner agreed this on 2026-12-31.
- **`[checks] docs_test`**, empty by default, names a command to run in place of `test` on such a PR. A project whose tests read its documents, or whose Markdown is part of the product, sets it. Its failure fails the check.
- **Every doubtful case runs the full tests.** The paths come from git, comparing the default branch's commit with the merge before any project command runs. A renamed file counts under both names, and a deleted one under its old name. If git fails or lists nothing, the full tests run.
- **The settings come from the default branch,** as before, so a PR can't change its own check. An empty `lint` or `test` is still an error for every PR.
- **The run record** gains two forms: `test=skipped`, when the tests were skipped, and `docs_test=pass`, `fail` or `error`. The state is `success` only when every step that ran passed. The output and the log say that only documents changed and the full tests are not run.

Actions mode, `gc-factory checks` with no PR and `checks setup` are unchanged.

Alternatives considered:

- **Off by default.** Safer for a project whose tests read its documents, but every other project would keep paying for runs that find nothing until its owner learnt of the setting.
- **A separate on/off switch.** Not needed: a project that wants the full tests for documents too sets `docs_test` to the same command as `test`.

## Consequences

- A text-only PR merges after setup and lint, and frees the machine for the others.
- **The accepted risk:** in a project that needs `docs_test` and hasn't set it, a document change that breaks a test can merge, and the scheduled GitHub run or the next code PR finds it. That PR's author then sees a failure their change didn't cause.
- An older plugin refuses a config that holds `docs_test`, as it does any unknown key, so a project sets it only after updating.

**Confirm later:** what counts as a document, and leaving `test=skipped` out of the record when an earlier step failed; undo by a new record that supersedes this one.
