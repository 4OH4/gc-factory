# 0050: A setting change is a question for the owner, in a PR of its own

- **Status:** Accepted
- **Date:** 2026-12-09
- **Related:** [0041](0041-milestone-sign-off-can-be-turned-off.md), [0042](0042-early-project-tiers.md), [0043](0043-options-go-in-config-and-commands-not-briefs.md); task #110

## Context

The values in `.factory/config.toml` are the owner's choices. The file is fixed Tier C, but nothing stopped a setting change arriving inside a larger PR. On a project the factory built, a milestone recommended turning off one autonomy setting and put the change in the same PR as the cost-of-failure update and method notes. The owner merged it, then asked for the setting back minutes later, and a second PR restored it. Merging a mixed PR agrees to all of it.

## Decision

The owner decided that a change to a setting is a question they agree to (merge) or decline (close), in a PR of its own. The current setting holds until they do, and nothing waits on it.

1. **A settings PR** changes `.factory/config.toml`, as the path or as a rename's old path. The whole file counts, so no list of keys needs upkeep.
2. **Related files** may sit beside it: the narrative, a narrative entry file, and decision records, at the `[docs]` paths in force. Everything else is unrelated, including `CLAUDE.md`, `docs/AUTOMATION.md`, milestone reports, workflows and code. The setting's own description lives in the plugin's `docs/CONFIGURATION.md` and the config's comments.
3. **Exemption.** The PR that adds the config (GitHub status `added`) is the setup PR and isn't a settings PR. `gc-factory upgrade` never changes the config.
4. **Enforcement.** `classify` sets `settings_change` and `settings_mix` without touching the tier or its reasons, and adds a block naming the unrelated files. `queue_stage` returns `rework` for a block (after `held`), with the block as a note, so the PR is never `awaiting-owner` and loses `merge-now`. A settings PR with nothing unrelated is marked `question` in `tier queue`; its stage stays `awaiting-owner`, so `board.py` and the briefs learn no new stage. The lead doesn't count a `question` PR waiting only for the owner as unfinished.
5. **Where it lives.** In the two commands, which print the instruction when it applies (0043, option 3), and one paragraph in the milestone skill. No brief changes.

## Alternatives weighed

- **A reviewer rule.** Adds brief text and relies on the reviewer noticing.
- **A list of owner-chosen keys.** Needs upkeep and misses new keys.
- **Allowing `docs/AUTOMATION.md` and `CLAUDE.md` lines as related.** It would have let the mixed PR that prompted this through.

## Consequences

Work that needs both a setting and other changes goes as two PRs. A project that deletes and re-adds its config in one PR escapes the check; that is rare, visible and still Tier C. The `rework` stage was reused rather than adding a stage, which would need `board.py`, the delivery manager's brief and lead-start to learn it.
