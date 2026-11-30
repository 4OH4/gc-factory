# gc-factory: plan

The plan follows the owner's extraction brief: extract faithfully first, then package, then evaluate. Each phase ends in a PR the owner reviews. Tasks are in `docs/BACKLOG.md`.

## Requirements

### Functional

- FR-1: every rule of the source project's factory is generalised, made optional, or listed as product-specific in `docs/EXTRACTION_MAP.md`.
- FR-2: the scripts read every project value from `.factory/config.toml`, with strict defaults.
- FR-3: both tracking modes (`github`, `backlog`) work behind one set of commands.
- FR-4: `factory-init` takes a fresh repository to a configured project in either mode, with one command plus the human's settings step.
- FR-5: `factory-doctor` checks the setup and offers an upgrade when the method's version is behind the plugin's.
- FR-6: `claude plugin eval` runs a suite against the plugin and a no-plugin baseline.

### Non-functional

- NFR-1: the scripts use the Python standard library only.
- NFR-2: nothing from the source project's live data, eval snapshots or article text enters this repo.
- NFR-3: `usage` never prints or saves the login token, and fails open.
- NFR-4: anything agents must not change themselves stays owned by the human: Tier C project files and a settings snippet the human applies.

## Phases

### Phase 0: Survey

- Read the source project's factory and write the extraction map.
- **Exit:** the map sorts every file and section, lists every hard-coded value and the open questions.
- **Milestone demo:** read `docs/EXTRACTION_MAP.md`.
- **Status:** done (PR #1).

### Phase 1: Extract

- Epics: the scripts and their tests; the briefs and skills; the templates; this repo's documents and history.
- **Exit:** tests pass; a grep for the source project's names finds only the case study, decision records' evidence links, README credits and config examples; this repo's docs follow the convention.
- **Milestone demo:** run `python3 -m pytest -q tests`, then `bin/gc-factory help`.
- **Status:** done (PR #2).

### Phase 2: Package

- Epics: the manifest and layout; `factory-init`; `factory-doctor`; installing into a scratch repo; adopting the factory in this repo.
- **Exit:** a fresh empty repo goes from `factory-init` to a configured project in either mode, and `factory-doctor` reports green.
- **Milestone demo:** in an empty repo, run `claude --plugin-dir <this repo>`, then `/gc-factory:factory-init`, then `/gc-factory:factory-doctor`.
- **Status:** done (PR #3).

### Phase 3: Evaluate

- Epics: the fixture project; cases and graders; the first run against the baseline.
- **Exit:** `claude plugin eval` runs the suite against the plugin and the baseline, and `evals/RESULTS.md` records the first run.
- **Milestone demo:** read `evals/RESULTS.md`; run the smallest set with `claude plugin eval . --tag smoke --scaffold --allow-tools Write Edit --runs 1 --no-publish`.
- **Status:** in progress: the first run is recorded; the full suite waits for the owner (T21).

## Risks and open questions

- Plugin features changed a lot during 2026; each one is checked against the current docs before it is relied on.
- The board's Status options are set by an API call that was not run during extraction (see `DEFERRED_WORK.md`).
- Open questions for the owner are listed at the end of `docs/EXTRACTION_MAP.md`.
