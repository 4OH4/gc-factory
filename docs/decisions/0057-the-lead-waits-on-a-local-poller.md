# 0057: The lead waits on a local poller, not a recurring check

- **Status:** Accepted
- **Date:** 2026-12-15
- **Related:** supersedes in part [0022](0022-status-checks-and-the-pr-queue.md) (the recurring check and the three quiet checks); [0055](0055-watch-long-jobs-with-a-script.md), [0056](0056-the-driver-stays-on-the-owners-machine.md); task #226; [`scripts/gc_factory/status.py`](../../scripts/gc_factory/status.py); [`skills/lead-start/SKILL.md`](../../skills/lead-start/SKILL.md); `docs/DEPENDENCY_ASSUMPTIONS.md` (CC-03, CC-04, CC-16)

## Context

Under record 0022 the lead's session ran a status check every 15 minutes from a recurring `CronCreate` job, and finished itself after three quiet checks in a row. Each check was a model turn that re-read the lead's whole context and read GitHub, and most found nothing: up to 96 turns a day. A merge or an owner's comment still waited up to 15 minutes to be noticed.

Task #108 showed that a background command's exit wakes an idle session within seconds, also after `/compact` (CC-03), and `gc-factory watch` already uses that for long jobs (0055). Record 0056 settled that the factory is driven from the owner's machine and that only the owner's account's activity is a reason to wake a model, because on a public repository anyone can comment or open a PR.

## Decision

The lead runs `gc-factory status --since <T> --wait` as one background command, in place of the recurring check. It reads GitHub every 5 minutes with the same REST reads as `gc-factory status`, prints nothing while nothing has changed, and exits, which wakes the lead, only for news from the owner's account:

- a PR it opened merged; its comment, review comment or review whose first line isn't an agent heading (`Independent review`, `Delivery review`, `Evaluation scores`), or any that holds a **Needs human:** item, unless it carries the hidden marker line `gc-factory log note` ends each Phase Log note with (`<!-- gc-factory: log note -->`), since those are the lead's own;
- its open PR turning `dirty`; its PR in `ready-for-delivery-review` or `ready-to-merge` for over 20 minutes (from `gc-factory tier queue`'s records), and again at 40 and 60 minutes while it stays there, so the 50-minute take-over still has a line to act on, then no more for that head commit and stage;
- its open issue labelled `triage` (read only; no label is removed); a change in the nightly run; and, with `--batch`, every task of the batch closed or closed by an open PR of its own.

Each exit prints `news:` lines, the usual report since `<T>`, and a `next:` line that starts it again from the start of its last poll, so nothing falls in a gap. A record in the git directory keeps the running waiter's pid and what it reported, for 7 days, so a restart doesn't report the same thing again; a second waiter is refused. Other exits: 4 after `--idle-after` with no news (the lead uses 45 minutes when idle, then finishes itself), 3 after three failed polls in a row, 2 for a usage error or a second waiter. A waiter records the Claude Code process that started it (`CLAUDE_PID`, CC-16) and ends (exit 5) once that process has gone; a new waiter takes over from one whose session has ended, so a waiter left behind can't block the next session's.

Kept from 0022: the PR queue, the 20-minute prompt to a delivery manager and the 50-minute take-over, the rule that a 5-hour pause isn't idle, and stopping the wait (formerly deleting the check) during a weekly pause.

Alternatives considered:

- *Keep the recurring check, less often.* Every check is still a model turn, and the delay grows.
- *Wake on any account's activity and filter in the lead.* Another account could then wake the lead at will, and its text would reach a model (0056).
- *Report a stalled PR only once.* Simpler, but nothing would wake the lead for the take-over at 50 minutes while the delivery manager stays silent.
- *Report it every 20 minutes for as long as it waits.* A PR can wait in `ready-to-merge` for a good reason, such as a "Merge after" PR held for the owner; it would then wake the lead every 20 minutes and keep restarting the idle clock. After the take-over the PR is the lead's, and `gc-factory tier queue` shows it at every wake.

## Consequences

- No model turn runs while nothing changes; a merge is noticed within 5 minutes, not 15; and only the owner's account wakes a model.
- The lead's skill no longer explains a 15-minute cadence or the prompt cache; its word count fell.
- Agents post as the owner's account, so an agent's comment without one of the three headings or the log-note marker (a question on a task, say) wakes the lead once; it tells them apart by content, as before. The lead's own Phase Log notes never wake it.
- The project's "Lead checks" in `CLAUDE.md` run only when the waiter wakes the lead, not every 15 minutes. A check that must run on a schedule belongs in `gc-factory watch`.
- Revisit if delivery managers stop being model sessions (the 20- and 50-minute rules then lose their purpose), or if GitHub's rate limit becomes a constraint (each poll reads every open owner PR's queue record).
