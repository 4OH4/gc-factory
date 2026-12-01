# Adopting the factory

How to add `gc-factory` to a new or existing repository. It takes one skill run plus one step only the human can do: applying the permission settings.

## What you need

- Claude Code with plugin support (`claude plugin --help`).
- Python 3.11 or later as `python3`, git, and the GitHub CLI (`gh`), logged in.
- A GitHub repository with an `origin` remote. Both tracking modes use GitHub for PRs, CI and the merge gate.

## 1. Install the plugin

The repository is its own plugin marketplace (`.claude-plugin/marketplace.json`, marketplace name `gc-factory`):

- **For every session in this project:** `claude plugin install gc-factory --marketplace 4OH4/gc-factory --scope project`, which records it in the project's `.claude/settings.json`. On Claude Code older than 2.1.275, run `claude plugin marketplace add 4OH4/gc-factory` first, then `claude plugin install gc-factory@gc-factory --scope project`.
- **For one session, from a local clone:** `claude --plugin-dir /path/to/gc-factory`.

Each person who works in the repo installs the plugin once per clone. Committing it to the project's settings tells collaborators about it but doesn't install it for them. Cloud sessions, including the Claude GitHub Action, don't load personal installs: if the project uses the Action, install the plugin there too.

**Pin the version.** The merge gate's code lives in the plugin, so a plugin update can change how the gate behaves, even though its rules come from your config. Pin a version, and upgrade on purpose: the milestone report notes any upgrade.

## 2. Run `factory-init`

In the repository, run `/gc-factory:factory-init`. It:

1. reads the repo (remote, default branch, existing documents, languages, CI checks) and asks a few questions: the project's purpose and motivations, its stage and what failure costs, the owner's login, and the tracking mode:
   - **`github`** gives triage forms and phase milestones on GitHub;
   - **`backlog`** keeps tasks in the repo, with less setup;
2. writes `.factory/config.toml`, the `CLAUDE.md` sections and the `docs/` convention from `templates/`, filling in `docs/PROJECT_CONCEPT.md` from your answers;
3. for an existing repo, maps the documents already there onto the convention instead of duplicating them (it sets `[docs]` paths, or moves files only if you agree), and records the adoption as the first entry in `docs/PROJECT_NARRATIVE.md`;
4. offers to run the GitHub bootstrap (`gc-factory bootstrap`): labels, and phase milestones in `github` mode. This changes the repository's settings, so it asks first;
5. prints the settings snippet.

It commits its changes to a branch and opens a PR for you to merge: the files it writes are Tier C.

## 3. Apply the settings snippet

Merge the printed snippet into `.claude/settings.json` yourself. Agents can't edit that file, by design: they can't loosen their own limits. Add your project's own build, lint and test commands to its `allow` list. `docs/CONFIGURATION.md` explains each rule.

Claude Code ignores a project's `allow` rules until the folder is trusted: open Claude Code interactively in the repo once and accept the trust prompt. `deny` rules apply at once. Each collaborator does this once per clone.

## 4. Check it

Run `/gc-factory:factory-doctor`. It checks that the config is valid, the convention's documents are present, the method's version matches the plugin's, the settings snippet is applied, and that the labels the merge gate puts on PRs exist (the three tier labels, `agent-merged`, `hold` and `needs-human`), in either mode. In `github` mode it also checks the task labels; in `backlog` mode, that `docs/BACKLOG.md` parses, task IDs are unique and dependencies point at real tasks.

## 5. Start

Write or confirm the plan's first phase in `docs/PROJECT_PLAN.md`, then run `/gc-factory:lead-start`. The lead starts the architect for the phase design and tasks, then runs them in batches.

## Upgrading

`factory-doctor` compares the version line at the top of `docs/AUTOMATION.md` with the plugin's, and offers an upgrade when the plugin is newer. An upgrade replaces the method and the factory's marked sections of `CLAUDE.md` (between `gc-factory:begin` and `gc-factory:end`), and keeps the "Project-specific" section of `docs/AUTOMATION.md` and every project section of `CLAUDE.md`. It is a Tier C PR.
