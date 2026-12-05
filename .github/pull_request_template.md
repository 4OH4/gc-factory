Closes <!-- the task: #N; one line per task for a chain. This line is the only place for a closing keyword (close, fix or resolve followed by a task reference): name any other task without one, e.g. "task 25 stays open" --> · **Tier** <!-- A/B/C, from `gc-factory tier classify <PR>` --> · **Merge after:** <!-- "any order", or the PRs that must merge first -->
**Confirm later:** <!-- Each decision the task didn't settle: what you chose, the reason, and how to undo it. A dependency also states its licence and why that package. Required on Tier B. Delete this line if there are none. -->

## Context
<!-- The task's opening plain-language Context paragraph, word for word (reword a phrase that names a task after a closing keyword so it names the task without one), without its References. For a chain: the first task's paragraph, plus one line for each other task. If the task has none, one short plain paragraph from the task. -->

## Task
<!-- The task's **Summary:** paragraph from its Task, word for word (reword a phrase that names a task after a closing keyword so it names the task without one), without the Details. Same rules for a chain or a missing paragraph. -->

## Summary
<!-- Two or three plain sentences: what was actually done and why. -->

## For human review
<!-- Pending independent review. Filled in by the independent reviewer: judgement calls you approve by merging, risks and open questions, one or two lines each, most important first. On a Tier C PR, open with a bold **Why Tier C:** line naming what makes it Tier C and what could go wrong with each; end with a **Lower priority:** group of minor notes. Leave out empty parts; "None" if there is nothing at all. This and the sections above are all the human has to read; everything below is evidence, collapsed. -->

## Evidence

<details><summary>Acceptance criteria (<!-- n/n --> met)</summary>

<!-- The task's checklist, ticked, with a short pointer to the evidence. For a chain, one list per task. -->
- [ ]

</details>

<details><summary>Verification</summary>

<!-- The lint and test commands from CLAUDE.md, and anything in the task's "How to verify", with their results. If the PR touches the evaluation's trigger paths, the lead adds the scores in a comment. -->

</details>

<details><summary>Contracts, documents, design notes and follow-ups</summary>

<!-- project: the contract checks this project wants on every PR, for example "No change to the interface files (or: this is the contract change's own PR)". -->
- [ ] Documents this change affects describe the project as it now is; a design change has a narrative entry file in `docs/narrative/`

**Design notes:** <!-- Notable choices worth capturing as a decision record, or "None". -->

**Follow-ups:** <!-- New tasks this work revealed, one line each, or "None". -->

</details>
