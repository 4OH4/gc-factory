# What failure looks like here

Failure patterns for the plugin's own code and briefs, taken from real defects in the factory while it ran on its first project (see [the case study](case-studies/news-bot.md)) and from building this repo. Read this before changing a script, a brief or a skill. When a review finds a new kind of defect, add a line here, naming the PR that showed it.

The project template's seed (`templates/docs/REVIEW.md`) carries the general patterns; this file keeps the ones about the factory's own machinery.

## Rules that classify changes

- A rule must match the whole class of change, not one example path or line. Each tool takes the nearest configuration file, so a rule for one config file must cover every folder; a one-line IAM change shows its risk only through the lines around it. Ask what else does the same job under another name or in another place.
- A new item in a first-match list must be checked against the items above it, because one of them may already match.
- A pattern rule must say how it matches: by file name in any folder, or by whole path. In this repo, a pattern without `/` matches the name; with `/`, the whole path (`config.matches`).
- Changing a default list means checking every shipped copy of it, such as an active key in the config template or a test fixture, because a list set in config replaces the default rather than adding to it (PR #48).
- A rule that moves from code into config must still be judged by the default branch's copy, or a branch can loosen the rules it is judged by.
- The same holds when a check moves from an owner-held document into a test: its list of exemptions (`ALLOWED_FILES` in PR #228's proposed `tests/test_source_names.py`, closed unmerged) would move to a plain Tier A file that a PR could change together with the content it judges, so one PR could then add a forbidden name and exempt its own file. Make that file Tier C, or have the check read its list from the default branch (PR #228).
- A setting described as read the way the merge gate reads it must be read that way where it takes effect, not only where it is reported: the lead resumed on `gc-factory usage`'s read of the working tree, while only the milestone report used `config get --gate` (PR #86).
- A read meant to come from the default branch must take the branch's name from somewhere a branch can't change (GitHub's `default_branch`), not from the working tree's config, which the branch controls (PR #72).
- Letting agents merge a CI workflow lets them use every repository secret and the token's write permissions, not only the checks it runs, so a workflow change can merge or push around the merge gate. Keep workflows Tier C in any rule that releases files to agents (PR #87).
- A released file name doesn't release a folder that stays Tier C: a check-file name inside a kept folder, such as `.github/workflows/eslint.config.yml`, stays Tier C, and a test pins it (PR #87).

## Designs and reports

- A design built on a tool's reference carries over the tool's hard limits, so check each limit the reference states before planning on it (for example, a workflow script has no shell access) (PR #13).
- Moving where the project keeps something (its tasks, the Phase Log) moves everything kept there, including the files the installer writes only for the new place, such as the issue forms (PR #35).
- A file the installer renders must be rendered when it is added by hand, not copied: a copied issue form keeps its unfilled Area placeholder as a dropdown option, which GitHub rejects (PR #35).
- An installer that keeps a file the project already has must not write config that assumes its own copy was installed, such as required check names for a workflow it didn't write (PR #74).
- A rule that works out a file's purpose from where it sits, such as 'any workflow is CI', must be checked against files in that place that serve another purpose, such as a release, CodeQL or docs workflow (PR #164).
- A statement of what a control closes is checked against every route it names: protection with no bypass was said to close the routes past the deny rules, which include merges through the API, and a ruleset with 0 approvals allows those (PR #206).
- A check on a protection judges every field that decides what it protects, including its target (for a ruleset, whether it applies to branches or tags), not only its settings: a ruleset whose target was `tag`, not `branch`, passed `doctor` with every rule in place (PR #160).
- A pattern taken from a review is written from the review, not from a summary of it, because paraphrase drifts: one example described a ruleset on the wrong branch where the defect was a ruleset with the wrong target (PR #227).
- A design that gives a task's merge to the owner through `needs-human` is checked against the task's live labels, and the label stays until its PR merges: removing it once the question was answered dropped PR #150 from Tier C to Tier B (batch 32).
- A change that relies on a Claude Code, GitHub or Anthropic-account behaviour with no entry in `docs/DEPENDENCY_ASSUMPTIONS.md`, or that changes such reliance without updating the entry, leaves the next surprise unrecorded. Ask for the entry, and for a `# relies on <ID>` comment in any script that depends on it; briefs and skills get none.
- A new phase heading in the plan must be one the scripts parse: check what `gc-factory phase` prints once the phase before it is marked done, and that the milestone and Phase Log names match. A phase the lead will run also needs its design file, or lead-start sends it to the architect again (PR #112).
- A check written to confirm a register entry must be one that would fail if the entry were wrong: a check that passes under both readings confirms nothing (PR #177).
- Two PRs in one batch can take the same next-free decision-record number, because each looks only at `main`: check the number against open PRs as well (PRs #122 and #123 both took 0043).
- A design's list of the PRs the owner must merge comes from the tier rules, task by task: every `needs-human` task, and every task whose scope touches a fixed Tier C name, which matches in any folder (`templates/CLAUDE.md` is Tier C), or a human-owned document such as `docs/PROJECT_CONCEPT.md`. A list written from memory missed four, which makes the owner a bottleneck nobody planned for (PR #112).
- When a rework changes a figure in a report, search the report, its PR body and the documents it updates for every other place the figure appears: a worktree count was corrected under "Risks" and left stale in the process-review table (PR #80).
- Anything a current-state document says about another part of the repo (a count, a register entry, a status) is checked again after rebasing, because a PR that merged first may have changed it: a count in a milestone report went stale after a late merge (PR #80), and register entry CC-01 in PR #155 was stale once PR #156 merged (PRs #155 and #156).
- A current-state document that records a decision about work not yet merged names the PR or task that brings it, so a reader can tell what is true now from what is planned (PR #153).
- Relative links in a file that will be moved or folded into another file break at the new home: the narrative fold (`scripts/gc_factory/narrative.py`) copies entries from `docs/narrative/` into `docs/PROJECT_NARRATIVE.md`, one folder up, and rewrites no links. Write links that work where the text ends up (PR #155).
- A current-state document that describes how a script reports something is checked against that script's code, not against what the task expected: a template header and `docs/CONFIGURATION.md` said a timed-out nightly run "fails like any other", while the script reports it as didn't finish (PR #187).
- A pattern drawn from a PR that closed unmerged names its files and checks as proposed, not present, or the next agent looks for them (PR #247).
- When an epic joins a design, its "Cost of failure" section (the high-risk list and any claim that the statement holds) is checked against each new task's `**Risk:**` line and against what the epic changes (PR #275, first review).
- A rework that shortens a line in a box-drawing graph moves its connector: check the corners still meet (PR #275, second review).

## Gates

- A PR that changes a task's status without finishing it must not close that task, because the merge marks every task it closes as done; it closes a housekeeping task instead (PR #12).
- A gate rule stricter than GitHub's own handling of a state (such as a `skipped` check, which GitHub treats as passing) needs a test for that state and documentation of how a project avoids it (PR #15).
- A template the plugin ships must pass the plugin's own gate. For a shipped workflow, check every event it listens to and where its check result lands: a `skipped` or failing run reported on a PR's head commit blocks that PR at the gate, though nothing in the PR caused it (PR #44). It must also pass once the project follows the plugin's own setup steps: a CI template pinned to one Python version failed after `uv init` chose a newer one (PR #74).
- A regex that reads one line must not use `\W` or `\s`, which match a newline: an empty field takes its text from the next line, and an empty `Reason:` passes. Use `[^\w\n]` and `[^\S\n]`.
- Placeholders (`n/a`, `none`, `tbd`) must not satisfy a required field.
- A parser for a free-text field that agents write (a PR header's "Merge after") is tested against the field's real forms in past PRs, not only the template's: `merge_after` misread 6 of 32 real headers (PR #63).
- A rule that refuses a PR over a word refuses only where the word means what the rule is about, and the refusal quotes the text it refused: a bare "skipped" anywhere on the `Checks done:` line, and "Merge after" task numbers read as PRs, held PRs without saying why (PR #125). Narrowing such a rule lists what the old rule refused, and keeps refusing each case the task doesn't name: narrowing "skipped" first let "mutation spot-check skipped" through (PR #125). Say what keeps the word apart from the name (a comma, a parenthesis, a number), not which words may join them, because that list never ends: a list of joining words let "mutation was deliberately skipped" through (PR #125).
- A script that reads a trailer looks in the trailer paragraphs at the end of the message, not only the last: agents set the attribution line off with a blank line, which hid the trailer above it (PRs #178 and #180). Text inside the body that looks like a trailer still doesn't count.
- A count that subtracts one commit's lines from a PR's net diff hides later edits to the same lines; count what changed after that commit instead (PR #150).
- A rule that changes which commit comes first in a PR is checked against every script that reads a PR's leading commits, such as `tier tests`'s `test_author_commits` (batch 32, PR #150).
- A count that drops only once a later step confirms it (a reviewer's `Formatting only:` line) must not be refused by an earlier step that reads the unconfirmed count, or the confirming step never runs (PR #150).
- Every reason the merge gate holds a PR in the queue must show in `gc-factory tier queue` as a `!` note, or the agent sent to rework the PR has nothing to fix (PR #157).
- A comparison of patches as text (`git range-diff`, `patch-id`) can't see a binary file's content, a text file marked `-diff`, a file whose `textconv` driver is lossy, or the mode of a file the commit creates (a symlink or an executable bit in place of a regular file): each pairs as unchanged (`=`), so a check built on it said a rebase was clean after the content changed (PR #234).
- A gate check whose exemption is a marker agents write (a **Resolved** line naming the head) holds only as far as the brief that writes the marker: check whether the brief's routine output already satisfies the exemption (PR #254).
- A new CI check counts only if the merge gate reads it.
- An exemption that needs both sides of a word (a backtick on each side) can't be written as two negative lookarounds. Remove the whole exempt form first, then search what is left.
- Moving a section of a template changes where a parser finds its end: test with the real template's shape, not a shortened body.
- An access check must compare the author's login with the configured owner, never the account type, which is `User` for every person.
- A rule with no enforcement will be passed. If a limit matters, a script or a gate checks it.
- A permission rule must be checked against how the installed Claude Code reads it: a rule ending `:*` matches only at a word boundary, so `Bash(git push origin task-:*)` never matches `git push origin task-31-x` (PR #49).
- A deny rule matches a command's text, so it can't stop an allowed command that runs another command (`git rebase -x`, `git fetch --upload-pack=`, a test or script the agent writes): before relying on a deny rule, list the allowed commands that take a command to run, and record what gets past (PR #49).
- A review point placed at a release must cover everything the update installs: with the version raised, the update installs the marketplace's head (CC-13), so a commit merged between the release and the update reaches projects unreviewed (PR #280).

## Agent briefs and skills

- A command in a brief must be checked under the isolation that agent runs with: isolated agents are refused git commands aimed at another worktree, by `git -C` or by `cd`, and compound commands the harness can't verify. It must also match the settings snippet's allow list: a command the list doesn't allow is refused in unattended runs, so the brief's fallback becomes its normal path (PR #50).
- When a change narrows what agents may run, search `templates/CLAUDE.md`, this repo's `CLAUDE.md` and the evaluation fixture for advice to run the removed commands, as well as the briefs and skills: the `gh api` reading advice outlived PR #49 in both `CLAUDE.md` files (PR #51).
- A brief must call scripts by command name (`gc-factory tier`), not path: plugin variables are not set in the agents' shell.
- A step that reads something later must name where it is stored, because agent reports and lead sessions don't persist.
- A promise to record something is not a record: the step that promises it writes it.
- A brief must stay complete by itself. If a rule moves, every brief that needs it carries it. The one exception is text a `gc-factory` command prints at the moment it applies, when the brief names the command at that step (decision record 0043).
- A step meant to run at a set point (a milestone, the start of a session) goes in the skill or brief that runs at that point, because nothing reads a document about the step at that moment (PR #155).
- A PR that raises a count from `uv run python tests/word_counts.py` (also in the CI `lint` log) says why in its description, and why the text couldn't go in config, a command or a rarely run skill. The reviewer runs the script and asks when it doesn't.
- A brief's or skill's description of what a command does in a case covers everything it changes in that case: the doctor skill said `upgrade` only adds missing documents, though it also rewrites the method and the `CLAUDE.md` sections (PR #163).
- A trim to fit the size limit can drop behaviour the PR text still claims: diff the trim commit against the one before it (PR #213, which lost an encoding guard and a test).
- A change split across PRs must leave the default branch coherent after each merge: cut it by rule, not by file type, and check the route to Ready and Done (PR #14).
- Text that orders one PR against another ("Merge after", "run after") is checked against that PR's state when the PR is opened, because the other PR may have merged or closed since the text was drafted (PR #16).
- When a rework changes a task's fields (its dependencies, risk or size), check the task's free text for sentences that now contradict them (PR #16).
- Moving a step earlier in a brief, such as pushing the branch before the work, changes what every stop or abandon path leaves behind: check each exit path (PR #19).
- A rule that forbids some text must be checked against every step that copies text in word for word from elsewhere, because the source may hold that text (PR #21).
- When a step changes in a brief, search the method template for every paragraph that describes that agent's step, not only the sections the task names (PR #37).
- When an edit removes a step or a reference from a document meant to stand alone, search the rest of it for passages that depend on what went: a guide kept "the comparison" and "the first project's case study" after the only link to them was cut (PR #93).
- When a command takes over a comment an agent used to write (the Delivery review), search the briefs and the method for every rule about what goes in that comment: the command's fixed form silently drops them (PR #251).
- A comment an agent posts as the owner's account needs an agent heading, or the waiter and the lead read it as the owner's (PR #251, second review).
- A rule that a brief states but the script's routing contradicts has no enforcement: when a brief narrows what a script accepts, change the script or record why not (PR #281).

## Scripts

- A script that reads a credential must never print or save it, and must fail open (work continues) when it can't read it.
- Network calls must have timeouts, so a session can't hang.
- A script that tidies must never delete uncommitted or unmerged work; it lists it instead.
- A file shared by parallel agents is written atomically.
- A value read from the working tree before a step that updates it (a pull, a rebase, a checkout) is stale after that step: read it again afterwards, or read it from the default branch (PR #147).
- A config key refused once it is removed also stops the upgrade command that would fix the config, so the error names the key as removed and says how to fix it (PR #15).
- Before an upgrade PR for this repo's own config, check the open PRs that remove or refuse a config key: if one merges first, the updated plugin refuses the config the upgrade PR leaves (PRs #59 and #61).
- A key added to this repo's own config breaks the installed plugin, which refuses keys it doesn't know, in every worktree on that branch (the reviewer's included) and on `main` until the owner updates it. The key goes in its own PR, after the update (PR #72).
- A fail-open read that catches `Exception` misses `sys.exit`, which `gh.run` raises on a timeout or a missing `gh`: catch `SystemExit` as well, or the fallback never runs (PR #86).
- Output a script decodes as UTF-8 may hold other bytes: `git log --raw -z` prints file names raw, and a strict decode of a Latin-1 name raises `UnicodeDecodeError`, a `ValueError`, which a fail-closed `except (OSError, subprocess.SubprocessError)` misses, so `tier queue` and `board show` would stop with a traceback (PR #234, third review).
- A fallback for "the default branch has no such file" must not also catch "the default branch couldn't be read" (a failed fetch, a single-branch clone with no remote ref), or the working tree's copy decides. Establish "no file" positively, and stop otherwise (PR #72).
- A command that runs its steps in a new process session must stop them on every signal that ends the command, in every mode, or they outlive it and keep any lock they hold (PR #170).
- A signal handler that raises can land inside library code that holds a lock, such as `Popen.wait`'s `_waitpid_lock`, and a later call that takes the same lock then waits for ever (one `pytest` run in 8 hung). Have the handler set a flag and the wait loop check it in short slices (PR #244).
- A flag a signal handler sets is checked after the last point where the signal can change the outcome, not only before each wait slice. Otherwise a signal that lands as the work finishes is lost or reported as that work's own result: a step killed with the process tree was classified `failed`, not as interrupted (PR #244, second review).
- A private helper added to a module that another PR also changed can share a name with one the other PR added, and Python keeps the later definition. GitHub shows the merge as clean, but `tier classify` on a local ref raised `TypeError` because the two `_git_out` helpers took different arguments. After rebasing onto a branch that changed the same module, look for duplicate top-level names and run the tests on the merged result. `ruff check` does not catch it: with this repo's settings it flags a redefined function (F811) only when the name has no leading underscore, and both helpers were private (PRs #234 and #239).
- A check that decides by the wording of a message (a warning's text) stops working silently when the message is reworded: decide from the value the message reports (PR #213, first review).
- A formatter can change text a module prints: `ruff format` strips an indent shared by every line of a docstring after the first, so a `--help` built from `__doc__` loses its layout (PR #67).
- A read of the default branch ignores replace refs, and a git flag that turns a feature off may also need the matching `-c` setting for older versions of git (PR #82).
- A status worked out from GitHub counts only what the owner's account made (its issues and PRs), because on a public repo anyone can open a PR whose body says `Closes #12`, and a status that counts it changes what agents pick up (PR #17).
- A path put into a shell command is quoted with `shlex.quote` and never placed inside other quotes, where its single quotes become part of the path (`owner_command`, PR #178). The suite's `tmp_path` puts a backslash in a parent folder's name, and a backslash and a space in its own, so an unquoted path fails on any machine; a single folder named `back\slash and space` caught only 8 of 13 on CI. A test folder meant to catch unquoted paths needs the special characters in a parent folder too, because splitting at a space leaves a first word whose parent may exist (PR #178).
- An API field documented as reflecting current state, such as a workflow run's `pull_requests` (open PRs only), undercounts when it is used as a historical record: the Actions-minutes estimate saw 1.5 runs per PR where grouping by branch gave 2.0 (PR #181).
- An option whose real values start with `-` can't be passed to argparse as `--opt value`: every Claude Code transcript folder name starts with `-`, so `--folder -home-...` exited 2 while `--folder=-home-...` worked. Test options with values shaped like the real ones; the tests had used `proj` (PR #235).
- A price weighting must cover every price class the data reports: the token script weighed all cache writes at 1.25 times fresh input, but the lead's writes were all one-hour (`usage.cache_creation.ephemeral_1h_input_tokens`), which cost 2 times, so the orchestration figure was about 6% low (PR #235).
- A dedupe key for a condition that can recur includes what makes a new occurrence new, such as the head commit or the time it entered the stage. The waiter's `stalled:<PR>:<stage>:<n>` keys, kept for 7 days, left a PR that left a stage and came back to it silent (PR #236).
- A local stand-in for a GitHub API field matches the field's shape, not git's: GitHub's `files[].patch` starts at the first `@@` hunk, while `git diff` adds `diff --git`, `---` and `+++` lines that a line-by-line parser reads as changes. A `pyproject.toml` that opens with `[tool.ruff]` and only bumped `version` classified as Tier C locally and Tier B from GitHub, and the test built its expected result from the same headed patch (PR #239).
- Two runs of a command in one checkout share every file git rewrites on each command (`FETCH_HEAD`, `ORIG_HEAD`): read what you fetched from a ref of your own, fetched with a forced refspec (`+`) so that a rebased branch still updates it (PR #188).
- A path-limited `git log --first-parent A..B -- <paths>` leaves out a merge whose first parent is an ancestor of A but not A itself (seemingly judged against its other parent). That happens when A is off the main line, such as a commit inside a release branch. To find which main-line commits touched some paths, list the commits with `--diff-merges=first-parent --name-only -z --no-renames` and no pathspec, and filter the names. Without `--no-renames`, a PR that moves an area's file out of its area shows only the new path and drops out of the area's list; without `-z`, a PR changing several files is missed (PR #273, third and fourth reviews).
- To find the last release from the history of one file (the manifest's version change), follow the main line only: a version change inside a PR branch or a release branch is not a release until its merge reaches the main line, and for a release merge the starting point is the bump inside it (PR #273, second review).
- A check added to a command's entry point (`main`) misses every in-process caller of the function it guards: search for direct calls (`workflow.py` calls `deliver.deliver`) (PR #278).
- A summary of git history written for a reviewer reads diffs through the repository's own `.gitattributes`: `-diff` turns a patch into "Binary files differ" and hides a change from the release report. Pass `--text --no-textconv --no-ext-diff` to `git diff`, and show any change to `.gitattributes` itself (PR #273, fifth review).

## Tests that can fail

- A test or check for unfilled template placeholders uses the installer's own pattern (`setup.PLACEHOLDER_RE`), because a shipped workflow legitimately contains `${{ ... }}` expressions (PR #180).
- A test must fail when the behaviour it covers is broken. Break the code and watch it fail.
- A test for a guard must reach the guard's line.
- A test of a rule must use the real input that showed the defect, not a tidied-up copy.
- A case-insensitive comparison needs a test where the configured value, not only the input, differs in case (PR #45).
- A test that needs a git checkout makes its own (`support.make_repo`) and runs from it: reviewers run the suite in a copy made with `git archive`, which has no `.git` (PR #276).
- When a value changes type, such as a phase number becoming a string, test every comparison it takes part in with values whose text order and number order differ (9 and 10), or a comparison left on the raw value passes every test (PR #116).
- A test that forbids a value, such as a pinned `python-version` in a shipped workflow, must also assert that what it reads is there (the setup step), or it passes once the step is renamed or removed (PR #74).
- When a feature is removed, a test that forbids its old text must cover every form the removal takes out, not only the feature's name, and tests in the feature's test file that cover code which stays move to another file rather than going with it (PR #51).
- A guard test's pattern needs tests of its own, with text it must catch and text it must leave alone, or a form it misses passes unnoticed: the old-mode guard missed "mode-specific" (PR #60).
- Stubs must copy real side effects: a stub that skips a file the real command writes hides the defect that file would show.
- A fake of a helper must keep the helper's failure behaviour (`run(check=True)` exits): fake the lowest layer, such as `subprocess.run`, so the code's own error path runs (PR #148).
- A fake that raises to forbid a call proves nothing when the code under test catches `Exception` to fail open: the error is swallowed and the test passes whatever the code calls. Record the calls and assert on them instead (PR #154).
- A mutation spot-check is cheap: break the key line and confirm a test fails. Run it with `PYTHONDONTWRITEBYTECODE=1`, or in a fresh copy, because a stale `.pyc` file can run the unmutated code (batch 27 and PR #160).
- Test each shortfall from an otherwise compliant starting point, so each test fails for one reason only (PR #160).
- A rework commit re-runs every check in `CLAUDE.md`'s Checks before it is pushed: a comment added under the imports broke Ruff's import sorting after the review had passed the lint (PR #213).
- A rule that picks one item and falls back to another is tested where the two differ (PR #201, the nightly line's choice of run).
- A guard test that forbids a word must not spell that word in a file where another guard forbids it: a launcher test spelled the names PR #228's proposed name check (closed unmerged) would have banned, so whichever PR merged second would have left `main` with a failing test. Read the value from the test config (PR #232).
- A test that drives a polling loop sets a maximum number of polls. Otherwise a regression hangs the suite instead of failing it: breaking the stall bucket left a test looping for ever, at 1.2 GB of memory in 46 seconds (PR #236).
- A cap or count that exists to reach a later threshold needs a test of its last occurrence, not only of the first and of "no more after". With `STALL_REPORTS` lowered from 3 to 2, all 110 tests in the status, waiter and Phase Log files passed, though the third line, at 60 minutes, is the only wake after the 50-minute take-over threshold (PR #236).
- A test that sets up git state through a side effect that differs between git versions passes locally and fails on CI. A push by URL left `origin/main` stale on git 2.43 but updated it on CI's git. Set the state directly with `git update-ref` (PR #239, second review).
- A fixture that runs before every test and sets a module-level value hides that value's default from every test: a test of the default then can't fail. Restore the import-time value instead (PR #86).
- A new check inside a command that tests run whole (`doctor.run_checks`) must isolate every file outside the repo it reads: adding a `~/.claude` read made nine existing tests read the developer's real settings (PR #81).
- A marker that agents write in a task is parsed in every form past tasks use, including list items and indented lines, not only at the start of a line (PR #156).
- A git command that takes paths (`ls-tree`, `diff`, `log --`) reads them relative to the current folder: a script meant to run from anywhere in a checkout passes `--full-tree` or runs from the top folder, and a test runs it from a subfolder (PR #168).
- A test that polls `/proc` for a process's end treats every exiting state (`Z`, a zombie, and `X`, dead but not yet released) as ended, and a clean-up that signals a process it didn't start ignores `ProcessLookupError`: a process in state `X` is thought to still answer `kill(pid, 0)`, a cause reasoned but not reproduced (0 failures in 40 runs) (PR #249).
- Narrowing one condition of a gate expression can leave an older guard's only test unable to fail. After narrowing, break each guard again and check that a test fails (PR #261).
- `contextlib.redirect_stdout` captures only Python's own output: child processes still write to file descriptor 1. Redirect the descriptors, and give the fake a child that prints (PR #260).
- pytest's `capfd` can't show whether a command restores descriptor 1. Check that with a real process (PR #260).
- A check that a ref is safe to delete is tested against a ref made the way the scripts make it: a leftover written with `commit-tree` is never on a remote, so a test that uses a pushed commit tests a case that never arises. The ordinary restart case is the example (PR #276, first and second reviews).
- A test that reads `capfd.readouterr()` after a helper has already read it sees empty streams and cannot fail: have the helper return every stream it reads, and assert on those (PR #276, second review).
- A test harness that splits a command line at whitespace cannot test shell quoting: use a parser that honours quotes, such as `shlex.split` (PR #279).
- A reader of another tool's log takes the list of record types from the tool itself, not only from the samples at hand: runs.py missed the failed record because no local journal held one (PR #298).
