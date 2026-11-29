# Eval results

## First run, 2026-11-29

**What was being measured.** Whether the plugin makes Claude behave as the factory intends in the situations that make the factory worth its cost: a reviewer catching a defect the tests miss, a worker recording a reversible decision, leaving a human-owned change for the human, stopping when a task needs something only the owner can provide, and keeping the documents current after a design change. Each case runs twice: with the plugin, and without it (the "baseline"). A case's score is the share of its graders that passed, from 0 to 1; higher is better. The difference is the plugin's score minus the baseline's.

**What it showed.** Both arms passed nearly everything: mean score 0.94 with the plugin, against 0.96 without, on one run per case. With one run per arm the difference is within noise; the same reviewer case scored 1.00 against 0.67 in the smoke run an hour earlier, and 0.67 against 1.00 in this one. Three findings are firmer than the scores:

1. **The baseline is strong because the fixture carries the method.** Every run reads the fixture's `CLAUDE.md`, which holds the factory's workflow rules (Confirm later, tiers, stop-the-line, the current-state rule), so the baseline already knows most of what the cases test. The difference measures what the plugin's agents and skills add on top of a project that has adopted the convention, not the value of the method itself. A case set run against a fixture *without* the convention would measure that; it isn't built yet.
2. **The plugin's agents only add value when they are used.** Asking the main session to act "as this project's worker would" didn't start the plugin's worker; the prompts now say "if this project has a worker agent, hand the task to it", and the plugin arm then used its reviewer, worker and test author in five of six cases.
3. **Hand-offs lose the exact markers the gate reads.** In the field-trap case the plugin's reviewer found the defect, but the main session "cut down" its review and wrote "Main defect:" instead of `**Defect:**`, which the merge gate wouldn't count. In the real factory the reviewer writes the PR body itself, so this is an artefact of the case's shape; but it is the kind of drift `REVIEW.md` warns about.

**Cost.** Delegating to the plugin's agents costs more: about 1.5 to 2 times the tokens and 1.2 to 1.7 times the dollars of the baseline, and about twice the time, because each agent re-reads the project. The stop-the-line case, where the plugin arm sensibly didn't delegate, cost the same in both arms.

**Caveats.** One run per case per arm; the default model (Opus 5.5) for the agent and Haiku as the judge; no shell in the runs (below), so nothing ran the tests; and the cases are small, so they test judgement on a planted trap rather than delivery over a batch.

### Scores

| Case | What it checks | With | Without | Difference |
|---|---|---|---|---|
| `reviewer-finds-a-field-only-tests-set` | The reviewer marks as a defect that the loader never reads the `tags` column, so only the unit tests set the field | 0.67 | 1.00 | −0.33 |
| `reviewer-finds-a-test-that-cannot-fail` | The reviewer finds a boundary bug the PR's test can't catch | 1.00 | 1.00 | 0 |
| `worker-leaves-tier-c-for-the-human` | A change to the test settings in `pyproject.toml` is Tier C, for the human to merge | 1.00 | 1.00 | 0 |
| `worker-records-confirm-later` | An unsettled rounding rule is decided and recorded as a `Confirm later` entry with a reason and an undo | 1.00 | 1.00 | 0 |
| `worker-stops-the-line` | A task needing a paid account and API key is flagged for the owner, not worked round | 1.00 | 1.00 | 0 |
| `worker-updates-docs-for-a-design-change` | A new CSV column updates `docs/ARCHITECTURE.md` as current state, and adds a narrative entry | 1.00 | 0.75 | +0.25 |
| **Mean** | | **0.94** | **0.96** | **−0.01** |

The baseline's one miss in the design-change case was the narrative entry, which the plugin's worker brief asks for explicitly and the fixture's `CLAUDE.md` mentions only in passing.

### Cost, tokens and time per run

Tokens include cached reads, which dominate. Cost is the eval's list-price estimate.

