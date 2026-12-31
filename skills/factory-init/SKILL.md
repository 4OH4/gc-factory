---
name: factory-init
description: Set up the gc-factory delivery method in this repository. Reads the repo, asks the owner a few questions (purpose, cost of failure), writes .factory/config.toml, the CLAUDE.md sections and the docs/ convention from the plugin's templates, maps existing documents onto the convention, offers the GitHub bootstrap, the GitHub settings (branch protection, deleting merged branches), the auto-mode exception and the launcher in one form, writes the permission settings into the setup PR on the owner's yes, and hands over the steps left to the owner. Use when the user runs /gc-factory:factory-init or asks to add the factory to a repo.
disable-model-invocation: true
---

# Set up the factory in this repository

You are installing the gc-factory method in the repository in the current folder. The method is in `${CLAUDE_PLUGIN_ROOT}/templates/docs/AUTOMATION.md`; you don't need to read it all. The templates you install are in `${CLAUDE_PLUGIN_ROOT}/templates/`. The `gc-factory init` command copies them and fills in what it can know; you fill in the rest from the repo and the owner's answers.

Rules for the whole skill:
- Never edit `.claude/settings.json` or `.claude/settings.local.json`; permission rules are the owner's. The one exception: when `.claude/settings.json` doesn't exist, step 7 may create it with `gc-factory settings > .claude/settings.json` and no other way, only after the owner's yes, and only in the setup commit. Never change an existing one.
- The one file outside the repository you may edit is the owner's `~/.claude/settings.json`, and only its `autoMode.allow` list, only after the owner says yes in step 7.
- Never overwrite an existing document. Map it onto the convention, or merge the factory's sections into it (step 5).
- Ask before anything that changes the repository on GitHub (labels, milestones, branch protection, a push to the default branch).
- Every document you write describes the project as it is now. History goes only in `docs/PROJECT_NARRATIVE.md` and the entry files in `docs/narrative/`.
- Keep it short for the owner: a few questions in the chat, two forms of settings, one form of offers, then a summary of what you did and the steps left to them.

## 1. Check the repository

- `git rev-parse --show-toplevel`. If this isn't a git repository, offer to run `git init` and stop until the owner agrees.
- `git remote get-url origin`. The factory needs a GitHub repository for PRs, CI and the merge gate. With no `origin`, ask the owner for the `owner/name` slug and whether the repository exists yet; don't create one yourself.
- `gh auth status`. Note whether `gh` is logged in.
- `python3 --version` must be 3.11 or later.
- `gc-factory version` confirms the plugin's commands are on the path.
- If `.factory/config.toml` already exists, the factory is already set up here: run `/gc-factory:factory-doctor` instead, and stop.

## 2. Read the repository

Read, without changing anything:
- the default branch, the last few commits, and whether the default branch exists on the remote (`git ls-remote --heads origin`);
- `README.md`, any `CLAUDE.md`, and existing documents that look like a concept, plan, architecture, decision records (`docs/adr/`, `docs/decisions/`), review notes or a deferred list;
- the languages, package manager and build files, to propose the setup, worktree setup, lint and test commands and the source paths. For a Python project (`pyproject.toml`, `requirements.txt` or `setup.py`) or an empty repository (nothing but a README, a licence, `.gitignore` and any factory config), the default is uv, Ruff and pytest: `uv sync` for setup and worktree setup, `uv run ruff check .` with `uv run ruff format --check .` for lint, and `uv run pytest -q --timeout=300` for test. The worktree setup, lint and test commands go in `[checks]` of `.factory/config.toml`, not in `CLAUDE.md`, which names `gc-factory checks` instead. `gc-factory init` fills these in itself and, unless the project already has a workflow that runs on pull requests, installs a CI workflow with one `checks` job that runs the `[checks]` setup, lint and test commands: `ci.yml` on every PR in Actions mode, where it also sets `[checks] required` to `["checks"]`; in local mode the template with only a scheduled run (nightly or weekly, or none, as the owner chooses), where `required` stays empty because the gate requires `gc-factory/checks` by itself. For any other language, propose that project's own commands; no workflow is installed;
- infrastructure files other than Terraform's and `infra/` (for example `Pulumi.yaml`, `*.bicep`, `template.yaml`, `cdk.json`, `terragrunt.hcl`), noted for step 3;
- the workflows in `.github/workflows/`: for each, whether its `on:` triggers include `pull_request` and, if they do, whether its steps run the project's lint and tests, and its job names (the check names the merge gate can require);
- the owner's login: `gh api user --jq .login`.

