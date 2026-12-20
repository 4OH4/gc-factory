## 2026-12-20: A task the owner merges needs the `needs-human` label

The release task for 0.6.0 (PR #364) said in its notes that the owner merges it, but it carried no `needs-human` label. The tier comes from the diff and the labels, not from the text, so the PR stayed at Tier B. The delivery step's `gc-factory tier merge` could have merged it before the owner read the release review.

`docs/REVIEW.md` now says that any task the owner merges, such as a release, needs the label. The review pattern about the tidy step already matches decision record 0068 (merged worktrees are removed with their leftover files; unmerged or uncommitted-in-unmerged work is never deleted), after PR #365, so it needed no further change.
