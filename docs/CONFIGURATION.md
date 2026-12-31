# Configuration

Each project's factory settings live in one file, `.factory/config.toml`, which `factory-init` writes. Every key is optional. The defaults give a safe, strict setup: a missing key never loosens a rule. `gc-factory config show` prints the merged settings, and `gc-factory config check` validates the file. A key the plugin no longer reads is refused, with a message that names it as removed and says to delete the line; every command refuses such a config, `gc-factory upgrade` included.

**A change is a question.** The values are the owner's choices, so a change to one goes in a PR of its own, with at most its narrative entry or decision record beside it. `gc-factory tier classify` blocks a PR that mixes it with other work, and the current setting holds until the owner merges the question.

**Why TOML in `.factory/`.** TOML has comments and is easy to read, and Python reads it with the standard library (Python 3.11 or later), so the plugin needs no install step. A folder of its own keeps it apart from the permission settings in `.claude/`, so `factory-init` can create it. Agents must not edit those settings files; a shell write can still reach them (`docs/RISKS.md` entry 13).

**Who owns it.** The file is Tier C: agents propose changes in a PR, and the human merges them. The merge gate reads it from the default branch on the remote, not from the branch it is judging, so a branch can't carry a looser copy. The gate takes that branch's name from GitHub (`gh api repos/<repo>`, for the `origin` remote's repository) and fetches it from `origin`. It reads that branch with the checkout's replace refs (`git replace`) ignored, whatever the checkout's `core.useReplaceRefs` says, so a local replacement can't change what the branch's config reads as. Until the default branch has a config file (a new repo), the gate uses the working tree's and says so. If it can't read the branch at all (GitHub unreachable, the fetch failing or timing out, no such branch on `origin`, an invalid file there, or a `[project] repo` that differs from the `origin` remote's), `gc-factory tier`, `board show`, `status`, `protect`, `config show --gate` and `config get --gate` stop with a one-line error rather than judge by the working tree's copy, so they don't work offline.

**Commands from the config.** A command the scripts run from the config, such as `[lead] setup_command`, runs without a permission prompt, so the scripts read it from the default branch in the same way, and never from the working tree. The new-repo fallback doesn't apply: until the default branch has a config file, or when it can't be read, the command doesn't run, and the script says why.

**Patterns.** One rule throughout: a pattern without a `/` matches a file's name in any folder (`CLAUDE.md`, `*.lock`); a pattern with a `/` matches the whole path from the repo root (`src/*`). `*` matches across folders, so `src/*` covers everything under `src/`.

## `[project]`

| Key | Default | Meaning |
|---|---|---|
| `repo` | the `origin` remote | `owner/name` on GitHub |
| `owner` | empty | The only GitHub login whose issues, PRs and comments agents trust. While empty, the gate trusts no review, and the task commands, `gc-factory board show` and `gc-factory tier queue` refuse to run. Agents post as the owner's account too, so this is also whose reviews the gate reads |
| `default_branch` | `"main"` | The branch PRs merge into, as the lead's tidy-up and the installed templates name it. The merge gate doesn't use it to choose the branch it reads: it uses GitHub's default branch, and warns if the config on that branch names another |

A config that still has `[project] tracking` (tasks are always GitHub issues, so there is nothing to choose; [decision record 0038](decisions/0038-tasks-are-always-github-issues.md)), `[docs] backlog` or `[project] areas` is refused the same way, with a message that says to delete the line. A config that still has a `[github]` section, which held the Project board's owner and number before status was worked out from GitHub ([decision record 0035](decisions/0035-tasks-are-issues-with-status-worked-out.md)), is refused like a removed key, with a message that says to delete the section and its lines.

## `[docs]`

The documentation convention's paths. Change them only to map an existing repo's documents onto the convention (`docs/ADOPTION.md`). The tier rules follow these paths.

| Key | Default | Tier |
|---|---|---|
| `claude` | `CLAUDE.md` | C |
| `readme` | `README.md` | A |
| `concept` | `docs/PROJECT_CONCEPT.md` | C |
| `architecture` | `docs/ARCHITECTURE.md` | B |
| `plan` | `docs/PROJECT_PLAN.md` | B |
| `automation` | `docs/AUTOMATION.md` | C |
| `review` | `docs/REVIEW.md` | B |
| `deferred` | `docs/DEFERRED_WORK.md` | A |
| `risks` | `docs/RISKS.md` | B: the risks the owner has accepted, so an entry added or removed outside the milestone report needs a `Confirm later` entry. `gc-factory upgrade` adds it to a project set up before it existed |
| `narrative` | `docs/PROJECT_NARRATIVE.md` | A |
| `decisions` (folder) | `docs/decisions` | B |
| `phases` (folder) | `docs/phases` | A |
| `narrative_entries` (folder) | `docs/narrative` | A: one file per narrative entry, folded into `narrative` by `gc-factory narrative fold` at each milestone |
| `milestones` (folder) | `docs/milestones` | C by default: a milestone report is the human's sign-off. B when `[milestones] sign_off` is `"none"`, and agents merge it |

The operating notes, `docs/OPERATING.md`, have no key: `CLAUDE.md` imports them by that path in fixed template text, and a key would split the file the gate holds at Tier B from the file every agent reads (decision record [0060](decisions/0060-operating-notes-in-a-tier-b-file.md)). A `[docs] operating` key is refused as unknown.

## `[tiers]`

