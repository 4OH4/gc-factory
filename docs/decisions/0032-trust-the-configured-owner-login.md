# 0032: Trust the configured owner's login, not the author association

- **Status:** Proposed (taken on the owner's behalf during extraction; Accepted once the owner merges it)
- **Date:** 2026-11-29
- **Related:** [0018](0018-tier-c-drafts-and-owner-comment-checks.md), [0023](0023-config-in-factory-config-toml.md); [case study: trusting the owner's login](../case-studies/news-bot.md#trusting-the-owners-login); [extraction map: every hard-coded project value found](../EXTRACTION_MAP.md#every-hard-coded-project-value-found); [`scripts/gc_factory/tier.py`](../../scripts/gc_factory/tier.py)

## Context

On a public repo anyone can open an issue or comment on a PR, so agents act only on text the owner's account wrote. Agents also post as the owner's account, so the merge gate trusts a review or Delivery review only if the owner's account posted it. On the first project, a check on the account type let any GitHub user's comment through, because every person's account type is `User`; filtering by author fixed it. The source project's gate then compared GitHub's `author_association` field with `OWNER`. That works on a personal repo, but on an organisation's repo the owner's association is `MEMBER`, which every other member of the organisation shares. The owner was not available, so this was decided on the owner's behalf during extraction.

## Decision

`[project] owner` in `.factory/config.toml` names the one login whose issues and comments agents trust. The merge gate, `gc-factory task show` and `gc-factory pr comments` compare an author's login with it, case-insensitively, and show or count only that account's text. With no owner configured, the gate trusts no review and refuses.

## Consequences

- The same rule works on personal and organisation repos.
- Only one account is trusted. A team with several humans, or a separate machine account for agents, would need a change; the machine-user item in `docs/DEFERRED_WORK.md` covers the second.
- Renaming the owner's GitHub account means updating the config, through a Tier C PR.
