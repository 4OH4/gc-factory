## 2026-12-22: The reviewer reads by section and takes fewer turns

The independent reviewer is the factory's largest single cost: in Phase 6 it used about 43% of all agents' tokens. Each review cost about 527,200 tokens, weighted by price relative to fresh input (lower is better). More than half of that was the reviewer rereading its own context, because everything it has read is read again on each later turn, and a review took about 33 turns.

So the reviewer's brief now cuts reading and turns, and keeps every check:

- It reads the sections of `docs/REVIEW.md`, the plan and the architecture that the change touches, not the whole documents. Its review comment names the `docs/REVIEW.md` sections it read, so that a wrongly skipped one can be seen.
- It sends calls that don't depend on each other together, and sets up the scratch copies for the red check and the mutation spot-check in three messages.
- When a PR changes no code, no tests and nothing that decides how tests run, it marks those checks and the test change report as not applicable, with the reason, and skips their set-up.
- It writes only its own section of the PR body, instead of retyping the body.

The target is at most 420,000 weighted tokens a review, measured over the reviews run after the owner installs a release with this change. The risk is a missed failure pattern in a section the reviewer didn't open. The alternative, a cheaper model or fewer reviews, would have weakened the review itself, which is the acceptance gate (`docs/decisions/0002-independent-review-is-the-acceptance-gate.md`).
