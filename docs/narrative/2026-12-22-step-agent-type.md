## 2026-12-22: step agents have their own agent type

The batch workflow's step agents, which each run one `gc-factory workflow step` command, are now the plugin's `gc-factory:step` type, with the shell as their only tool. In Phase 6 they were general agents, and each cost about 46,900 weighted tokens (weighted by price relative to fresh input; lower is better), mostly the context a general agent loads before doing anything. The aim is at most 30,000 a call. It is not yet measured: `tests/token_use.py` now counts agents per role for that.

A step call that fails or returns nothing is retried once as a general agent, the delivery step included, so a Claude Code that doesn't honour the type costs a call per step and never stops a run. The assumption is register entry CC-32.
