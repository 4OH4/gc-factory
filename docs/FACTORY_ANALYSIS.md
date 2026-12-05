# Analysing a project the factory has built

This guide is for a Claude Code session asked to look back over a project built with the `gc-factory` plugin (the "factory"). The aim is to judge how well the factory did there and to draw out learnings that would improve it on any project. It stands alone: copy it into any repository and ask Claude to follow it.

It is a way of thinking, not a script. Each review answers the same questions and puts its learnings through the same tests, so reviews of different projects can be compared. How you gather the evidence is up to you.

## What the factory is for

Judge everything against this. The factory is meant to deliver good software quickly with little unplanned human oversight. Agents decide and merge where the cost of a mistake is low. The human keeps the decisions and limits that can't safely be left to agents: the rules on what agents may merge, credentials, spending, irreversible changes, and anything that harms third parties. Success means the human's time goes on planned check-ins (a working demo at each milestone) rather than on reviewing code, and that quality holds up. The plugin's own statement is in its [concept document](https://github.com/4OH4/gc-factory/blob/main/docs/PROJECT_CONCEPT.md).

The project has goals of its own too: its plan, and the cost-of-failure statement in its `CLAUDE.md`. A finding can matter for the project without mattering for the plugin, and the other way round.

## Ground rules

- **Learn about the factory, not the project.** The product is context. Draw learnings only about how the work was planned, done, checked, merged and paid for.
- **Evidence before opinion.** Every claim points at something you can check: a PR, an issue, a Phase Log entry, a transcript, a count. Give counts with their totals ("4 of 27"), not percentages alone, because these samples are small.
- **Keep observation, interpretation and recommendation apart.** What happened, what you think it means, and what you would change are three separate statements.
- **Don't overfit.** One project with one owner is a single data point. A rule that would have prevented one memorable incident often costs more across every other project than the incident did. The tests below are there to catch this.
- **Ask the user at a genuine fork.** If the scope, the period or a source is unclear, ask rather than guess.
- **Keep the project's details with the project.** The report stays in the repository where the work started (see [The report](#the-report)), the user decides if it gets commited. The plugin's public repository receives only generalised learnings.

## Before you start

Agree with the user:

1. which project, and which period or phases;
2. which plugin version or versions ran over that period (the "Method version" line at the top of `docs/AUTOMATION.md`, and its git history);
3. where the Claude Code session transcripts are, and whether you may read them;

## Sources

| Source | What it gives | Where |
|---|---|---|
| PRs and issues | What was built, tiers, who merged, rework, reverts, follow-up fixes, stop-the-line events | `gh pr list --state all --json ...`, `gh issue list`, `gc-factory task show`, the PRs' review comments |
| Phase Log | The lead's running record: batches, friction, pauses, decisions | `gc-factory log show` |
| Milestone reports | Measures and process review per phase, and the owner's response | `docs/milestones/` |
| Phase designs and the plan | What was intended, and so what changed | `docs/phases/`, `docs/PROJECT_PLAN.md` |
| Method and decisions | The rules in force, and the project's own additions | `docs/AUTOMATION.md` (its "Measuring it" and "Learnings" sections especially), `docs/decisions/`, `docs/PROJECT_NARRATIVE.md` |
| Config | Autonomy settings, size limits, Tier C additions | `.factory/config.toml`, and its git history |
| Session transcripts | Token use by session and by role; what agents actually did | `~/.claude/projects/<folder>/`, where `<folder>` is the repository's absolute path with `/` and `.` replaced by `-` |

### Token use from transcripts

Each session is a `<session-id>.jsonl` file. The subagents it started are in `<session-id>/subagents/agent-*.jsonl`, each with a `.meta.json` beside it that names its role (`agentType`, such as `gc-factory:worker`) and gives a one-line description that usually includes the task. Assistant lines carry `message.usage`, with four counts: `input_tokens`, `output_tokens`, `cache_creation_input_tokens` and `cache_read_input_tokens`. Several lines can share one `message.id`, so count each id once. Each line also has a `timestamp` and a `gitBranch`, which link a session to a task branch.

