## 2026-12-16: Phase 5 design revised after the live Workflow run

The live run of the Workflow tool (#217) confirmed the batch-workflow route but broke one thing the batch workflow (#229) relied on: the plugin's clean-tree hook can't send an agent given a schema back, because it fires only after the agent has returned its answer. It also found that a workflow agent's worktree is kept, still holding its branch, when the agent commits or leaves files, which stops the next agent from checking that branch out. And each agent start costs about 35,000 to 40,000 tokens of context.

The design now has each test author and worker end by running a new command, `gc-factory workflow release`. It reports anything left in the worktree, saves it as a commit other agents can read, and frees the branch. The script restarts an agent that left work, once. The delivery step settles the task's worktrees as well. A separate checking agent after every agent was the alternative; it was rejected because it would add two or three agent starts per task, a large share of the phase's token target. The commands, and `lead start` treating `worktree-wf_*` branches as agent placeholders, are a new task (#256), ahead of #229.

The switch-over (#230) loses its fallback, a background delivery manager running the workflow, because a background subagent has no Workflow tool. Since a workflow stops with its session, a cut-off run is not resumed: the next session starts a new run with the open work as carried items.

The owner also decided to narrow the merge gate's rework route: a rework skips a second review only when every commit since the review is a `test:` commit (#257). That removes the wording-only exemption, and #230's judgement brief starts from the narrower rule.

The batch workflow stays a JavaScript file under `scripts/`, and #229 extends rule 1 to say so, which the owner had held until the live run showed the route works.
