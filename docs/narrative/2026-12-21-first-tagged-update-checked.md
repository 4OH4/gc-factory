## 2026-12-21: The first update from a tag passed its check

On 2026-12-21 the owner updated the installed plugin to release 0.7.0, the first release installed from its tag, and restarted Claude Code. The lead ran the one-off check that the update installs the tag and not `main`. It passed on Claude Code 2.1.353: `gc-factory version` printed `0.7.0`, the installed commit was the tag's commit, and the install folder is not a git clone. The result is in `docs/DEPENDENCY_ASSUMPTIONS.md` (CC-31).

The hold on merges between a release review and the owner's update has therefore ended, as decision record 0075 said it would. What merges to `main` after the release review no longer reaches the installed plugin, so the review still covers exactly what runs. The hold's text is removed from `CLAUDE.md` ("Cost of failure") and from `docs/AUTOMATION.md` ("Project-specific"), along with the one-off check's steps.

The same PR upgrades this repo's method to 0.7.0 with `gc-factory upgrade`, so that `gc-factory doctor` no longer shows `docs/AUTOMATION.md` behind. Both changes touch Tier C files, so they share one PR for the owner to merge.

See [0075](decisions/0075-releases-are-tagged-and-installed-from-the-tag.md).
