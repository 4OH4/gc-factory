# 0053: Protection with no bypass stops direct pushes, not a merge through the API

- **Status:** Accepted
- **Date:** 2026-12-13
- **Related:** supersedes in part [0039](0039-branch-protection-with-an-admin-bypass.md); [0042](0042-early-project-tiers.md); task 207; PR #206; `docs/RISKS.md` entry 5; `docs/DEFERRED_WORK.md`

## Context

Record 0039, under "Alternatives considered" ("No bypass"), says protection with no bypass "closes the routes through commands that run other commands, for agents as well as the owner". Five other documents repeated that claim. It is true for pushes and wrong for merges. The `gc-factory` ruleset requires a pull request with 0 approvals, so it refuses a direct push, but any account with write access can still merge a pull request through GitHub's API. The ruleset asks for no approval, so nothing stops that merge, a Tier C one included. Record 0042 already says so ("would block the direct push but not the merge"). The review of PR #206 found the overclaim in the other documents.

## Decision

We will describe protection with no bypass as stopping a direct push to the default branch from every account, while the ruleset stands. It does not stop a merge through the API.

Agents act as the owner's account, which is an admin. Code they run could therefore edit or delete the ruleset first (record 0039, Consequences). `gc-factory doctor` shows that afterwards and doesn't stop it.

For merges, the only controls on agents are the rule that they merge through `gc-factory tier merge` and the settings snippet's deny rules behind it. Nothing on GitHub holds them.

What would close each route:

- **Pushes:** protection with no bypass, with agents on an account that isn't an admin, so their code can't edit the ruleset (the machine-user entry in `docs/DEFERRED_WORK.md`).
- **Merges:** a condition on the ruleset that agents' credentials can't meet, such as a required status check that only a credential agents don't hold can post.

Neither is planned. Record 0039's decision stands: protection with or without a bypass is a per-project choice, and this repo keeps the bypass.

Alternatives considered:

- **Edit record 0039's text in place.** Rejected. Records are history, and the template says not to edit an Accepted record. The status line points to the correction, as records 0006, 0016, 0029 and 0043 do.
- **Require one approval, so the ruleset stops API merges.** Rejected. The account that opens PRs can't approve its own, so every merge would stop, `gc-factory tier merge` included (record 0039 gives the same reason for 0 approvals).

## Consequences

- `docs/RISKS.md`, `docs/DEFERRED_WORK.md`, `docs/PROJECT_PLAN.md`, `docs/ARCHITECTURE.md`, `docs/CONFIGURATION.md`, `docs/DEPENDENCY_ASSUMPTIONS.md` and `templates/docs/AUTOMATION.md` now say what protection does and doesn't stop.
- `docs/AUTOMATION.md` is Tier C and still carries the old sentence. It takes the corrected template text at the next method upgrade.
- A reader choosing between the bypass and no bypass should not expect no bypass to hold agents on merges.

**Confirm later:** the wording of what each route needs to close it (a non-admin account for pushes, a ruleset condition agents can't meet for merges) is the agent's reading of GitHub's rulesets, not tested live. To undo, supersede this record.
