# Known risks

The residual risks the owner has knowingly accepted in this repo. A residual risk is one that a review found and that rework can reduce but not remove. Each entry says what can go wrong, who could cause it and how, how far it reaches, why it was accepted, where it was decided and what would close it.

A risk that a later change closes is removed from this list, and the narrative records the change. When the owner accepts a new residual risk, the lead notes it in the Phase Log with `gc-factory log note --risk`, which refuses a note without the six parts below, and copies the phase's notes here at each milestone. Each "accepted because" line relies on a line of `CLAUDE.md`'s "Cost of failure".

`docs/DEPENDENCY_ASSUMPTIONS.md` is a separate register of what the plugin assumes of Claude Code, GitHub and the Anthropic account. It and this list are linked but not merged: this one is about risks in our own design, that one is about things we depend on.

## 1. An agent can bring the usage limits down to the plugin's defaults

- **Risk:** when `gc-factory usage` can't read the project's limits from the default branch, it falls back, for each limit, to the lowest of the plugin's default, the working copy's value and the value in the copy of the default branch the clone last fetched. An agent can overwrite that last-fetched copy, so the fallback ends at the plugin's defaults (pause at 90%) instead of a stricter merged value.
- **How:** an agent runs `git fetch . +HEAD:refs/remotes/origin/main`, which the settings snippet allows, while the read is failing. A deliberate `git update-ref` does the same.
- **Limit:** never looser than the plugin's defaults, and only while the read fails. A project that set stricter limits (say pause at 70) is then paced at 90.
- **Accepted because:** the "Matters" list covers agents loosening their own limits, but this loosening is bounded, temporary and takes a deliberate command; the alternative, pausing all work on a failed read, would stop work on any network fault.
- **Decided:** the owner, PR #145 (task 142), 2026-12-05. The fallback is in place (`scripts/gc_factory/usage.py`, task 132).
- **Would close it:** none planned.

## 2. The setup command runs on the main checkout's working files

