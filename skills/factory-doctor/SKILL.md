---
name: factory-doctor
description: Check that this repository's gc-factory setup is complete and current - config and owner, documents and placeholders, method version, CLAUDE.md sections, cost of failure and size, the settings snippet, the autonomy settings, the owner's auto-mode exception, whether the owner's own terminal can run `gc-factory`, labels and issue forms, the merge check (in local mode, that lint and test commands are set) and an estimate of Actions minutes for a private repository in Actions mode, and the GitHub settings (branch protection on the default branch, deleting merged branches) - and say exactly how to fix anything that fails. Use when the user runs /gc-factory:factory-doctor, after factory-init, after a plugin upgrade, or when the factory's commands behave unexpectedly.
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
| `new documents` | A `warn`: the convention gained a document after this project was set up: `docs/RISKS.md` or the operating notes, `docs/OPERATING.md`. Offer `gc-factory upgrade --dry-run`, which lists every change, then, if the owner agrees, file a task for the upgrade in the current phase's milestone, then run `gc-factory upgrade` on a branch `task-<ID>-factory-upgrade`, with a narrative entry and a PR closing that task, which goes into a run from `needs-review`. Besides adding the missing documents, it brings the method and `CLAUDE.md`'s factory sections up to date, as in `method version`. It never changes a document the convention gained once it exists |
| `placeholders` | Fill the `{{...}}` placeholders with the owner, in a PR |
| `method version` | The plugin's method is newer. Offer `gc-factory upgrade --dry-run` to show what changes, then, if the owner agrees, file a task for the upgrade in the current phase's milestone, then run `gc-factory upgrade` on a branch `task-<ID>-factory-upgrade`, a narrative entry saying what the upgrade changed, and a Tier C PR closing that task, which goes into a run from `needs-review`. It keeps the "Project-specific" section of `docs/AUTOMATION.md` and every project section of `CLAUDE.md` |
| `CLAUDE.md sections` | Add the missing factory sections from `${CLAUDE_PLUGIN_ROOT}/templates/CLAUDE.md`, with their markers, in a PR |
| `cost of failure` | Ask the owner for the stage, what is cheap and what matters, and propose it in a Tier C PR |
| `settings snippet` | Show `gc-factory settings` and ask the owner to merge it into `.claude/settings.json`. Never edit that file yourself |
| `release permissions` | Only a `warn`: releases are on and the settings files lack a rule it names. Show the owner the missing rules, and the list (allow or deny) each belongs in, for them to add to `.claude/settings.json`; `gc-factory settings` prints them. Never edit that file yourself |
| `settings files` | Only a `warn`: the file named can't be read as settings (unreadable, not JSON, or allow or deny of the wrong type). The owner fixes or removes it. Agents never edit either settings file |
| `extra allow rules` | Only a `warn`: the file named holds allow rules the snippet lacks. Ask the owner whether they added them; they remove any they did not, and confirm the rest in `[permissions] confirmed_allow` through a config PR they merge. Agents never edit either settings file |
| `issue form <name>` | When missing, copy the form from `${CLAUDE_PLUGIN_ROOT}/templates/github/ISSUE_TEMPLATE/` in a PR (Tier C: the owner merges). When it holds a `{{...}}` placeholder, replace the form with the template's current one, which has none, in the same kind of PR |
| `owner's terminal` | Only a `warn`: the owner's own terminal can't run `gc-factory`. Offer `gc-factory launcher --install` and run it only if the owner agrees; for `not-on-path`, the owner adds `~/.local/bin` to PATH in their shell's startup file (agents don't edit it) |
| `auto mode exception` | Only a `warn`: auto mode's classifier has refused agents' task-branch pushes without it (the cause is unknown), and the owner then pushes them by hand. Show `gc-factory automode`'s fragment; the owner applies it by merging it into `~/.claude/settings.json` (`autoMode.allow`, after `"$defaults"`). For a different wording, show the owner both. The check reads only the owner's own settings, not managed settings. Agents never edit `~/.claude/settings.json` |
| `weekly resume` | Information only: the owner turned on `[limits] weekly_resume`. To turn it off, propose a config PR (Tier C: the owner merges) |
| `milestone sign-off` | A `warn`: the owner set `[milestones] sign_off = "none"`, so agents merge each milestone report and start the next phase. The owner turns sign-off back on with a config PR that removes the line or sets `"owner"` (Tier C: the owner merges) |
| `early project` | A `warn`: the owner let agents merge test and build settings (`[tiers] early_project = true`): changes to check configuration, `.gitignore` and `Dockerfile`; CI workflows stay Tier C. Once the project's checks have settled, propose a config PR that removes the line (Tier C: the owner merges) |
| `CLAUDE.md size` | A `warn`: the whole `CLAUDE.md`, with the operating notes it imports (`docs/OPERATING.md`), is over one and a half times the plugin's template, and every agent reads them on every dispatch. The line also says how many of its words are in the notes and in the project's own sections. At the next milestone, list the project rules that haven't come into play and propose removing them, or moving lessons to the "Project-specific" section of `docs/AUTOMATION.md`, the Phase Log or a decision record, in a Tier C PR |
| `merge check` | A `FAIL` in local mode when `[checks] lint` or `test` is empty: an agent opens a Tier C PR filling the key it names |
| `actions minutes` | Only a `warn`, for a private repository in Actions mode: an estimate of the billed minutes per merged PR and a month of nightly runs, from recent runs, or the rule of thumb when there are none. Moving to local mode takes two Tier C PRs, opened by an agent and merged by the owner in this order: one sets `[checks] where = "local"` and `required = []`, with at most its narrative entry or decision record beside it; the next replaces the workflow's triggers with the local template's (`ci-local.yml`) |
| `labels` | Offer `gc-factory bootstrap` (it changes the repository's settings, so ask first) |
| `branch protection` | Judged against `[branch_protection] admin_bypass` in the default branch's config. **Not chosen yet** (`warn`): the owner chooses. Open a Tier C PR adding `[branch_protection]` with `admin_bypass = true` (the owner and agents, who act as the owner's account, can still push to the default branch directly) or `false` (nobody can), with the choice and what each value means under "Decisions you approve by merging"; once the owner merges it, the owner runs `gc-factory protect`. **Falls short while not chosen** (`FAIL`): the same config PR first, then the owner's run. **Missing or falls short once chosen** (`FAIL`): the owner runs `gc-factory protect`; show `gc-factory protect --dry-run` first. A wrong target the owner fixes on GitHub first, as the line says. **Can't read the default branch, or its config is invalid** (`FAIL`): fix what the line names (fetch `origin`, or fix the config in a PR). **Not available on the plan** or **can't read GitHub** (`warn`): say so; an admin of the repository runs `gc-factory protect` when it can be |
| `delete head branches` | A `warn` when off: the owner runs `gc-factory protect`, which turns it on |

Make no change without the owner's agreement, and never one to `.claude/settings.json` or `~/.claude/settings.json`. Run `gc-factory protect` without `--dry-run` only when the owner says yes in this session.
