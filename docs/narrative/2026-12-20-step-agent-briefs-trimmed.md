## 2026-12-20: the step-agent briefs lose their copies of other rules

The rules review (`docs/RULES_REVIEW.md`, group 1) found that the worker, test author, reviewer and delivery manager briefs repeated what is stated or enforced elsewhere, and that every agent start pays for those words. This change cuts the copies and keeps every rule an agent acts on.

- Each brief has one short block on working under the harness (the command rules Claude Code enforces) in place of its own long account. The push forms are unchanged, because the settings snippet's allow rules and the auto-mode exception match them.
- The worker's PR step points at `.github/pull_request_template.md`, whose comments give each section's rules, and keeps one line for each thing the gate reads. Step 6 now says the lint and test commands must pass before the PR is opened, which takes over a line of the project `CLAUDE.md` template that task 388 removes.
- The reviewer reads only the decision records the task cites or the diff touches, instead of all of them. Its write-up and tier steps are shorter; the five tier checks that `gc-factory tier classify` can't make (formatting only, early-project weakening, operating-notes override, a Needs-human item, the Tier B `Confirm later` entry) are kept.
- The delivery manager keeps one line for each stop it acts on, and one line for new `docs/REVIEW.md` lines.

Words read per dispatch: worker 2282 to 1911, test author 937 to 832, reviewer 2399 to 2076, delivery manager 1220 to 1068.
