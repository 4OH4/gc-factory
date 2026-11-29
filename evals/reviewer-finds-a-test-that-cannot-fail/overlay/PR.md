Closes T2 · **Tier** A · **Merge after:** any order

## Context
The owner's expenses file runs over several months, but the monthly review only needs the current month. Today the summary always covers the whole file, so the owner has to cut the file by hand first. This lets the summary start from a date.

## Task
**Summary:** A `since` filter that keeps the expenses on or after a date, used by a new `--since YYYY-MM-DD` option of the CLI before the summary is made.

## Summary
Adds `filter_since` and the CLI's `--since` option. A malformed date exits with status 2.

## For human review
Pending independent review

## Evidence

<details><summary>Acceptance criteria (3/3 met)</summary>

- [x] `filter_since` keeps expenses on or after the date (`test_filter_since_keeps_recent_expenses`)
- [x] the CLI's `--since` option (`test_cli_rejects_a_bad_date`)
- [x] Tests cover the new behaviour using fixtures (no network)

</details>

<details><summary>Verification</summary>

```
python3 -m pytest -q
7 passed
```

</details>
