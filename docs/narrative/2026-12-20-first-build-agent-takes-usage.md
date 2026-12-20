## 2026-12-20: a fresh task's first build agent takes the usage reading

A task that starts fresh in the batch workflow no longer has a usage step agent of its own. Its first build agent (the test author, or the worker when there are no tests to write) runs `gc-factory workflow step --usage` as its first command, returns the reading in its answer and stops with status `paused` when the reading says to pause. Pacing rules are unchanged. A task carried in with a branch keeps its usage step, which also frees the branch.

Why: each step agent start costs about 35,000 to 40,000 tokens of context, and Phase 5's step agents took a larger share of the orchestration tokens per merged PR than its target allowed. A build agent runs commands anyway, so the reading costs it almost nothing. The owner kept the batch workflow (option A of the driver question) at Phase 5's sign-off.

One consequence: a reading that lowers the limit arrives while its own agent is already running. That agent carries on, and the lower limit holds later starts.
