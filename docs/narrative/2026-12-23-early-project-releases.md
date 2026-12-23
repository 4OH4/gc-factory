## 2026-12-23: Early-project tiers no longer block a release

A project that chose to release at each milestone got no release while early-project tiers were also on. The two settings are unrelated: one decides who merges changes to the check configuration, the other whether a milestone is published as a version. `gc-factory steps release` now follows `[release] at_milestone` alone. With milestone sign-off off, a release that waits for the owner doesn't hold up the next phase. See [decision record 0081](decisions/0081-early-project-tiers-do-not-block-a-release.md).
