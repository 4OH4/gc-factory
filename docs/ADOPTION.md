# Adopting the factory

How to add `gc-factory` to a new or existing repository. It takes one skill run plus one step only the human can do: applying the permission settings.

## What you need

- Claude Code with plugin support (`claude plugin --help`).
- Python 3.11 or later as `python3`, git, and the GitHub CLI (`gh`), logged in.
- A GitHub repository with an `origin` remote. Tasks, PRs, CI and the merge gate all use GitHub.

## 1. Install the plugin

The repository is its own plugin marketplace (`.claude-plugin/marketplace.json`, marketplace name `gc-factory`):

- **For every session in this project:** `claude plugin install gc-factory --marketplace 4OH4/gc-factory --scope project`, which records it in the project's `.claude/settings.json`. On Claude Code older than 2.1.275, run `claude plugin marketplace add 4OH4/gc-factory` first, then `claude plugin install gc-factory@gc-factory --scope project`.
- **For one session, from a local clone:** `claude --plugin-dir /path/to/gc-factory`.

Each person who works in the repo installs the plugin once per clone. Committing it to the project's settings tells collaborators about it but doesn't install it for them. Cloud sessions, including the Claude GitHub Action, don't load personal installs: if the project uses the Action, install the plugin there too.

**Pin the version.** The merge gate's code lives in the plugin, so a plugin update can change how the gate behaves, even though its rules come from your config. Pin a version, and upgrade on purpose: the milestone report notes any upgrade. After an update, quit Claude Code and start it again so sessions use the new copy, since `/clear` keeps the old one.

## 2. Run `factory-init`

In the repository, run `/gc-factory:factory-init`. It:

1. reads the repo (remote, default branch, existing documents, languages, CI checks) and asks a few questions: the project's purpose and motivations, its stage and what failure costs, and the owner's login. It also asks where the merge check runs: on your machine (`gc-factory checks`, recommended for every repository, because running the same checks locally and on GitHub for each PR is duplicate work) or on GitHub Actions. `init --checks local|actions` stores the answer as `[checks] where`; on a private repository the Actions answer comes with an estimate of the Actions minutes each PR will bill;
2. sets up the commands and CI. For a Python project or an empty repository (one holding nothing but a README, a licence and `.gitignore`), it proposes uv, Ruff and pytest as the commands: `uv sync`, `uv run ruff check .` with `uv run ruff format --check .`, and `uv run pytest -q --timeout=300`, a time limit on every test. It installs a CI workflow (`.github/workflows/ci.yml`) with one `checks` job that runs those commands from `[checks]`, on every PR, nightly and on request, and in Actions mode sets `[checks] required` to `["checks"]`. (In local mode `file_map` installs `ci-local.yml` instead, which runs the same job nightly and on request only, and `required` stays empty because the gate requires `gc-factory/checks` by itself.) A project's own workflow stops that only if it runs on pull requests: `init` then keeps it, writes no `ci.yml` and leaves `required` empty, and `factory-init` reads the workflow. If it runs the lint and tests, `factory-init` proposes its job names for `required` (Actions mode; in local mode `required` stays empty); if not (CodeQL, a docs build), it proposes `--with-ci`, which installs `ci.yml` beside it. A workflow that doesn't run on pull requests, such as a release workflow, is kept and changes nothing. A project in another language gets no workflow and is asked for its own commands, and a project can give its own commands in either case. On an existing Python project the merge check (the `checks` job, or `gc-factory checks` in local mode) fails until the code is formatted with Ruff, so it offers two commits in the setup PR: a formatting-only commit (`uv run ruff format .`), named in `.git-blame-ignore-revs`, and Ruff's automatic lint fixes (`uv run ruff check --fix .`) as a separate commit, not named there because those fixes can change behaviour, with the tests run before and after it. If you decline, the merge check stays red until you format the code;
3. writes `.factory/config.toml`, the `CLAUDE.md` sections and the `docs/` convention from `templates/`, filling in `docs/PROJECT_CONCEPT.md` from your answers;
4. for an existing repo, maps the documents already there onto the convention instead of duplicating them (it sets `[docs]` paths, or moves files only if you agree), and records the adoption as the first entry in `docs/PROJECT_NARRATIVE.md`;
5. offers to run the GitHub bootstrap (`gc-factory bootstrap`): labels and phase milestones. This changes the repository's settings, so it asks first;
6. asks whether to protect the default branch: with an admin bypass (proposed), without one, or not now. With the bypass you can still push to the default branch directly, and so can agents, because they act as your account; without it every change goes through a pull request. It records your choice as `[branch_protection] admin_bypass` in the config and, if the default branch exists on GitHub, shows `gc-factory protect --dry-run` and applies it only if you say yes: a ruleset named `gc-factory` that requires a pull request and refuses force pushes and deletion of the branch, and GitHub's "automatically delete head branches". A private repository on GitHub's free plan has no rulesets, so it says so and turns on only the second. `docs/CONFIGURATION.md` (`[branch_protection]`) has the details;
7. prints the settings snippet.

It commits its changes to a branch and opens a PR for you to merge: the files it writes are Tier C.

