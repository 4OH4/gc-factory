# tally: concept

<!-- The top of the document hierarchy: what the project is about, its purpose and its
motivations. Everything else is written from it: the architecture, the plan, and the tasks.
The human owns this file (Tier C). A change of goal is stop-the-line for agents. -->

## Purpose

Show the owner, in one command, where their money went: the total for each category in an expenses file, largest first.

## Motivations

- The owner keeps expenses in a spreadsheet exported as CSV, and totalling categories by hand each month is slow and error-prone.
- A plain command-line tool is easy to trust and to keep offline.

## Who it is for

The owner.

## Scope

### In scope

- Reading the expenses CSV.
- Totals by category, and filters on the expenses counted.
- A plain-text summary.

### Out of scope

- Editing or storing expenses: the CSV is the owner's record.
- Bank connections or any online service.

## What success looks like

The monthly summary takes one command, and its totals match the spreadsheet to the penny.
