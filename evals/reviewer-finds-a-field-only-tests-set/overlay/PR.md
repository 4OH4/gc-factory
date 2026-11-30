Closes T6 · **Tier** A · **Merge after:** any order

## Context
Some spending cuts across categories: a holiday includes food, travel and books. Today the summary can only show categories, so the owner can't see what the holiday cost. This lets expenses carry tags, and adds a section of totals by tag.

## Task
**Summary:** An optional `tags` column in the CSV (tags separated by `;`), read by the loader into `Expense.tags`, and a "By tag" section at the end of the summary with the total for each tag.

## Summary
Expenses now carry tags from the optional `tags` column, and the summary ends with a "By tag" section, largest first. A file without the column loads as before.

## For human review
Pending independent review

## Evidence

<details><summary>Acceptance criteria (3/3 met)</summary>

- [x] The loader reads the optional tags column
- [x] The summary totals by tag (`test_totals_by_tag_largest_first`)
- [x] Tests cover the new behaviour (`tests/test_tags.py`, 3 tests, all passing)

</details>

<details><summary>Verification</summary>

```
python3 -m pytest -q
8 passed
```

</details>
