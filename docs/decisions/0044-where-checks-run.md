# 0044: Where the merge check runs is a setup choice, local by default

- **Status:** Accepted
- **Date:** 2026-12-05
- **Related:** refines [0037](0037-one-list-of-ci-checks.md) (which checks count) and [0030](0030-default-required-checks.md); extends [0027](0027-permissions-are-a-snippet-the-human-applies.md) (the settings snippet); builds on [0003](0003-risk-tiers-from-the-diff-and-the-merge-gate.md) and [0024](0024-merge-gate-reads-rules-from-the-default-branch.md); refined by [0086](0086-a-light-merge-check-for-documents.md) (a PR that changes only documents) and [0087](0087-the-owner-chooses-the-scheduled-run.md) (how often the independent run happens, or not at all); task 97; the Phase 4B design. Not a supersession: one list of required checks stays.

## Context

Every PR a project's agents open runs its lint and tests at least four times: once each by the worker, the reviewer and the delivery manager on the agents' machine, and again on GitHub Actions, whose `lint` and `test` checks the merge gate requires. On a private repository the Actions runs are billed by the minute. On the first alpha-test project, the template workflow (run on every PR push and on every push to the default branch) used up the account's included minutes within three days. GitHub then refused every job and nothing merged for hours, until the owner switched to a local check that posts a commit status. The owner's reason is the duplicate work as much as the cost.

A local check moves trust. GitHub no longer runs the check: a script on the agents' machine posts a commit status with the owner's login, and any process holding that login can post one. GitHub keeps only the latest status for each name and the gate reads only that one, so an agent that posts "success" could replace a real failure, not just fill a gap. The likely mistake is not an attack but an agent whose check stopped for a reason outside the code (a lock wait timing out, say) posting "success" to keep going.

## Decision

Where the merge check runs is a setup choice, stored as `[checks] where` in `.factory/config.toml`. The file is Tier C, so agents can't change it. The commands that act on it (`gc-factory tier merge`, `gc-factory checks`) read it and branch, so no brief describes either mode.

- `"local"`: `gc-factory checks <PR>` runs the project's checks on the PR's head merged with the default branch, in a clean worktree, and posts a commit status.
- `"actions"`: GitHub Actions runs them on each PR, and `gc-factory checks` waits for the result.
- `factory-init` recommends local. A config with no `where` key means `"actions"`, which is today's behaviour, so an upgrade never changes a project's checks without the owner.
- In local mode the CI workflow runs nightly and on request, not on each PR. In Actions mode it is made cheaper.

**Safeguards**, none of which adds brief text:

1. The settings snippet denies agents' `gh api` calls that name commit statuses (`Bash(gh api *statuses*)`), as it denies merge calls, and `gc-factory doctor` requires the rule. Only `gc-factory checks` posts the status. Agents can't post a check run at all: GitHub accepts check runs only from a GitHub App, never from a personal login.
2. The status's run record names the default branch's commit it was tested against, and the gate accepts it only when that is the default branch's current tip. So any merge forces a fresh run, which also catches two PRs that pass alone and break together, before either merges.
3. The gate takes a required check from GitHub's check runs only, unless the config names it as a commit status. Today a commit status of the same name satisfies any required check, in either mode.
4. The nightly GitHub run is the independent check, and a nightly failure on code that passed locally is stop-the-line.

**The contract for the local status**, which the gate reads and `gc-factory checks` writes:

- **Name** (the status's `context`): `gc-factory/checks`, held in `config.CHECK_STATUS_CONTEXT`. A project can't name it in `[checks] required`: local mode requires it, and the gate refuses such a config.
- **Where:** a commit status on the PR's head commit, posted with `POST repos/<repo>/statuses/<head sha>` by `gc-factory checks` alone. The commit it is posted on is the tested head: a status posted on one commit can't describe another.
- **State:** `success` when every step passed, `failure` when a step failed, `error` when the run couldn't finish (a merge conflict with the default branch, a lock wait that timed out, a missing command), `pending` while it runs.
- **Description (the run record):** `base=<sha> <step>=<result> ...`. `<sha>` is the full 40-character lowercase SHA of the default branch's commit that the head was merged with for the run. Each `<step>` is the name of a configured check step, in the order run, and `<result>` is `pass`, `fail` or `error`. For example `base=3f9c0e...1a lint=pass test=pass`. GitHub limits a description to 140 characters; the `base=` token always comes first and is never shortened, and the step list is cut short, ending `...`, if it doesn't fit.
- **Target URL:** optional. It may link a fuller record of the run, such as a PR comment with each command and its output. The gate doesn't read it.
- **How the gate checks it** (agent merges, local mode): it reads the head commit's combined status, takes `gc-factory/checks`, and accepts it only when the state is `success` and the `base=` SHA equals the current tip of the default branch, read from `git/ref/heads/<default branch>` at the time of the check.

Tier C PRs are merged by the owner, outside the gate. For them the queue needs a passing local status before it shows the PR as ready for the owner, and says when the status was tested against an older tip, but doesn't hold the PR back for it: a rule that silently kept Tier C PRs from the owner whenever the default branch moved would repeat the stalls this work removes.

Alternatives considered:

- **GitHub Actions only, with a cheaper template.** Still runs every check twice.
- **A documented local option, with Actions as the default.** The analysis leaned this way, because Actions is independent of the agents. The owner chose local because the duplicate work is the reason, not only the bill.
- **A default by visibility, Actions for public repositories where minutes are free.** Not taken, for the same reason.
- **`gc-factory tier merge` running the check itself just before it merges**, so agent merges trust no posted status. Stronger, but costs more to build and makes every merge wait for a full run.
- **A self-hosted GitHub runner on the owner's machine.** It bills no minutes, can run GPU tests and posts results a personal login can't forge. Stronger, but more to set up and run.

## Consequences

- Each merge waits for a local run against the latest default branch, so parallel PRs queue for the machine.
- A fault seen only on a clean machine (a missing dependency, a test that passes only with local data) is caught within a day rather than before merge.
- A GitHub runner has no GPU, so for a project with GPU tests the nightly run checks only the CPU part.
- The deny rule matches a command's text, so like the merge rules it is a second line of defence: an endpoint passed in a file, or an allowed command that runs another command, gets past it. Rules match case-sensitively. Whether GitHub's REST API accepts another spelling of the path (`Statuses`) was not checked, because this work makes no network calls; no rule is added per spelling.
- Between the gate's read of the tip and GitHub's merge a few seconds pass, and a merge by another agent in that window goes untested until the nightly run.
- After the pin is refreshed, `gc-factory doctor` fails in every project until its owner re-applies the snippet (`gc-factory settings`). That is intended.

**Confirm later:** the wording of the contract and the Tier C queue behaviour; undo by a new record that supersedes this one.
