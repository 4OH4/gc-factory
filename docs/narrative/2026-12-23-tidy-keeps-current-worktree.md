## 2026-12-23: The tidy step keeps the worktree it is run from

A lead ran `gc-factory lead finish` from inside its own worktree, whose work had merged. The tidy step removed the folder under it, so every later command in the same call failed. Nothing was lost, but uncommitted files in a merged worktree are discarded on removal, so work in progress there could have been.

`lead start` and `lead finish` now keep the worktree that holds the current folder, list it under "Kept back" and say to run the command again from the main checkout. Everything else is removed and kept as before.
