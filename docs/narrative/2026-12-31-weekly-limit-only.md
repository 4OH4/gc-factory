## 2026-12-31: The factory paces against the weekly limit alone where there is no 5-hour limit

The owner moved to a package with a weekly usage limit and no 5-hour one. `gc-factory usage` required both, so it reported usage as unavailable: nothing paused near the weekly limit, and only the fallback number of tasks ran. It now works out from each reply whether a 5-hour limit applies, so moving between packages needs no setting. See [decision record 0082](decisions/0082-a-missing-five-hour-limit-is-read-from-the-reply.md).