Report the four counts separately, or weight them by price, because cache reads cost about a tenth of fresh input. These files are Claude Code's internal format and can change, so check a few lines before relying on the field names. If the transcripts are missing, say so, and fall back to the usage pauses and window peaks in the Phase Log.

## The questions

Every report answers these.

1. **Did the factory meet its goals here?** Use the measures from the project's `docs/AUTOMATION.md`: PRs merged by agents (product code only), agent-merged PRs later reverted or needing a behaviour fix, decisions the owner overturned, rework rounds, defects found by review that tests should have caught, tasks reworked because the plan was wrong, stop-the-line events and usage pauses. Fill in what the sources support and mark the rest as unknown. Did the owner's time go where the factory intends?
2. **Where did the friction cost most?** Rank it by the time or tokens lost, not by how often it was mentioned. Include friction nobody recorded: PRs that sat idle, work the owner did by hand, steps agents skipped or did twice.
3. **What did it cost?** Tokens per merged PR, split by role (lead, architect, delivery manager, test author, worker, reviewer). Show where the spend went and whether it bought anything: for example, whether the test author's and reviewer's tokens track the defects they caught.
4. **Did the user customise the factory methodology?** What changes were made to the ways of working? Why? Are these general improvements or likely project-specific? Was it sufficiently easy to customize the process? 
5. **What happened that no goal or measure covers?** Behaviour the method doesn't anticipate, value it doesn't count, risks it doesn't name. This is where gaps in the goals themselves show up.

## Testing a learning

Put each candidate learning through these tests, and record the result in the report.

1. **It recurs.** Several separate instances, or one instance of something the cost-of-failure statement says matters (an agent loosening its own limits, a leaked credential, an irreversible change). A single striking incident is a note, not a learning.
2. **It's stated about a class of change.** "A review note that matters is fixed before merge", not "PR 212 missed a null check".
3. **It holds against the comparison.** Would the change have helped or hurt the first project, and any project reviewed since? If you can't tell, say so.
4. **It goes on the lowest rung that solves it.** From lowest to highest: (a) the project's own `CLAUDE.md`, config or `docs/REVIEW.md`; (b) a setting the plugin already offers; (c) a change to a plugin default; (d) a change to the method; (e) a change to the factory's goals. Most findings belong on rung (a). Prefer a better default to a new setting: the plugin aims at simple, opinionated defaults for the common case, not a setting for every edge case.
5. **It beats doing nothing.** Name what the change costs (more process, more tokens, more for the owner to read) and any evidence against it.

Then tag each surviving learning against the goals: it **supports** them, **conflicts** with them, or **isn't covered** by them. Conflicts and gaps are decisions for the owner. Set out the options and a recommendation, but don't change a goal yourself.

## The report

Write it to `docs/factory-analysis-<project>-<YYYY-MM-DD>.md` in the repository where this session started. Don't commit it: the user decides whether it is kept, committed or moved. Write it for a reader who hasn't seen the project, in plain language, saying what each number measures and which way is better. Follow the shape of the first project's case study:

1. **Summary.** A short paragraph each on what was expected, what happened, and the main caveats.
2. **The project.** A few sentences on what it builds, its stakes and the period covered, with the plugin version or versions.
3. **Timeline.** The phases and the changes to the method or its settings over the period.
4. **What the measures showed.** One table: measure, what it counts and which way is better, target, then a value per phase or overall, with the comparison project alongside where it helps.
5. **Cost.** Tokens per merged PR and by role, and what the spend bought.
6. **Findings.** One short section each, with the evidence linked: what happened, what it suggests, and the test results.
7. **Learnings for the plugin.** Only those that passed the tests, each with its rung, its goal tag and a recommendation. Keep the list short: three or four strong items beat ten weak ones. Put the rest under a heading for items considered and not taken, each with the reason.
8. **Learnings for the project.** Rung (a) items, for the project's own lead or owner.
9. **Questions for the owner.** Goal conflicts and gaps, each with the options, a recommendation and its long-term effect.
10. **Sources.** What was read, at which commit or date, and what wasn't available.

## After the report

The owner decides what happens next. A learning for the plugin usually becomes an issue or a decision record in the plugin's repository, written without the project's private details. A learning for the project goes through that project's normal process. If this guide itself got in the way, add a short note at the end of the report saying how, so the guide can be improved.
