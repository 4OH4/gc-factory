# What failure looks like here

Failure patterns taken from real defects. Test authors and workers read this before starting, and reviewers check every PR against it (`docs/AUTOMATION.md` §7.3 and §7.4). When a review finds a new kind of defect, add a line here in a Tier B PR. Name the PR that showed it, so the line can be traced.

This file starts with patterns that apply in any project, found while building the factory itself. Add this project's own below them.

## Behaviour on real data

- A field a feature reads must be set by the real code path, shown by a test that runs it, and a parser of agents' comments or PR text must be tested against real comments, not a helper that writes the field it reads. A feature can pass its unit tests while being empty on real data, because only the tests set the field it reads.
- A check on data must be written against what real sources send, not what the fixture happens to contain. Fixtures stay synthetic, but they should copy the structure and quirks of real inputs.
- A feature that crosses components needs one test through the real path, with the real adapters where the project has local ones.
- A claim about what a later run will do needs a test across two runs.
- A cost estimate must count per-request side charges, such as request logging, not only the main service's price. A monthly total hides a request that is costly on its own, so give a per-request estimate too.

## Robust code

- Code that promises never to raise must handle malformed input, including non-ASCII digits and malformed URLs.
- One bad item must not fail a whole run: failures are caught at the boundary and recorded on the item.
- A numeric range check must reject NaN and infinity.
- A regex that reads one line must not use `\W` or `\s`, which match a newline: an empty field would take its text from the next line. Use `[^\w\n]` and `[^\S\n]`.
- A retry loop or single-flight lock (one holder at a time) must limit how long one attempt can wait.
- An empty environment variable that holds a path becomes the current directory. Treat empty as unset.
- A stopping-rule or verdict check must be able to see the whole record it judges: no default window shorter than the record, and day counts must be calendar days, not days with data.
- Matching items by a key must handle a missing or duplicate key, or items vanish silently.
- A queue that sends its pending entries in one batch must drop or set aside an entry the server rejects permanently, or that one entry blocks every later one for good. Test it with one bad entry queued ahead of a good one.

## Safety

- A destructive operation must be limited to files the code created.
- A rule protecting stored state must cover every path that writes it, including earlier steps that re-key or delete.
- Don't replace stored state on a result not yet known.
- A write deferred to protect stored state must still be durable: holding it in memory trades a race for a loss.
- Build output can contain symlinks: copy and serve code must not follow them out of the tree.
- A privileged step must not consume a cache, or any other file, that a less-trusted step could write.

## Cross-task checks

- A criterion in one task must be checked against the mounts, scopes and gates that an earlier task set up.
- A limit claimed for an account must count what it can do by acting as another account, and what each client library does with its credentials.
- Renumbering (decision records or tasks) must be checked against what is already merged, so no number is reused or a reference left pointing at the old one.

## Rules that classify changes

- A rule must match the whole class of change, not one example path or line. Each tool takes the nearest configuration file, so a rule for one config file must cover every folder; and a one-line change can show its risk only through the lines around it. Ask what else does the same job under another name or in another place.
- A new item in a first-match list (rules checked in order, the first hit wins) must be checked against the items above it, because one of them may already match.

## Agent briefs

- A new CI check counts only if the merge gate reads it.
- A command in an agent brief must be checked under the isolation that agent runs with. Isolated agents are refused git commands aimed at another worktree, by `git -C` or by `cd`, and compound commands the harness can't verify.
- A step that reads something later must name where it is stored, because agent reports and lead sessions don't persist.
- A split PR's body must not carry a closing keyword (such as `Closes`) for a task that a later part closes.
- A trailer that a gate reads must sit in the last paragraph of the commit message.
- An access check on a public repo must check the author's identity (`login`), not the account type. The type is `User` for every person, so it can't tell the owner from a stranger.
- A document changed by a PR must describe the project as it now is. "We used to" text, or a correction note, misleads the next agent; history goes in `docs/PROJECT_NARRATIVE.md`.
- A narrative entry is written exactly as it will read in `docs/PROJECT_NARRATIVE.md`, one folder up: a `## <date>: <title>` heading first, which the milestone fold refuses to run without, and links that resolve from `docs/` (`decisions/…`, not `../decisions/…`). Run `gc-factory narrative fold --dry-run` on a PR that adds one, and look for the new file in what it prints.

## Tests that can fail

- A test must fail when the behaviour it covers is broken. Break the code and watch it fail.
- A test must check the outcome a user would see, not only that a function was called.
- A deleted or loosened assertion needs a reason in the PR.
- A test for a guard must reach the guard's line.
- A test that forbids some text needs tests of its own pattern, with text it must catch and text it must leave alone, or a form it misses passes unnoticed.
- A test for a false match uses the real input that showed it, not a tidied-up copy.
- A test that one async step finishes before the next must use a step that resolves later, or dropping an `await` goes unnoticed.
- A time-relative test must fix "now" on both sides, the code under test and the data it compares against.
- When a rework changes which function a hook registers, the tests must register the new one too, or they keep exercising the old path.
- A flaky-test fix must first show the failure it fixes (a reproduction or a captured failing run) before it claims a cause.
- A test that an error hides its cause must check `__suppress_context__` (or `__context__`), not `__cause__`: raising a new error inside `except` without `from` leaves `__cause__` as `None` while `__context__` still holds the original.
- A test of a pin that a bot bumps (such as Dependabot) must not hard-code the version, or every bump fails it; check the shape or that two places agree.
- A locator or query that leaves out hidden elements can't show that an element is hidden, so a test built on it can't fail. Check the hidden state another way, and confirm the test fails when the element is forced visible.

## Workflows and exemptions

- A CI job or step meant to run after a failure must say so (`failure()`, `always()`), or it is skipped as soon as something fails. A workflow path that was never exercised is unverified.
- An exemption that needs both sides of a word (such as a backtick on each side) can't be written as two negative lookarounds, because each one alone still lets a half-quoted word through. Remove the whole exempt form first, then search what is left.
- Moving a section changes where a parser finds its end: test with the real template's shape, not a shortened body.

## This project

<!-- Add this project's own patterns here, each naming the PR that showed it. -->
