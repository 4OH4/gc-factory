## 2026-12-22: The tidy step also removes what a closed pull request holds

The owner asked why old agent worktrees were not deleted. Two kinds never passed the "has it merged?" test: work from a pull request closed without merging, and work from a merged one older than the newest 200, which was as far as the list went (this repo had 269).

`gc-factory lead start` now reads every merged PR. It also removes a clean worktree or a branch whose commit GitHub holds for a PR closed unmerged, and names the PR and the commit so it can be fetched back. Anything GitHub doesn't hold is kept and listed, including uncommitted files. See [decision record 0080](decisions/0080-the-tidy-step-removes-work-a-closed-pr-holds.md).
