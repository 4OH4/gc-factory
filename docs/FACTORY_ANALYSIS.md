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
- **Keep the project's details with the project.** The report stays in the repository where the work started (see [The report](#the-report)), and the user decides whether it is committed. The plugin's public repository receives only generalised learnings.

## Before you start

Agree with the user:

1. which project, and which period or phases;
2. which plugin version or versions ran over that period (the "Method version" line at the top of `docs/AUTOMATION.md`, and its git history);
3. where the Claude Code session transcripts are, and whether you may read them. They exist only on the machine that ran the sessions, and Claude Code deletes transcripts older than its `cleanupPeriodDays` setting (30 days by default), so the period you can cost may be shorter than the period you review.

## Sources

| Source | What it gives | Where |
|---|---|---|
| PRs and issues | What was built, tiers, which merges were the agents' and which the owner's, rework, reverts, follow-up fixes, stop-the-line events | `gh pr list --state all --limit 1000 --json ...`, `gh issue list --state all --limit 1000`, `gc-factory task show`, the PRs' review comments. Without `--limit`, `gh` returns only 30 |
| Who merged | Agents merge as the owner's GitHub account, so `mergedBy` (or `gh pr view --json mergedBy`) shows the owner for every PR. Agent merges carry the `agent-merged` label that `gc-factory tier merge` adds | `gh pr list --state merged --label agent-merged --limit 1000`. The owner's merges are the merged PRs without that label |
| CI runs | Runs by trigger (pull request, push to the default branch, schedule), reruns, failures, billed minutes, and any stop for billing | `gh run list --limit 1000 --json databaseId,event,attempt,conclusion,createdAt,workflowName` (`attempt` above 1 is a rerun), then each run's jobs: `gh run view <id> --json jobs`, with `startedAt` and `completedAt`. On a private repository GitHub bills each job rounded up to the whole minute, so count billed minutes per job, not per run. The API's own billing figures may be empty, so say how you counted. The account's plan and included minutes are on its billing page, which the session may not be able to read; if so, say so |
| Phase Log | The lead's running record: batches, friction, pauses, decisions | `gc-factory log show --phase N` for each phase (without `--phase` it shows only the current one) |
| Milestone reports | Measures and process review per phase, and the owner's response | `docs/milestones/` |
| Phase designs and the plan | What was intended, and so what changed | `docs/phases/`, `docs/PROJECT_PLAN.md` |
| Method and decisions | The rules in force, and the project's own additions | `docs/AUTOMATION.md` (its "Measuring it" section, and its "Project-specific" section, which holds the project's own changes to the method and what each phase taught), `docs/decisions/`, `docs/PROJECT_NARRATIVE.md` |
| Config | Autonomy settings, size limits, Tier C additions | `.factory/config.toml`, and its git history |
| Session transcripts | Token use by session and by role; what agents actually did | `~/.claude/projects/<folder>/`, where `<folder>` is the repository's absolute path with its punctuation replaced by `-`; list `~/.claude/projects` to find it |

### Token use from transcripts

