# 0077: The settings snippet carries the release permissions when a project releases

- **Status:** Accepted
- **Date:** 2026-12-22
- **Related:** task #502; records [0027](0027-hook-in-the-plugin-permissions-as-a-snippet.md), [0071](0071-factory-init-writes-a-new-settings-file-on-the-owners-yes.md) and [0076](0076-projects-can-release-at-each-milestone.md), which this amends

## Context

With `[release] at_milestone` on, the lead publishes a GitHub release with `gh release create`. The settings snippet didn't allow that command, so the lead could be refused at each milestone and hand the owner the command.

## Decision

With the option on, `gc-factory settings` adds an allow rule, `Bash(gh release create:*)`, and a deny rule, `Bash(gh release delete:*)`. With it off, the snippet is the template unchanged. The owner still applies the rules: nothing edits an existing settings file.

- **The rules follow `at_milestone` alone,** not `[tiers] early_project`, so turning early-project tiers off needs no second settings change.
- **A missing release rule warns and never fails.** A failing settings check stops the lead from starting agents, while a missing release rule costs one command handed to the owner.
- **The publish step still goes to the owner when a workflow runs on releases or tags** (record 0076). The printed steps say so; the permission rule doesn't enforce it.

## Why

The owner's choice to release at each milestone already tells the lead to publish. A project that leaves the option off gains no publishing permission.

## The cost

The allow rule matches every `gh release create` command by any agent in the project, at any time, not only the lead's at a milestone. The command can also create a tag and attach files from the machine to the release. Undo by removing the rules from `setup.snippet` and from the project's settings.
