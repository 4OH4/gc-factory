# 0084: The merge check says why a step didn't pass and keeps its output

- **Status:** Accepted
- **Date:** 2026-12-31
- **Related:** extends the posted text of [0044](0044-where-checks-run.md); task 559; the second half of the request in task 556

## Context

When the local merge check failed, an agent learned only the step ("test failed"): not which test, and not whether a test failed or the run was cut off part-way. In a delivery the output is discarded, so finding out meant running the whole check again, which takes 10 to 15 minutes in some projects.

## Decision

We will keep the merge check's output in one log per PR, `gc-factory/checks/pr-<N>.log` under the repository's common git directory, which `gc-factory checks <PR> --log` prints. Steps write straight to that file, not to a pipe, which a process left behind by a step could hold open.

The run record of 0044 is unchanged, and may be followed by ` | <reason>` when a step didn't pass, within GitHub's 140 characters. `base=` and the steps are never shortened to make room; a long reason keeps its end. The gate reads `base=` only at the start of a `success` status, so nothing after ` | ` can make a failing check count as a pass.

The reason is the first failing test on pytest's short summary, or the output's last non-empty line. A step that timed out, was interrupted or was killed by a signal (including exit codes 137 and 143) is reported as cut off, and a killed step is posted as `error`, not `failure`. An interrupted step and one that couldn't start keep the posted text they had: their reason appears only in the command's last line.

Alternatives considered:

- **A setting for the failure pattern, or reading other test tools' summaries.** More to set up; the last line is enough until a project needs more.
- **Posting the output to GitHub.** It can be large and can hold things that shouldn't be published.

## Consequences

- A delivery that stops at the merge check names the failing test, and the output can be read without a second run.
- The log holds whatever the project's commands print. It stays on the agents' machine; logs of other PRs are deleted after 14 days, at the next run.
- A command that exits 137 or 143 for its own reasons is reported as cut off.
- Characters beyond the Basic Multilingual Plane, such as most emoji, are left out of the posted reason, because GitHub refuses them in a description.

**Confirm later:** the reason's form, and no posted reason for an interrupt or a step that couldn't start; undo by a new record that supersedes this one.
