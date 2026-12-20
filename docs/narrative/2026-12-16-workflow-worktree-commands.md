## 2026-12-16: Workflow worktree commands

The live run of the Workflow tool (task 217) showed that a workflow agent's worktree outlives it when the agent commits or leaves files, and that the clean-tree hook cannot send back an agent that has already returned its answer. A kept worktree holds its branch, so the next agent cannot check that branch out.

`gc-factory workflow` now gives the batch workflow's agents commands for this. `release` is a build agent's last step: it reports whether its tree is clean and pushed, saves anything left as a commit under `refs/gc-factory/leftover/<folder>` (which any worktree can read) and detaches the worktree from its branch. `step` is the mechanical agent's call between stages: a usage reading, settling or freeing worktrees, and delivery of a PR only when the queue says it is ready. Nothing here removes a dirty or locked worktree, uses `--force` or changes a file. `lead start` treats `worktree-wf_*` branches as placeholders and deletes leftover refs whose worktree is gone.

Relies on CC-19 in `docs/DEPENDENCY_ASSUMPTIONS.md`.
