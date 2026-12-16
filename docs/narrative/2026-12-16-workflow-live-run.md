## 2026-12-16: The Workflow tool, tried live

Task #217 ran Claude Code's Workflow tool from the lead's session, with no-op agents and the owner at hand, to test what the batch workflow (#229) and the switch-over (#230) assume before either is built. The results are in `docs/PHASE_5_FINDINGS.md`, "What a live run showed", and five new entries in `docs/DEPENDENCY_ASSUMPTIONS.md` (CC-17 to CC-21).

The six assumptions held, with three limits: a start without a prompt held in auto mode only, `gc-factory` commands without a prompt held in auto mode only, and the script path held for the session's scratch folder only. The list:
- the lead stays free and is woken when a workflow ends;
- a start needs no prompt or rule in auto mode;
- the plugin's agents run in worktrees and return structured results (for agents given a schema);
- they run `gc-factory` without a prompt (in auto mode);
- a script runs by path from outside the project;
- a headless `claude -p` run can start a plugin agent.

The route goes ahead as designed.

Two results change what #229 must do. The plugin's clean-tree hook can't send back a workflow agent that was given a schema: it fires, but only after the agent has returned its result. An agent with no schema returns through `SubagentHandback`, and the hand-back hook for it was not tried. So the workflow checks each agent's tree itself. And a workflow's worktrees are `wf_<run id>-<n>`, with `worktree-wf_*` branches, which `lead start` lists but doesn't yet treat as agent leftovers. A background subagent has no Workflow tool, which closes the design's first fallback; it isn't needed. Closing the session stops a running workflow, and `resumeFromRunId` in the resumed conversation restarts any agent that hadn't finished.
