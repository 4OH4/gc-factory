# 0027: The compaction hook ships in the plugin; permissions are a snippet the human applies

- **Status:** Accepted. Amended by [0071](0071-factory-init-writes-a-new-settings-file-on-the-owners-yes.md): `factory-init` may write a new settings file into the setup PR, on the owner's yes
- **Date:** 2026-11-29
- **Related:** [0019](0019-lead-context-checkpoint-and-compaction-hook.md), [0026](0026-one-gc-factory-launcher.md); [extraction map: settings, hooks and templates](../EXTRACTION_MAP.md#settings-hooks-and-templates); [`hooks/hooks.json`](../../hooks/hooks.json)

## Context

The source project kept both its permission rules (allow and deny lists) and its compaction recovery hook ([0019](0019-lead-context-checkpoint-and-compaction-hook.md)) in `.claude/settings.json`, which agents can't edit, so the human owned both. The brief expected both to go in a settings snippet for the human to apply. The Claude Code documentation shows that a plugin can ship hooks, but can't ship permission rules. The owner was not available, so this was decided on the owner's behalf during extraction.

## Decision

- **The hook ships in the plugin,** in `hooks/hooks.json`. It loads whenever the plugin is enabled, with no step for the human. Its message names the plugin's skill, `/gc-factory:lead-start`.
- **Permissions are a snippet the human applies.** `factory-init` prints it: the allow list (including `Bash(gc-factory:*)`) and the generic deny rules (merging other than through the gate, approving, pushing to the default branch, force pushes, forced worktree removal, secrets, editing settings and `.env`, reading credentials). Cloud deny rules are an example block in `docs/CONFIGURATION.md`, not part of the default. Agents never edit `.claude/settings.json`.

## Consequences

- The hook can't be forgotten or applied wrongly, and a plugin upgrade can change it.
- Permission rules stay with the human, as principle 6 requires: agents can't loosen their own limits.
- `factory-doctor` checks that the snippet is applied, since nothing else enforces it.
