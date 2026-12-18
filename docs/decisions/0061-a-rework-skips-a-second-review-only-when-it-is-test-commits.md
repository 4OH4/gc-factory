# 0061: A rework skips a second review only when it is test commits

- **Status:** Accepted. Supersedes in part [0058](0058-the-gate-requires-a-review-of-the-head.md) (that the gate's review check accepts any later commits that aren't `feat`)
- **Date:** 2026-12-16
- **Related:** task #257; [0058](0058-the-gate-requires-a-review-of-the-head.md); task #229 (the batch workflow) and task #230 (the delivery manager's brief rewrite, which builds on this); tasks #272, #300, #304 and #311 (the check of the diff); [`scripts/gc_factory/tier.py`](../../scripts/gc_factory/tier.py) (`review_gap`, `rework_failure`, `more_than_added_tests`, `changes_lines_below`)

## Context

Since record 0058 the merge gate refuses a PR unless the latest "Independent review" covers its head commit. One way a review covers the head is the rework route: the review names an earlier commit, a **Resolved** line in "For human review" names the head, and no commit since is a `feat` commit. A `fix:`, `refactor:` or `docs:` rework could then merge without a second review, on the delivery manager's word that it changed no behaviour or only applied the reviewer's wording to a document that states no rule.

Once the batch workflow (task #229) runs delivery with no model in the loop, that word comes from a short judgement call, and the gate is the only fixed check left. A one-commit `fix:` with a **Resolved** line would pass it.

The lead put three options to the owner on 2026-12-16 (Phase Log, issue 215):

- (a) leave the route as it is;
- (b) allow it only for reworks whose commits are all test commits, judged by commit type;
- (c) also require a `**No second review:**` comment naming the head.

## Decision

The owner chose (b). `review_gap` accepts the rework route only when every commit after the reviewed one has a message that starts with a `test` type, with an optional scope or `!`: the pattern `^test(\([^)\n]*\))?!?:`, matched at the start of the whole message. A merge commit, a revert, a `tests:` or `testing:` prefix, a `fix:`, `docs:` or `refactor:` commit, or a message with text before the type, fails it. Any other commit needs a review that covers the head.

A commit type can be wrong, so the route also reads the diff, in one compare of the last reviewed commit the review names with the head (`rework_failure`; agreed by the owner on 2026-12-16 after PR #261's review). It holds only when every changed file matches the `[size] tests` patterns and the change only adds lines. A removed or changed line, a rename, a file with no patch, or any change to a file named `conftest.py`, whose hooks and settings change how every test in its folder is collected and run, fails it. So does any change to a file that defines how the checks run (a name in `[tiers] check_config_names`, such as `tests/pytest.ini`, `tests/pyproject.toml` or `tests/jest.config.js`), even one the tier rules treat as split or as test infrastructure, because one `addopts` line can deselect any test. So does an added line that switches a test off by itself: a skip, `xfail`, `live` or exit marker, `__test__`, a `del` of a test, `expectedFailure`, a collection hook or ignore list, an empty `parametrize` list on one line, or Jest's and Vitest's `xtest(`, `fit(`, `test.failing(`, `test.skipIf(` and `describe.runIf(` forms (`SKIP_RE`). The pattern is a list of known forms (`self.skipTest(...)`, `from pytest import skip` then `skip(...)`, `pytest.exit(...)`, `raise pytest.exit.Exception(...)`, `os._exit(...)` and `posix._exit(...)` among them), not a reading of what a name refers to, so a form it doesn't list is left to a second review. Because a later line can use an alias without the pattern seeing it, it also refuses the line that makes one: any `as` in an import of `pytest`, `_pytest`, `unittest`, `os`, `posix` or `sys` (`import unittest as u`), anything that names `_pytest` or `Skipped`, an exit imported under its own name (`from os import _exit`), and any call whose name starts `skip` (`u.skipIf(...)`). So does an added `return` or `yield` unless the `def` that encloses it in the same hunk is itself an added line. So does an added line that changes what the existing lines below it in its hunk mean (`changes_lines_below`): one less indented than the next existing line of code, which makes the existing lines the body of a new block such as `if False:` or `def helper():`; one that an existing line continues, through a trailing `\` or a JavaScript `if (...)` with no brace; one that ends in an open bracket (`{`, `(` or `[`, and outside Python `&&`, `||` or `=>`) when the next line of code is an existing one, such as a JavaScript `if (false) {`; a decorator whose next line of code no deeper than it is an existing one, such as `@lambda f: None` or a multi-line `@pytest.mark.parametrize(` over an existing test; and one that opens a string or comment (an odd number of `"""` or `'''`, or a `/*` outside Python) that no added line ends before the next existing line. That check looks ahead only as far as the end of the hunk, which GitHub ends three unchanged lines after the last added line, so it doesn't see an existing line further down. A trailing comment doesn't hide a continuation or an open bracket: the line is read as it is and cut at each place a comment may start (`#` in Python, `//` and `/*` elsewhere). So does a patch whose added lines don't match GitHub's count of them, as a patch cut short would not. A compare that can't be read, lists no files, or lists 300 or more (GitHub's cap) fails it too. The refusal, and a `!` note in `gc-factory tier queue`, name the file or the reason.

The other routes are unchanged: a review that names the head, one posted after the head commit, and a rebase with every commit unchanged. With no commits after the review, the review names the head, so the lead's "**Resolved** in <head>: accepted, <reason>" after a failed second review, which adds no commit, still passes.

The exemption from a second review for wording-only rework goes, because a `docs:` commit no longer passes the gate. The test-only exemption stays: the worker commits a rework that only adds tests as `test:` commits, apart from any other change.

Alternatives the owner weighed:

- *(a) Leave it.* Keeps reworks cheap, but leaves the gate taking a model's word for "no behaviour change" once the workflow runs delivery.
- *(c) Also require a `**No second review:**` comment naming the head.* Adds a statement the gate reads, but the statement is the same model's judgement written down; it narrows nothing on its own, and the comment has so far been an agent heading that no gate check reads.

## Consequences

- `gc-factory tier queue` shows a non-test rework at `needs-review`, and `gc-factory tier merge` and `gc-factory deliver` refuse it with `doesn't cover the head`, because both call `review_gap`.
- More reworks get a second review: every `fix:`, `refactor:` or `docs:` rework, including a reviewer's wording applied word for word. That costs a review per such rework, which the owner accepted for a gate that no longer rests on judgement.
- A rework that mixes tests with other changes in one commit needs a second review even if the other change is small, so workers keep test commits separate.
- A `test:` commit that changes source, or rewrites or removes a line of an existing test, needs a second review. Some harmless reworks do too, because the checks read lines, not code: a corrected typo in a test; a new JavaScript test that contains a `return`, because the check finds the enclosing function only in Python; a diff that GitHub aligns so that a new function's first line sits above the end of the function before it, which reads as a less-indented line over existing ones; a fixture string that contains a marker or an odd number of triple quotes; a `.skip(` method call on an object that isn't a test; an `import os.path as osp`, or any other `as` in an import of `pytest`, `_pytest`, `unittest`, `os`, `posix` or `sys`; a call such as `skip_header(`; a new decorator or bracket line that GitHub's diff aligns above existing lines; a Python `fit(...)` call, which reads as Jest's `fit(`; and a JavaScript glob string such as `"src/**/*.ts"`, whose `/*` reads as a comment.
- **What the gate still can't tell**, so only a second review catches it:
  - a test switched off by a name the line doesn't show: `getattr`, `globals()`, `setattr` or `monkeypatch` on a test or on the code under test, a name built from strings, or an alias made in a line the patch doesn't change;
  - an alias of a module other than `pytest`, `_pytest`, `unittest`, `os`, `posix` and `sys`, the only ones whose aliases the pattern refuses, such as a JavaScript `const { skip } = test` then `skip("a", ...)`;
  - a `parametrize` with an empty list written over several lines on a new test, which the one-line pattern doesn't see and the decorator check passes because the test below it is new;
  - a line that changes what the existing lines below it mean when the hunk's three lines of context don't reach the next line of code (an `if False:` at column 0 above blank lines or comments);
  - a new test, or a new module-level name, that reuses an existing test's name, which replaces the test (a check of lines can't see the rest of the file, and refusing every `test_cases = ...` at column 0 would refuse common parametrised data);
  - test infrastructure other than `conftest.py` that matches the test patterns (shared fixtures, fakes, a JavaScript setup file);
  - a JavaScript template literal (a backtick is common in Python strings, so counting them would refuse ordinary tests), JavaScript's automatic semicolon insertion, and a quote inside another string or a comment, which counting quotes can't tell from one that opens a string;
  - whether a new test proves anything.

  The batch workflow sends every rework after a review to a second review for these reasons, so this route passes only a rework that something else sends to delivery.