## 3. Ask the owner

Ask the free-text questions in the chat, then the setting questions in forms: testing first. Propose an answer for each from what you read, so the owner can accept it.

**In the chat:**

1. **The owner's login**: the only account whose issues and comments agents will trust. Propose the one from `gh api user`.
2. **What the project is for**: its purpose, its motivations, who it is for, what's in and out of scope, and what success looks like. For an existing repo, draft these from the README and ask the owner to correct them.
3. **The cost of failure**: the project's stage (for example "development; the owner is the only user"), what failures are cheap, and what failures matter (third parties harmed, a bill, a leaked secret, data that can't be recreated, anything public that shouldn't be). Agents use this to judge how much a problem matters, and the owner confirms it at each milestone.
4. **The commands**: confirm your proposed setup, worktree setup, lint and test commands, and the source paths. For the uv defaults, ask only whether to keep them; if the owner has other commands, pass `--setup-command` (it fills the setup line in `CLAUDE.md` and both setup commands in the config), replace `[checks] lint` and `test` in the config and, in Actions mode only, the names in `[checks] required` (in local mode `required` stays empty). In Actions mode, when a kept workflow runs the lint and tests on pull requests, propose its job names for `[checks] required`. When a kept workflow runs on pull requests but not the lint and tests (for example CodeQL or a docs build), propose `--with-ci` (uv defaults only), which installs `ci.yml` beside it: without it, in Actions mode the merge gate passes any PR whose reported checks pass, with no lint or tests run. In local mode `gc-factory checks` runs them either way; without `--with-ci` local mode gets no scheduled workflow (`ci-local.yml`), the one check agents can't influence. A kept workflow that doesn't run on pull requests (a release workflow) changes nothing: `init` installs the CI workflow, with its schedule, as usual.
   When the project's tests read its Markdown, or its Markdown is part of the product (prompts, site content), also propose a `[checks] docs_test` command: in local mode a PR that changes only Markdown runs it in place of the tests, and runs no tests without it.
5. **Infrastructure tool**, only when step 2 found an infrastructure file other than Terraform's: does the project use that tool (for example OpenTofu, Terragrunt, Pulumi, CloudFormation, Bicep or CDK)? If yes, propose the tool's file patterns for the owner to confirm; step 4 uses them. For a tool whose program is ordinary code (Pulumi, CDK), settings files alone are not enough: also propose the folder holding the program (for example `deploy/*`), or moving it under `infra/`. If no, leave `paths` unset, so the project follows the plugin's default. When step 2 found no such file, don't ask, and leave `paths` unset.
6. **For an existing repo only**: how to map each document you found (step 5): keep it where it is and point the config at it (recommended), or move it into the convention.

**The testing stage** comes first. Every setting form uses `AskUserQuestion`, with each question's recommended answer first (relies on CC-29: the tool takes up to four questions in one call, and `multiSelect`). Keep each option's description to a line; anything longer goes in one message just before the form. Before this first one, say that each answer is stored in `.factory/config.toml`, which only the owner changes.

7. **Which tests are the primary ones**, the merge check (`[checks] where`), two answers, asked alone.
   - **Local tests (recommended)**: `gc-factory checks` runs lint and tests on your machine for each PR, merged with the latest default branch, and posts the result. PRs queue for your machine.
   - **GitHub CI**: GitHub Actions runs the checks on each PR, and once a day. On a private repository (`gh repo view --json isPrivate`) each run bills Actions minutes: in the message before the form, say that this is `doctor.ROUGH_MINUTES_PER_PR`, about 5 to 10 billed minutes per merged PR with the one-job template and a test suite of a minute or two (it allows for the runs rebases and rework cause, and about 30 nightly runs a month), that GitHub Free includes 2,000 minutes a month for private repositories, which a busy factory can use in one to two weeks, and that the owner's own allowance is at `https://github.com/settings/billing` (the plugin can't read the plan). Say that the figures are rough, and that `/gc-factory:factory-doctor` replaces them with an estimate from the project's own runs.
