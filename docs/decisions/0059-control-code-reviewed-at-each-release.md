# 0059: This repo reviews the code that enforces the limits at each release, not in each PR

- **Status:** Accepted
- **Date:** 2026-12-16
- **Related:** builds on [0025](0025-plugin-code-protected-outside-the-repo.md), [0034](0034-this-repo-runs-from-a-pinned-plugin.md) and [0045](0045-this-repo-runs-from-the-installed-plugin.md); [0016](0016-cost-of-failure.md); tasks #262 (this record), #263 (the checkout check), #264 (the release review), #266 (the cost of failure); the Phase 5 log (issue 215), the owner's decision of 2026-12-16; `CLAUDE.md` "Cost of failure" and rule 5; `docs/RISKS.md` entries 5 and 6

## Context

The owner is often the merge bottleneck here: lead sessions end because a PR waits for the owner, and most of what the owner merges turns out to be sensible. Of the owner's last 20 merges in this repo, 9 were Tier C only because their task carried `needs-human`, and most of those changed the merge gate's own code (`scripts/gc_factory/tier.py` and the modules around it).

Two lines of this repo's cost of failure pull against each other. "Cheap" says a bug in the plugin's code merged to `main` reaches no project until the owner updates the installed plugin, which is records 0025, 0034 and 0045: the plugin's code is protected by where it runs, not by a tier. "Matters" names a gate or tier rule that lets a Tier C change through. Architects read the second as a reason to send every gate change to the owner, one PR at a time.

The first line's premise had also stopped holding. In Phase 5 the installed copy (0.3.0) had no `gc-factory deliver`, so a delivery manager ran `bin/gc-factory` from this repo's checkout, and merges went through gate code that had reached `main` hours earlier, reviewed only by agents. While that happens, per-PR review of gate code is the only review it gets.

The owner considered and rejected two other routes on 2026-12-16: a Tier D for changes that cost money or touch a production system, with a threshold that could let agents merge Tier C; and an "owner at hand" label. The first lets agents merge what the human should, which is the failure "Matters" names; the second the owner judged low impact.

## Decision

We will review this repo's control code once per release, in the release PR, and stop sending it to the owner one PR at a time, once three things are in place.

1. **Everything runs the installed plugin.** `gc-factory` refuses to merge (`tier merge`, `deliver`) or to post the merge check's commit status when its own code sits in a git checkout of the repository it acts on (#263). Dry runs and read-only commands still run from a checkout, and the tests run the checkout's code, which is how a change is checked. When the installed copy lacks a merged command, the lead asks the owner for a release.
2. **The release PR is the review point.** `tests/release_review.py` (#264) lists every change to control code since the last release, by area, with the PRs that made it, the rule tests added, removed or changed by name, and the full diff on request. The release PR carries that summary under "For human review", and the owner reviews it before merging. The update to the installed plugin only follows the merge.
3. **The cost of failure says so** (#266). A bug in control code merged to `main` is cheap, and is reviewed at the release.

"Control code" means the areas `tests/release_review.py` lists: the merge gate and tiers, permissions, hooks and upgrades, whose text agents act on, and the login token. That is wider than `tier.py`, because each area implements a line of "Matters". The script lists its own file first, so an edit to the list is the first thing the owner reads, and lists any other plugin code that changed, so a new module can't slip past.

**Where the line falls.** A change still goes to the owner in its own PR (`needs-human`) when its purpose is to let agents merge or decide what they can't today: a PR the gate would let through that it refuses or sends to the owner today; a Tier C path or a gate condition removed or narrowed; a default that loosens; another account's text trusted; a new route that merges or posts a status; or any weakening of the checkout check. These are decisions the owner owns (`CLAUDE.md` rule 5), not mistakes to catch. A release review is good at catching a mistake, and poor at catching an intended loosening that reads as one feature among twenty. A change that tightens, fixes or reorganises control code without widening what agents may do is reviewed at the release. In this repo's history: #234 (a rebase that keeps the review, so the gate accepts a review it refused before) stays per PR; #239 (classify a local branch before a push), #254 (refuse a review that doesn't cover the head) and #257 (the rework route narrowed to test commits) would be reviewed at the release.

Code whose harm happens when it runs, not when a project receives it, also stays on the per-PR side, because read-only commands and dry runs still run from a checkout, before any release: the checkout check itself; how `gc-factory usage` handles the login token, which it reads on every run, so a change that printed or logged it would leak it the first time someone ran `bin/gc-factory usage`; and what `gc-factory protect` writes to GitHub without `--dry-run`. Everything Tier C by path stays Tier C: this repo's `CLAUDE.md`, config, `.claude/`, `.github/` and method copy, and `templates/CLAUDE.md`.

Nothing here changes a project. A project's plugin code is never in its own repository (record 0025), so the templates and each project's own statement are unchanged, and the check never fires there.

Alternatives considered:

- **Tier D and an allow-threshold.** Rejected by the owner: a switch that lets agents merge Tier C loosens the limit the method rests on.
- **A `[tiers] tier_c` entry for the checkout check's module.** A config change must be its own PR for the owner, and it would cover one file of the three that call the check. The per-PR line above covers the check, and the reviewer sees any change to it.
- **A deny rule for `bin/gc-factory` in the settings.** A human step; deny rules match a command's text only (`docs/DEPENDENCY_ASSUMPTIONS.md` CC-09), so `python3 scripts/gc_factory_cli.py` would pass; and it wouldn't cover a separate clone.

## Consequences

- Fewer owner merges here: the estimate put to the owner was from about 40% of merged PRs to about 20%.
- A defect in control code can sit on `main` until the next release, and the release review is where it is caught, so that review has to be read. A long gap between releases makes a long review: release more often in a phase of gate work.
- `gc-factory deliver` can't be run from the checkout. Until a release carries it, batches merge with `gc-factory tier merge`.
- The check is not a security boundary. An agent can still run code it wrote through `uv run pytest` (`docs/RISKS.md` entry 5) or copy the scripts outside any checkout. It stops the routine route: a lead or delivery manager reaching for `bin/gc-factory` because the installed copy lags.
- `docs/RISKS.md` entry 6 (a release that shortens a default list) narrows: the release review shows every change to `config.py` and `templates/factory/config.toml`.
- **Revisit** when someone other than the owner installs the plugin from `main` (the "Cheap" line holds only while nobody else does), or when release reviews grow too long to read.

**Confirm later:** the line between per-PR and per-release review (by whether a change widens what agents may merge or decide, or does its harm when run from a checkout); the areas of control code; no `tier_c` entry for the checkout check. To undo, reverse #266's statement and send gate tasks to the owner as before; #263 and #264 can stay, since they loosen nothing.
