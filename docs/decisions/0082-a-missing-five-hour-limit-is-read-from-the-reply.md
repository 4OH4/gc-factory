# 0082: Whether a 5-hour limit applies is read from the usage reply

- **Status:** Accepted
- **Date:** 2026-12-31
- **Related:** task #557; extends [0013](0013-pace-against-usage-limits.md) and [0078](0078-a-temporary-weekly-threshold-and-a-late-rise.md)

## Context

Some packages, such as Ultra, have only a weekly limit. `gc-factory usage` required both limits, so on such an account it reported usage as unavailable: nothing paused near the weekly limit, and only the fallback number of tasks ran. The owner wants packages with a 5-hour limit to keep working.

## Decision

We will work out from each reply whether a 5-hour limit applies. A `five_hour` entry that is null, or has a null `utilization`, means none is in force: the weekly limit alone paces the work, and `parallel_low` tasks may run until it pauses. The weekly limit is always required, and every other missing or malformed value still reads as usage unavailable.

A setting naming the package was rejected. The owner would have to change it at every change of package, and a stale value would either ignore a real limit or bring back the failure above.

## Consequences

- Moving between packages needs no setting and no upgrade.
- The shape of the reply without the limit is inferred, not seen (`docs/DEPENDENCY_ASSUMPTIONS.md`, AN-02). If it differs, usage reads as unavailable and work continues unpaced.
- A package with the limit might also send an empty entry while no window is open. Nothing is used then, so `parallel_low` is right, and the next reading picks the limit up.
- A reply that wrongly empties the entry would go unnoticed except for the `5-hour: no limit in force` line.
