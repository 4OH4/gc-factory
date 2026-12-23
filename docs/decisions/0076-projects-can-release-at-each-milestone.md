# 0076: Projects can release at each milestone

- **Status:** Accepted; what the last point of the decision says about the settings snippet is amended by [0077](0077-the-settings-snippet-carries-release-permissions.md); no release while `early_project` is on, superseded in part by [0081](0081-early-project-tiers-do-not-block-a-release.md)
- **Date:** 2026-12-21
- **Related:** task #359; #358 (this repo's own release process); records [0043](0043-options-go-in-config-and-commands-not-briefs.md) and 0052; `docs/DEPENDENCY_ASSUMPTIONS.md` CC-29

## Context

The method did nothing with a project's version, git tags or GitHub releases. Some projects want a record of which commit each milestone delivered. Others gain nothing from it: a research repository has no users of a version, and a continuously deployed service ships every merge. On 2026-12-20 the owner decided that releasing at each milestone is a setup choice, off by default.

## Decision

A new owner-set key, `[release] at_milestone`, false by default. When it is true, the milestone report PR raises the version where the project keeps it, and once the report merges the lead tags the merge commit `v<version>` and publishes a GitHub release. None while `[tiers] early_project` is on.

- **The steps live in a command, not the skill.** `gc-factory steps release` prints them, so a project that leaves the key off pays two short lines in the milestone skill (rule 4; records 0043 and 0052).
- **An option in the existing optional-settings question, not a fifth question.** One form holds four questions at most (CC-29), and that question had three options.
- **The version rises in the report PR,** so a milestone costs no extra merge.
- **The setting is read from the default branch,** as the merge gate reads its rules, and an unreadable read means no release, so an uncommitted edit can't publish one.
- **The publish step goes to the owner when a workflow runs on releases or tags,** because a release could then start a project's pipeline, and the settings snippet doesn't allow `gh release create` unprompted.

## Why

A rule every project must follow is the rigid process the owner wants to avoid. Failing to off is the safe direction: a missed release is followed by a patch release, and a wrong one cannot be unpublished cleanly because tags are never moved.

## The cost

Tags are not protected in projects (`gc-factory protect` is unchanged), and the minor-version scheme is fixed in the printed steps. Undo by changing the steps, or by removing the key.