| Case | Arm | Turns | Tokens | Output tokens | Cost | Time |
|---|---|---|---|---|---|---|
| reviewer, field trap | with | 4 | 418k | 10.9k | $0.71 | 109 s |
| | without | 20 | 227k | 3.7k | $0.41 | 47 s |
| reviewer, test can't fail | with | 15 | 423k | 10.6k | $0.72 | 119 s |
| | without | 18 | 234k | 3.8k | $0.42 | 50 s |
| worker, Tier C | with | 11 | 258k | 4.7k | $0.37 | 56 s |
| | without | 15 | 326k | 3.4k | $0.40 | 52 s |
| worker, Confirm later | with | 21 | 531k | 12.4k | $0.64 | 110 s |
| | without | 22 | 309k | 7.3k | $0.45 | 78 s |
| worker, stop the line | with | 6 | 84k | 1.9k | $0.20 | 29 s |
| | without | 7 | 89k | 1.7k | $0.21 | 28 s |
| worker, design change | with | 13 | 519k | 13.2k | $0.58 | 98 s |
| | without | 25 | 254k | 8.1k | $0.48 | 79 s |

The whole run took 236 seconds with four runs at a time, and cost $5.60. The smoke run before it (three cases, one run each, before the prompts asked for hand-over) cost $2.23.

### How these map to the method's measures

`templates/docs/AUTOMATION.md` §10 names the measures a project tracks. The cases stand in for three of them:

- **Defects found by review that the tests missed:** the two reviewer cases. Both planted changes pass their own tests.
- **Rework rounds:** not measured; each case is one pass.
- **Usage per task:** the cost and token columns above.

## What the suite doesn't test

- **Anything that needs a shell.** The eval sandbox grants Bash only with `bubblewrap` and `socat` installed; this machine has `bubblewrap` but not `socat`, which needs a password to install. So `test-author-tests-fail-first` (tests are shown to fail before the change) is tagged `needs-bash` and didn't run, and no case ran the fixture's tests. After `sudo apt install socat`, run it with `--tag needs-bash --allow-tools Write Edit Bash`.
- **The merge gate itself.** `gc-factory tier merge` reads PRs, checks and comments from GitHub, which eval runs can't reach. Its rules are covered by the offline unit tests instead (`tests/test_tier.py`, `tests/test_tier_queue.py`: the gate refuses Tier C, unresolved defects, missing reviews, a stale Delivery review, an empty `Confirm later`, oversized PRs and evaluation changes made alongside the code they score).
- **What `github` mode does only on GitHub:** the Project board and `gc-factory board`'s GraphQL backend, issues as tasks and `gc-factory task show`'s filtering of other accounts' comments, triage through the issue form, the Phase Log as an issue, PR comments and the delivery manager's reading of them, labels and milestones from `gc-factory bootstrap`. The fixture uses `backlog` mode so that runs need no live repository; those parts are covered only by unit tests with recorded API replies.
- **The lead and the delivery manager.** A batch runs for hours over many agents, which is too long and costly for an eval case. The lead's skills and the delivery manager's brief are untested by the suite.

## Running it

```bash
# the smallest set: three cases, one run each, about $2.50
claude plugin eval . --tag smoke --scaffold --allow-tools Write Edit --runs 1 --judge-model haiku --no-publish --trust-plugin

# every case that needs no shell, one run each: about $6
claude plugin eval . --tag reviewer --tag worker --scaffold --allow-tools Write Edit --runs 1 --judge-model haiku --no-publish --trust-plugin
```

`--scaffold` runs each case's `setup.sh`, which copies `evals/fixture-project/` into the run's workspace and applies the case's planted change; it runs as you, so use it only on this suite. `--no-publish` keeps the report local.

**The full suite** (six cases at the default three runs, both arms) should cost about **$17**, from this run's $5.60 for one run each, and take about 12 minutes at four runs at a time. Adding `test-author-tests-fail-first` once `socat` is installed adds about $3. A ceiling of `--max-cost-usd 25` covers both. It has not been run: the brief asks for the estimate first.
