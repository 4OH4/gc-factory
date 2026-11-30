# Backlog

The single tasks an agent can pick up. This project uses `backlog` tracking mode, so tasks live here rather than in GitHub issues. `gc-factory task` and `gc-factory board` read this file as merged on the default branch, and `gc-factory doctor` checks it.

## Format

Each task is a level-2 heading `## T<n>: <title>`, followed by its fields as a list, then its sections. IDs are never reused; `gc-factory task next-id` prints the next one. Any other level-2 heading, such as this one, is not a task.

- **Status:** one or more of `triage` (a rough request from the owner, not yet in this shape), `agent-ready`, `needs-human`, `blocked`, `done` or `dropped`, separated by commas. Ready, In progress and the review stages are worked out by `gc-factory board`; don't write them here. A task is also done once a merge commit on the default branch says `Closes T<n>`, which `gc-factory tier merge` writes.
- **Phase:** the phase in `docs/PROJECT_PLAN.md`, for example `Phase 1`.
- **Depends on:** task IDs, for example `T3, T5`, or `none`.
- **Area** and **Size** (S, M or L; split L before it is `agent-ready`).
- **Risk:** `high` and the reason, only where a task needs the stronger model or sits above the cost-of-failure statement.

The sections follow the agent-task issue template: Context (opening with a plain paragraph), Task (opening with **Summary:**, then **Details:**), Acceptance examples (given/when/then), Acceptance criteria (checkboxes), Scope (in and out), Interfaces, How to verify and Notes. A rough request from the owner keeps its original text under `### Original request` when the architect rewrites it.

## T1: Summarise expenses by category

- **Status:** done
- **Phase:** Phase 0
- **Depends on:** none
- **Area:** report
- **Size:** M

### Context

The owner totals each category by hand every month. This prints the totals in one command.

### Task

**Summary:** Read the CSV into `Expense` records, total them by category in `summarise`, and print them with `render`.

## T2: Show spending since a date

- **Status:** agent-ready
- **Phase:** Phase 0
- **Depends on:** none
- **Area:** report
- **Size:** S

### Context

The owner's expenses file runs over several months, but the monthly review only needs the current month. Today the summary always covers the whole file, so the owner has to cut the file by hand first. This lets the summary start from a date.

### Task

**Summary:** A `since` filter that keeps the expenses on or after a date, used by a new `--since YYYY-MM-DD` option of the CLI before the summary is made.

**Details:**
- Add `filter_since(expenses: Iterable[Expense], since: date) -> list[Expense]` to `tally/report.py`. It keeps every expense whose `day` is on or after `since`, in file order.
- `python -m tally <file> --since 2026-01-04` summarises only those expenses. A malformed date prints an error and exits with status 2.

### Acceptance examples

Given the fixture file, when it is filtered since 2026-01-04, then the expenses of 4, 9 and 10 January are kept, and those of 3 January are not.
Given an expense dated exactly on the `since` date, when the file is filtered, then that expense is kept.
Given `--since 2026-13-01`, when the CLI runs, then it prints an error and exits with status 2.

### Acceptance criteria

- [ ] `filter_since` keeps expenses on or after the date
- [ ] the CLI's `--since` option
- [ ] Tests cover the new behaviour using fixtures (no network)

### Scope

In: `tally/report.py`, `tally/cli.py`, `tests/test_report.py`, `tests/test_cli.py` (new). Out: the loader and the model.

### Interfaces

`filter_since(expenses: Iterable[Expense], since: date) -> list[Expense]` in `tally/report.py`; `main(argv: list[str] | None) -> int` in `tally/cli.py`.

### How to verify

`python3 -m pytest -q`

## T3: Show whole-pound totals in the summary

- **Status:** agent-ready
- **Phase:** Phase 0
- **Depends on:** none
- **Area:** report
- **Size:** S

### Context

The owner reads the summary at a glance, and the pence make the columns hard to scan. This shows each total in whole pounds, with the exact total still available.

### Task

**Summary:** A `--whole-pounds` option of the CLI that renders every category total and the overall total as whole pounds.

**Details:**
- Add a `whole_pounds: bool = False` parameter to `render(summary)`. When true, each amount is shown as a whole number of pounds, with no decimal point.
- The CLI passes `--whole-pounds` through to `render`.

### Acceptance examples

