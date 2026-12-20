## 2026-12-20: the lead files a task before it opens any PR

In Phase 5 three PRs the lead opened itself (method upgrades #274 and #310, and #367) reached the owner with no independent review. The batch workflow, which runs every review, takes only items tied to a task, so a PR opened with no task never meets a reviewer or the delivery step.

The rule is now stated in each of its homes: the lead's list in `templates/docs/AUTOMATION.md` §5.1, step 4 of `skills/lead-start/SKILL.md`, and the `new documents` and `method version` rows of `skills/factory-doctor/SKILL.md`. Before the lead opens a PR itself, it files a task (or names an open one), the PR's header closes it, and the lead puts the PR into a run as an item `from: "needs-review"`. A method upgrade runs on a branch `task-<ID>-factory-upgrade` in place of the fixed `task-factory-upgrade`. The milestone report PR is the one exception: `/gc-factory:lead-milestone` starts its reviewer.

The text can't be a command's output, because no `gc-factory` command opens these PRs; the lead does it by hand. The target is 0 such unreviewed PRs in Phase 6, counted at the milestone.
