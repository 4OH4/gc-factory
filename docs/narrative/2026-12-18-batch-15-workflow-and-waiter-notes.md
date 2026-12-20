## 2026-12-18: Batch 15's notes on the batch workflow and the waiter

The reviews of the batch workflow and the waiter's `hung:` report (PRs #296 and #298) left small notes. This change closes them before the release whose first real use is the exit batch.

- A `hung:` line now says what to do: note it and start the waiter again on the first report, stop and restart the run on the second, and tell the owner when a run has no records. The lead's skill keeps only what the line cannot say (what it means, and the advice to raise `--hung-minutes` when merge checks are slow). This follows `CLAUDE.md` rule 4: instructions for a rare case belong in the command's output. The lead's start skill fell by well over 100 words.
- The delivery manager answers a pending, missing or doubled "For human review" section with `review`, not `second-review`, because only the reviewer writes that section.
- Tests now pin two routing lines in the batch workflow, two guards in the run-record reader and the `--hung-minutes` minimum.
- Register entry CC-25 now states what Claude Code's records are known to do, and records that an agent held on a usage limit looks hung.
