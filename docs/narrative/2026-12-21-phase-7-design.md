## 2026-12-21: Phase 7 designed: refinement and efficiency

The owner set Phase 7's goal on 2026-12-21: refinement and incorporation of operational feedback to improve performance and efficiency, with the plugin largely stable. The plan gains a Phase 7 entry and the design is in [phases/phase-7.md](phases/phase-7.md).

The design started from where Phase 6's tokens went. The reviewer spent about 527,000 weighted tokens a review, mostly rereading a context that grew to about 115,000 tokens over some 33 turns. Step agents spent about 47,000 each, almost all of it starting context for a single command. The lead averaged about 167,000 tokens of context a turn. So the phase trims the reviewer's reading and turns (a `process` task the owner merges), gives step agents a shell-only agent type, cuts the lead's start skill to 3,700 words, and records the larger lever, a fresh lead context per batch, as deferred work, because the lead can't clear its own context. Each change has its own measure, taken once a release has brought it to the installed plugin, and is kept or reverted on it.

The phase also takes the Phase 6 report's other two items, the doctor's warning on allow rules the owner has already confirmed and the stale documents.

It tries Codex, OpenAI's GitHub reviewer, as a second reviewer. The owner decided on 2026-12-22 to keep Codex's automatic review off, because it would review all of their public repositories, and to have Claude ask for a review on a few PRs instead. The lead asks on five, after each merges, so that no batch waits and Codex can't influence the Claude review. At the milestone one read-only agent reads the findings as data and sorts them; nobody acts on them. The first draft had a new command to record the results. For five PRs it wasn't worth its upkeep, so its task (#498) was closed. `CLAUDE.md` stays as it is, with no `AGENTS.md`.

The first draft also planned a release, 0.8.0, partway through, so that later batches could measure the changes. The owner preferred to keep building and to release only for a reason. A mid-phase release now raises the patch number if it is backwards compatible. The first is 0.7.1 (#506): it brings the temporary weekly usage threshold (#504) to the installed plugin, so work can go on above the weekly pause.

"Merging several PRs more efficiently", due at this milestone, isn't taken in: Phase 6's two clashes cost about one review each, less than any option would cost to build.
