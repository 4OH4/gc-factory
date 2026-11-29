# CLAUDE.md

Guidance for Claude Code agents working on the `gc-factory` plugin itself. `docs/PROJECT_CONCEPT.md` says what the plugin is for, `docs/ARCHITECTURE.md` what it is made of and which script enforces which rule, and `docs/PROJECT_PLAN.md` what is being built. `docs/AUTOMATION.md` says how this repo is built. The method the plugin ships is `templates/docs/AUTOMATION.md`.

## Project summary

A Claude Code plugin that installs an agentic delivery method in a GitHub repository: role briefs (`agents/`), the lead's skills (`skills/`), a compaction hook (`hooks/`), the `gc-factory` scripts (`bin/`, `scripts/`), and the templates `factory-init` installs in a project (`templates/`). It was extracted from news-bot; `docs/EXTRACTION_MAP.md` says what came from where.

## Commands

```bash
python3 -m pytest -q tests        # test: the script tests, offline
ruff check scripts tests          # lint
bin/gc-factory help               # the launcher, from a checkout
claude plugin validate .          # the manifest and layout (once .claude-plugin/ exists)
```

There is no setup step: the scripts use the Python standard library (3.11+), and the tests need only `pytest`.

## Rules

These are hard rules. If a task seems to require breaking one, stop and say so.

1. **Standard library only** in `scripts/`. No third-party imports, so the plugin works without an install step. Tests may use `pytest`.
2. **No project values in the plugin.** Nothing in `agents/`, `skills/`, `hooks/`, `scripts/` or `templates/` names a project, an owner or a path that varies by project. Values come from `.factory/config.toml` through `scripts/gc_factory/config.py`, with strict defaults. Briefs call `gc-factory` commands by name, never by path.
3. **Rules change in one PR across all their homes.** A rule in `templates/docs/AUTOMATION.md` is implemented by the briefs, skills and scripts. A change to one changes the others in the same PR, and the tests cover the script side.
4. **Briefs stay complete by themselves.** No agent needs `AUTOMATION.md` in context. Keep each brief's structure and wording discipline.
5. **The human owns the limits.** Anything agents must not change themselves (the fixed Tier C list, the gate's conditions, the settings snippet, the cost-of-failure statement) stays human-owned in the projects the plugin serves. Don't add a way for agents to loosen them.
6. **Credentials.** `usage` reads Claude Code's local login token: it must never print, log or save it, and must fail open when it can't read usage.
7. **No third-party content.** Nothing from news-bot's live data, evaluation snapshots or article text goes into this repo. The source project's names (`news-bot`, `4OH4`, `newsfeed`) appear only in `docs/case-studies/news-bot.md` and links to it, decision records' evidence links, `README.md` credits, config examples (`docs/CONFIGURATION.md`, this repo's own `.factory/config.toml`), `docs/EXTRACTION_MAP.md`, and this repo's own GitHub URLs and author name (`4OH4/gc-factory`, the manifest).

## Documents

Every document except `docs/PROJECT_NARRATIVE.md` and `docs/decisions/` describes the repo as it is now. When something changes, update those documents to the new state and add an entry to `docs/PROJECT_NARRATIVE.md` saying what changed and why, linking the decision record if there is one. Don't leave dated "we used to" text in the current-state documents. Top-level documents in `docs/` have names in capitals; numbered records keep their slug names (`0001-two-gears.md`, `phase-3.md`).

## Checks

Before opening a PR:

- `python3 -m pytest -q tests` and `ruff check scripts tests` pass;
- `claude plugin validate .` passes, once the manifest exists;
- `grep -rnE 'news-bot|4OH4|newsfeed' --exclude-dir=.git .` finds only the places rule 7 allows (and `factory-extraction-brief.md`, which is not committed).

## Workflow

- Conventional commits (`feat:`, `fix:`, `test:`, `docs:`, `chore:`, `refactor:`), small and coherent, ending with the `Co-Authored-By:` line given in your attribution system-reminder.
- Push to a branch and open a PR. Never push to `main`; the owner merges.
- Tasks are in `docs/BACKLOG.md` (`backlog` mode's format) until the repo moves to GitHub issues.
- Ask the owner before changing the repository's settings or visibility, creating labels, milestones or a Project board, or publishing anything elsewhere, such as a plugin marketplace.
- Decisions made without the owner go in `docs/decisions/` and are listed in the PR.

## Key references

- `docs/EXTRACTION_MAP.md`: what came from news-bot, and where it went
- `docs/CONFIGURATION.md`: every setting, with defaults
- `docs/ADOPTION.md`: adding the factory to a repo
- `docs/REVIEW.md`: failure patterns for the plugin's own code and briefs
- `docs/decisions/`, `docs/PROJECT_NARRATIVE.md`: decisions and history
- `docs/DEFERRED_WORK.md`: ideas not on the plan
- `docs/case-studies/news-bot.md`: how it ran on its first project
