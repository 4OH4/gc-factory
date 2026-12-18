## 2026-12-18: batch 15's review notes on the gate, before the 0.5.0 release

The merge gate lets a rework skip a second review when every commit since the review is a `test:` commit and the diff only adds lines to test files. PR #297's review found three small ways past that check, and the owner asked for batch 15's notes to be fixed before the 0.5.0 release, which the exit batch runs on. Task 300 tightens the check in each place:

- An early `return` added to an existing test passed when the same rework also added a nested function above it, because the check took the nearest indented `def` without noticing that the code had stepped back out of it. The check now follows the block the `return` sits in, so only the function that encloses it counts.
- `self.skipTest(...)`, `raise SkipTest` and `pytest.exit(...)` switch a test off as a `pytest.skip` does, and now fail the route. The test change report (`gc-factory tier tests`) uses the same pattern, so it lists them too.
- The check compared only removed lines with GitHub's count, so a patch cut short would have hidden the added lines past the cut. It now also compares the added lines, and a mismatch sends the rework to a second review. GitHub isn't known to cut a patch; register entry GH-18 now states the assumption.

Five notes were left out, each for its reason:

- The test patterns also match tools such as `tests/release_review.py`: the route only adds lines, the release review lists that file first, and narrowing the patterns would change every PR's size count.
- A new test that reuses an existing test's name replaces it: a line check can't see the rest of the file, so [decision record 0061](decisions/0061-a-rework-skips-a-second-review-only-when-it-is-test-commits.md) lists it for the reviewer.
- A chain costs the owner one merge per task: the owner accepted that by merging PR #295, and `docs/DEFERRED_WORK.md` records the alternative.
- The PR template's "for a chain" comments apply only to a chain, which no brief now produces, so they are revisited with the deferred chain row.
- This repo's `docs/AUTOMATION.md` §11 is brought up by the upgrade PR after the release.

The same task brought `docs/phases/phase-5.md` and `docs/PROJECT_PLAN.md` up to date with what has merged, and corrected the leftover-refs entry of 2026-12-17, which credited task 286 with a rule that came from task 271.
