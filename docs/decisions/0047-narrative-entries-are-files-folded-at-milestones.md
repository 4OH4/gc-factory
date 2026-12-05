# 0047: Narrative entries are files, folded into the narrative at each milestone

- **Status:** Accepted
- **Date:** 2026-12-05
- **Related:** [0011](0011-phase-designs-and-milestone-reports-are-files.md); `templates/docs/AUTOMATION.md` §13 ("The current-state rule"); task #106

## Context

The method asks every PR that changes the design to add an entry at the bottom of `docs/PROJECT_NARRATIVE.md`. When several PRs run in parallel, they all add their entry in the same place, so each one that rebases after another merges conflicts there. On the first alpha-test project the factory built, the narrative was the file most often touched across PRs. About a quarter of all worker runs were dispatched only to rebase a PR, and two PRs needed fixes for entries that had run together. Each rebase also reran CI and sometimes needed a fresh review.

## Decision

A narrative entry is a new file, `docs/narrative/<YYYY-MM-DD>-<slug>.md` (`[docs] narrative_entries`), holding one entry exactly as it will read in the narrative: a `## <date>: <title>` heading, then the text. Two PRs never edit the same file, so there is nothing to conflict.

`gc-factory narrative fold [--dry-run]` appends every entry file to `docs/PROJECT_NARRATIVE.md` in name order (so by date, then slug) and deletes the files. It refuses the whole fold, changing nothing, if a file is misnamed or lacks a heading. The lead runs it in the milestone report's PR, after its narrative check has read the files. It runs no git: the lead commits the result. There is no setup choice: every project uses this layout.

## Why

On the first alpha-test project the factory built, writing each entry as its own file and folding them at each milestone ended the narrative conflicts, and the share of worker runs spent only on rebasing fell by about a third.

## Alternatives

- **`merge=union` in `.gitattributes`.** Tried first. GitHub's merges ignore it, so the conflicts stayed.
- **Entries in PR bodies, collected at the milestone.** Loses an entry if a PR body is edited, and needs GitHub to read the history back.
- **One narrative file per phase.** Still conflicts between PRs in the same phase.

## The cost

One command and one step at each milestone. Between milestones the narrative is in pieces: the newest entries are in `docs/narrative/`, and a reader of only `docs/PROJECT_NARRATIVE.md` misses them. An existing project picks the rule up from its next `gc-factory upgrade` (the marked sections of `CLAUDE.md`), while its narrative's introduction still says "at the bottom" until an agent edits it.

## Revisit

If the fold step is skipped often enough that entries pile up, or if a project's narrative stops being read directly.
