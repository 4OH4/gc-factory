# 0002: Independent review is the acceptance gate

- **Status:** Accepted
- **Date:** 2026-10-11
- **Related:** [0008](0008-test-first-by-a-separate-test-author.md), [0016](0016-cost-of-failure.md), [0017](0017-a-firm-review-limit.md); [case study: defects that passed their tests](../case-studies/news-bot.md#defects-that-passed-their-tests); [`agents/reviewer.md`](../../agents/reviewer.md)

## Context

From the start on 2026-10-11, each PR had a read-only reviewer. On 2026-10-31, when test-first development was added ([0008](0008-test-first-by-a-separate-test-author.md)), the question was whether passing tests could replace review. A proposal under consideration then used passing tests as its only gate ([0004](0004-reject-the-two-gear-factory-daemon.md)).

The evidence said no. On the first project, reviewers found more than 40 distinct defects in work that had already passed its tests. In one, a report section was always empty on real data, because only the unit tests set the field it read. Tests catch the cases somebody thought of; review looks for the ones nobody did.

## Decision

Every PR is reviewed by a fresh, read-only reviewer that sees only the PR and its task. Review is the acceptance gate, and test results are evidence for it, not a replacement. The reviewer:

- re-runs lint and the tests itself, rather than trusting the PR's claims;
- confirms that new tests fail against the code from before the change;
- breaks the key changed lines in a scratch copy and confirms a test fails (a mutation spot-check);
- reads the test change report, which lists deleted or loosened assertions and added skips;
- checks the PR against `docs/REVIEW.md`, the list of failure patterns from real defects.

The reviewer writes only the "For human review" section of the PR body. The merge gate refuses a PR without an independent review that states these checks were done.

Alternatives considered: a gate on passing tests alone, rejected because it misses the defects that mattered; and review by the agent that wrote the code, rejected because it shares the code's assumptions.

## Consequences

- Defects that tests can't see are caught before merge, and each new kind becomes a `docs/REVIEW.md` line.
- Each PR costs a reviewer on the stronger model, plus any rework rounds. The cost-of-failure statement ([0016](0016-cost-of-failure.md)) and the review limit ([0017](0017-a-firm-review-limit.md)) keep that cost in proportion.
