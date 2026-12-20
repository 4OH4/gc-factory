## 2026-12-17: The batch workflow itself sends every rework to a review

The batch workflow script now sends every rework after a review to a second review. Before, only the delivery manager's brief said so: a judgement call that answered `rework` after a review sent the reworked PR straight to delivery, and the merge gate lets a rework of only `test:` commits through with no new review, so a test change nobody had read could have merged. A rule that a brief states and the script contradicts is a rule nothing enforces.

A judgement call can also ask for a review alone. A PR that only needed reviewing used to get a worker first, told there was nothing to change. Both answers count towards the limit of two reviews in a run, and a third is still the lead's.

A delivery that stopped before it ran, as when `gc-factory` refuses to merge from a checkout of this repo, now reaches the judgement call as a stop with its message, not as a PR ready for delivery, and the brief sends it to the lead. The release review lists the script and its tests under the merge gate, because the script decides which steps a task skips.

The action is an addition within [decision record 0063](decisions/0063-a-batch-runs-as-a-workflow-script.md), point 2; the rule is its point 6.
