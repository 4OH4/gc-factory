# Configuration

Each project's factory settings live in one file, `.factory/config.toml`, which `factory-init` writes. Every key is optional. The defaults give a safe, strict setup: a missing key never loosens a rule. `gc-factory config show` prints the merged settings, and `gc-factory config check` validates the file.

**Why TOML in `.factory/`.** TOML has comments and is easy to read, and Python reads it with the standard library (Python 3.11 or later), so the plugin needs no install step. A folder of its own keeps it out of `.claude/`, which agents can't write, so `factory-init` can create it.

**Who owns it.** The file is Tier C: agents propose changes in a PR, and the human merges them. The merge gate reads it from the default branch on the remote (`origin/<default_branch>`), not from the branch it is judging, so a branch can't carry a looser copy. Until the default branch has a config file (a new repo), the gate uses the working tree's and says so.

**Patterns.** One rule throughout: a pattern without a `/` matches a file's name in any folder (`CLAUDE.md`, `*.lock`); a pattern with a `/` matches the whole path from the repo root (`src/*`). `*` matches across folders, so `src/*` covers everything under `src/`.

## `[project]`

| Key | Default | Meaning |
|---|---|---|
| `repo` | the `origin` remote | `owner/name` on GitHub |
| `owner` | empty | The only GitHub login whose issues and comments agents trust. While empty, the gate trusts no review and the task commands refuse to run. Agents post as the owner's account too, so this is also whose reviews the gate reads |
| `default_branch` | `"main"` | The branch PRs merge into |
| `tracking` | `"github"` | `"github"`: tasks are issues, status is a Project board, phases are milestones, the Phase Log is an issue. `"backlog"`: tasks are entries in `docs/BACKLOG.md`, status is worked out on every call from the file and from merges, the Phase Log is a file on the `factory-log` branch. PRs and the gate are on GitHub in both |
| `areas` | `["core", "docs"]` | `area:` labels, and the Area options in the issue forms |

## `[github]` (github mode)

| Key | Default | Meaning |
|---|---|---|
| `project_owner` | `[project] owner` | The user or organisation that owns the Project board |
| `project_number` | `0` | The board's number, from its URL. `gc-factory bootstrap --create-board` prints it |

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
| `backlog` | `docs/BACKLOG.md` | A |
| `deferred` | `docs/DEFERRED_WORK.md` | A |
| `narrative` | `docs/PROJECT_NARRATIVE.md` | A |
| `decisions` (folder) | `docs/decisions` | B |
| `phases` (folder) | `docs/phases` | A |
| `milestones` (folder) | `docs/milestones` | C: a milestone report is the human's sign-off, so agents never merge one |

## `[tiers]`

**Always Tier C, whatever the config says:** `.factory/*`, `.claude/*`, `.github/*`, `CLAUDE.md` in any folder (Claude Code loads nested ones too), `.gitignore`, and the `claude`, `automation`, `concept` and `milestones` paths above. A needs-human PR or task is Tier C too.

| Key | Default | Meaning |
|---|---|---|
| `tier_c` | `["Dockerfile", ".dockerignore"]` | Added to the fixed Tier C list. For example a security-sensitive module, or the code that talks to third parties |
| `tier_b` | `pyproject.toml`, `requirements*.txt`, `*.lock`, `package.json`, `package-lock.json`, `Cargo.toml`, `go.mod`, `go.sum`, `Gemfile` | Added to the decide-and-record documents (`architecture`, `plan`, `review`, `decisions`). Dependencies and contracts belong here |
| `test_infrastructure` | `conftest.py` under `tests/` folders | Tier B, because it keeps every other test honest. Also exempt from `check_config_names` |
| `check_config_names` | `Makefile`, `.pre-commit-config.yaml`, `conftest.py`, `pyproject.toml`, `pytest.ini`, `tox.ini`, `setup.cfg`, `ruff.toml`, `mypy.ini`, `pyrightconfig.json`, `.coveragerc`, `tsconfig*.json`, ESLint, Prettier, Jest, Vitest and Playwright configuration, and their dotted forms | The files that define the checks, Tier C by name in any folder, because each tool takes the nearest one it finds: a two-line `pytest.ini` can replace the test settings |
| `split_toml` | `["pyproject.toml"]` | Exact paths of TOML files where a change inside a `[tool.*]` table, or to a table header, is Tier C, and anything else (such as dependencies) follows the other rules. The gate reads the file at the head to tell, because a patch's context lines don't show which table a line is in. Renaming the file away is Tier C |

### `[tiers.infra]`

Terraform rules. They apply only to files matching `paths`, so they cost nothing in a project with no Terraform.

| Key | Default | Meaning |
|---|---|---|
| `enabled` | `true` | Turn the rules off for a project whose infrastructure files are reviewed some other way |
| `paths` | `infra/*`, `*.tf`, `*.tfvars`, `*.tf.json` | Infrastructure files: Tier B, or Tier C when a rule below matches |
| `store_resources` | GCP, AWS and Azure storage, database and project resource types | Removing one of these, or changing its `count` or `for_each`, is Tier C. Matched as a prefix of the resource type |