8. **Only if local, in a second call: how often GitHub also runs the full tests** (`[checks] scheduled_run`), as a check agents can't influence. On a private repository each run bills Actions minutes.
   - **Daily (recommended)**: a fault that shows only on a clean machine (a missing dependency, a test that needs local data) is found within a day.
   - **Weekly**: such a fault is found within a week.
   - **Not at all**: nothing outside the agents' machine ever runs the tests, so such a fault, or a wrong local result, can stay unseen.

**In the next form:** the three questions below go in one call.

9. **Branch protection on the default branch**, three answers. Protection is a GitHub ruleset that requires a pull request for every change to the default branch and refuses force pushes and its deletion; `gc-factory protect` sets it up, and also turns on GitHub's "automatically delete head branches".
   - **Protection with the admin bypass** (recommended): the owner can still push to the default branch directly, and so can agents, because they act as the owner's account. It holds every other account.
   - **Protection without the bypass**: nobody can push to the default branch directly; every change goes through a pull request.
   - **Not now**: nothing is recorded, and `/gc-factory:factory-doctor` warns until the owner chooses.
10. **What the project favours** (`[pace] priority`), two answers.
   - **More parallel work (recommended)**: up to two batch runs at once, batches of about 5 to 8 tasks, phases split into epics when large; faster, with milestones further apart.
   - **More regular check-ins**: one run at a time, batches of about 3 to 4 tasks, phases of about ten tasks; a milestone to review more often, and slower.
11. **Optional settings**: the first three options are for a low-risk project the owner wants to run with no oversight. A question with `multiSelect`, one option per setting, recommending none. The options: "Resume after the weekly usage reset without waiting for you" (`[limits] weekly_resume = true`); "No milestone sign-off: agents merge each phase's report and carry on" (`[milestones] sign_off = "none"`); "Let agents merge test and build settings" (`[tiers] early_project = true`), with the description "For a new project, where these change often. Covers lint and test settings, `.gitignore` and `Dockerfile`. If off, each change waits for you.", recommended only for a new project that has no settled checks. "Tag and publish a release at each milestone: the report PR raises the version, then a `v<version>` tag and GitHub release; agents may then publish releases without asking" (`[release] at_milestone = true`). In the message before the form, say this about the third option:

    > **Test and build settings.** These files decide how your code is checked and packaged. For example, an agent may need to add a test plugin or ignore a new build folder. Early in a project this happens often, and each change normally waits for you to merge it.
    >
    > If you turn this on, agents merge these changes once a separate agent has reviewed them, and list them for you to confirm later. The risk is that an agent could loosen a check, such as switching off a lint rule, with only that reviewer to catch it.
    >
    > Turn it on for a new project whose checks are still being set up. Leave it off if your checks are already settled, and turn it off once they are. Changes to GitHub's own workflow files always come to you, because those can reach the repository's secrets.

**In a last form,** after that one: the two usage thresholds, in one call. The tool adds a free answer by itself. Ask both on every package, so the answers still hold if the owner changes package. In the message before the form, say that a threshold is where new tasks stop, and that running tasks can go past it.

12. **"At what percentage of a usage limit should work pause?"** (`[limits] pause_at`): 90% (recommended), 80%, 95%. The question's description says that it covers the weekly limit, and the 5-hour limit on packages that have one.
13. **"How much of the weekly limit may be used in the last 5 hours before it resets?"** (`[limits] weekly_final_pause_at`): 99% (recommended), 100%, and no increase (keep to the first answer).

An answer must be above 0 and at most 100; ask again for any other.

**At 100%.** If either answer is 100%, give this warning in the chat, then ask the owner to confirm 100% or choose another figure, before writing anything:
- agents may be cut off mid-task: pushed work is safe, but some may be repeated, and the owner has no Claude allowance left until the reset;
- work may not restart by itself, because the lead is cut off too: running `/gc-factory:lead-start` after the reset picks it up;
- it could cost money if paid extra usage is turned on in the owner's Claude account, so check that setting first;
- for the last-5-hours figure, use may still not reach 100%, because work paused at the first figure has only five hours to use the rest: raising the first figure helps.

## 4. Install the templates

Run, with the answers:

```bash
gc-factory init --owner <login> --name "<project name>" \
  --source "<src/*,lib/*>" --setup-command "<setup command>" [--repo owner/name] \
  [--admin-bypass | --no-admin-bypass] [--with-ci] [--checks local|actions] [--scheduled-run daily|weekly|none] [--dry-run]
```

