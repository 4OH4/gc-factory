## 2026-12-05: narrative entries become files, folded at each milestone

Every PR that changed the design added its entry at the bottom of the narrative, so parallel PRs conflicted there on every rebase. An entry is now a new file in `docs/narrative/`, and `gc-factory narrative fold` appends the files to the narrative at each milestone, in the report's PR. The narrative is in pieces between milestones. See [decision record 0047](../decisions/0047-narrative-entries-are-files-folded-at-milestones.md).
