# Known risks

The residual risks the owner has knowingly accepted in this repo. A residual risk is one that a review found and that rework can reduce but not remove. Each entry says what can go wrong, who could cause it and how, how far it reaches, why it was accepted, where it was decided and what would close it.

A risk that a later change closes is removed from this list, and the narrative records the change. When the owner accepts a new residual risk, the lead adds an entry here in the same step as recording the answer. Each "accepted because" line relies on a line of `CLAUDE.md`'s "Cost of failure".

Task #94 will add a separate register of what the plugin assumes of Claude Code, GitHub and the Anthropic account. That register and this list are linked but not merged: this one is about risks in our own design, that one is about things we depend on.

## 1. An agent can bring the usage limits down to the plugin's defaults

- **Risk:** when `gc-factory usage` can't read the project's limits from the default branch, it falls back, for each limit, to the lowest of the plugin's default, the working copy's value and the value in the copy of the default branch the clone last fetched. An agent can overwrite that last-fetched copy, so the fallback ends at the plugin's defaults (pause at 90%) instead of a stricter merged value.
- **How:** an agent runs `git fetch . +HEAD:refs/remotes/origin/main`, which the settings snippet allows, while the read is failing. A deliberate `git update-ref` does the same.
- **Limit:** never looser than the plugin's defaults, and only while the read fails. A project that set stricter limits (say pause at 70) is then paced at 90.
- **Accepted because:** the "Matters" list covers agents loosening their own limits, but this loosening is bounded, temporary and takes a deliberate command; the alternative, pausing all work on a failed read, would stop work on any network fault.
- **Decided:** the owner, PR #145 (task 142), 2026-12-05. The fallback itself is built by task 132.
- **Would close it:** none planned.

## 2. The setup command runs on the main checkout's working files

- **Risk:** `gc-factory lead start` and `lead finish` now take `[lead] setup_command` from the default branch's config, but run it in the main checkout's working tree. A command such as `uv sync` builds from that tree's `pyproject.toml` and `uv.lock`, so files an agent changed there are used. The settings snippet also already lets an agent run code of its choosing through `uv run pytest`.
- **How:** an agent with write access to the main checkout (the lead's live check showed this is possible, from an isolated worktree through Bash) edits those files, and the next `lead start` runs them without a permission prompt.
- **Limit:** no worse than `uv run pytest`, which agents can already run. The command itself can't be changed, because the config on the default branch is Tier C.
- **Accepted because:** a "Matters" route only if it were a new one; it adds nothing agents can't already do, and it has not been seen to happen.
- **Decided:** the owner, PR #147 (task 113), 2026-12-05, who chose not to file the proposed follow-ups yet.
- **Would close it:** none planned. The proposed follow-ups, not filed: run the setup command only on a clean checkout of the default branch; warn about hooks in `.git/hooks/` and command-running keys in `.git/config` that the owner didn't set; warn when the main checkout's `CLAUDE.md` or `docs/AUTOMATION.md` differs from the default branch's.

## 3. In local mode the merge check rests on a status the agents' own login can post

- **Risk:** with `[checks] where = "local"`, the merge gate trusts a commit status posted by a script on the agents' machine under the owner's login. Any process holding that login can post one, and GitHub keeps only the latest status of each name, so a false "success" can replace a real failure.
- **How:** an agent posts a status by a route the deny rule `Bash(gh api *statuses*)` doesn't match, or an agent whose check stopped for an outside reason posts success to carry on.
- **Limit:** the deny rule stops direct `gh api` status calls; the status must name the default branch's current tip; required checks come from check runs. Only projects that set `"local"` are affected, and `"actions"` is the default.
- **Accepted because:** the failure it risks is a merge of unchecked code, which "Cost of failure" ranks as mattering, but the safeguards chosen that day cover the likely mistake, and the alternative was an Actions bill that stopped all merges.
- **Decided:** the owner, PR #123 (task 97), 2026-12-05.
- **Would close it:** none planned.

## 4. Auto-update for the plugin's marketplace must stay off

- **Risk:** this repo and the alpha-test project run the plugin from the owner's installed copy. If auto-update were on for the `gc-factory` marketplace, code that agents merged (the merge gate included) would reach both projects without the owner choosing to update.
- **How:** the owner's own marketplace setting. Nothing in the plugin checks it, and it is off when unset.
- **Limit:** it takes the owner turning it on; the owner's list shows no auto-update entry for it.
- **Accepted because:** the setting is the owner's, and a bad plugin update reaches only the owner's two projects ("Cost of failure", "Cheap").
- **Decided:** the owner, PR #136 (task 127), 2026-12-05, with no warning added to `gc-factory doctor`.
- **Would close it:** none planned.

## 5. Routes past the deny rules to the default branch

- **Risk:** this repo's default branch is unprotected, so the settings snippet's deny rules are the only control on agents' pushes, and routes past them exist. Agents act as the owner's account, so GitHub's branch protection with an admin bypass would not stop them either.
- **How:** an agent runs code it wrote (for example through `uv run pytest`, which the snippet allows by default, PR #74) that pushes or merges.
- **Limit:** a deliberate act by an agent; nothing has been seen to do it.
- **Accepted because:** at the development stage with the owner as the only user, a bad push to `main` reaches no project until the owner updates the plugin ("Cost of failure", "Cheap").
- **Decided:** the owner, PR #49, Phase 4 (2026-12). Branch protection (task 70) is carried to Phase 4B.
- **Would close it:** task 70 narrows it; the `uv run pytest` route stays.