- **Risk:** `gc-factory lead start` and `lead finish` take `[lead] setup_command` from the default branch's config, but run it in the main checkout's working tree. A command such as `uv sync` builds from that tree's `pyproject.toml` and `uv.lock`, so files an agent changed there are used. The settings snippet also already lets an agent run code of its choosing through `uv run pytest`.
- **How:** an agent with write access to the main checkout (the lead's live check showed this is possible, from an isolated worktree through Bash) edits those files, and the next `lead start` runs them without a permission prompt.
- **Limit:** no worse than `uv run pytest`, which agents can already run. The command itself can't be changed, because the config on the default branch is Tier C.
- **Accepted because:** it would matter only as a new route to run code unprompted, and it adds nothing agents can't already do; it has not been seen to happen.
- **Decided:** the owner, PR #147 (task 113), 2026-12-05, who chose not to file the proposed follow-ups yet.
- **Would close it:** none planned. The proposed follow-ups, not filed: run the setup command only on a clean checkout of the default branch; warn about hooks in `.git/hooks/` and command-running keys in `.git/config` that the owner didn't set; warn when the main checkout's `CLAUDE.md` or `docs/AUTOMATION.md` differs from the default branch's.

## 3. In local mode the merge check rests on a status the agents' own login can post

- **Risk:** with `[checks] where = "local"`, the merge gate trusts a commit status posted by a script on the agents' machine under the owner's login. Any process holding that login can post one, and GitHub keeps only the latest status of each name, so a false "success" can replace a real failure.
- **How:** an agent posts a status by a route the deny rule `Bash(gh api *statuses*)` doesn't match, or an agent whose check stopped for an outside reason posts success to carry on.
- **Limit:** the deny rule stops direct `gh api` status calls, the status must name the default branch's current tip and required checks come from check runs. Only projects that set `"local"` are affected, and `"actions"` is the default.
- **Accepted because:** the failure it risks is a merge of unchecked code, which "Cost of failure" ranks as mattering, but the safeguards chosen that day cover the likely mistake, and the alternative was an Actions bill that stopped all merges.
- **Decided:** the owner, PR #123 (task 97), 2026-12-05.
- **Would close it:** none planned.

## 4. Auto-update for the plugin's marketplace must stay off

- **Risk:** this repo and the alpha-test project run the plugin from the owner's installed copy. If auto-update were on for the `gc-factory` marketplace, code that agents merged (the merge gate included) would reach both projects without the owner choosing to update.
- **How:** the owner's own marketplace setting. Nothing in the plugin checks it, and it is off when unset.
- **Limit:** it reaches both projects, including the unattended alpha-test one, at once and with no step the owner chooses. It happens only if the owner turns the setting on; the owner's list shows no auto-update entry for it.
- **Accepted because:** the setting is the owner's, and a bad plugin update reaches only the owner's two projects ("Cost of failure", "Cheap").
- **Decided:** the owner, PR #136 (task 127), 2026-12-05, with no warning added to `gc-factory doctor`.
- **Would close it:** none planned.

## 5. Routes past the deny rules to the default branch

- **Risk:** this repo's default branch has the `gc-factory` ruleset (a pull request is required; no force pushes or deletion), but with a bypass for repository admins (decision record 0039). Agents act as the owner's account, which is an admin, so the ruleset doesn't stop them: the settings snippet's deny rules are the only control on agents' pushes, and routes past them exist.
- **How:** an agent runs code it wrote that pushes or merges, by any of three routes the snippet allows: `uv run pytest` (PR #74), `git rebase -x`, or `git fetch --upload-pack=` (`.claude/settings.json`, lines 19 and 20).
- **Limit:** a deliberate act by an agent; nothing has been seen to do it.
- **Accepted because:** this is the "Matters" line about agents merging what the human should, but at the development stage, with the owner as the only user, a bad push to `main` reaches no project until the owner updates the plugin ("Cost of failure", "Cheap").
- **Decided:** the owner, PR #49, 2026-12-01 (chose option A on merging, about 09:00 UTC).
- **Would close it:** for pushes, agents on an account that isn't an admin, so the admin bypass covers only the owner and agents' code can't edit the ruleset (`docs/DEFERRED_WORK.md`); for merges through the API, the same account plus a condition on the ruleset that agents' credentials can't meet, such as a required status check (an admin bypass can merge past a required check, and admin rights let agents' code delete it). None planned ([0053](decisions/0053-what-protection-without-a-bypass-closes.md)).

## 6. A plugin release that shortens a default list loosens every project's gate

- **Risk:** the plugin's default lists (infrastructure paths, the fixed Tier C list) apply to every project that hasn't set its own. A release that shortens one loosens those projects' gate at the owner's next update, with no config PR to review or merge.
- **How:** a plugin PR that removes entries from a default list, merged by the delivery manager, then installed by the owner. The release review lists the change, because the default lists sit in the gate's code ([0059](decisions/0059-control-code-reviewed-at-each-release.md)), and the milestone report flags it; nothing else stands between the change and the projects.
- **Limit:** reaches every project that relies on the default, including the alpha-test one, and takes effect only when the owner updates the installed plugin. There is no guard test.
- **Accepted because:** this is the "Matters" line "a missing key that loosens a default", but the owner chose to accept and flag it rather than add a guard test.
- **Decided:** the owner, PR #38 (issue #36, Phase 4 log), 2026-12-01, about 02:15 UTC.
- **Would close it:** none planned. A test that fails when a default list shrinks would.

## 7. A workflow an agent pushes can post a passing check run

- **Risk:** the gate takes a required check from the newest check run of that name on the PR's head (`fetch_checks`). A workflow's job token can post a check run, so a workflow an agent pushes on any branch can post a passing run under a required name on any commit, and a later "success" replaces a real failure. The same token can post a commit status, which entry 3 covers in local mode.
- **How:** an agent adds or edits a file under `.github/workflows/` on a branch it pushes, triggered by that push. The workflow asks for the permission it needs in its own `permissions:` key (not re-checked for this entry) and posts the run through the REST API. It runs before any review: Tier C governs the merge, not the run.
- **Limit:** a deliberate act, not a mistake an agent could make by accident; nothing has been seen to do it. The workflow is visible in the branch's history and in the repository's Actions tab. Every project the gate serves is exposed, in either checks mode. The worst case is a merge of a Tier A or B PR whose checks failed; Tier C PRs still need the owner. The entry assumes the project's CI workflows restrict their job token (this repo's CI and the shipped templates set `contents: read`); a workflow with no `permissions:` key and a write-default token would give another route (unverified).
- **Accepted because:** a merge of unchecked code is a "Matters" item in "Cost of failure" (a gate rule that lets through what it should stop). It is accepted because it needs a deliberate act, it is the same exposure `docs/DEPENDENCY_ASSUMPTIONS.md` GH-01 already records for commit statuses, and, at the development stage, a bad merge to `main` reaches no project until the owner updates the installed plugin ("Cost of failure", "Cheap").
- **Decided:** the owner, 2026-12-13 (Phase Log #126), from PR #169's review (task 98).
- **Would close it:** none planned. Two changes would: a gate check that traces each required check run to a workflow run of the default branch's own workflow file, and refuses any run it can't trace; or agents' credentials that can't push a workflow file (over HTTPS, GitHub refuses a push that changes `.github/workflows/` from a token without the `workflow` scope; but an agent's commit in PR #168 (0bc8c39) changed `.github/workflows/ci.yml` and was pushed over this repo's HTTPS remote, so the agents' login can push workflow files; SSH keys aren't limited this way).

## 8. An agent's comment can lower the size count

- **Risk:** the size limit counts from after a PR's first commit once a review comment confirms that commit is a reformat (PR #150, record 0054). Any agent can write that comment, with a `Formatting only:` line naming the commit, and lower the count.
- **How:** every agent posts as the owner's account, so the gate's filter for the owner's comments can't tell an agent's comment from the owner's.
- **Limit:** the worst case is a PR over the size limit merging. It is still fully reviewed, the reformat must be the PR's first commit, and the commits after it must form one line.
- **Accepted because:** it is the same trust the `Checks done:` line already relies on, and an oversized PR is reviewed in full.
- **Decided:** the owner, in the chat, 2026-12-13 about 23:00 UTC (Phase Log #126).
- **Would close it:** agents posting under a login of their own, so that the owner's comments are truly the owner's (`docs/DEFERRED_WORK.md`, the machine-user entry).

## 9. The source project's names are checked by hand only

- **Risk:** the source project's names, or text from it, reach this public repo in a merged PR.
- **How:** an agent writes a name in a file that `CLAUDE.md` rule 7 doesn't allow, and no one runs the name check in `CLAUDE.md`'s "Checks" before the merge.
- **Limit:** names only, not live data. "Checks" still asks every PR's author to run the check, and reviewers check rule 7.
- **Accepted because:** third-party content reaching this repo is a "Matters" item in "Cost of failure", but the owner judged a test on every run to be bloat for this risk.
- **Decided:** the owner, in the lead's chat, 2026-12-15 (task 223 dropped, PR #228 closed unmerged; Phase Log #215).
- **Would close it:** running the check as a test or a CI step (PR #228's approach). None planned.

## 10. The operating notes are Tier B, so a line that loosens a rule is caught only by review

- **Risk:** a line added to `docs/OPERATING.md` that loosens a rule in `CLAUDE.md` merges as Tier B, without the owner.
- **How:** `CLAUDE.md` imports the notes, so agents read them as instructions, and the gate classifies the file as Tier B.
- **Limit:** an added `@` import in the notes is Tier C; the independent reviewer checks each change; `CLAUDE.md` says its rules are hard rules and that the notes can't relax them.
- **Accepted because:** the owner was the merge bottleneck, and most of the operating-rule edits the owner had merged were sensible ("Cost of failure": development stage, the owner is the only user).
- **Decided:** the owner, in the chat, 2026-12-16; decision record [0060](decisions/0060-operating-notes-in-a-tier-b-file.md), PR #268.
- **Would close it:** a gate check that sends a change to the notes that reads as a rule to the owner. None planned.

## 11. The installed plugin may not be the commit the owner reviewed at the release

- **Risk:** the owner reviews the code that enforces the limits once per release, from the release review's output in the release PR. Nothing checks that the commit the owner then installs is the one that review ends at, so control code merged after the review could reach both projects unread.
- **How:** an agent merges a PR to `main` through the gate after the release review's last run and before the owner updates the installed plugin. The hold on merges in that window, or the review's rerun, rests on the lead following the release step in `docs/AUTOMATION.md`, "Project-specific".
- **Limit:** only changes merged between the review's last run and the owner's update, and only once the owner updates. Changes meant to let agents merge or decide more, and changes to code that does harm when run from a checkout, still go to the owner one PR at a time. The next release's review starts at this release's version change, so it would list what slipped through, but only after it had been running.
- **Accepted because:** this touches the "Matters" line about a gate or tier rule that lets a Tier C change through, but the window is short, the gate still reviews every PR in it, and the owner chooses when to update ("Cost of failure", "Cheap": a bug merged to `main` reaches no project until then).
- **Decided:** the owner, in the chat, 2026-12-17 about 19:50 UTC, on PR #280 (task 266), who decided that no check is needed.
- **Would close it:** #358 (Phase 6, filed only), which points the marketplace entry at the release's tag, so an update installs exactly the reviewed commit.

## 12. The tidy step can discard an interrupted agent's uncommitted files

- **Risk:** `gc-factory lead start` removes a merged, unlocked worktree together with any uncommitted or untracked files in it (decision record [0068](decisions/0068-the-tidy-step-removes-merged-worktrees-with-their-leftover-files.md)). An agent cut off before its first commit, while still on a placeholder branch or detached at the default branch's tip, has a worktree that looks merged, so its uncommitted files are discarded once its lock is gone.
- **How:** no deliberate act: a usage cut-off, a crash or an ended session stops an agent before it commits, and a later `lead start` tidies its worktree.
- **Limit:** only files never committed, from an agent that had not yet made its first commit; committed or pushed work, and any branch with a commit of its own, is kept. The work is redone when the task runs again.
- **Accepted because:** "Cost of failure" ranks lost scratch work as cheap: agents must commit their work, and a task that loses it is rerun. Keeping every such worktree let 46 of 65 pile up (about 560 MB).
- **Decided:** the owner, by merging PR #365 (task #314), 2026-12-20. PR #365 merged after release 0.6.0, so the installed plugin does this from the next release.
- **Would close it:** none planned. PR #365's second review suggested a test that a fresh branch with no commit of its own is kept, whatever the list of merged PRs holds.

## 13. Agents can rewrite the permission settings files with a shell write

- **Risk:** an agent can replace `.claude/settings.json` or `.claude/settings.local.json` with a shell write, including `gc-factory settings > .claude/settings.json`, which the snippet allows through `Bash(gc-factory:*)`. The snippet's only guard on the files is `Edit(./.claude/settings.json)` and `Edit(./.claude/settings.local.json)`, and whether Claude Code applies them to a shell redirect is unrecorded (register entry CC-30). `gc-factory settings > file` writes only the bare snippet, but an allow rule can be added by code run through `uv run pytest` (entry 2) or `tar -xf`, both allowed and both able to write any file, or by a shell write naming the file.
- **How:** an agent session runs that command, or any shell write to either file, in a live checkout or a worktree.
- **Limit:** the Tier C limit applies to `.claude/settings.json` in a worktree only: it is under `.claude/`, so a change reaches the default branch only through the owner's merge. `.claude/settings.local.json` is git-ignored, so no PR, tier rule or owner merge applies to it: a write there takes effect at once, on that machine only. In a live checkout (such as the lead's) a write to either file takes effect at once and drops deny rules the owner added beyond the snippet. The doctor's `extra allow rules` warning (PR #459, task 455) reports an added allow rule at its next run, after the fact.
- **Accepted because:** the "Matters" line of "Cost of failure" covers agents loosening their own limits, but the route predates PR #437 (any shell write is one), it needs a deliberate command, and it has not been seen to happen. For the local file it adds nothing beyond entry 2: a test run already writes any file there. The owner accepts it on that footing, and says so here. PR #437 rewords decision record 0071 to state the route plainly instead of claiming there is none.
- **Decided:** the owner, in the lead's chat, 2026-12-20, on PR #437 (task 377), with this entry now rather than at the milestone. The owner accepted the residual risk, as described here, in the lead's chat, 2026-12-20, on PR #457 (task 454). The owner decided again on 2026-12-20, in the lead's chat, from PR #444's review, that this entry names both files, and that the doctor warns on added allow rules (PR #459).
- **Would close it:** CC-30's agent-session check after the next release, and a deny rule on Bash writes under `.claude/` in the settings snippet (Tier C). The deny rule covers only commands whose text names the path, so it doesn't stop a write made by test code. Closing the test-run route needs tests run in a sandbox that can't write outside the worktree, or no unprompted test command; neither is planned. The doctor's `extra allow rules` warning (#455, PR #459) makes a widened allow list visible, but only afterwards.
