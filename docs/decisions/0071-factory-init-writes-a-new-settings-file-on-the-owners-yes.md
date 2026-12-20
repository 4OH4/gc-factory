# 0071: `factory-init` writes a new settings file into the setup PR, on the owner's yes

- **Status:** Accepted. Amends [0027](0027-hook-in-the-plugin-permissions-as-a-snippet.md) for this one case
- **Date:** 2026-12-20
- **Related:** [0027](0027-hook-in-the-plugin-permissions-as-a-snippet.md); task #376 (the owner's answer), task #377; #88 (part 2); `skills/factory-init/SKILL.md` step 7 and its rules

## Context

Record 0027 made the permission rules a snippet the human applies: a plugin can't ship permission rules, and agents never edit `.claude/settings.json`, so that they can't loosen their own limits. In practice that left the owner one more step after `factory-init`: create the file and paste in what `gc-factory settings` printed. On the first alpha-test project the owner created the file, left it empty by mistake, and needed a second round to fill it (#88).

`factory-init` runs in the owner's own session, at the owner's request, and everything it writes goes into a setup PR the owner merges. #376 asked the owner whether it may write the settings file into that PR itself. The owner answered A, yes, on 2026-12-20.

## Decision

- **When `.claude/settings.json` doesn't exist,** `factory-init` shows the snippet with its other offers, asks the owner yes or no, and on yes runs `mkdir -p .claude`, then `gc-factory settings > .claude/settings.json`, so the file is the snippet exactly: the model never types it. It adds the file to the setup commit and names it in the PR. If Claude Code or auto mode refuses the write (register entry CC-30), the handover gives the owner the same commands.
- **When the file exists,** nothing changes from 0027: the owner merges the snippet into it.
- **On no,** the handover gives the owner `mkdir -p .claude`, then `gc-factory settings > .claude/settings.json`: a new repository has no `.claude/` folder, and the redirect alone would fail.
- **Nothing else changes.** Agents never edit the file after setup: the template `CLAUDE.md`'s "must not" rule and the snippet's own deny rules stand, `.claude/` stays on the fixed Tier C list, and `/gc-factory:factory-doctor` and the setup check in `gc-factory lead start` still check every deny rule. A later agent still has a route to the file: the snippet allows `Bash(gc-factory:*)`, so an agent could run `gc-factory settings > .claude/settings.json`, or write the file with any shell command. In a worktree, that change is under `.claude/`, which is Tier C, so it reaches the default branch only through the owner's merge. In a live checkout it would replace the owner's file with the bare snippet and drop any deny rules the owner added. Whether Claude Code applies the `Edit(./.claude/settings.json)` deny rule to a shell redirect is unrecorded (register entry CC-30).

The exception lives in the rules list of `skills/factory-init/SKILL.md`, which names it as the one exception to "Never edit `.claude/settings.json`".

## Why

The rules are still the owner's: the owner approves them in the chat and again by merging the setup PR, whose diff shows the file in full. Writing them from the command's output removes the step where they went wrong, an empty or half-pasted file.

## The cost

The skill is a model, so it writes the file with a shell redirect from the command rather than copying the 86-line snippet out itself; a copy could add an `allow` rule that the setup check, which looks only for missing deny rules and required allows, would pass. The file takes effect in the owner's checkout as soon as step 7 writes it, for the rest of the setup session. No agent starts before the owner merges the setup PR, whose diff shows the file, and runs `/gc-factory:lead-start`, whose setup check fails on any missing deny rule. A project that installed the plugin with `--scope project` already has the file, so its owner still merges the snippet by hand. Undo by removing the exception from the skill's rules and step 7, and restoring the handover's settings step.