A change to an infrastructure file is Tier C when its whole patch, context lines included, mentions IAM, roles, members, policies, bindings, permissions, ACLs, public access, service accounts, billing or budgets; when it mentions a delete rule or retention; when a changed line sets `force_destroy` to anything but `false`, changes a protection setting, adds a `removed` block or runs a delete command; when it removes a store resource or a `module`, or changes its `count` or `for_each`; or when it renames a `*.tf` file.

## `[checks]`

| Key | Default | Meaning |
|---|---|---|
| `required` | `[]` | CI check names that must pass. **Empty:** every check reported on the head commit must pass, and there must be at least one. Name them once CI is settled, matching any branch ruleset |
| `conditional` | `[]` | Checks that must pass when present, and may be absent (for example one that runs only when some paths change) |

## `[size]`

One size limit for every PR, so review stays effective. An oversized PR is split, with one sub-task per part.

| Key | Default | Meaning |
|---|---|---|
| `max_source_lines` | `400` | Lines added or removed in source files |
| `max_total_lines` | `1500` | Lines added or removed in all files except generated ones |
| `source` | `["*"]` | What counts as source |
| `not_source` | `*.md`, `*.rst`, `*.txt`, `docs/*` | Counted in the total, not as source |
| `tests` | common test file and folder patterns | Counted in the total, not as source; also what the test change report reads |
| `generated` | `*.lock`, `package-lock.json`, `go.sum` | Not counted at all |

## `[evaluation]`

For projects that score output quality with a command (an extraction benchmark, a model eval). Off while `command` and `triggers` are empty.

| Key | Default | Meaning |
|---|---|---|
| `command` | `""` | The command the lead runs, for example `make eval`. Subagents may not be able to run it, so the lead owns it |
| `triggers` | `[]` | A PR touching these needs an "Evaluation scores" comment naming its head commit, with `Before:` and `After:` lines; a fall needs a `Reason:` |
| `expectations` | `[]` | The expected answers, the scorer and its data. Tier B, and never in the same PR as a trigger path, because an agent could otherwise improve a score by moving the goalposts |
| `score_name` | `"overall"` | The score the comment reports |

## `[limits]`

| Key | Default | Meaning |
|---|---|---|
| `pause_at` | `90.0` | Usage percentage, on either limit, at which no new agent starts |
| `low_usage_at` | `50.0` | 5-hour usage at or below which `parallel_low` applies |
| `parallel_low` | `10` | Tasks in progress at once while usage is low |
| `parallel_high` | `5` | Tasks in progress at once above `low_usage_at` |
| `parallel_unreadable` | `3` | Tasks in progress when usage can't be read |
| `checkpoint_tokens` | `150000` | Lead context size at which it checkpoints its handoff note at a batch close |

## `[lead]`

| Key | Default | Meaning |
|---|---|---|
| `setup_command` | `""` | Run in the main checkout by `gc-factory lead start` and `finish`, for example `uv sync` |

## The settings snippet

A plugin can't ship permission rules, so `factory-init` prints `templates/settings/settings.json` for the human to merge into `.claude/settings.json`. Agents never edit that file. The snippet:

- **allows** the routine steps: editing files in the repo, `gc-factory`, the git commands the briefs use, pushes to `task-` branches, and the `gh` commands for issues, PRs, runs, the board and the REST API for this repository;
- **denies** what agents must never do: `gh pr merge` and approving PRs (merging goes through `gc-factory tier merge`), pushing to the default branch, force pushes other than `--force-with-lease` to a task branch, forced worktree removal, deleting or editing the repository, secrets and variables, `gh auth`, editing the settings files, and reading or editing `.env` files and Claude Code's credentials.

File rules are written as `Edit(...)`, which covers every file-editing tool; a `Write(...)` rule is never matched. Claude Code ignores a project's `allow` rules until the folder is trusted, while `deny` rules apply at once.

Deny rules are prefixes, which a reordered command can get past, so they are a second line of defence behind the rules agents follow, not a security boundary. Add the project's own commands (build, lint and test tools) to `allow`.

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

## Example: news-bot's settings

How the factory's first project would be configured, for comparison with its original hard-coded rules (`docs/case-studies/news-bot.md`):

```toml
[project]
repo = "4OH4/news-bot"
owner = "4OH4"
tracking = "github"
areas = ["ingest", "extract", "rank", "store", "api", "client", "infra", "eval", "docs"]

[github]
project_number = 1

[docs]
plan = "PROJECT_PLAN.md"
automation = "AUTOMATION.md"
review = "REVIEW.md"
deferred = "DEFERRED_WORK.md"
decisions = "docs/adr"

[checks]
required = ["lint", "test", "docker"]
conditional = ["terraform", "client"]

[tiers]
tier_c = ["backend/Dockerfile", ".dockerignore", "backend/src/newsfeed/fetching/*", "infra/*iam*", "infra/*billing*", "infra/*budget*"]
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
