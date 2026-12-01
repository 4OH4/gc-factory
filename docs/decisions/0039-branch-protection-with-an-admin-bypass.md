# 0039: factory-init sets up branch protection, with an admin bypass as a per-project choice

- **Status:** Accepted
- **Date:** 2026-12-01
- **Related:** [0032](0032-trust-the-configured-owner-login.md), [0036](0036-every-infrastructure-file-is-tier-c.md); task 70; the Phase 4 log (issue 36), the owner's notes of 2026-12-01; `docs/DEFERRED_WORK.md` ("Branch protection with no bypass for agents"); `CLAUDE.md` rule 5

## Context

Agents may merge only through `gc-factory tier merge`. The settings snippet backs that rule up with deny rules on `gh pr merge`, on `gh api` calls that name a merge and on pushes to the default branch. Deny rules match a command's text, so an allowed command that runs another command (`git rebase -x`, `git fetch --upload-pack=`, a test an agent writes) still reaches the default branch. The owner accepted that at the development stage (PR #49) and deferred branch protection. The deferred entry said protection was only worth turning on with no bypass: agents act as the owner's account, which is an admin of the repository, so GitHub can't tell them from the owner, and an admin bypass covers them too.

On 2026-12-01 the owner asked for `factory-init` to set up GitHub for each project: branch protection on the default branch, and GitHub's "automatically delete head branches" option, so merged task branches don't pile up. The lead recommended no bypass. The owner chose to allow an admin bypass, knowing agents get it too, so the owner can still push to the default branch directly. The plugin's rules on loosening still apply: agents must have no way to loosen the protection once it is on (`CLAUDE.md` rule 5), and a missing config key must never loosen anything.

## Decision

We will add a `gc-factory protect` command, which `factory-init` offers and runs once the owner agrees, and `factory-doctor` checks:

- **Branch protection is a repository ruleset** named `gc-factory`, on the default branch (`~DEFAULT_BRANCH`). It requires a pull request with 0 approvals, and refuses force pushes and deletion of the branch. 0 approvals, because the account that opens the PRs can't approve its own, so any required approval would stop every merge. It adds no required status checks: the merge gate checks CI itself.
- **Automatically delete head branches** is turned on.
- **The admin bypass is a per-project setting,** `[branch_protection] admin_bypass` in `.factory/config.toml`. The plugin's default, when the key is missing, is no bypass, so a missing key never loosens anything. `factory-init` asks the owner, proposes the bypass (this owner's choice for the plugin), says that agents get it too, and writes the answer into the new config, so every project states its choice. This repo sets `admin_bypass = true`.
- **The command can only add or tighten.** It creates the ruleset when it is missing and tightens it when it falls short (makes it active, adds a missing rule, covers the default branch, removes a bypass the config doesn't allow). It never deletes a ruleset, removes a rule, lowers a parameter, adds a bypass actor to an existing ruleset, touches any other ruleset or classic branch protection, or turns auto-delete off, and it has no option to. It reads `admin_bypass` from the default branch's config, as the merge gate does, so a branch can't carry a looser copy. Any agent can run it, because the snippet allows `gc-factory`, and running it can only make the protection stricter.
- **It reaches GitHub through the script.** The snippet allows no raw `gh api` command; `protect` calls `gh api` itself, as `bootstrap` and `doctor` do.
- **On a plan without protection** (a private repository on GitHub's free plan has no rulesets), `protect` and `doctor` say so and carry on; auto-delete is on every plan.

Alternatives considered:

- **No bypass** (the lead's recommendation). It closes the routes through commands that run other commands, for agents as well as the owner, but the owner then can't push to the default branch directly either. It stays available per project (`admin_bypass = false`, or no key) and is the deferred item for this repo.
- **A bypass only through pull requests** (GitHub's `pull_request` bypass mode). With 0 approvals and no required checks there is nothing on a PR to bypass, so for direct pushes it is the same as no bypass.
- **Classic branch protection.** Its update call replaces the whole setting, so a command that rewrote it could drop stricter settings a project already had. Rulesets layer: GitHub applies every active ruleset and the strictest rule wins, so adding `gc-factory` can't weaken a project's own protection.
- **Leaving protection deferred.** The owner wanted it set up now.

## Consequences

- With the bypass, the ruleset holds every account that isn't an admin (collaborators with write access, apps, workflow tokens), and refuses force pushes and deletion from them. It doesn't hold agents, so the snippet's deny rules stay the control on agents, and the routes they can't stop stay open, as accepted on PR #49. Without the bypass, nobody can push to the default branch directly.
- `gc-factory tier merge` is unaffected: it merges through the PR, which is what the ruleset requires.
- When a PR merges, GitHub deletes its head branch. A PR stacked on that branch is retargeted to the default branch by GitHub. `gc-factory lead start` deletes only local branches and prunes remote ones, so it is unaffected; the briefs' branch deletions are for unmerged branches.
- `doctor` warns when the ruleset is missing (protection is the owner's choice) and fails when it exists but falls short of the config, since a weaker ruleset than the one applied is something to look at.
- If agents later get their own account without admin rights (the machine-user entry in `docs/DEFERRED_WORK.md`), an admin bypass would cover only the owner, and the same ruleset would then hold agents. Revisit this record then, and before a project that isn't the owner's own uses the plugin.
- The GitHub API details (endpoints, the admin role's id, the plan error) were written from GitHub's REST reference without a live call, because agents make no outbound requests. The owner's first run of `gc-factory protect` on this repo checks them.
