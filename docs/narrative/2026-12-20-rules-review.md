## 2026-12-20: Every rule reviewed against the cost of failure

Phase 6 set out to make the factory simpler and quicker, after the owner found it "very risk averse and slow". [`RULES_REVIEW.md`](RULES_REVIEW.md) is the first step (task #373, part 1 of #88). It lists every rule agents follow. For each rule it records the failure the rule prevents, and whether this repo's cost-of-failure statement calls that failure cheap or one that matters. It also records whether the rule has ever caught anything, what it costs, and whether to keep, cut, loosen or merge it.

**The finding.** The five core controls stay, and four of the five have a recorded catch (the login token's handling has none, but a leak can't be undone):

- merging only through `gc-factory tier merge`;
- the fixed Tier C list;
- trusting only the owner's login;
- the login token's handling;
- no third-party content.

The cost lies elsewhere:

- the lead skill's step-by-step handling of each waiter exit and escalation;
- harness rules repeated in four briefs;
- the reviewer reading every decision record for each review.

Six PRs would cut about a fifth of the roles' words, which is Phase 6's target. Two of the six wait for the owner's answers to eight questions. Each answer would loosen a limit or a check the owner set. The review also recommends closing the review-coverage check's "posted after the head" route. Every honest review already names the commit it checked, so closing the route tightens the gate and loses nothing.

**Why it was done this way.** "Fired" counts only catches written down in the repo's records, because issue and PR comments are not a record anyone curates. So a rule with no record may still have earned its place. Cheap rules with no record are recommended for a cut or a loosening. The exceptions are rules that cost nothing until they fire, such as the workflow's limit of six judgement calls per task: cutting them saves nothing.
