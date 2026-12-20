## 2026-12-15: The rule 7 name check stays a hand-run check

Rule 7 in `CLAUDE.md` keeps the source project's names out of this public repo except in a
few listed places, and `CLAUDE.md` "Checks" has a `grep` to run before each PR. The Phase 4B
milestone report found that delivery reviews had skipped that `grep` twice, and Phase 5's
first batch planned task #223 to turn it into a test, so CI would run it on every PR
(PR #228).

The owner dropped the task. A test run on every PR is more machinery than this risk needs,
and the owner accepts the risk that a name gets through when nobody runs the `grep`; the
acceptance is in the Phase 5 Phase Log (#215). PR #228 closed unmerged, #223 closed as not
planned, and the Phase 5 design and the plan no longer list it. The `grep` in `CLAUDE.md`
"Checks" stays the check.
