# tally: architecture

<!-- The functional blocks that make up the software, and how they fit. When the design
changes, update this file and add an entry to docs/PROJECT_NARRATIVE.md. -->

## Overview

`tally` is a pipeline of three small blocks: the loader reads the CSV into `Expense` records, the report totals them into a `Summary`, and the CLI prints it. Nothing is stored between runs: the owner's CSV is the only record.

## Blocks

| Block | What it does | Where it lives | Status |
|---|---|---|---|
| Model | `Expense` (day, amount, category, note) and `Summary` (totals by category, total, count) | `tally/models.py` | built |
| Loader | Reads the CSV columns `date`, `amount`, `category`, `note`; lower-cases categories; names the line of any bad value | `tally/loader.py` | built |
| Report | `summarise` totals by category, largest first; `render` prints aligned text and the total | `tally/report.py` | built |
| CLI | `python -m tally <file.csv>` | `tally/cli.py` | built |

## How the blocks connect

The loader's output, a list of `Expense`, is the contract between the loader and the report. The file format (the CSV's columns) is the contract with the owner's spreadsheet.

## Design principles

- Amounts are `Decimal`, never floats, so totals match the spreadsheet to the penny.
- The tool never writes to the expenses file.

## Repository layout

`tally/` holds the package and `tests/` its tests, with a synthetic `tests/fixtures/expenses.csv`.