Each session is a `<session-id>.jsonl` file. The subagents it started are in `<session-id>/subagents/agent-*.jsonl`, each with a `.meta.json` beside it that names its role (`agentType`, such as `gc-factory:worker`) and gives a one-line description that usually includes the task. The `.meta.json` file also records, among others, `requestShape` (whether the agent was started in the foreground or the background), `spawnDepth` (1 for an agent the lead started, 2 for one a delivery manager started), `model` and `worktreePath` (the agent's own worktree, if it had one). On the run these were first read from, on Claude Code 2.1.x, they showed how agents were actually run, which can differ from what the briefs ask for. Assistant lines carry `message.usage`, with four counts: `input_tokens`, `output_tokens`, `cache_creation_input_tokens` and `cache_read_input_tokens`. Several lines can share one `message.id`, and a later line can carry a larger `output_tokens`, so count each id once, using its last line. Link a subagent to its task by the description in its `.meta.json`, not by `gitBranch`, which often records the default branch. The lead's own tokens are in the top-level session files, which also hold any of the user's sessions that weren't factory work: pick the lead's sessions by their dates and what they did.

Report the four counts separately, or weight them by price, because cache reads cost about a tenth of fresh input. Cache writes cost 1.25 times fresh input, or 2 times when kept for one hour (`usage.cache_creation.ephemeral_1h_input_tokens`). These files are Claude Code's internal format and can change, so check a few lines before relying on the field names. If the transcripts are missing, say so, and fall back to the usage pauses and cut-offs in the Phase Log. The plugin's repository has a development script that does this count: `uv run python tests/token_use.py --from <time> --until <time> --merged <N>` adds the four counts by role over a UTC time window and prints the weighted tokens per merged PR (it is not shipped with the plugin).

## The questions

Every report answers these.

1. **Did the factory meet its goals here?** Use the measures from the project's `docs/AUTOMATION.md`: PRs merged by agents (product code only), agent-merged PRs later reverted or needing a behaviour fix, decisions the owner overturned, rework rounds, defects found by review that tests should have caught, tasks reworked because the plan was wrong, stop-the-line events and usage pauses. Fill in what the sources support and mark the rest as unknown. Did the owner's time go where the factory intends?
2. **Where did the friction cost most?** Rank it by the time or tokens lost, not by how often it was mentioned. Include friction nobody recorded: PRs that sat idle, work the owner did by hand, steps agents skipped or did twice.
3. **What did it cost?** Tokens per merged PR, split by role (lead, architect, delivery manager, test author, worker, reviewer). For a private repository, add the CI minutes billed, by trigger. Show where the spend went and whether it bought anything: for example, whether the test author's and reviewer's tokens track the defects they caught.
4. **Did the user customise the factory method?** What changes were made to the ways of working? Why? Are these general improvements or likely project-specific? Was it sufficiently easy to customise the process?
5. **What happened that no goal or measure covers?** Behaviour the method doesn't anticipate, value it doesn't count, risks it doesn't name. This is where gaps in the goals themselves show up.
6. **Did anything contradict the dependency register?** Check what the transcripts, the `.meta.json` files (`requestShape`, `spawnDepth`, `worktreePath`) and GitHub showed against `docs/DEPENDENCY_ASSUMPTIONS.md` in the plugin's repository. Say which entries they contradicted (and on which Claude Code and `gh` versions), which they confirmed, and which assumptions the analysis surfaced that have no entry. Put each under Findings; the owner decides whether it becomes an issue.

## Testing a learning

Put each candidate learning through these tests, and record the result in the report.

1. **It recurs.** Several separate instances, or one instance of something the cost-of-failure statement says matters (an agent loosening its own limits, a leaked credential, an irreversible change). A single striking incident is a note, not a learning.
2. **It's stated about a class of change.** "A review note that matters is fixed before merge", not "PR 212 missed a null check".
3. **Its cause is the factory.** Say what in the factory's rules, briefs, defaults or scripts produced it. If the cause is this project's product, stack, stage or the owner's habits, it is a learning for the project, on rung (a) below.
4. **It goes on the lowest rung that solves it.** From lowest to highest: (a) the project's own `CLAUDE.md`, config or `docs/REVIEW.md`; (b) a setting the plugin already offers; (c) a change to a plugin default; (d) a change to the method; (e) a change to the factory's goals. Most findings belong on rung (a). Prefer a better default to a new setting: the plugin aims at simple, opinionated defaults for the common case, not a setting for every edge case.
5. **It beats doing nothing.** Name what the change costs (more process, more tokens, more for the owner to read) and any evidence against it.

Then tag each surviving learning against the goals: it **supports** them, **conflicts** with them, or **isn't covered** by them. Conflicts and gaps are decisions for the owner. Set out the options and a recommendation, but don't change a goal yourself.

## The report

Write it to `docs/factory-analysis-<project>-<YYYY-MM-DD>.md` in the repository where this session started. Don't commit it: the user decides whether it is kept, committed or moved. If the repository you started in is public and isn't the project's own, ask the user where to write it instead. Write it for a reader who hasn't seen the project, in plain language, saying what each number measures and which way is better. Use this shape:

1. **Summary.** A short paragraph each on what was expected, what happened, and the main caveats.
2. **The project.** A few sentences on what it builds, its stakes and the period covered, with the plugin version or versions.
3. **Timeline.** The phases, and the changes to the method or its settings over the period, with why each was made (question 4).
4. **What the measures showed.** One table: measure, what it counts and which way is better, target, then a value per phase or overall.
5. **Cost.** Tokens per merged PR and by role, and what the spend bought.
6. **Findings.** One short section each, with the evidence linked: what happened, what it suggests, and the test results.
7. **Learnings for the plugin.** Only those that passed the tests, each with its rung, its goal tag and a recommendation. Keep the list short: three or four strong items beat ten weak ones. Put the rest under a heading for items considered and not taken, each with the reason.
8. **Learnings for the project.** Rung (a) items, for the project's own lead or owner.
9. **Questions for the owner.** Goal conflicts and gaps, each with the options, a recommendation and its long-term effect.
10. **Sources.** What was read, at which commit or date, and what wasn't available.

## After the report

The owner decides what happens next. A learning for the plugin usually becomes an issue or a decision record in the plugin's repository, written without the project's private details. A learning for the project goes through that project's normal process. If this guide itself got in the way, add a short note at the end of the report saying how, so the guide can be improved.
