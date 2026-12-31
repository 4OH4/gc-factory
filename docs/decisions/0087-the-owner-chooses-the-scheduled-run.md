# 0087: The owner chooses how often GitHub runs the tests, or that it doesn't

- **Status:** Accepted
- **Date:** 2026-12-31
- **Related:** refines [0044](0044-where-checks-run.md) (its safeguard 4, the independent run on GitHub); builds on [0086](0086-a-light-merge-check-for-documents.md); task 564

## Context

[Decision record 0044](0044-where-checks-run.md) lets the merge check run on the owner's machine and keeps a nightly GitHub run as the one check agents can't influence (its safeguard 4). The plugin assumed that run was nightly: a project that ran it weekly got false "didn't run" and "didn't finish" warnings, and one that didn't want it was warned at every start that it was missing. Setup never asked. The owner decided on 2026-12-31 to add weekly and none, and to ask about testing in a stage of its own.

## Decision

- A setting, `[checks] scheduled_run`: `"daily"` (the default), `"weekly"` or `"none"`. It is owner-set, because the config file is Tier C.
- `gc-factory init --scheduled-run` writes it and installs the local-mode workflow with the same schedule, or no workflow. Weekly and none need the local merge check.
- A run is late after its interval plus 2 hours. A single run still unfinished after 26 hours is stuck, whatever the interval.
- Setup asks which tests are the merge check and, if local, how often GitHub also runs them, saying what each choice loses.
- Daily stays the default, and a config without the key behaves as before, so an upgrade changes no project.
- Release-tag runs are not reported.

**What "none" gives up.** Nothing outside the agents' machine ever runs the tests. A fault seen only on a clean machine, a wrong local result, or a document change that breaks a test can stay unseen (the last until the next code PR). This removes 0044's safeguard 4 for that project. The owner may choose it; agents can't.

## Alternatives considered

- **Read the schedule from the workflow's YAML.** One source of truth, but it means parsing YAML and cron with the standard library only, and a workflow the plugin didn't write can schedule in many ways.
- **A free number of days.** More flexible, but nothing needs it yet, and a long interval quietly delays the warning that the independent check has stopped.

## Consequences

The setting and the workflow's schedule can disagree after a hand edit: changing one means changing the other too, in two Tier C PRs, because the merge gate takes a setting change only in a PR of its own. A plugin version without the key refuses a config that sets it.

**Confirm later:** refusing weekly and none in Actions mode even from a kept config; undo by allowing it in `gc-factory init`.