When it installs `ci.yml`, the CI cannot pass until the project has a `pyproject.toml` with Ruff, pytest and pytest-timeout as development dependencies. Agents can't add them later, because `pyproject.toml` is Tier C, so `factory-init` adds them to the init PR: `uv init --bare` (if there is no `pyproject.toml`), then `uv add --dev ruff pytest pytest-timeout`. Pytest exits with an error when it finds no tests, so `init` writes `tests/test_project.py`, a test that checks `pyproject.toml` names the project, when the repository has no tests yet. The project may delete it once it has its own.

To change mode later, ask an agent for a config PR (Tier C: you merge it). Moving to local mode sets `[checks] where = "local"` and `required = []` and replaces the workflow's triggers with `ci-local.yml`'s; moving to Actions mode does the reverse. Nothing switches mode by itself.

## 3. Apply the settings snippet

Merge the printed snippet into `.claude/settings.json` yourself. Agents can't edit that file, by design: they can't loosen their own limits. The snippet already allows `uv sync`, `uv run pytest` and `uv run ruff` by name, and no other `uv run`, which would allow any command. Add the project's own build, lint and test commands to its `allow` list if they differ. `docs/CONFIGURATION.md` explains each rule.

Claude Code ignores a project's `allow` rules until the folder is trusted: open Claude Code interactively in the repo once and accept the trust prompt. `deny` rules apply at once. Each collaborator does this once per clone.

**Optional: running `gc-factory` in your own terminal.** Claude Code puts the plugin's commands on the PATH only in its own shell, so a command this guide tells you to run yourself (`gc-factory doctor`, `gc-factory protect`, `gc-factory automode`) can say `gc-factory: command not found`. If it does, ask Claude Code to run `gc-factory launcher --install`, or run `/gc-factory:factory-doctor`. `factory-init` offers it. It writes one small script, `~/.local/bin/gc-factory`, which finds the installed plugin each time it runs, so it keeps working after an update; it never overwrites a file it didn't write, and `~/.local/bin` must be on your PATH. Doctor's `owner's terminal` line says whether your terminal can run `gc-factory`.

**Optional, for auto mode: the task-branch exception.** Auto mode's classifier has refused agents' task-branch pushes in a form the snippet's allow rules were expected to match (observed 2026-12-01). Claude Code's documentation says such rules resolve before the classifier, so the cause is unknown. The plain push forms in the briefs cover the allow rules' side, and this exception covers the classifier's side. The classifier's exceptions are read only from your own `~/.claude/settings.json`, not from the project or the plugin. `factory-init` shows the plugin's exception (`gc-factory automode` prints it) and, if you say yes, adds it to that file's `autoMode.allow`, after `"$defaults"`, changing nothing else. It covers pushing, force-pushing with `--force-with-lease` and deleting `task-<ID>-<slug>` branches, and PRs from them; not the default branch, pushes that don't name their task branch, other force pushes, or settings, rulesets or protection. Without it, you push the refused branches by hand. `docs/CONFIGURATION.md` ("Auto mode and task-branch pushes") gives the entry.

## 4. Check it

Run `/gc-factory:factory-doctor`. It checks that the config is valid, the convention's documents are present, the method's version matches the plugin's, and the four issue forms are installed and have no unfilled placeholder. It checks that every deny rule in the settings snippet is applied, and whether your `~/.claude/settings.json` has the auto-mode exception (a warning at most).

On GitHub, it checks that the labels the merge gate puts on PRs exist (the three tier labels, `agent-merged`, `hold`, `merge-now` and `needs-human`), and the task labels. In local mode it fails when `[checks] lint` or `test` is empty (`merge check`). For a private repository in Actions mode it warns with an estimate of the billed Actions minutes per merged PR, from the last 30 pull-request runs, or a rule of thumb (about 5 to 10 minutes) when there are none. GitHub Free includes 2,000 minutes a month for private repositories; your own allowance is at `https://github.com/settings/billing`. It also checks the two GitHub settings `gc-factory protect` applies: the `gc-factory` ruleset, judged against your recorded `admin_bypass` choice (a warning while you haven't chosen), and deleting merged branches. `--offline` skips the GitHub checks.

It also reports the size of your `CLAUDE.md` (every agent reads it on every dispatch), with a warning when the whole file runs past one and a half times the plugin's template.

## 5. Start

Write or confirm the plan's first phase in `docs/PROJECT_PLAN.md`, then run `/gc-factory:lead-start`. The lead starts the architect for the phase design and tasks, then runs them in batches.

## Upgrading

`factory-doctor` compares the version line at the top of `docs/AUTOMATION.md` with the plugin's, and offers an upgrade when the plugin is newer. An upgrade replaces the method and the factory's marked sections of `CLAUDE.md` (between `gc-factory:begin` and `gc-factory:end`), and keeps the "Project-specific" section of `docs/AUTOMATION.md` and every project section of `CLAUDE.md`. It also adds any document the convention gained since the project was set up (`docs/RISKS.md` and the operating notes, `docs/OPERATING.md`) where it is missing, and never changes one that exists; doctor's `new documents` check warns until it does. If the project already has a `docs/OPERATING.md`, which the new `CLAUDE.md` imports into every agent's context, it names the file and says to ask the owner to read it in the upgrade PR. When it adds the operating notes, it says to propose moving the project's know-how about how work runs out of `CLAUDE.md`'s project sections into them, in a Tier C PR of its own. It is a Tier C PR. When an upgrade changes the settings snippet, doctor's settings check fails until the owner applies the new one from `gc-factory settings`.