Add `--checks local` or `--checks actions` for the answer to question 7 (`local` if the flag is left out), and, with `local`, `--scheduled-run` for the answer to question 8. With `local`, `required` stays empty, because the gate requires `gc-factory/checks` by itself, and the CI workflow installed is the template with only a scheduled run; with `none` no workflow is installed, so leave out `--with-ci`. When `init` keeps the project's own workflow or installs none (another language), tell the owner that the schedule is theirs to set in the file `[checks] nightly_workflow` names, to match their answer. A workflow of the project's own that `init` keeps still gets `where` written: tell the owner that in local mode it keeps running on PRs, which duplicates the merge check, until they change its triggers (a Tier C change that is theirs to make). Add `--admin-bypass` for protection with the bypass, `--no-admin-bypass` for protection without it, and neither for "not now" (no `[branch_protection]` section is written). Run it with `--dry-run` first if the repo already has documents, to see what it would write and what it would keep. Add `--with-action` only if the owner wants the `@claude` GitHub Action, and `--with-ci` only if the owner accepted it in step 3, because no kept workflow runs the lint and tests on pull requests. It never overwrites a file; it lists what it kept and the placeholders left to fill.

If the owner confirmed another infrastructure tool, then edit the `[tiers.infra]` section of the written `.factory/config.toml`. Run `gc-factory config get tiers.infra.paths` first, and set `paths` to those default entries plus the confirmed patterns (setting `paths` replaces the default list). For Pulumi: `paths = [<the default entries>, "Pulumi.yaml", "Pulumi.*.yaml", "<the program folder>/*"]`, with the entries written out. If the owner said no other tool, leave `paths` unset.

For each optional setting the owner chose, add it to the written `.factory/config.toml`, uncommented, under its section (for example `weekly_resume = true` under `[limits]`, replacing the commented line; `at_milestone = true` under `[release]`, uncommenting the section). Write nothing for a setting the owner didn't choose. If the owner chose regular check-ins, also write `priority = "check-ins"` under `[pace]`, uncommented; write nothing for the default.

Write a usage threshold under `[limits]`, uncommented, only when it differs from the default: `pause_at` from question 12 when it isn't 90, and `weekly_final_pause_at` from question 13 when it isn't 99. "No increase" writes `weekly_final_pause_at` with the value of the answer to question 12.

## 5. Map existing documents

For each document `gc-factory init` kept, or that already plays a convention role under another name:

- **Keep it where it is (default):** set its path in `[docs]` of `.factory/config.toml` (for example `plan = "PROJECT_PLAN.md"`, `decisions = "docs/adr"`), and delete the empty template that `init` wrote at the convention's path, if any. The tier rules follow the config's paths.
- **Move it:** only if the owner chose to, with `git mv`, so history follows the file.
- **An existing `CLAUDE.md`:** keep the project's content. Add the factory's sections from `${CLAUDE_PLUGIN_ROOT}/templates/CLAUDE.md`, with their `gc-factory:begin` and `gc-factory:end` markers unchanged, and the "Cost of failure", "Commands" and "Board and tracking" sections. Don't duplicate rules the file already has; where an existing rule conflicts with the method, keep the stricter one and tell the owner. Offer to move the project's know-how about how work runs into `docs/OPERATING.md`, by the test in the template's "Operating notes": a line stays in `CLAUDE.md` if removing it would let an agent cause a failure that matters, skip a check, or decide what the human decides.
- **Content that belongs to two levels** (for example architecture inside a plan): don't split it now. Point the config at the file that holds it, and note the split as a follow-up in `docs/DEFERRED_WORK.md`.

## 6. Fill in the placeholders

Replace every `{{...}}` placeholder `init` listed, from the repo and the owner's answers:
- `docs/PROJECT_CONCEPT.md`: purpose, motivations, users, scope, success, in the owner's words where possible.
- `CLAUDE.md`: the project summary, the main checkout's setup command, the cost of failure (stage, cheap, matters). Add the project's architecture rules if the owner has any; otherwise leave that section's comment.
- `docs/PROJECT_PLAN.md`: a first phase from the owner's goal, with an exit criterion and a milestone demo the owner can run. Mark it `**Status:** not started.` Leave later phases for the owner and the architect.
- `docs/ARCHITECTURE.md`: for an existing repo, the blocks you can see in the code; for a new one, leave the skeleton.
- `docs/PROJECT_NARRATIVE.md`: the first entry, "the factory adopted", saying in two or three sentences what the project was before (for a new repo: that it starts with the factory), and which existing documents were mapped where.
- `.factory/config.toml`: for a language other than the uv defaults, the `[checks]` setup, lint and test commands. In local mode `required` stays empty: leave it. In Actions mode, if `init` wrote `.github/workflows/ci.yml`, `[checks] required` is already `["checks"]`. A workflow of the project's own counts as its CI only if it runs on pull requests: `init` lists it as "existing CI: <name>" and, without `--with-ci`, writes no `ci.yml` and leaves `required` empty. Then set `required` to the job names the owner confirmed in step 3. A workflow listed as "not run on pull requests" reports no checks on PRs and changes nothing.

