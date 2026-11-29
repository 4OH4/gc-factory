# 0015: A curated Phase Log

- **Status:** Accepted
- **Date:** 2026-11-01
- **Related:** [0006](0006-milestone-reviews-with-a-working-demo.md), [0014](0014-a-light-improvement-loop.md), [0031](0031-the-backlog-tracking-mode.md); [case study: the Phase Log](../case-studies/news-bot.md#the-phase-log); [`scripts/gc_factory/phaselog.py`](../../scripts/gc_factory/phaselog.py)

## Context

Collating a phase's decisions and friction at the end loses things. On the first project, a milestone review read friction notes that existed in no file, issue or comment, and a slip the lead promised to record was only in its handoff note, which the next session overwrote. A file in the repo would need a PR for every update and would conflict across parallel PRs.

## Decision

The lead keeps one Phase Log per phase, and writes the milestone report from it. `gc-factory log` reads and writes it the same way in both tracking modes: in `github` mode it is an issue titled "Phase N log"; in `backlog` mode it is a file on the `factory-log` branch ([0031](0031-the-backlog-tracking-mode.md)). Neither needs a PR, and neither conflicts with work branches.

- **The curated summary,** which only the lead rewrites, has: What's new (one plain line per merged change), Decisions to confirm, Friction (merged and counted across batches), Proposed process changes, and Follow-ups (each marked drop, a task, carried forward or undecided; nothing stays undecided past the milestone).
- **Raw notes** hold anything else, including the human's.
- **Write it when it happens.** Anything the lead tells the human will be recorded goes into a note at that moment. The handoff note holds session state only.
- **Curate at each batch close, and reconcile before finishing:** `/lead-finish` checks the session's reports against the log.

## Consequences

- The human can see where the phase stands at any time, and the milestone report draws on a complete record.
- The lead spends some effort at each batch close keeping it current.
