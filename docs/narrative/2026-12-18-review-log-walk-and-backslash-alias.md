## 2026-12-18: review patterns from PRs #322 and #323

`docs/REVIEW.md` gains one line from PR #322: a rule that walks a log while a condition holds needs a test where the condition breaks and later holds again, such as a commit followed by a reset back, or "stop at the first break" and "skip the breaks" pass the same tests. The line about matching an alias in every syntax also names a list continued with a backslash, which PR #323 found. Both are wording only, so a later docs change can reword or remove them.