Then run `grep -rn "{{" CLAUDE.md docs .factory` and fill anything left.

## 7. Show the offers, ask once, then commit

If `init` wrote `.github/workflows/ci.yml`, or would have but for `--scheduled-run none` (the uv defaults, and no workflow of the project's own that runs on pull requests), add the development dependencies to the setup PR yourself: `uv init --bare` if there is no `pyproject.toml`, then `uv add --dev ruff pytest pytest-timeout`. `pyproject.toml` is a file agents can't change through the gate later, so it goes in now.

**Show.** Gather what each offer would change, changing nothing yet, and show it all in one message:
- **The GitHub bootstrap:** what `gc-factory bootstrap --dry-run` prints: the labels and one milestone per phase in the plan, created on GitHub.
- **Branch protection,** if the owner chose it in step 3 and the default branch exists on the remote: what `gc-factory protect --dry-run` prints. If it says the plan doesn't offer rulesets (a private repository on GitHub's free plan), say so in one line; it still turns on deleting merged branches. If the repository has no commits yet, there is no offer: the handover tells the owner to run `gc-factory protect` after their first push.
- **The auto-mode exception,** unless the owner doesn't use auto mode: run `gc-factory automode` and show the fragment it printed, which would go in `autoMode.allow` of the owner's `~/.claude/settings.json`. If its last line says the file already has the entry, say so; there is no offer. Auto mode's classifier has refused agents' task-branch pushes in a form the snippet's allow rules were expected to match, and the cause is unknown: Claude Code's documentation says such rules resolve before the classifier. The plain push forms cover the allow rules' side, and this exception covers the classifier's side. Its exceptions are read only from the owner's own settings, never from a project or a plugin, so the plugin can't ship one. Tell the owner in two lines:
  - it lets agents push, force-push with `--force-with-lease` and delete branches named `task-<ID>-<slug>`, and open PRs from them, in a repository with `.factory/config.toml`;
  - it doesn't cover pushes to the default branch, pushes that don't name their task branch, any other force push, or changes to repository settings, rulesets, branch protection or Claude Code's permission settings.
- **The owner's own-terminal launcher:** Claude Code puts `gc-factory` on the PATH only in its own shell, so a command the owner runs elsewhere fails with "command not found". Run `gc-factory launcher`; if it says `missing`, the offer is `gc-factory launcher --install`, which writes only `~/.local/bin/gc-factory`, never over another file. Otherwise there is no offer.
- **The permission settings,** when `.claude/settings.json` doesn't exist: what `gc-factory settings` prints, which would be written as `.claude/settings.json` in the setup commit. Say that the snippet denies agents' edits to it, that a change to it is Tier C, and that the owner approves it again by merging the setup PR. When the file exists, there is no offer: the handover asks the owner to merge the snippet into it.
- **The formatting commits,** for an existing project that got the development dependencies above: the merge check fails until the code is formatted with Ruff (the `checks` job on every PR in Actions mode, `gc-factory checks` in local mode), and agents can merge nothing while it does. Say what `uv run ruff format --check .` reports, and that the offer is two commits in the setup PR, each apart from the setup commit: a formatting-only commit, and Ruff's automatic lint fixes, which can change behaviour.

**Ask once.** Then ask in one `AskUserQuestion` call (relies on CC-29), with only the questions that have an offer:
- **Which of these should I apply?** With `multiSelect`, one option per offer shown of the first four above, each saying in one line what it changes and where (for example "Bootstrap: creates the labels and phase milestones on GitHub"). When only one of them has an offer, ask it as yes (recommended) or no instead, because a question needs two options.
- **Write the permission settings into the setup PR?** Yes (recommended) or no.
- **Add the formatting commits?** Yes (recommended) or no.

