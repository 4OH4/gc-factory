---
name: factory-doctor
description: Check that this repository's gc-factory setup is complete and current - config, documents, method version, CLAUDE.md sections, the settings snippet, labels and board (github mode) or the backlog file (backlog mode) - and say exactly how to fix anything that fails. Use when the user runs /gc-factory:factory-doctor, after factory-init, after a plugin upgrade, or when the factory's commands behave unexpectedly.
---

# Check the factory's setup

Run:

```bash
gc-factory doctor
```

Add `--offline` if GitHub can't be reached; the GitHub checks are then skipped, and you say so.

It prints one line per check (`ok`, `warn` or `FAIL`) and ends with "healthy" or "not healthy". Report the result to the owner in a few lines: healthy or not, then each `FAIL` and `warn` with the fix below. Don't repeat the `ok` lines unless asked.

| Check | Fix |
|---|---|
| `config` | Fix the key it names in `.factory/config.toml` in a small PR (Tier C: the owner merges). If there is no config, run `/gc-factory:factory-init` |
| `owner` | Set `[project] owner` to the owner's GitHub login, in a PR |
| `documents` | Restore the missing document from `${CLAUDE_PLUGIN_ROOT}/templates/docs/`, or point `[docs]` in the config at where it lives |
| `placeholders` | Fill the `{{...}}` placeholders with the owner, in a PR |
| `method version` | The plugin's method is newer. Offer `gc-factory upgrade --dry-run` to show what changes, then, if the owner agrees, `gc-factory upgrade` on a branch `task-factory-upgrade`, a narrative entry saying what the upgrade changed, and a Tier C PR. It keeps the "Project-specific" section of `docs/AUTOMATION.md` and every project section of `CLAUDE.md` |
| `CLAUDE.md sections` | Add the missing factory sections from `${CLAUDE_PLUGIN_ROOT}/templates/CLAUDE.md`, with their markers, in a PR |
| `cost of failure` | Ask the owner for the stage, what is cheap and what matters, and propose it in a Tier C PR |
| `settings snippet` | Show `gc-factory settings` and ask the owner to merge it into `.claude/settings.json`. Never edit that file yourself |
| `labels` | Offer `gc-factory bootstrap` (it changes the repository's settings, so ask first) |
| `gh scopes` | Ask the owner to run `gh auth refresh -s project` |
| `board` | Offer `gc-factory bootstrap --create-board`, then set `[github] project_number` in a PR |
| `backlog` | Fix the entries it names in `docs/BACKLOG.md`: duplicate IDs get new ones (`gc-factory task next-id`), unknown statuses one of `triage`, `agent-ready`, `needs-human`, `blocked`, `done`, `dropped`, and dependencies a real task or `none` |

Make no change without the owner's agreement, and never one to `.claude/settings.json`.
