# 0073: The Checks done line only for code or tests

- **Status:** Accepted
- **Date:** 2026-12-20
- **Related:** task #391; #390 (the owner's answer to question 1); [`docs/RULES_REVIEW.md`](../RULES_REVIEW.md) "The gate" (the `Checks done:` row), "Questions for the owner" question 1 and group 5; [`scripts/gc_factory/tier.py`](../../scripts/gc_factory/tier.py) (`checks_statement_failure`, `touches_code_or_tests`, `classify`, `gate_failures`, `queue_stage`)

## Context

The merge gate (`gc-factory tier merge`) refused every PR whose latest "Independent review" had no `Checks done:` line naming the red check, the mutation check, the test change report and `docs/REVIEW.md`, or whose line said a check was not done or skipped. The red and mutation checks test code against its tests. For a PR that changes only documents or briefs there is nothing for them to test, so the reviewer wrote "n/a (reason)" against each, about 80 words a review, and a missing or malformed line refused such PRs for no gain (`docs/REVIEW.md`, the bare "skipped" case). The rules review proposed asking for the line only when a PR changes code or tests. Dropping a gate condition for some PRs loosens a limit the owner holds, so it waited for the owner, who answered yes in #390.

## Decision

The gate and `gc-factory tier queue` require the `Checks done:` line only when the PR changes code or tests: when any changed file, by its new path or, for a rename, its old one, counts as source or as a test under the project's `[size]` rules. A path counts as source when it matches `source` and not `not_source`, and as a test when it matches `tests`; a path that matches `generated` counts as neither. These are the patterns the size limit uses, so one setting decides both.

For any other PR, a review with no `Checks done:` line passes this check. A line that is present is read as before: a check it names as not done or skipped still refuses the PR, and so does a line that leaves a check out.

`classify` works out the answer once and keeps it on the classification (`touches_code`, true by default), as it does for the evaluation paths, so the gate and the queue read the same value. `checks_statement_failure` takes it as `needs_checks`.

## Why

- The checks the line records can't apply to a documents-only PR. Requiring "n/a" against each cost words in every review and refused PRs over the wording, with no check behind it.
- Using the size rules keeps one definition of "code" per project. A project that counts `agents/*` as source but `*.md` as not source gets the same answer for its briefs here as for its size limit.
- The old path of a rename counts, so moving code out of a source folder into `docs/` still needs the line.

## Consequences

- A PR that changes only documents, or other files the size rules don't count, can merge on a review with no `Checks done:` line. The reviewer still reads it against its task, `docs/REVIEW.md` and the documents rules, and still marks defects.
- A project whose `[size] source` is narrow (this repo's lists only `scripts/`, `bin/`, `agents/`, `skills/` and `hooks/`) asks for the line less often. A change to a file outside those patterns, such as a workflow or a config file, needs no line. Widening `source` brings the line back for it.
- The default `source = ["*"]` with `not_source` for `*.md`, `*.rst`, `*.txt` and `docs/` makes config files, scripts and anything not a document count as code.

## Alternatives

- **Keep the line for every PR.** It costs about 80 words a review and refuses PRs over wording, for checks that can't apply.
- **A separate list of paths that need the line.** A second setting that could drift from the size rules, for no case the size rules miss.
- **Tie it to the PR's tier or the presence of a test-author commit.** Neither says whether the code changed: a Tier A change can be code, and a `refactor` has no test author but changes code.

## Confirm later

Loosens a merge-gate condition, so the PR is `needs-human` and the owner approves it by merging. To undo, revert the PR for task #391: every review then needs the line again.
