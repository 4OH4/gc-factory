# 0075: Releases are tagged, and an update installs the tag

- **Status:** Accepted
- **Date:** 2026-12-21
- **Related:** task #358 (with #357, #360, #361 and #362 folded in); [0034](0034-this-repo-runs-from-a-pinned-plugin.md), [0045](0045-this-repo-runs-from-the-installed-plugin.md), [0059](0059-control-code-reviewed-at-each-release.md), [0074](0074-the-milestone-checks-a-sample-of-the-register.md); #127; #359; `docs/DEPENDENCY_ASSUMPTIONS.md` CC-13, CC-15, CC-31 and GH-20; `docs/RISKS.md` entry 11

## Context

A release of this plugin was a version raise in four files, merged by the owner in a release PR. Nothing in git or on GitHub marked which commit was released, so nobody could see what a version contained without reading PR history. The release review script, `tests/release_review.py`, found the last release by searching history for a commit that changed the version, a search that had already needed two fixes. And an update installed `main` as it stood when the owner ran it, not the release the owner reviewed, because the marketplace entry's source was `"./"`, which can't be pinned to a commit. So nothing could merge to `main` between the release review and the owner's update, which held work up while the owner read a release (`docs/RISKS.md` entry 11).

The owner decided on 2026-12-20, and asked for it to be built before release 0.7.0, so that 0.7.0 is the first release tagged and installed from its tag.

## Decision

- **A tag and a GitHub release for each release.** The tag is `v<version>`, on the release PR's merge commit, not `claude plugin tag`'s `gc-factory--v<version>`: one plugin lives in this repository, so the shorter form names it fully. The GitHub release's notes are the release PR's plain-words change list, ending with the PR's link. The lead creates both with one command, `gh release create v<version> --target <the merge commit's full SHA>`, checks the tag names the merge commit, and only then tells the owner to update.
- **Tags never move.** A `release tags` ruleset with no bypass actors refuses moving or deleting a `v*` tag, for every account, while allowing a new one. A release published wrong is followed by a patch release. The owner sets the ruleset by hand; tag protection in `gc-factory protect` for every project is left for later, because what `protect` writes to GitHub is a change the owner reviews in its own PR.
- **The release review starts from the newest `v*` tag** reachable from `main`, unless a release merged after that tag and is not tagged yet, in which case today's version-change search decides. Earlier releases, 0.1.0 to 0.5.1, stay untagged: only the newest matters to the review and the pin.
- **The marketplace entry names the tag**: `{"source": "github", "repo": "4OH4/gc-factory", "ref": "v<version>"}`. An update then installs exactly the reviewed commit. It uses `ref`, not `sha`, because the release PR can't know its merge commit before it merges. `tests/test_version.py` checks the `ref` as a fifth place the version lives, and checks that the source is a tag pin of this repository.
- **The marketplace file is Tier C here,** the one exception to record 0034's "no Tier C entries". Record 0034 relies on the plugin's code being protected by where it runs: a change reaches no agent until the owner updates the installed copy. The marketplace file is not read from the installed copy. Claude Code reads it from `main` at each `claude plugin marketplace update`, so a change to its `ref` merged after a release would decide what the owner's next update installs, and reach both projects unreviewed. Release PRs go to the owner already (`needs-human`), so this adds no merge for the owner. The entry in `.factory/config.toml`'s `[tiers] tier_c` lands in a PR of its own, because the gate takes a setting change only alone, and it merges before the pin does.
- **The "nothing merges before the update" rule ends once the pin is confirmed,** because what merges after a release no longer reaches the update. Until then it holds for the first update from a tag (0.7.0) only, since the pin relies on CC-31, which nobody has confirmed: if the pin failed, that update would install `main` as it stands. That update carries a check: the installed commit is the tag's, and the install folder is not a git work tree (which the checkout check would refuse). The rule is dropped when the check passes, and the lead records the pass in CC-31's "Last confirmed". If any part fails, the rule stays and the pin is undone: a Tier C PR puts the source back to `"./"` and the rule back, and if the installed commit was not the tag's, the owner first gets the release review from the tag to that commit.
- **When the version rises.** By default at the end of each phase, and the release rides in the milestone report PR, so a phase end costs the owner one merge, not two. Mid-phase only on a clear need, which the lead states to the owner with the reason. Not while `[tiers] early_project` is on, unless there is a clear need.

The Phase 4B choice of no `version` in `marketplace.json` (#127) still holds for that field: the `ref` names the tag, and Claude Code still reads the version from `plugin.json`. Record 0059 stands: the control code is still reviewed at each release, and this record changes only where the review starts and what the update installs.

## Why

A tag makes a release visible in git and on GitHub, gives the release review a fixed starting point in place of a search, and lets the marketplace entry name exactly what the owner reviewed. With the update pinned, merges can continue while the owner reads a release, which removes the hold-up behind `docs/RISKS.md` entry 11.

## The cost

Two more steps at each release for the lead (create the release, check the tag) and two settings for the owner, once (the ruleset and a permission rule for `gh release create`). The pin relies on how Claude Code reads a `github` source with a `ref` (CC-31); parts of that are undocumented, which is why the first update from a tag is checked. A release not yet tagged leaves the marketplace naming a tag GitHub doesn't have, which is why the lead tells the owner to update only after checking the tag.
