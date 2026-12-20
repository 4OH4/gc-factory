## 2026-12-20: A finish starts nothing new

On 2026-12-20 the owner asked the lead to finish its session, and the lead started a batch run anyway. The finish skill told the lead to wait for a running run and then handle its result as the start skill does, and that includes starting the next batch, a one-off worker or the architect. A run started during a finish stops when the session ends, which cuts off its agents' work.

The finish skill now says a finish starts nothing: no run, one-off agent or architect, even for Ready tasks, an orphan PR that needs work, or a result that arrives during the finish. A run's result is recorded in the Phase Log and the handoff note, and the handoff note's next step names what would have started. The same holds when the idle shutdown starts the finish. A later, explicit request from the owner in the same chat still wins.

The measure is runs or agents started after the owner asked the lead to finish: one in Phase 5, with a target of none flagged by the owner in Phase 6.
