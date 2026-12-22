# 0070: The lead waives a process step itself, and the milestone lists each waiver

- **Status:** Accepted
- **Date:** 2026-12-20
- **Related:** supersedes [0021](0021-process-steps-are-defaults.md); [0006](0006-milestone-reviews-with-a-working-demo.md), [0015](0015-a-curated-phase-log.md), [0069](0069-a-rule-earns-its-place-by-the-cost-of-failure.md); task #89 (recommendation 7), task #374; [`docs/GOALS_AND_JUDGEMENT_PROPOSAL.md`](../GOALS_AND_JUDGEMENT_PROPOSAL.md)

## Context

Record 0021 made the factory's steps defaults: the lead could propose skipping or reordering one, and the human agreed in the chat. But the factory runs unattended for hours, with the lead's sessions resuming on their own, and nobody is in the chat to agree. In practice the lead had two choices when a step added nothing in the case in hand, such as starting the architect for a one-task follow-up: follow it anyway, or stop and wait for the owner. Both cost time, and the waiting is part of the slowness the owner reported on 2026-12-20.

What can't be waived (the stop-the-line items, the tiers, the architecture rules, merging only through `gc-factory tier merge`) is mostly enforced by scripts or owned by the human; the stop-the-line items rest on agent judgement, which a waiver does not change. A step that waits for the human's word (a weekly-pause wait, the milestone sign-off, "until the human says it's enough", the referral of a residual risk that matters) is a limit the human owns, so it is never waived.

## Decision

The owner agreed on 2026-12-05:

- **The lead waives a step itself.** Where a step doesn't fit the case in hand, the lead skips or reorders it without waiting for the owner, and records it in one line in the Phase Log: `gc-factory log note "Waived: <step>: <reason>"`.
- **The milestone report lists every waiver.** Each `Waived:` note goes under "Decisions to confirm", with its reason, for the owner to reverse.
- **What can never be waived:** the stop-the-line items, the tiers, the architecture rules, merging only through `gc-factory tier merge`, and any step that waits for the human's word.
- **Work can carry forward at a milestone**, as before: the milestone can be prepared once the phase's work is done, or once the human has agreed what carries forward to the next phase.

The rule lives in the method's principle 8 (`templates/docs/AUTOMATION.md` §3), the "These steps are defaults" paragraph of `skills/lead-start/SKILL.md`, and the "Decisions to confirm" bullet of `skills/lead-milestone/SKILL.md`. `Waived:` is a convention in the note's text, not a new option of `gc-factory log note`.

## Why

- By record 0069, a rule earns its place when the failure it prevents matters or can't be undone. A skipped step is reversible, and the milestone report makes it visible, so requiring the owner's agreement in advance costs more than it saves.
- A one-line note in the Phase Log keeps the record that 0021 asked for, at the moment it happens, where the milestone report already reads.

## Consequences

- The lead adapts overnight instead of following a step that adds nothing or stopping to wait.
- The risk is a skipped step that mattered, for example skipping the architect for a phase that needed a design. That is reversible, and the owner sees it at the milestone and can reverse it.
- The safety limits stay fixed, so a waiver never loosens an agent's limits.
- To undo: supersede this record, and restore the wording that the lead proposes a waiver and the human agrees to it. The never-waived list lives in five places: principle 8 of `templates/docs/AUTOMATION.md` and of `docs/AUTOMATION.md`, the "These steps are defaults" paragraph of `skills/lead-start/SKILL.md`, and the "Judgement" paragraph of `templates/CLAUDE.md` and of `CLAUDE.md`.