**Always Tier C, whatever the config says:** `.factory/*`, `.claude/*`, `.github/*` (the CI workflows included), `CLAUDE.md` and `CLAUDE.local.md` in any folder (Claude Code loads nested ones too, and `CLAUDE.local.md` beside each), `.mcp.json` (the project's MCP servers, which Claude Code reads from the root one; the rule matches the name in any folder), and the `claude`, `automation`, `concept` and `milestones` paths above (the `milestones` path unless `[milestones] sign_off` is `"none"`). A needs-human PR or task is Tier C too.

**Always Tier B at least:** the operating notes, `docs/OPERATING.md` (above). A `tier_b` list doesn't drop it, and a `tier_c` entry can raise it to Tier C. A change that adds an `@` import to it, renames a file onto or off it, deletes it, or leaves it as anything but a regular file (a symlink, or a path through one) is Tier C. `gc-factory upgrade` adds it to a project set up before it existed.

**Tier C unless `early_project` is on:** `.gitignore` in any folder, the files that define the checks (`check_config_names`, and `[tool.*]` changes or renames of `split_toml` files), and the `tier_c` entries that are in the default list (`Dockerfile`, `.dockerignore`). With the setting on, these are Tier B, unless another Tier C pattern also matches the file.

| Key | Default | Meaning |
|---|---|---|
| `tier_c` | `["Dockerfile", ".dockerignore"]` | Added to the fixed Tier C list. For example a security-sensitive module, or the code that talks to third parties |
| `tier_b` | `pyproject.toml`, `requirements*.txt`, `*.lock`, `package.json`, `package-lock.json`, `Cargo.toml`, `go.mod`, `go.sum`, `.terraform.lock.hcl`, `Gemfile` | Added to the decide-and-record documents (`architecture`, `plan`, `review`, `risks`, `decisions`). Dependencies and contracts belong here |
| `test_infrastructure` | `conftest.py` under `tests/` folders | Tier B, because it keeps every other test honest. Also exempt from `check_config_names` |
| `check_config_names` | `Makefile`, `.pre-commit-config.yaml`, `conftest.py`, `pyproject.toml`, `pytest.ini`, `tox.ini`, `setup.cfg`, `ruff.toml`, `mypy.ini`, `pyrightconfig.json`, `.coveragerc`, `tsconfig*.json`, ESLint, Prettier, Jest, Vitest and Playwright configuration, and their dotted forms | The files that define the checks, Tier C by name in any folder, because each tool takes the nearest one it finds: a two-line `pytest.ini` can replace the test settings |
| `early_project` | `false` | `true`, for a new project with no settled checks: the paths in "Tier C unless `early_project` is on" above are Tier B, so agents merge them after the independent review with a `Confirm later` entry, and each reason names the setting. Other `tier_c` entries and everything always Tier C stay Tier C, the CI workflows included: a workflow can read every repository secret and ask for write access, so one an agent merged could push or merge a Tier C PR without going through the merge gate. An agent could weaken a check's configuration with only the reviewer to catch it. Turn it off once the checks have settled. Owner-set: the file is Tier C (decision record [0042](decisions/0042-early-project-tiers.md)) |
| `split_toml` | `["pyproject.toml"]` | Exact paths of TOML files where a change inside a `[tool.*]` table, or to a table header, is Tier C, and anything else (such as dependencies) follows the other rules. The gate reads the file at the head to tell, because a patch's context lines don't show which table a line is in. Renaming the file away is Tier C |

### `[tiers.infra]`

Infrastructure files. Every change to one is Tier C, whatever it changes, including a file moved out of one of these paths: a one-line change can open access to the public, change who pays or destroy stored data, and the lines that show it are often not the ones that changed (decision record [0036](decisions/0036-every-infrastructure-file-is-tier-c.md)). In a project with no such files the rule never fires.

| Key | Default | Meaning |
|---|---|---|
| `paths` | `infra/*`, `*.tf`, `*.tf.json`, `*.tfvars`, `*.tfvars.json`, `*.tftpl` | Infrastructure files, added to the Tier C list |

The default covers an `infra/` folder and Terraform's own files, including the template files (`*.tftpl`) that `templatefile()` reads. `gc-factory config get tiers.infra.paths` prints the list in force: the default until the project sets its own. A name can't show that Terraform reads a file with `file()`, so keep such files under `infra/` or add them to `paths`. Terraform's provider lock file, `.terraform.lock.hcl`, is Tier B like any other dependency lock, so a routine provider upgrade doesn't wait for the owner. A project that uses another tool (OpenTofu, Terragrunt, Packer, Bicep, Pulumi, CDK, CloudFormation and so on) keeps its files under `infra/` or adds them to its own `paths`. Setting `paths` replaces the default list, so keep its entries and add yours:

```toml
[tiers.infra]
paths = ["infra/*", "*.tf", "*.tf.json", "*.tfvars", "*.tfvars.json", "*.tftpl", "*.bicep", "Pulumi.*.yaml"]
```

The gate matches file names only; it doesn't read a file to decide whether it is infrastructure. The config `factory-init` writes leaves `paths` unset, so a project follows the plugin's default until it sets its own.

## `[checks]`

| Key | Default | Meaning |
|---|---|---|
| `required` | `[]` | CI check names that must have run and passed, as check runs unless `statuses` names them. Every other check reported on the head commit must have passed too, so a failing check blocks the merge whether it is named or not. **Empty:** there must also be at least one check run, unless `where` is `"local"`. Name them once CI is settled; in Actions mode `factory-init` writes `["checks"]` (the one job of the workflow) beside the CI workflow it installs for a Python project or an empty repository (including when `--with-ci` installs it beside the project's own workflows), and leaves the list empty otherwise; in local mode it stays empty, because the gate requires `gc-factory/checks` by itself, matching any branch ruleset (decision records [0030](decisions/0030-default-required-checks.md) and [0037](decisions/0037-one-list-of-ci-checks.md)) |
| `statuses` | `[]` | Required checks that a CI service reports as commit statuses rather than check runs, such as `["ci/jenkins"]`. Each must also be in `required`, and neither list may name `gc-factory/checks`, which local mode requires by itself; the config is refused otherwise |
| `where` | `"actions"` | Where the merge check runs. `"actions"`: GitHub Actions runs the checks on each PR. `"local"`, the value `factory-init` recommends: `gc-factory checks` runs them on the agents' machine and posts the commit status `gc-factory/checks`, and GitHub also runs them as an independent check, as often as `scheduled_run` says. `gc-factory init` writes the key, `"local"` unless `--checks actions` is given, and installs the matching workflow template (none in local mode with `scheduled_run = "none"`); a kept config's own `where` decides, and `init` refuses a `--checks` that disagrees with it; local is recommended for every repository, public or private, because running the same checks locally and on GitHub for each PR is duplicate work. A config with no `where` key means `"actions"`, so an upgrade changes nothing. `gc-factory doctor` fails in local mode when `lint` or `test` is empty, and for a private repository in Actions mode warns with the billed minutes per merged PR, estimated from the last 30 pull-request runs (each job rounded up to a whole minute), or with a rule of thumb of about 5 to 10 minutes per merged PR when there are none; GitHub Free includes 2,000 minutes a month for private repositories. Owner-set: the file is Tier C (decision record [0044](decisions/0044-where-checks-run.md)) |
| `setup` | `""` | The worktree setup command, such as `"uv sync"`: `gc-factory checks setup` runs it in an agent's worktree, and the local merge check runs it first. It must not install git hooks or other shared state. Empty: the step is skipped |
| `lint` | `""` | The lint command, such as `"uv run ruff check . && uv run ruff format --check ."`: format check, lint and type check. `gc-factory checks` refuses to run without it, and the local merge check posts `error` |
| `test` | `""` | The offline test suite, such as `"uv run pytest -q"`. Empty is refused as for `lint` |
| `docs_test` | `""` | Local mode only: the command the merge check runs in place of `test` on a PR that changes only documents, with the same `wrapper` and `timeout_minutes`. A document is a `*.md` file that matches none of `[size] tests`. Empty: such a PR runs `setup` and `lint` and no tests. Set it when the project's tests read its Markdown, or its Markdown is part of the product (prompts, site content); to run the full tests on documents too, give it the same command as `test`. **The risk:** in a project that needs it and hasn't set it, a document change that breaks a test can merge, and the scheduled GitHub run or the next code PR finds it (with `scheduled_run = "none"`, only the next code PR does). A plugin version without this key refuses a config that sets it, so update the plugin before setting it. Owner-set: the file is Tier C (decision record [0086](decisions/0086-a-light-merge-check-for-documents.md)) |
| `wrapper` | `""` | A prefix for the lint, test and `docs_test` commands (not setup), for something a project needs around them, such as a lock on a shared GPU: `"flock -w 3600 /tmp/gpu.lock"`. A wrapper that exits non-zero without running the command, as a lock wait that times out does, fails the step. Applies to `gc-factory checks` only: the CI workflow templates run no wrapper |
| `timeout_minutes` | `60` | The limit for each step, and for the wait for GitHub's checks in Actions mode. A step that runs longer is stopped, with everything it started, and counts as `error`. Applies to `gc-factory checks` only: the CI workflow templates have the job's own limit instead, `timeout-minutes: 30` |
| `scheduled_run` | `"daily"` | How often GitHub runs the full tests: `"daily"`, `"weekly"` or `"none"`. `gc-factory init --scheduled-run` writes the key (only when it isn't daily) and installs the local-mode workflow with the same schedule (`17 3 * * *`, or `17 3 * * 1` on Mondays), or no workflow. It refuses `weekly` or `none` in Actions mode, `none` with `--with-ci`, and a value that disagrees with a kept config. `gc-factory status` and `lead start` count a run late after its interval plus 2 hours (26 hours, or 7 days 2 hours), and print `nightly:` or `weekly:`; a run still unfinished 26 hours after it was created is stuck either way. With `"none"` they print no line and read nothing from GitHub. **What `none` gives up:** nothing outside the agents' machine ever runs the tests of a local-mode project, so a fault seen only on a clean machine, or a wrong local result, can stay unseen. **Changing it later:** nothing reads the workflow's cron line, so change the workflow's schedule too (for `none`, remove the schedule or the workflow). That takes two Tier C PRs, because the gate takes a setting change only in a PR of its own: the setting first when running less often, the workflow first when running more often ([adoption guide](ADOPTION.md)). A plugin version without this key refuses a config that sets it, so update the plugin before setting it. Owner-set: the file is Tier C (decision record [0087](decisions/0087-the-owner-chooses-the-scheduled-run.md)) |
| `nightly_workflow` | `"ci.yml"` | The workflow file under `.github/workflows/` whose latest scheduled run `gc-factory status` and `gc-factory lead start` report, and where to look if it didn't run. Not owner-set. Both workflow templates are installed under this name. `scheduled_run` says how often that run is due. Hosted runners have no GPU, so for a project with GPU tests the scheduled run checks only the CPU part |

`gc-factory checks` runs each command through the shell (`sh -c`), so a command may chain steps with `&&`; with a wrapper it runs as the wrapper's words followed by `sh -c <command>`. `factory-init` writes the uv defaults for a Python project or an empty repository, and the `CLAUDE.md` template names `gc-factory checks` instead of the commands. Every mode reads these keys from the default branch, as the gate reads its rules (`gc-factory config get checks.test --gate` shows them), never from the working tree. The settings snippet allows `gc-factory` without a prompt, and its deny rules match only the command an agent types, not the ones a script runs, so a command read from the working tree would let an uncommitted edit to `.factory/config.toml` run anything. Reading the default branch means only a change the owner merged changes what runs. The snippet's uv allow rules are still needed: agents also run a tool directly, such as one test file while they work.

Two workflow templates ship, copied once into a project, which then owns them. `ci.yml` (Actions mode) runs one job, `checks`, on pull requests, once a night and on request, cancels a PR's older run when it is pushed again, and does not run on pushes to the default branch: the nightly run catches two PRs that pass alone and break together. `ci-local.yml` (local mode) runs the same job on a schedule (nightly, or weekly with `scheduled_run = "weekly"`) and on request only, as the independent check of the default branch; `scheduled_run = "none"` installs neither template. Both run `[checks]` `setup`, `lint` and `test` in order from `.factory/config.toml` and stop at the first failure. They apply neither `wrapper` nor `timeout_minutes`: the job's only limit is its `timeout-minutes: 30`, which a project raises in its own copy if its checks take longer on a hosted runner, and in local mode a scheduled run stopped by it is reported as didn't finish (GH-12). GitHub's hosted runners have no GPU, so a test that needs one must skip itself when none is present, or every scheduled run fails.

`gc-factory checks <PR>` in local mode refuses a PR that is closed, based on another branch or from a fork, posting nothing. It fetches the default branch and the PR, merges the head into the default branch's commit in a new detached worktree under the system temporary directory, runs `setup`, `lint` and `test` there (on a PR that changes only documents, `docs_test` in place of `test`, or neither when it is empty), and posts the status on the head: `pending` first, then `success` only when every step that ran exited 0, `failure` when a step failed, and `error` when the merge conflicted or a step timed out, was killed by a signal (a negative exit code, 137 or 143), couldn't start or was interrupted. It removes the folder it created and prunes the worktree's record, and touches no other worktree. A head that already has a passing run against the default branch's current commit is not run again. The run record is `base=<sha>` followed by each step run, in order, as `<step>=pass`, `fail` or `error` (with `merge=error` for a conflict); steps not run are left out, except that `test=skipped` ends the record of a document-only PR that passed without tests. A line in the output and the log says when only documents changed and the full tests are not run. The changed files are those that differ between the default branch's commit and the merge, a renamed file counting under both names; if they can't be read, or there are none, the full tests run. The run record is at most 140 characters, GitHub's limit for a description: `base=` comes first and is never shortened, and a step list that doesn't fit is cut short and ends `...`. When a step didn't pass, ` | <reason>` follows in what room is left; a longer reason keeps its end, after `...`. For a failed step the reason is the first test on a `FAILED` or `ERROR` line of pytest's last short summary, with `(and <n> more)`, or else the output's last non-empty line. A step that didn't get to finish gives `cut off (after 60 minutes)` or `cut off (killed by signal 9)`. A merge conflict, an interrupt and a step that couldn't start add no reason. The command's last line carries the reason too (for those last two as well) and names `gc-factory checks <PR> --log` (decision record [0084](decisions/0084-merge-check-says-why-and-keeps-its-output.md)).

The merge check also writes its output to `gc-factory/checks/pr-<N>.log` in the repository's common git directory, so every worktree sees it: a line naming the PR, the head and the default branch's commit, then each step's heading, standard output and error, and result, or git's message for a conflict. Each run replaces the PR's log and deletes other PRs' logs older than 14 days. `gc-factory checks <PR> --log` prints its last 200 lines, and runs, fetches and posts nothing; with no log it exits 1. A log that can't be written is warned about and the check runs without it. `gc-factory checks` with no PR keeps no output. Only `gc-factory checks` posts the status: the snippet denies agents `gh api` calls that name commit statuses. In Actions mode the command posts nothing: it waits for GitHub's checks on the head, polling every 30 seconds for up to `timeout_minutes`, and prints the result.

GitHub holds two kinds of result for the head commit, and the gate reads them apart. A check run is what GitHub Actions and other GitHub Apps post, named by its job; only a GitHub App can post one. A commit status is what some CI services, deployment previews and coverage tools post, named by its context, such as `ci/jenkins`; anyone with write access to the repository can post one, including agents acting as the owner's account. So a required check is met only by a passing check run, unless `statuses` names it, when only a passing commit status of that name meets it. A required check reported only as a commit status is refused with a message that says so. Every other check run and commit status on the head commit must have passed too: a status with state `failure` or `error` blocks the merge, and one with state `pending` holds it until it finishes, whatever its name. So an optional tool that posts a failing status, a coverage report say, blocks every merge until it passes or stops posting. With `required` empty and `where = "actions"`, at least one check run must be reported; a commit status alone doesn't count.

In local mode (`where = "local"`) the gate also requires the commit status `gc-factory/checks` that `gc-factory checks` posts on the head commit. Its description is the run record, `base=<sha> <step>=<result> ...`, where `<sha>` is the full SHA of the default branch's commit the head was merged with for the run (decision record [0044](decisions/0044-where-checks-run.md) holds the contract). The gate accepts the status only when its state is `success` and its `base=` SHA is the default branch's current commit, which it reads from GitHub before it judges the PR and again just before it merges. So any merge to the default branch means a fresh local run before the next agent merge, which also catches two PRs that pass alone and break together. `gc-factory tier queue` applies the same rules and prints each reason as a note. For a Tier C PR, which the owner merges outside the gate, the queue waits for a passing local run before it shows the PR as awaiting the owner, and notes it when that run was against an older commit of the default branch rather than holding the PR back.

A check that a job skips reports as `skipped`, and a skipped check blocks the merge, named or not. Two kinds of condition need care:

- **On paths.** GitHub reports nothing for a workflow its `paths` filter skipped, so put a condition on which files changed in the workflow's `paths` filter, not in a job's `if:`.
- **On the event or anything else.** A job whose `if:` tests the event, the branch or another condition reports `skipped` whenever the condition is false. For example, a deploy job with `if: github.event_name == 'push'`, in a workflow that also runs on pull requests, reports `skipped` on every pull request and blocks every merge. Put such jobs in a workflow of their own that runs only on pushes to the default branch or on a schedule. Not running on the `pull_request` event isn't enough: a workflow triggered by any push, with no branch filter, also runs when the PR's branch is pushed, and its skipped job lands on the PR's head commit. Events about a PR's reviews (a submitted review, a comment on the diff) also report on its head commit, so a job conditioned on them skips there too. The optional Claude workflow avoids this by not listening to them: `@claude` works in issues, issue comments and a PR's conversation comments only.

So a check that runs only sometimes is fine only if it is not named in `required` and is never reported as `skipped` on a pull request.

## `[size]`

One size limit for every PR, so review stays effective. An oversized PR is split, with one sub-task per part.

| Key | Default | Meaning |
|---|---|---|
| `max_source_lines` | `400` | Lines added in source files |
| `max_total_lines` | `1500` | Lines added or removed in all files except generated ones |
| `source` | `["*"]` | What counts as source. A PR that changes a file counted as source or as a test needs a `Checks done:` line in its review |
| `not_source` | `*.md`, `*.rst`, `*.txt`, `docs/*` | Counted in the total, not as source |
| `tests` | `tests/*`, `*/tests/*`, `test/*`, `*/test/*`, `test_*.py`, `*_test.py`, `*_test.go`, `*.test.*`, `*.spec.*`, `*__tests__/*`, `e2e/*`, `*/e2e/*` | Counted in the total, not as source; also what the test change report reads |
| `generated` | `*.lock`, `package-lock.json`, `go.sum`, `.terraform.lock.hcl` | Not counted at all |

What counts follows what a reviewer has to read, the same way for every project. A removed source line counts towards `max_total_lines` but not `max_source_lines`: an edit of 300 lines counts 300 source lines and 600 in total. When the PR's first commit only reformats, and the owner account's latest "Independent review" comment names it on a `Formatting only: <sha>` line (which the reviewer writes after re-running the project's formatter on the commit's parent and getting exactly that commit), the size is counted from what changed after that commit, as GitHub's compare of it with the PR's head lists it. That holds only when the PR's commits form one line with no merge commit and none of them carries the test author's `Test-Author:` trailer: in a test-first task the reformat goes in a PR of its own. Any other named SHA is counted, and `gc-factory tier classify` says why. The commits and the compare are read only when a PR is over a limit and the review names a SHA.

## `[evaluation]`

For projects that score output quality with a command (an extraction benchmark, a model eval). Off while `command` and `triggers` are empty.

| Key | Default | Meaning |
|---|---|---|
| `command` | `""` | The command the lead runs, for example `make eval`. Subagents may not be able to run it, so the lead owns it |
| `triggers` | `[]` | A PR touching these needs an "Evaluation scores" comment naming its head commit, with `Before:` and `After:` lines; a fall needs a `Reason:` |
| `expectations` | `[]` | The expected answers, the scorer and its data. Tier B, and never in the same PR as a trigger path, because an agent could otherwise improve a score by moving the goalposts |
| `score_name` | `"overall"` | The score the comment reports |

## `[limits]`

`gc-factory config get --gate <key>` prints a value as the merge gate reads it, from the default branch on GitHub, as `config show --gate` does. The milestone report reads the autonomy settings this way, and `gc-factory usage` reads every key below the same way, once per run, so neither a branch's copy of the config nor an uncommitted edit can loosen one. If that read fails, `usage` uses, for each threshold, the lowest of the plugin's default, the working tree's value and the last fetched copy of the default branch, treats `weekly_resume` as off, and says so on its first line.

**Packages with and without a 5-hour limit.** Every package has a weekly limit, and some also have a 5-hour one. `gc-factory usage` works out which from each reply, so there is no setting, and moving between packages needs no change. With no 5-hour limit it prints `5-hour: no limit in force` and paces against the weekly limit alone.

| Key | Default | Meaning |
|---|---|---|
| `pause_at` | `90.0` | Usage percentage, on any limit in force, at which no new task starts. Tasks already running carry on, so use can go past it. The weekly limit's threshold can differ (see below the table) |
| `weekly_final_pause_at` | `99.0` | The weekly limit's threshold in the last five hours before the weekly reset, so that allowance about to expire is mostly used. It applies whatever `pause_at` is: a project that pauses at 70 also goes to 99 in those hours, unless this key is lowered. A value at or below `pause_at` turns this late rise off |
| `low_usage_at` | `50.0` | 5-hour usage at or below which `parallel_low` applies. No effect with no 5-hour limit |
| `parallel_low` | `10` | Tasks in progress at once while usage is low, and, with no 5-hour limit, until the weekly pause |
| `parallel_high` | `5` | Tasks in progress at once above `low_usage_at`. No effect with no 5-hour limit |
| `parallel_unreadable` | `3` | Tasks in progress when usage can't be read |
| `weekly_resume` | `false` | `true`: after a weekly usage pause that the late rise doesn't end, the lead resumes at the reset without waiting for the owner, for a low-risk project run with no oversight. `gc-factory usage` prints which case applies, reading the key from the default branch as the merge gate does (in a new repo, until the default branch has a config file, that means the working tree's copy); if that read fails, the lead waits. Owner-set: the file is Tier C |

**Setup asks for both thresholds.** `/gc-factory:factory-init` asks for `pause_at` and `weekly_final_pause_at` on every package, so the answers still hold after a change of package. It writes a figure here only when it differs from the default. Answering "no increase" to the second question writes `weekly_final_pause_at` with the value of the first answer.

**Before setting either to 100.** Setup gives this warning and asks you to confirm:

- agents may be cut off mid-task: pushed work is safe, but some may be repeated, and you have no Claude allowance left until the reset;
- work may not restart by itself, because the lead is cut off too: running `/gc-factory:lead-start` after the reset picks it up;
- it could cost money if paid extra usage is turned on in your Claude account, so check that setting first;
- for the last-5-hours figure, use may still not reach 100%, because work paused at the first figure has only five hours to use the rest: raising the first figure helps.

**A temporary weekly threshold.** When you tell the lead to carry on past the weekly threshold (or to stop sooner), it runs `gc-factory usage --threshold <percent>`. That replaces both weekly keys for this repository until the weekly reset, in every worktree and session on this machine. Every reading shows it on a `threshold:` line when it differs from `pause_at`. When you tell the lead to stop, it saves the value of `pause_at` (or your number), which also holds back the late rise until the reset. `gc-factory usage --threshold default` goes back to normal, late rise included. It is kept in the repository's git directory (`gc-factory/usage-threshold.json`), never in the config. The 5-hour limit, where there is one, always keeps `pause_at`.

**The late rise and `weekly_resume`.** When a weekly pause starts before the last five hours, and weekly use is below `weekly_final_pause_at`, the lead schedules a check for the start of those hours and restarts the held-back work if usage no longer pauses. Work restarted this way carries on past the reset without waiting for you, even with `weekly_resume` off. To keep the wait, set `weekly_final_pause_at` to the value of `pause_at`.

## `[milestones]`

| Key | Default | Meaning |
|---|---|---|
| `sign_off` | `"owner"` | Who signs off each phase. `"owner"`: the owner, by merging the milestone report, which is Tier C. `"none"`: the milestone reports folder is Tier B, so the lead merges the report through `gc-factory tier merge` after the independent review, with a `Confirm later` entry, and starts the next phase without waiting. The report's Tier C parts (the cost of failure in `CLAUDE.md`, the method notes in `docs/AUTOMATION.md`) go to the owner in a separate Tier C PR. For a low-risk project run with no oversight. Only these two values are accepted, matched exactly. Owner-set: the file is Tier C, and the lead reads it with `config get --gate` (decision record [0041](decisions/0041-milestone-sign-off-can-be-turned-off.md)) |

## `[pace]`

| Key | Default | Meaning |
|---|---|---|
| `priority` | `"parallel"` | What the project favours. `"parallel"`: up to two batch runs at once, batches of about 5 to 8 tasks and about 2 hours of work, a phase with several distinct features split into named epics; more work at once, milestones further apart. `"check-ins"`: one run at a time (the waiter, `gc-factory status --wait`, prints no `closing:` line), batches of about 3 to 4 tasks and about 1 hour, a phase of about ten tasks at most (the architect splits a larger one into consecutive phases); a milestone to review more often, and slower. Only these two values are accepted. Owner-set: the file is Tier C |

`gc-factory pace` prints what the value means for the run count, the batch size and the phase size. It reads the key from the default branch, as `[limits]` is read, so an uncommitted edit can't change it. It leaves alone the tasks in progress (`parallel:` from `gc-factory usage`, set by `[limits]`), which protects the usage allowance, and phases never overlap under either value. Decision record [0067](decisions/0067-pace-is-a-setup-choice.md).

## `[lead]`

| Key | Default | Meaning |
|---|---|---|
| `setup_command` | `""` | Run in the main checkout by `gc-factory lead start` and `finish`, for example `uv sync`. Read from the default branch as the merge gate reads it, never from the working copy, so an uncommitted edit, an unpushed commit or another branch checked out doesn't change what runs; both commands warn when the working copy names a different command. If the default branch can't be read, or has no config file yet, nothing runs and both say why. Owner-set: the file is Tier C |

## `[release]`

Whether each milestone is a release (decision record [0076](decisions/0076-projects-can-release-at-each-milestone.md)). The section is commented out in the template.

| Key | Default | Meaning |
|---|---|---|
| `at_milestone` | `false` | `true` makes each milestone a release: the report PR raises the version, and once it merges the lead tags the merge commit `v<version>` and publishes a GitHub release (`gc-factory steps release` prints the steps). Read from the default branch, as the merge gate reads its rules; an unreadable read means no release. To publish, the lead needs `Bash(gh release create:*)` in `.claude/settings.json`; `gc-factory settings` prints it, with a deny rule for `gh release delete`, when this is `true`. Without it the lead may be refused, and gives the owner the command. Owner-set: `.factory/config.toml` is Tier C |

## `[watch]`

For jobs that run for hours outside any agent, such as a long training run a worker launched detached. `gc-factory watch` (decision record [0055](decisions/0055-watch-long-jobs-with-a-script.md)) polls the project's status command from a background command, so a healthy job costs no model turns and a finish or a crash wakes the lead. The section is commented out in the template; set it when a project needs it.

| Key | Default | Meaning |
|---|---|---|
| `status_command` | `""` | The project's status command, run through the shell, with any wrapper, for example `ssh trainer '~/proj/scripts/run-status {job}'`. `{job}` is replaced by the job name. Empty: `gc-factory watch` refuses, saying to set it. Put it here and not in `CLAUDE.md` "Lead checks", which run each time the lead's waiter (`gc-factory status --wait`) wakes it |
| `interval_minutes` | `5` | Minutes between status calls |
| `failures_allowed` | `3` | Status-command failures in a row before the watcher exits as `unreachable` |
| `heartbeat_stale_minutes` | `30` | A running job whose heartbeat is older than this is `stale` |
| `first_look_minutes` | `60` | Minutes after the job's start for the first health check look |
| `late_look_minutes` | `30` | Minutes after the expected finish for the late look |

**Read from the default branch only.** The command runs through the shell, so it is read as the merge gate reads its rules (`config.load_for_gate`), never from the working tree: an agent's branch could otherwise point it at any command, outside the settings snippet's deny rules. If the default branch can't be read, or has no config file yet, `watch` stops with the reason and runs nothing. The file is Tier C, so only the owner's merge sets the command.

**The status command's contract.** Exit code 0, and a last non-empty line of standard output whose first word is one of:
- `running`, optionally with `heartbeat_age=<seconds>` anywhere on the line: the seconds since the job last wrote its heartbeat, measured on the job's own machine, so the two machines' clocks don't matter;
- `finished`;
- `failed`;
- `stale`, if the project prefers to judge its heartbeat itself.

Anything else counts as a failure of the command: a non-zero exit (ssh's 255 when the server can't be reached), no output, an unknown first word, or no answer within 120 seconds. The rest of the output is free text for the lead's looks (losses, step counts); `watch status` prints its last 40 lines.

An example status script, `run-status`, for a job that writes `runs/<job>/heartbeat` (touched every minute) and `runs/<job>/pid`, and `runs/<job>/exit` when it ends:

```bash
#!/bin/bash
dir="$HOME/proj/runs/$1"
tail -n 3 "$dir/log.txt" 2>/dev/null
if [ -f "$dir/exit" ]; then
  [ "$(cat "$dir/exit")" = 0 ] && echo finished || echo "failed exit=$(cat "$dir/exit")"
elif kill -0 "$(cat "$dir/pid")" 2>/dev/null; then
  echo "running heartbeat_age=$(( $(date +%s) - $(stat -c %Y "$dir/heartbeat") ))"
else
  echo "failed: the process is gone with no exit code"
fi
```

**Looks.** `gc-factory watch plan` prints two one-shot `CronCreate` looks in local time, with the minute pinned and nudged by one minute off :00 and :30: the first health check `first_look_minutes` after the job's start, and a late look `late_look_minutes` after the expected finish. A look whose time has passed is left out.

## `[permissions]`

The section is commented out in the template.

| Key | Default | Meaning |
|---|---|---|
| `confirmed_allow` | `[]` | Allow rules beyond the settings snippet that the owner has confirmed, as a list of strings. `gc-factory doctor` leaves them out of its `extra allow rules` warning, in either settings file. A rule is matched exactly as written: `Bash(gh release create)` doesn't cover `Bash(gh release create:*)`. It grants nothing: Claude Code reads permissions from the settings files alone. Owner-set: `.factory/config.toml` is Tier C, so the owner's merge is the confirmation. The doctor reads it from the checkout's config, as for its other checks |

## `[branch_protection]`

| Key | Default | Meaning |
|---|---|---|
| `admin_bypass` | unset | The owner's choice of branch protection on the default branch. `true`: protection, and repository admins may bypass it, which covers agents too, because they act as the owner's account. `false`: protection that nobody may bypass, so every change reaches the default branch through a pull request. Unset (no key, or no section): the owner hasn't chosen; it counts as no bypass in every comparison, so a missing key never loosens anything. Any other value is refused. `gc-factory config get branch_protection.admin_bypass` prints `true`, `false` or `null` for unset. Owner-set: the file is Tier C (decision record [0039](decisions/0039-branch-protection-with-an-admin-bypass.md)) |

**What `factory-init` writes.** It asks the owner: protection with the admin bypass (proposed), protection without it, or not now. It passes `gc-factory init --admin-bypass` or `--no-admin-bypass` for the first two, which write the section with `true` or `false`, and neither for "not now", which leaves the section commented out as the template has it. If the owner then declines to apply protection after seeing the dry run, the skill comments the section out again.

**Where it is read from.** `gc-factory protect` and `gc-factory doctor`'s `branch protection` line read it as the merge gate reads its rules (`config.load_for_gate`, above): from GitHub's default branch, never the working tree's `[project] default_branch`. Until that branch has a config file, they use the working tree's and say so. If the branch can't be read, `protect` stops with no write and exits 1, and `doctor`'s line is a `FAIL`; neither falls back to the working tree.

**`gc-factory protect [--dry-run]`.** It makes sure of two GitHub settings, reading them with `gh api` (which the settings snippet doesn't allow agents to call directly):
- a repository ruleset named `gc-factory` on the default branch (`~DEFAULT_BRANCH`), active, that requires a pull request with 0 approvals (the account that opens the PRs can't approve its own), refuses force pushes and refuses deletion of the branch. Its one allowed bypass actor is the repository admin role, and only with `admin_bypass = true`. It adds no required status checks, because the merge gate checks CI itself and a required check would also hold the owner's merges;
- GitHub's "automatically delete head branches", turned on.

It creates the ruleset when it is missing. When the ruleset falls short, it makes it active, puts the default branch back in its scope and empties its exclusions, adds each missing rule, and removes every bypass actor the config doesn't allow; it keeps the ruleset's other rules and stricter parameters, such as a higher approval count. A ruleset whose target isn't branches (tags or pushes) also falls short, but `protect` leaves its target alone, since a change could drop protection the owner set on tags: it says so and exits 1, and the owner sets the target to Branch, or deletes the ruleset so the next run creates it, in the repository's rules settings. It never deletes a ruleset, removes a rule, lowers a parameter, adds a bypass actor to an existing ruleset, touches any other ruleset or classic branch protection, or turns auto-delete off, and its only option is `--dry-run`. Rulesets layer (GitHub applies every active one, and the strictest rule wins), so adding `gc-factory` can't weaken a project's own protection. Without `--dry-run` it refuses while `admin_bypass` is unset, so it applies only a choice the owner has merged; `--dry-run` shows what it would set with no bypass. `--dry-run` is agent work; applying is the owner's step. It needs an account with admin rights on the repository, and otherwise stops with no write.

**Plans without rulesets.** A private repository on GitHub's free plan has no rulesets: `protect` says so, still turns on auto-delete (every plan has it) and exits 0, and `doctor` gives a `warn`.

**An existing project records its choice** in a config PR, because `gc-factory upgrade` never changes a project's config. `doctor` warns while the choice is unset; an agent opens a Tier C PR adding `[branch_protection] admin_bypass = true` or `false`, with the choice under "Decisions you approve by merging", and once the owner merges it, the owner runs `gc-factory protect`.

## The settings snippet

A plugin can't ship permission rules, so `factory-init` shows `templates/settings/settings.json` to the owner. When `.claude/settings.json` doesn't exist, on the owner's yes it writes the file into the setup PR with `mkdir -p .claude`, then `gc-factory settings > .claude/settings.json`, so the file is the snippet exactly ([0071](decisions/0071-factory-init-writes-a-new-settings-file-on-the-owners-yes.md)); otherwise the owner runs those two commands, or merges the snippet into the existing file. Agents never edit that file after setup. The snippet:

- **allows** the routine steps: editing files in the repo, `gc-factory`, the git commands the briefs use, pushing and deleting a `task-` branch, the uv defaults by name (`uv sync`, `uv run pytest`, `uv run ruff`, and no other `uv run`, which would run any command), and the `gh` commands for issues, PRs and runs. It allows no `gh api` or `gh project` command: `gc-factory status` and `gc-factory task triage` do the reads and the one label removal the briefs need;
- **denies** what agents must never do: `gh pr merge`, any `gh api` call that names a merge, any `gh api` call that names commit statuses (only `gc-factory checks` posts the merge check's status), and approving PRs (merging goes through `gc-factory tier merge`), pushing to the default branch, force pushes other than `--force-with-lease` to a task branch, forced worktree removal, deleting or editing the repository, secrets and variables, `gh auth`, editing the settings files, and reading or editing `.env` files and Claude Code's credentials.

With `[release] at_milestone = true`, the printed snippet also allows `Bash(gh release create:*)` and denies `Bash(gh release delete:*)`, so that a release, and with it the way back to its tag, isn't deleted ([0077](decisions/0077-the-settings-snippet-carries-release-permissions.md)). The allow rule matches every `gh release create` command by any agent in the project, at any time, not only the lead's at a milestone. The rules follow `at_milestone` alone. A project that turns the option on after setup adds the two rules itself; until then doctor's `release permissions` check warns.

File rules are written as `Edit(...)`, which covers every file-editing tool; a `Write(...)` rule is never matched. Claude Code ignores a project's `allow` rules until the folder is trusted, while `deny` rules apply at once.

**Kinds of rule.** Agents make no outbound requests, so this was read from the text that ships inside Claude Code 2.1.333, not from its documentation pages. That version matches a `Bash(...)` rule in one of three ways:

- **prefix**, a rule ending in `:*`: `Bash(gh pr merge:*)` matches `gh pr merge` and `gh pr merge` followed by a space and anything. It matches only up to a whole word, so `Bash(git push origin task-:*)` never matches `git push origin task-31-x`. A `*` earlier in such a rule is not expanded, so a rule can't mix the two forms, and a wildcard rule that must end in a colon and anything is written `:**`;
- **wildcard**, a `*` anywhere else: it matches any text, spaces and `/` included, and the text before the first `*` must start the command; `\*` is a literal star. `Bash(gh api *merge*)` matches `gh api -X PUT repos/o/r/pulls/5/merge` as well as `gh api repos/o/r/pulls/5/merge -X PUT`. `Bash(git push origin task-*)` matches `git push origin task-31-x`, and also `git push origin task-31-x:main`, so each such allow rule is paired with deny rules that catch every way its `*` could reach the default branch;
- **exact**: no `*`, the whole command.

Claude Code reads a run of spaces or a tab as one space, and drops a leading `timeout <n>` and any redirection such as `2>&1`. Before it checks a deny rule, it also removes quotes and leading variable assignments, and checks each part of a compound command (`&&`, `;`, `|`) by itself. It also has hard-deny rules (`autoMode.hard_deny`), but those are instructions to auto mode's classifier, and it reads them only from user, managed or command-line settings, never from a project's `.claude/settings.json`, so the snippet can't use them.

| Deny rule | Kind | What it stops |
|---|---|---|
| `Bash(gh api *merge*)` | wildcard | the REST merge endpoint for a PR (`pulls/<n>/merge`) and for branches (`merges`), and the GraphQL `mergePullRequest` and `mergeBranch` mutations, with the arguments in any order |
| `Bash(gh api *Merge*)` | wildcard | the GraphQL `enablePullRequestAutoMerge` mutation (rules match case-sensitively) |
| `Bash(gh api *statuses*)` | wildcard | the REST endpoint that posts a commit status (`statuses/<sha>`), and the list of a commit's statuses, which no brief reads (`gh pr checks` shows them) |
| `Bash(git push *:main*)`, `Bash(git push *:refs/heads/main*)` | wildcard | a push whose refspec names the default branch as its destination (`task-31-x:main`, `HEAD:main`, `:main`, which deletes it), with the default branch's name in place of `main` |
| `Bash(git push * main)`, `Bash(git push * main *)` | wildcard | a push that names the default branch as a word of its own (`git push origin task-31-x main`, `git push origin --delete main`) |
| `Bash(git push *task-* *)` | wildcard | a second word after an allowed task branch: another refspec (`HEAD`, `:`, `+main`) or an option such as `--delete` |
| `Bash(git push *task-*:**)` | wildcard | a colon in a task branch push: an explicit destination such as `task-31-x:heads/main`, or a pattern (`task-*:*`) |
| `Bash(git push *task-*\**)`, `Bash(git push *task-*?*)`, `Bash(git push *task-*[*)` | wildcard | a shell pattern in the task branch, which the shell would expand to whatever file names match, such as a file named `task-x:main` |
| `Bash(git archive *--remote*)` | wildcard | an archive read from another repository, where `--exec` names a command to run |
| every other `Bash(...)` rule | prefix | the command it names, written that way round |
| `Edit(...)` and `Read(...)` rules | path | the files they name |

Deny rules match a command's text, so they are a second line of defence behind the rules agents follow, not a security boundary. A prefix rule can be passed by reordering the command (`git -C . push origin main`), and no rule sees an endpoint or query that comes from a file or a variable (`gh api --input`, `-F query=@file`). Nor can they stop an allowed command that runs another command (`git rebase -x`, `git fetch --upload-pack=`, or a test or script an agent writes and runs under the test command). Only branch protection on the default branch, with agents on an account that isn't an admin, would close the push routes; a merge through the API stays open, since the ruleset requires no approvals, and only the rule to merge through `gc-factory tier merge`, with these deny rules behind it, covers that. A project can choose it with `[branch_protection] admin_bypass = false`, which stops every account, agents included, pushing to the default branch directly (the owner too: every change then goes through a pull request). This repo keeps the bypass (`admin_bypass = true`, decision record [0039](decisions/0039-branch-protection-with-an-admin-bypass.md)), so here the deny rules remain the only control on agents' pushes (`docs/DEFERRED_WORK.md`). `gc-factory doctor` fails until every deny rule of the current snippet is applied (the release deny rule only warns), so re-apply the snippet after an update of the plugin that changes it. Add the project's own commands (build, lint and test tools) to `allow` if they differ from the uv defaults. `gc-factory doctor` lists those, and any other allow rule beyond the snippet in either settings file, as extra allow rules for you to confirm; a rule listed in `[permissions] confirmed_allow` is not listed again.

**Example: a project with a cloud development scope.** news-bot allowed `terraform` and `gcloud` inside a limited development project, and denied the commands that touch access, billing, secrets and the project itself:

```json
"deny": [
  "Bash(gcloud secrets:*)", "Bash(gcloud iam:*)", "Bash(gcloud billing:*)", "Bash(gcloud auth:*)",
  "Bash(gcloud organizations:*)", "Bash(gcloud projects delete:*)",
  "Bash(gcloud projects add-iam-policy-binding:*)", "Bash(gcloud projects remove-iam-policy-binding:*)",
  "Bash(gcloud projects set-iam-policy:*)"
]
```

The limit that matters there rests on the service account's roles, not on these rules.

## Auto mode and task-branch pushes

Agents push their task branches many times a phase. The briefs write each push in one of the four forms the snippet allows, as a command by itself, with nothing before `git`: `git push -u origin task-<ID>-<slug>`, `git push origin task-<ID>-<slug>`, `git push --force-with-lease origin task-<ID>-<slug>` and `git push origin --delete task-<ID>-<slug>`. There is no `timeout` prefix, so the push matches an allow rule whether or not Claude Code drops one first; the Bash tool already stops a command after two minutes. A test checks every `git push` in the briefs, skills and method template against the rendered snippet.

Auto mode's classifier has refused agents' task-branch pushes in a form the snippet's allow rules were expected to match (observed 2026-12-01). Claude Code's documentation says such rules resolve before the classifier, so the cause is unknown. The plain push forms cover the allow rules' side, and the auto-mode exception that `gc-factory automode` prints covers the classifier's side. The classifier's exceptions, `autoMode.allow`, are prose instructions to the classifier, and Claude Code reads them only from the user's own `~/.claude/settings.json`, managed settings or `--settings`, never from a project's `.claude/settings.json` and not from a plugin. So the plugin can't ship one. It offers the owner this entry instead, kept in `scripts/gc_factory/automode.py` (`ENTRY`), and `gc-factory automode` prints it.

It leaves out every push to the default branch, any push that doesn't name its task branch (`git push origin HEAD` run on the default branch pushes that branch without naming it), any force push other than `--force-with-lease` to a task branch, and any change to the repository's settings, rulesets or branch protection, or to Claude Code's permission settings (the settings snippet among them).

`gc-factory automode` prints the fragment to merge, `{"autoMode": {"allow": ["$defaults", <the entry>]}}`, and says whether `~/.claude/settings.json` has the entry, has a task-branch entry in another wording, or can't be read (`--json` for the same as JSON). `"$defaults"` keeps Claude Code's built-in exceptions, which a list without it replaces. The command only reads the file. No `gc-factory` command writes it: every agent can run `gc-factory`, so a command that wrote the entry would let an agent widen what the classifier lets through without the owner. `factory-init` offers the entry beside its other offers and, on the owner's yes, adds it with Claude Code's own file editing in the owner's session, touching only `autoMode.allow`.

`gc-factory doctor` reports it as `auto mode exception`: `ok` when the entry is there word for word, otherwise `warn`, never `FAIL`, because the exception only saves the owner pushing by hand. It reads only the user's own settings file, since managed settings can't be read, works with `--offline`, and prints nothing from the file but that status.

## Example: news-bot's settings

How the factory's first project would be configured, for comparison with its original hard-coded rules (`docs/case-studies/news-bot.md`):

```toml
[project]
repo = "4OH4/news-bot"
owner = "4OH4"

[docs]
plan = "PROJECT_PLAN.md"
automation = "AUTOMATION.md"
review = "REVIEW.md"
deferred = "DEFERRED_WORK.md"
decisions = "docs/adr"

[checks]
required = ["lint", "test", "docker"]

[tiers]
tier_c = ["backend/Dockerfile", ".dockerignore", "backend/src/newsfeed/fetching/*"]
tier_b = ["backend/src/newsfeed/models.py", "backend/src/newsfeed/ports.py", "docs/feed.schema.json",
          "docs/feed.example.json", "backend/pyproject.toml", "backend/uv.lock", "client/package.json",
          "client/package-lock.json", "config/interests.yaml", "config/sources.yaml"]
test_infrastructure = ["backend/tests/conftest.py", "backend/tests/*/conftest.py", "backend/tests/fakes.py",
                       "backend/tests/*/fakes.py", "backend/tests/test_network_guard.py", "backend/tests/contract/*"]
split_toml = ["backend/pyproject.toml"]

[size]
source = ["backend/src/*", "client/*"]
generated = ["eval/results/*", "backend/uv.lock", "client/package-lock.json"]

[evaluation]
command = "make eval"
triggers = ["backend/src/newsfeed/extract/*"]
expectations = ["eval/urls.yaml", "eval/boilerplate.txt", "backend/src/newsfeed/eval/*"]
score_name = "Headline clean"

[lead]
setup_command = "uv --directory backend sync"
```
