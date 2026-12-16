## 2026-12-16: The Workflow tool, tried live

Task #217 ran Claude Code's Workflow tool from the lead's session, with no-op agents and the owner at hand, to test what the batch workflow (#229) and the switch-over (#230) assume before either is built. The results are in `docs/PHASE_5_FINDINGS.md`, "What a live run showed", and five new entries in `docs/DEPENDENCY_ASSUMPTIONS.md` (CC-17 to CC-21).

All six of the design's assumptions held:
- the lead stays free and is woken when a workflow ends;
- a start needs no prompt or rule in auto mode;
- the plugin's agents run in worktrees and return structured results;
- they run `gc-factory` without a prompt;
- a script runs by path from outside the project;
- a headless `claude -p` run can start a plugin agent.

The route goes ahead as designed.

Two results change what #229 must do. The plugin's clean-tree hook can't send a workflow's agent back: it fires, but only after the agent has returned its result. So the workflow checks each agent's tree itself. And a workflow's worktrees are `wf_<run id>-<n>`, with `worktree-wf_*` branches, which `lead start` lists but doesn't yet treat as agent leftovers. A background subagent has no Workflow tool, which closes the design's first fallback; it isn't needed. Closing the session stops a running workflow, and `resumeFromRunId` in the resumed conversation restarts any agent that hadn't finished.
