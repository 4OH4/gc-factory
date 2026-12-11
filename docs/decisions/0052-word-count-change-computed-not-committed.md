# 0052: The change in each role's word count is computed against the default branch, not committed

- **Status:** Accepted
- **Date:** 2026-12-11
- **Related:** supersedes in part [0043](0043-options-go-in-config-and-commands-not-briefs.md), the word-count-file part only; task 167; task 95; `CLAUDE.md` rule 4; `docs/REVIEW.md` "Agent briefs and skills"

## Context

Decision record 0043 made the cost of prose in briefs visible by committing each role's word count to `tests/word_counts.toml`, with a test that failed when the file was stale. The aim was that every PR shows, and justifies, any increase in what a role reads on every dispatch.

The file became the most-conflicted in the repo. Of about 22 PRs since 2026-12-05, 14 changed it. Any two open PRs that both edit the lead's start skill, and any PR that edits the `CLAUDE.md` template, conflicted on it, which caused rebases and narrow re-reviews all phase, for a number the files already hold. The owner decided on 2026-12-09 to compute the change instead.

## Decision

1. **A script, `tests/word_counts.py`,** counts the words (`len(text.split())`, as `wc -w`) in `templates/CLAUDE.md`, each `agents/*.md` and `skills/lead-start/SKILL.md`, in the working tree and at the merge base with the default branch, and prints one line per file: `lead +9 (5486 -> 5495)`. It measures and never limits: it exits 0 whatever the counts, and 2 only when the base can't be read.
2. **The comparison is with the merge base,** not the base's tip, so a branch that is behind doesn't show the default branch's newer changes as its own.
3. **CI prints it.** The `lint` job runs it last, on pull requests only, with the full history checked out. A rise never fails the job.
4. **The reviewer runs it** and asks why when a count rises; the PR's description says why and why the text couldn't go in config, a command or a rarely run skill.
5. The script lives in `tests/`, outside every shipped folder, so no project sees it. `tests/word_counts.toml` and its exact-match test are removed.

## Alternatives weighed

- **Keep the file and regenerate it on rebase.** This is the cost being removed.
- **A `merge=union` or generated-file rule.** The number still conflicts, and the change is hidden.
- **A CI step that posts a PR comment.** It needs a token that can write to PRs, which this repo's CI doesn't hold.

## Consequences

Nothing is committed, so two PRs can no longer conflict over a count. The increase shows in the CI log and in the reviewer's run, not in the diff. The rest of 0043 stands, including `gc-factory doctor`'s report on a project's own `CLAUDE.md` size.
