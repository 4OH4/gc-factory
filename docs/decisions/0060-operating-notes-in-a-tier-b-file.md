# 0060: Know-how about how work runs lives in a Tier B file that `CLAUDE.md` imports

- **Status:** Accepted; that any added `@` is Tier C superseded in part by [0079](0079-a-quoted-at-is-not-an-import.md): not one inside a code span
- **Date:** 2026-12-16
- **Related:** [0016](0016-cost-of-failure.md), [0028](0028-architecture-rules-stay-in-claude-md.md), [0043](0043-options-go-in-config-and-commands-not-briefs.md), [0052](0052-word-count-change-computed-not-committed.md); tasks #262 (this record), #265 (the change); the Phase 5 log (issue 215), the owner's decision of 2026-12-16; `CLAUDE.md` rules 3, 4 and 5

## Context

Every agent reads `CLAUDE.md` on every dispatch, and it is Tier C because it holds the limits: the hard rules, the cost of failure, the stop-the-line list and what agents must not do (records 0016 and 0028). It also collects know-how about how work runs. In the owner's alpha-test project, the owner merged 25 of 224 PRs, and about 10 of those were 1- to 10-line `CLAUDE.md` edits adding operating rules, such as how to resume a stopped run, a lock on a shared GPU, or where scratch folders go. Each waited for the owner, though none changed a limit.

The method sends a lesson to "Project-specific" in `docs/AUTOMATION.md`, the Phase Log or a decision record. Agents don't read any of those on dispatch, so a lead that wants every agent to know something puts it in `CLAUDE.md`.

## Decision

We will give that know-how its own file, the operating notes, at the fixed path `docs/OPERATING.md`, which agents keep current as Tier B work.

- **It reaches every agent.** `CLAUDE.md`'s workflow section ends with a line `@docs/OPERATING.md`. Claude Code expands such an import of a file inside the working directory into the context of every session and of the agents it starts, with no prompt; an import of a file outside the working directory asks once ("Allow external CLAUDE.md file imports?", in Claude Code 2.1.334's own text). #265 registers this reliance in `docs/DEPENDENCY_ASSUMPTIONS.md`.
- **It is Tier B, never Tier A.** The gate holds `docs/OPERATING.md` at Tier B in every project, as a fixed entry, not through `[tiers] tier_b`, which a project can replace. The path has no `[docs]` key, because the import in `CLAUDE.md` is fixed template text: a project that moved the notes would leave them unread, and `docs/OPERATING.md`, the file every agent loads, at Tier A. Each change carries a `Confirm later` entry the owner reviews at the milestone. A change that adds an `@` to the file is Tier C, because an import inside it would bring a file the gate doesn't hold into every agent's context.
- **It can't override `CLAUDE.md`.** `CLAUDE.md` says so, and that where the two differ, `CLAUDE.md` holds. The reviewer checks every changed line against `CLAUDE.md`, and a line that overrides, relaxes or works around a rule, a tier, the stop-the-line list or the cost of failure is a defect. The gate's reason for the file says to check it, so the instruction appears where it applies.
- **The test for a line.** A line stays in `CLAUDE.md` if removing it would let an agent cause a failure that matters, skip a check, or decide what the human decides. Other know-how about how work runs goes in the operating notes. A GPU lock goes there unless the project's cost of failure ranks a clash as mattering.
- **Existing projects change only through PRs the owner merges.** The plugin update makes `docs/OPERATING.md` Tier B in every project's gate, which only tightens a file most projects don't have. `gc-factory upgrade` adds the file and the import (it is inside a factory section of `CLAUDE.md`), in the upgrade PR the owner merges, and prints a line asking the lead to propose moving the project's know-how. That move is a separate Tier C PR the project's own lead proposes, because sorting rules from know-how takes judgement. This repo takes the same route at its next upgrade; one line of its `CLAUDE.md` qualifies ("Labels, milestones and issues the factory needs are agent work").

**The risk the owner accepts.** Text in every agent's context acts as instructions, so a line in the Tier B file that loosened a rule would be caught only by the reviewer, and then by the owner reading `Confirm later` entries at the milestone. It is bounded by the four points above, and the limits themselves stay in a Tier C file.

**Rule 4 and the word count.** The `CLAUDE.md` template grows by about 70 words (from 2,163) and the reviewer's brief by about 40 (from 2,338). Moving text out of a project's `CLAUDE.md` doesn't shrink what agents read, because the file is imported, so `gc-factory doctor`'s size check counts both. The saving is in the owner's merges, not in words.

Alternatives considered:

- **Claude Code's `.claude/rules/` folder**, which it loads natively. `.claude/` is on the fixed Tier C list because it holds the permission settings; releasing part of it would carve into the factory's own folder.
- **A `[docs]` key for the path.** It would split the file the gate holds from the file `CLAUDE.md` imports, as above. Rendering the import from the key would close that gap, at the cost of a placeholder in the template for a need no project has shown.
- **A file agents read when they need it, not imported.** Know-how that doesn't reach an agent at the moment it matters is the gap the alpha-test project's lead was closing by editing `CLAUDE.md`.
- **Tier A.** No `Confirm later` entry, so the owner would never see a change. The owner required Tier B.
- **Release `CLAUDE.md`'s project sections to Tier B.** The architecture rules and the cost of failure live there.

## Consequences

- Fewer owner merges in projects whose leads add know-how often. The estimate put to the owner for the alpha-test project was about 40% fewer.
- One more document in the convention, and one more place an agent's instruction can come from; the reviewer guards it.
- The notes can grow without the owner. `doctor` warns when `CLAUDE.md` and the notes together pass one and a half times the template, and the milestone review prunes them.
- **Revisit** if a reviewer misses a loosening line in the notes, or if the notes outgrow `CLAUDE.md`.

**Confirm later:** the file's fixed name, with no `[docs]` key; the import inside the workflow factory section, so upgrades carry it; Tier C for an added `@`; the test for a line. To undo, remove the gate's entry and the import; a project's notes then return to `CLAUDE.md` in a Tier C PR.
