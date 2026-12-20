# 0074: The milestone confirms a rolling sample of the dependency register

- **Status:** Accepted. Supersedes the review cadence in [0049](0049-dependency-assumptions-register.md)
- **Date:** 2026-12-20
- **Related:** task #392; [`docs/RULES_REVIEW.md`](../RULES_REVIEW.md) "Questions for the owner" 4 and 5, group 6; #390; `docs/DEPENDENCY_ASSUMPTIONS.md`

## Context

Record 0049 asked the lead to check every `silent` entry of the register at each milestone. A `silent` entry is an assumption about Claude Code or GitHub whose failure nothing would report. Each check needs a live run, and about twenty entries is too many for one milestone. In practice the sweep was not done, and no confirmation so far has found an assumption wrong. The owner answered yes to questions 4 and 5 in #390 on 2026-12-20 ("go with the recommendations on all items").

## Decision

At each review point (each factory analysis, each milestone, and before every plugin release or update) the lead confirms a sample of `silent` entries: those that the release notes of the current Claude Code or `gh` touch, plus the three confirmed longest ago or never. Each result goes in the entry's "Last confirmed". Every entry is then reached in turn, and the ones most likely to have moved are checked first. The sample replaces the full sweep at every one of 0049's review points, not only at the milestone, so a release is no longer preceded by a check of every `silent` entry.

`claude plugin validate .` moves from the checks before every PR to the release review, because the plugin's layout reaches projects only through a release and no catch is on record. It also runs again with the release review, so a change merged after it is covered.

## Why

The sample puts the live runs where a change is most likely and still lets no entry go unconfirmed for long. A full sweep that is skipped gives less assurance than a small one that is done.

## The cost

An assumption that breaks between sweeps and that no release notes mention can go unnoticed for several milestones. A broken manifest is found at the release, not in the PR that broke it. Both are cheap at this stage (`CLAUDE.md`, "Cost of failure"). Undo by restoring the full sweep in `docs/AUTOMATION.md` "Project-specific".
