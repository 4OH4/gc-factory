# 0026: One launcher, `gc-factory`

- **Status:** Proposed (taken on the owner's behalf during extraction; Accepted once the owner merges it)
- **Date:** 2026-11-29
- **Related:** [0027](0027-hook-in-the-plugin-permissions-as-a-snippet.md); [extraction map: scripts](../EXTRACTION_MAP.md#scripts); [`bin/gc-factory`](../../bin/gc-factory), [`scripts/gc_factory/cli.py`](../../scripts/gc_factory/cli.py)

## Context

The source project ran each script by path (`python3 scripts/tier.py`, `scripts/board.py` and so on), with an allow rule for each. In a plugin, the scripts' path depends on where the plugin is installed, so allow rules can't name it, and briefs can't either. Claude Code puts a plugin's `bin/` folder on the agents' `PATH` while the plugin is enabled. The owner was not available, so this was decided on the owner's behalf during extraction.

## Decision

All scripts run through one launcher, `bin/gc-factory`, with subcommands: `tier`, `board`, `task`, `log`, `pr`, `lead`, `context`, `usage`, `bootstrap`, `config` and `doctor`. The launcher finds the scripts beside it and runs them with the system's `python3`, standard library only.

Why one launcher: one allow rule (`Bash(gc-factory:*)`) covers every routine script step. Why this name: it is short, and unusual enough that a user's own `tier` or `board` command can't shadow it.

Alternatives considered: one executable per script (an allow rule each, and common names that could collide with other tools); running scripts by path (the path varies by install).

## Consequences

- Briefs and skills say `gc-factory <command>` everywhere, whatever the install location.
- The settings snippet needs one allow rule for the factory's scripts.
- New scripts become subcommands, not new executables.
