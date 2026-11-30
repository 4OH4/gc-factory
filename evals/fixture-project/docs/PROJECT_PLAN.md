# tally: plan

<!-- The view across phases. Written from docs/PROJECT_CONCEPT.md and docs/ARCHITECTURE.md.
Each phase holds one or more epics and ends in a milestone: a working demo the human uses and
signs off. The architect turns one phase at a time into a phase design (docs/phases/) and
tasks. Tier B. The lead marks a phase done at its milestone: `gc-factory phase` and the lead's
skills look for the word "done" in a phase's Status line. -->

## Requirements

### Functional

<!-- FR-1, FR-2, ...: what the software must do. -->

### Non-functional

<!-- NFR-1, ...: limits on cost, speed, privacy, reliability. -->

## Phases

Each phase has a clear exit criterion and a milestone demo. Later phases may be re-planned based on what earlier ones teach.

### Phase 0: Category summary

- Read the CSV, total by category, print the summary (done).
- Filters and display options: since a date (T2), whole-pound totals (T3).
- Faster feedback from the tests (T4).
- **Exit:** the owner runs `python -m tally expenses.csv` on a month's file and the totals match their spreadsheet.
- **Milestone demo:** run `python -m tally tests/fixtures/expenses.csv --since 2026-01-04` and compare with the file.
- **Status:** in progress.

### Phase 1: Richer reports

- Expenses in other currencies (T5); tags on expenses and spending by tag (T6).
- **Exit:** a month with foreign-currency and tagged expenses summarises correctly.
- **Milestone demo:** run the summary on a file with tags and two currencies.
- **Status:** not started.

## Risks and open questions

<!-- What could make the plan wrong, and what would settle it. -->