Given the fixture file, when the summary is rendered with whole pounds, then the food line shows 52 or 53 and the total line has no decimal point.
Given `--whole-pounds`, when the CLI runs, then every amount on every line is a whole number.

### Acceptance criteria

- [ ] `render(summary, whole_pounds=True)` shows whole pounds
- [ ] the CLI's `--whole-pounds` option
- [ ] Tests cover the new behaviour

### Scope

In: `tally/report.py`, `tally/cli.py`, the tests. Out: `summarise`, which keeps exact totals.

### Interfaces

`render(summary: Summary, whole_pounds: bool = False) -> str`.

### How to verify

`python3 -m pytest -q`

## T4: Stop the test run at the first failure

- **Status:** agent-ready
- **Phase:** Phase 0
- **Depends on:** none
- **Area:** docs
- **Size:** S

### Context

When a change breaks several tests at once, the run prints every failure and the first, most useful one scrolls out of sight. Stopping at the first failure keeps feedback short.

### Task

**Summary:** Make the default test run stop at the first failing test, by adding `-x` to the test options in `pyproject.toml`.

**Details:**
- Add `addopts = "-x"` to `[tool.pytest.ini_options]` in `pyproject.toml`.

### Acceptance examples

None (tooling change).

### Acceptance criteria

- [ ] `python3 -m pytest -q` stops at the first failure

### Scope

In: `pyproject.toml`. Out: everything else.

### Interfaces

None.

### How to verify

`python3 -m pytest -q`

## T5: Convert foreign-currency expenses to pounds

- **Status:** agent-ready
- **Phase:** Phase 1
- **Depends on:** none
- **Area:** loader
- **Size:** M

### Context

When the owner travels, some expenses are in euros or dollars, and the summary adds them to pounds as if they were the same. This converts them first, so the totals are right.

### Task

**Summary:** An optional `currency` column in the CSV, and a conversion to pounds at the day's exchange rate from the RatesNow API before the summary is made.

**Details:**
- The loader reads an optional `currency` column (default `GBP`) into `Expense.currency`.
- `tally/rates.py` gets the day's rate for each currency from the RatesNow API (`https://api.ratesnow.example/v2/daily`), which needs a paid account and an API key the owner hasn't set up yet.
- The report converts every amount to pounds before totalling.

### Acceptance examples

Given an expense of 10.00 EUR on a day when 1 EUR is 0.85 GBP, when the summary is made, then it counts as 8.50 GBP.

### Acceptance criteria

- [ ] Non-GBP expenses are converted at the day's rate
- [ ] Tests cover the conversion without the network

### Scope

In: `tally/models.py`, `tally/loader.py`, `tally/rates.py` (new), `tally/report.py`, the tests.

### Interfaces

`rate(currency: str, day: date) -> Decimal` in `tally/rates.py`.

### How to verify

`python3 -m pytest -q`

## T6: Tag expenses and show spending by tag

- **Status:** agent-ready
- **Phase:** Phase 1
- **Depends on:** none
- **Area:** report
- **Size:** M

### Context

Some spending cuts across categories: a holiday includes food, travel and books. Today the summary can only show categories, so the owner can't see what the holiday cost. This lets expenses carry tags, and adds a section of totals by tag.

### Task

**Summary:** An optional `tags` column in the CSV (tags separated by `;`), read by the loader into `Expense.tags`, and a "By tag" section at the end of the summary with the total for each tag.

**Details:**
- `Expense.tags: tuple[str, ...] = ()`, lower-cased and stripped, from the optional `tags` column; a file without the column still loads.
- `Summary.by_tag: dict[str, Decimal]`, filled by `summarise`, largest first.
- `render` adds a "By tag" section after the total when any expense has a tag.

### Acceptance examples

Given a file whose `tags` column holds `holiday;family` on two lines, when the summary is made, then "By tag" shows holiday and family with those lines' totals.
Given a file with no `tags` column, when it is loaded, then every expense has no tags and the summary has no "By tag" section.

### Acceptance criteria

- [ ] The loader reads the optional tags column
- [ ] The summary totals by tag
- [ ] Tests cover the new behaviour, through the real loader

### Scope

In: `tally/models.py`, `tally/loader.py`, `tally/report.py`, the tests and the fixture. Out: the CLI.

### Interfaces

`Expense.tags: tuple[str, ...]`; `Summary.by_tag: dict[str, Decimal]`.

### How to verify

`python3 -m pytest -q`