Take no offer before its dry run or fragment has been shown, and none the owner didn't choose.

**Apply** each chosen offer:
- **Bootstrap:** run `gc-factory bootstrap`.
- **Protection:** run `gc-factory protect`. If the owner didn't take this offer, take the `[branch_protection]` section out of the new `.factory/config.toml` again (comment it out as the template has it), so the config never records protection the owner turned down.
- **The auto-mode exception:** edit `~/.claude/settings.json` with your file-editing tools, which ask the owner before changing a file outside the project:
  - create the file, or `autoMode` or `autoMode.allow`, if it is missing;
  - put `"$defaults"` first in `autoMode.allow` if it isn't there, because without it the list replaces Claude Code's built-in exceptions;
  - add the entry once, word for word from the fragment. If `gc-factory automode` said the file has a task-branch entry in another wording, show the owner both and ask whether to replace it;
  - change nothing else: not `autoMode.environment`, `soft_deny`, `hard_deny` or `classifyAllShell`, and no other key.

  Run `gc-factory automode` again: its last line should say the file has the entry.
- **The launcher:** run `gc-factory launcher --install`.
- **The permission settings,** on yes: run `mkdir -p .claude`, then `gc-factory settings > .claude/settings.json`, so the file is the snippet exactly; never type or edit it yourself. Add it to the setup commit. If Claude Code or auto mode refuses the write (relies on CC-30), don't try another way: the handover's step 2 gives it to the owner. On no, the handover gives the owner the same commands.
- **The formatting commits,** on yes:
  - a formatting-only commit, `uv run ruff format .`, named in a new `.git-blame-ignore-revs` so blame skips it;
  - Ruff's automatic lint fixes, `uv run ruff check --fix .`, as a separate commit that is *not* named in `.git-blame-ignore-revs`, because those fixes can change behaviour. Run the test command before and after it, and drop the commit if a test fails after it that passed before.

  Then run `uv run ruff check .` and tell the owner how many lint errors are left: `checks` stays red until they are fixed. Also say that `.git-blame-ignore-revs` names the formatting commit by its hash, so it works only if the PR is merged with a merge commit (a squash merge gives the commit a new hash).

**Commit:**
- **If the default branch exists on the remote:** create the branch `task-factory-init`, commit (`chore: set up the gc-factory delivery method`), push it (`git push -u origin task-factory-init`), and open a PR. Name `.claude/settings.json` in the PR description if you wrote it. The files are Tier C, so the owner merges it. Don't merge it yourself.
- **If the repository has no commits yet:** commit on the default branch locally; the handover tells the owner to push it.

## 8. Hand over

Give a short summary: the files written, the documents mapped, the PR link, whether the bootstrap ran, which GitHub settings are on (branch protection, with or without the bypass, and deleting merged branches), whether the auto-mode exception and the launcher were added, and whether `.claude/settings.json` is in the setup PR.

Then list only the steps left to the owner, numbered, each with why only the owner can take it:
1. **Merge the setup PR:** its files are Tier C, which only the owner merges. For a repository with no commits yet, this step is instead the owner's push of the default branch (`git push -u origin <branch>`), because pushing to the default branch is theirs, followed by `gc-factory protect` if they chose protection.
2. **When `.claude/settings.json` isn't in the setup PR:** if the file didn't exist (the owner said no, or the write was refused), create it with `mkdir -p .claude`, then `gc-factory settings > .claude/settings.json`; if it existed, merge into it the snippet `gc-factory settings` prints, which you show here. The snippet denies agents' edits to it, and a change to it is Tier C.
3. **Run `/gc-factory:lead-start`:** only the owner starts the lead's session. It first runs the setup check (the doctor's offline checks) and shows the fix for anything that fails, then starts the architect for the first phase.

Number the steps that apply, so the default case has two. Then, in a line each, only when they apply:
- if the project's own build, lint or test commands differ from the uv defaults, the owner adds them to `allow` in `.claude/settings.json`, or agents are asked for permission each time they run one;
- if the owner declined the formatting commits, the uv defaults fail while the code is unformatted: in Actions mode the `checks` job of every PR stays red, and in local mode `gc-factory checks` (the merge check) fails instead, so agents can merge nothing either way.

End by saying that the first batch may show Claude Code's warning that a workflow is expensive: this is expected, and the lead paces batches by `gc-factory usage`. `/gc-factory:factory-doctor` runs the full check, GitHub included, at any time.
