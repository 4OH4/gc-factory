# Leftover refs are deleted once their work is safe, and print their commit

When an agent finishes with uncommitted work in its worktree, the factory saves it as a commit under `refs/gc-factory/leftover/<worktree name>`. Task 286 (PR #292) made `gc-factory lead start` delete such a ref once its worktree folder is gone and its work is safe: every commit is on a remote branch, or the branch commit it was saved on has merged into the default branch. That change added no narrative entry, so this one records it.

Task 293 closes the gaps its review left:

- The line for a deleted ref now gives the full commit, so in the rare case where the files are nowhere else (an agent started on another task's branch, committed nothing, and that branch merged) the owner can still recover them with `git show <sha>` until git cleans up.
- The line for a kept ref no longer claims the branch commit "has not merged". That was untrue when the agent committed nothing, or after a squash or rebase merge. It now says it can't be shown that the branch work has merged.
- Tests now cover the folder `workflow step --settle` and `--free` work from (the main checkout, not the current folder) and a project whose default branch is not `main`.
- The checkout check's test builds its own repository, so the suite passes in a `git archive` copy, as reviewers run it.

Which refs are deleted did not change. The rare wrong deletion is accepted because the commit is printed.
