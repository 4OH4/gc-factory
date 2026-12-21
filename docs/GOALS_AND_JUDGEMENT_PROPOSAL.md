# Proposal: project goals and agent judgement

Agents working in a project get detailed rules from gc-factory but almost no statement of what the rules are for. That limits the judgement and flexibility that are the reason for using agents at all. This proposal sets out nine recommendations. Four tidy how the plugin's own goals are recorded in this repo, and five change what the plugin gives agents in the projects it serves.

The owner has agreed eight of them, and all eight are implemented. Recommendations 2 (agents are trusted with judgement) and 7 (the lead waives a process step without waiting for the owner) came first. Recommendations 1, 3, 4, 5, 6 and 8 were decided on 2026-12-20 in [task 390](https://github.com/4OH4/gc-factory/issues/390), with the evidence from the rules review (`docs/RULES_REVIEW.md`), and built in Phase 6. A simplification pass over the briefs (recommendation 9) is not being pursued now; the rules review covered its ground.

## Background

The work started with a question from the owner: does the project record anywhere the high-level goals or principles that have shaped it? It does, but spread across four documents, with the principles in three different groups and no single place that lists them.

That led to a second question. Documents that guide development of the plugin need goal statements. But the plugin also ships briefs, skills and templates to agents working on other projects. Do those agents need the plugin's goals, or only rules?

The working answer separates the documents by who reads them:

| Reader | What they need | Where it lives |
|---|---|---|
| People and agents building gc-factory | The plugin's development goals and design principles | This repo's concept, architecture and plan documents, and its `CLAUDE.md` |
| A human adopting the method in their project | The method's purpose, principles and reasons | `templates/docs/AUTOMATION.md`, installed in each project |
| Lead, architect and reviewer in a project | Rules, a short reason wherever they must judge, and the project's own goals and cost of failure | The briefs and skills, plus the project's `CLAUDE.md` and concept document |
| Worker, test author and delivery manager in a project | Rules and steps; the task's Context gives the purpose | The briefs |

The plugin's development goals (keep it simple, standard library only, show the benefit in evaluations) are of no use to an agent in another project. But the owner's view is that agents should get more than rules. The point of using agents rather than hard code is that they bring judgement and flexibility. Much of the plugin's detail guards against extreme agent behaviour that is unlikely in practice, and the cost of that detail is a more rigid process.

## What was reviewed

The review covered the repo as it stood on 2026-12-05, after PR #87 merged.

- **Goals and principles:** `README.md`, `docs/PROJECT_CONCEPT.md`, `docs/AUTOMATION.md` (this repo's copy of the method; the shipped copy is `templates/docs/AUTOMATION.md`), `docs/ARCHITECTURE.md`, `docs/PROJECT_PLAN.md`, `docs/PROJECT_NARRATIVE.md` and the decision records, chiefly [0016](decisions/0016-cost-of-failure.md) (cost of failure), [0020](decisions/0020-briefs-are-complete-by-themselves.md) (briefs are complete by themselves) and [0021](decisions/0021-process-steps-are-defaults.md) (process steps are defaults).
- **Judgement calls:** all five agent briefs (`agents/`) and the lead and setup skills (`skills/lead-start`, `lead-milestone`, `lead-finish`, `factory-init`), read in full.
- **What projects give agents:** the templates for `CLAUDE.md` and `docs/PROJECT_CONCEPT.md`, and §6 of the method ("Who decides what").

For each point where an agent has to judge something (what matters, what to skip, when to escalate, whether a decision is reversible) the review asked two questions. Is the agent given the purpose behind the rule, or only the rule? And can it actually use the discretion it is given?

## Findings

### Where goals and principles are recorded

- **The goal.** Stated in `docs/PROJECT_CONCEPT.md` (Purpose) and again, in slightly different words, at the top of the method document. The concept says human review "becomes the bottleneck"; the method says it "can become a bottleneck". The concept document also has Motivations (four lessons from the first project), Who it is for, Scope and What success looks like.
- **The method's principles.** Eight numbered principles in §3 of the method, with the reasons in §2. For example: decide and record reversible decisions instead of asking; the tier comes from the diff, so nobody judges their own scrutiny; agents can't loosen their own limits.
- **The plugin's design principles.** Four in `docs/ARCHITECTURE.md`: each rule written once, strict defaults, standard library only, briefs complete by themselves. This repo's `CLAUDE.md` turns them into hard rules, and the plan restates them as requirements.
- **Simple and opinionated.** The owner's most recent direction lives in plan requirement NFR-5 ("one way to do each thing") and the narrative, not with the other principles.
- **Controls follow the cost of failure.** This runs through everything (the goal statement, record 0016, the Cost of failure section of `CLAUDE.md`) but is not one of the listed principles.
- **The README's Status section** still describes three phases; the plan has five.

### How the briefs handle judgement

1. **The roles that make judgement calls are not told what they are for.** The lead, architect and reviewer decide what matters, what to skip and what to escalate, but no brief states what the method is trying to achieve. This is by design: record 0020 keeps reasons in the method document, which no agent reads, and puts only rules in the briefs. The lead skill says to open the method "only for the rationale behind a rule", and nothing prompts it to.
2. **Where purpose is given, it works.** Reviewer step 2 asks whether the change "achieves what the task's Context says it is for, not just the letter of the task list". The rule for what counts as a defect is tied to the project's cost-of-failure statement. The method's best worked example of judgement, the "Where the line sits" test in §6 (judge an action by what it does, not what it resembles), is in the method document only, so no agent sees it.
3. **The lead checks designs against goals it never reads.** The lead skill says to check the architect's design "against the project's goals and later phases". But the session start reads only the handoff note, the Phase Log and the cost of failure, never the project's concept or plan. With milestone sign-off turned off, the lead also judges on its own whether a phase's exit criterion is met.
4. **The lead's flexibility needs the owner to be present.** The steps are defaults (principle 8, record 0021): the lead may propose skipping or reordering one, but only once the human agrees in the chat. The same skill says work must continue unattended, and sessions run for hours with nobody watching. In practice the flexibility can't be used. What can't be waived (the stop-the-line list, the tiers, the architecture rules, merging only through the merge gate) is enforced by scripts or owned by the human either way.
5. **Rules written after incidents have replaced judgement in places.** The lead's paragraph on a PR that fails its second review is about 250 words of nested exceptions. The delivery manager's rework step and the reviewer's tier step are similar. Each answers a real incident, but together they read as a decision table that a Sonnet delivery manager must parse every time. Some of what they guard is already enforced: the merge gate refuses any PR with an open **Defect:** or **Needs human:** item.

## Recommendations

### Recording the goals in this repo

**1. Give the plugin's guiding principles one home: a Principles section in `docs/PROJECT_CONCEPT.md`.**

- **Change:** list the principles that drive development: simple and opinionated, one way to do each thing; controls in proportion to the cost of failure; agents are used for their judgement (recommendation 2); human attention goes to working software, decisions that can't be undone, and the limits; no install step. `docs/ARCHITECTURE.md` keeps only its technical design principles and links up. Plan requirement NFR-5 stays as the testable form of "simple".
- **Reason:** the concept document is owned by the owner and sits at the top of the document hierarchy, so the principles that define the project belong there. Today they are spread over four documents, and two are missing from every list.
- **Impact:** future arguments about what belongs in the plugin have one place to point to.

**2. Record the judgement principle as a decision record.** *Agreed.*

- **Change:** a new record with this principle:

  > Agents are trusted with judgement. A rule earns its place when the failure it prevents is one the cost-of-failure statement says matters, or can't be undone. Such a rule is enforced by a script or setting where possible. Elsewhere, a brief states the purpose and leaves the call to the agent, who records it. No rule is added for an unlikely extreme behaviour whose cost would be cheap.

- **Reason:** it is new, it will drive later changes, and it narrows record 0020's rules-only stance for briefs, so the reasoning should be on record.
- **Impact:** recommendations 5 to 9 follow from it. It gives reviewers of later changes a test for whether a proposed rule earns its place.

**3. Keep one copy of each goal.**

- **Change:** the method's goal stays in the method document, which ships to projects. The concept document's Purpose states the plugin's own purpose (to package the method so any project can install it, configure it and measure whether it is worth its cost) and links to the method's goal rather than restating it.
- **Reason:** the two statements are for different things, and two copies have already drifted.
- **Impact:** small; ends the drift.

**4. Update the README's Status section** to describe the current phases. Cheap.

### What the plugin gives agents in projects

**5. Add a short purpose paragraph to the judgement roles.**

- **Change:** three to five lines at the top of the lead skills, the architect brief and the reviewer brief, saying what the role is for. For example, for the reviewer: "Your job is to find what would hurt the project before it merges, in proportion to the cost of failure. A review that sends back cheap notes costs more than it saves." The worker, test author and delivery manager don't need one: the task's Context and their rules are enough.
- **Reason:** finding 1. These roles make the calls that rules can't anticipate, and a rule applied without its purpose gets applied literally.
- **Impact:** a few lines of context per agent. Each brief stays complete by itself (this repo's rule 4).

**6. Put one shared statement of the stance in the `CLAUDE.md` template.**

- **Change:** in the template's Workflow section, which every agent has in context: you are trusted with judgement; where a rule or step doesn't fit the case, act on its purpose and say why in your report or PR; these limits are fixed: the stop-the-line list, the tiers, the architecture rules, and merging only through the merge gate. Also move the "Where the line sits" example from the method into the template's "Who decides what" section.
- **Reason:** findings 1 and 2. Record 0020 already names `CLAUDE.md` as the home for what every agent needs, so this is one place rather than five briefs.
- **Impact:** every agent in every project gets the stance. Projects pick it up when the factory's sections of `CLAUDE.md` are upgraded.

**7. Let the lead waive a process step itself, unattended.** *Agreed.*

- **Change:** the lead skips or reorders a step when it doesn't fit, records the reason in the Phase Log, and the milestone report lists every waiver for the owner to reverse. The items that can't be waived stay the same. This changes principle 8 of the shipped method, so it needs a record that supersedes 0021, and the method, the lead skills and any brief that repeats the rule change in the same PR (this repo's rule 3).
- **Reason:** finding 4. The current rule needs the owner in the chat, so the flexibility it grants can't be used while the factory runs unattended.
- **Impact:** the lead can adapt overnight instead of following a step that adds nothing. The risk is a skipped step that mattered, for example skipping the architect for a small phase. That is reversible and visible in the milestone report.

**8. Have the lead read the project's goals.**

- **Change:** the lead reads `docs/PROJECT_CONCEPT.md` and the current phase in `docs/PROJECT_PLAN.md` before it checks a design or prepares a milestone.
- **Reason:** finding 3.
- **Impact:** cheap; both documents are short.

**9. Simplify the rules written after incidents.** *Not pursued now.*

- **Change:** rewrite the lead's failed-second-review paragraph, the delivery manager's rework step and the reviewer's tier step as a purpose plus the few limits that matter, relying on the merge gate for what it already enforces. Run the evaluation suite before and after, to show the plugin still refuses unsafe merges and leaves the owner's decisions to the owner.
- **Reason:** finding 5, tested against the principle in recommendation 2.
- **Impact:** shorter briefs and less context per session; outcomes would vary more on edge cases.

## Decisions so far

The owner decided recommendations 2, 7 and 9 on 2026-12-05, and the rest on 2026-12-20 in task #390, each as the rules review recommended. Every agreed recommendation is implemented.

| # | Recommendation | Decision | Note |
|---|---|---|---|
| 1 | Principles section in the concept document | Agreed, implemented | Task #429, with 3 and 4 (PR #434) |
| 2 | Judgement principle as a decision record | Agreed, implemented | Wording as proposed; record [0069](decisions/0069-a-rule-earns-its-place-by-the-cost-of-failure.md) (task #374) |
| 3 | One copy of each goal | Agreed, implemented with a change | The repeated rule text was cut in tasks #385 and #386. For the goal, the owner chose to keep it word for word in the concept's Purpose, with the method's copy reading the same (task #429, PR #434); no test compares the two |
| 4 | README status | Agreed, implemented | Task #429 (PR #434) |
| 5 | Purpose paragraph for the judgement roles | Agreed, implemented | Task #430 (PR #445), with 8: the lead's start skill, the architect and the reviewer, at most 60 words each |
| 6 | Shared stance in the `CLAUDE.md` template | Agreed, as it fits in what task #388 cut; implemented | Task #431 (PR #440), at most 100 words; #388 cut the template by 456 |
| 7 | Lead waives steps itself, unattended | Agreed, implemented | Record [0070](decisions/0070-the-lead-waives-a-process-step-itself.md), superseding 0021; method principle 8 and the lead's start and milestone skills (task #374) |
| 8 | Lead reads the project's goals | Agreed, implemented | Task #430 (PR #445): before it checks a design and before it prepares a milestone |
| 9 | Simplify the incident-driven rules | Not pursued now | |

## What the review of the plugin in use looked for

The review of the plugin in use collected evidence for each open recommendation from the projects' history, Phase Logs, PRs, agent reports and token usage, looking as hard for evidence against the owner's view as for it: a case where a detailed rule caught real harm argues for keeping that rule. The rules review (`docs/RULES_REVIEW.md`, "#89's open recommendations") gives what it found.

| Question | Evidence to look for | Bears on |
|---|---|---|
| Did the lead wait on the owner for something it could have decided? | Idle time waiting for the owner; steps followed that added nothing; waivers proposed in the chat | 7 |
| Did agents apply a rule literally where its purpose called for something else? | Friction notes, rework on cheap issues, escalations the owner waved through | 5, 6 |
| Did any detailed rule catch a real problem? | Defects found at review, merges the gate refused, stop-the-line items, and what each would have cost | 2, 9 |
| Did designs or milestone judgements drift from the project's goals? | Owner corrections to designs, tasks revised because the plan was wrong, exit criteria judged by the lead | 8 |
| How good were the agents' own decisions? | `Confirm later` items the owner overturned, PRs reverted or needing a behaviour fix | 2, 5 |
| What do the briefs cost to carry? | Tokens per session for the lead and delivery manager, context checkpoints and compactions, how much of each run went on reading briefs | 9 |
| How much rework did review cause, and was it proportionate? | Review rounds per PR, second and third reviews, notes marked **Defect:** against the cost-of-failure statement | 5, 9 |

The method's own measures (§10 of the method: PRs merged by agents, stop-the-line events, overturned decisions, rework rounds) give a starting set of numbers for several of these.

## Next steps

Tasks #429, #430 and #431 build the recommendations agreed on 2026-12-20; the Phase 6 design (`docs/phases/phase-6.md`) orders them. Rule changes go in one PR across all their homes (this repo's rule 3).
