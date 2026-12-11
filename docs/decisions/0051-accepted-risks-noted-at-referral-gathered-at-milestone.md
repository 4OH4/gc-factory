# 0051: Accepted risks are noted in the Phase Log at the referral and gathered into docs/RISKS.md at each milestone

- **Status:** Accepted
- **Date:** 2026-12-09
- **Related:** [0043](0043-options-go-in-config-and-commands-not-briefs.md); `docs/RISKS.md`; `templates/docs/RISKS.md`; tasks #151 and #161

## Context

When a review finds a risk that rework can only reduce, the lead refers it to the owner. If the owner accepts it, the answer was recorded in that PR's body and in the Phase Log, and nowhere else. Once the phase closed, nothing gathered those decisions, so a later reader of a project couldn't see in one place which risks it knowingly carries, why each was accepted or what would close it. Task #151 started `docs/RISKS.md` for this repo only. The owner asked on 2026-12-09 for it to ship to projects, and settled two points in the chat that day: the record is made in the Phase Log at the referral and copied into the document at the milestone, and a project without the document gets a doctor warning, not a failure.

## Decision

- **At the referral,** the lead notes an accepted risk with `gc-factory log note --risk <title>`. The command refuses a note that lacks any of the entry's six parts (Risk, How, Limit, Accepted because, Decided, Would close it), each on a line of its own, and prints the shape. It posts nothing when it refuses.
- **At the milestone,** the lead copies the phase's accepted-risk notes into `docs/RISKS.md` as numbered entries in the milestone report PR, checks every entry against the phase's merged PRs and its "Would close it" line, and removes one that a merged change has closed, with a narrative entry.
- **The document is Tier B** (`[docs] risks`, in `TIER_B_DOCS`), so an entry added or removed outside the milestone report needs a `Confirm later` entry, and an agent can't quietly delete an accepted risk.
- **`gc-factory upgrade` adds a document the convention gained** (`setup.ADDED_DOCS`, today only `risks`) where it is missing, from its template, and never writes a path that exists, whatever it holds. `gc-factory doctor`'s `new documents` check warns, and never fails, while one is missing.

## Why

The lead commits documents only in the milestone report PR (its write list in the method, §5). An edit to `docs/RISKS.md` in the same step as the owner's answer would need its own task and PR for every accepted risk, or a push to a PR under review. A Phase Log note is made in the same step and needs no PR, and the command holds the entry's shape, so the skill names only the command (decision record 0043) and the note can't reach the document incomplete. `docs/DEFERRED_WORK.md` already works this way.

A warning rather than a failure keeps a project set up before this change healthy right after the plugin updates, while still saying what is missing and which command adds it. Adding such a document only where its path is free, and listing it in the dry run and the output, keeps to the "Cost of failure" line that an upgrade must not silently alter a project's documents. The same upgrade still brings the method and `CLAUDE.md`'s factory sections up to date whenever the plugin's copy differs, so `factory-doctor` asks the owner first and the PR shows every change.

## Alternatives

- **Edit `docs/RISKS.md` at the referral.** Not taken: it widens the lead's write list or adds a PR per risk.
- **Tier A for the document.** Not taken: any agent could then remove an accepted risk with no `Confirm later` entry. Undo: remove `"risks"` from `TIER_B_DOCS`.
- **Doctor fails when the document is missing.** Not taken, by the owner's decision: every project set up before this change would turn unhealthy on a plugin update.
- **`upgrade` restores every missing document.** Not taken: a project may have removed or moved one on purpose. Only documents the convention gained later are added.

## The cost

Between the referral and the milestone, an accepted risk lives only in the Phase Log (`gc-factory log show` shows it). The milestone step is a manual copy, which the lead can miss; the report's list of entries added and removed is where the owner would see it.
