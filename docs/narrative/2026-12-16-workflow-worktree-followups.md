## 2026-12-16: Workflow worktree follow-ups

Reviews of the workflow worktree commands (task 271) changed four behaviours. `step --free` now also finds a worktree stopped mid-rebase on the branch, saves its files as a leftover and ends the rebase with `git rebase --quit`, so the branch can be checked out again; it skips registered worktrees whose folder is gone. A removed worktree whose placeholder branch can't be deleted, or whose check timed out, reports `removed` with a `branch_error`.

`lead start` no longer deletes a leftover ref that holds commits no remote branch has, or whose commits can't be checked: it lists the ref under "Kept back". This replaces the earlier rule that deleted every leftover ref whose worktree was gone. Leftover refs the scripts write always hold such a commit, so they stay listed until someone deletes them; a way to clear them is a follow-up.
