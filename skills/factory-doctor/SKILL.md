---
name: factory-doctor
description: Check that this repository's gc-factory setup is complete and current - config, documents, method version, CLAUDE.md sections, the settings snippet, the owner's auto-mode exception, labels and issue forms - and say exactly how to fix anything that fails. Use when the user runs /gc-factory:factory-doctor, after factory-init, after a plugin upgrade, or when the factory's commands behave unexpectedly.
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
| `issue form <name>` | When missing, copy the form from `${CLAUDE_PLUGIN_ROOT}/templates/github/ISSUE_TEMPLATE/` in a PR (Tier C: the owner merges). When it holds a `{{...}}` placeholder, replace the form with the template's current one, which has none, in the same kind of PR |
| `auto mode exception` | Only a `warn`: auto mode's classifier has refused agents' task-branch pushes without it (the cause is unknown), and the owner then pushes them by hand. Show `gc-factory automode`'s fragment; the owner applies it by merging it into `~/.claude/settings.json` (`autoMode.allow`, after `"$defaults"`). For a different wording, show the owner both. The check reads only the owner's own settings, not managed settings. Agents never edit `~/.claude/settings.json` |
| `weekly resume` | Information only: the owner turned on `[limits] weekly_resume`. To turn it off, propose a config PR (Tier C: the owner merges) |
| `milestone sign-off` | A `warn`: the owner set `[milestones] sign_off = "none"`, so agents merge each milestone report and start the next phase. The owner turns sign-off back on with a config PR that removes the line or sets `"owner"` (Tier C: the owner merges) |
| `early project` | A `warn`: the owner set `[tiers] early_project = true`, so agents merge changes to check configuration, `.gitignore` and `Dockerfile`; CI workflows stay Tier C. Once the project's checks have settled, propose a config PR that removes the line (Tier C: the owner merges) |
| `CLAUDE.md size` | A `warn`: the whole `CLAUDE.md` is over one and a half times the plugin's template, and every agent reads the whole file on every dispatch. The line also says how many of its words are in the project's own sections. At the next milestone, list the project rules that haven't come into play and propose removing them, or moving lessons to the "Project-specific" section of `docs/AUTOMATION.md`, the Phase Log or a decision record, in a Tier C PR |
| `labels` | Offer `gc-factory bootstrap` (it changes the repository's settings, so ask first) |

Make no change without the owner's agreement, and never one to `.claude/settings.json` or `~/.claude/settings.json`.
