# 0049: A register of what the plugin assumes about its dependencies, ranked by how quietly each fails

- **Status:** Accepted; its review cadence is superseded in part by [0074](0074-the-milestone-checks-a-sample-of-the-register.md)
- **Date:** 2026-12-09
- **Related:** [0034](0034-this-repo-runs-from-a-pinned-plugin.md), [0045](0045-this-repo-runs-from-the-installed-plugin.md), [0047](0047-narrative-entries-are-files-folded-at-milestones.md); `docs/DEPENDENCY_ASSUMPTIONS.md`; `docs/FACTORY_ANALYSIS.md`; task #94

## Context

The plugin relies on how Claude Code, GitHub and the Anthropic account behave, and most of that was written down nowhere. A factory analysis of a project the factory had built found that three of its four costliest frictions came from one of these behaving differently from what the plugin assumed. Agents a delivery manager started with `run_in_background: true` ran in the foreground, so it could not act until they finished. Claude Code kept an agent's worktree locked while the session that started it was alive, so leftovers piled up. The template CI used up the account's GitHub Actions minutes, and every merge stopped. A fourth, `merge=union` in `.gitattributes`, was tried as a fix for conflicts and ignored by GitHub. None of these was reported by the plugin; each surfaced when the analysis read the transcripts. Both tools change often (Claude Code moved two patch versions within days during that analysis), so any release can stop matching what the plugin assumes.

On 2026-12-05 the owner agreed the approach and approved the task.

## Decision

Keep a register, `docs/DEPENDENCY_ASSUMPTIONS.md`, with one entry per assumption about Claude Code, GitHub (including `gh` and Actions) or the Anthropic account. Each entry states a testable behaviour, how solid it is (documented, undocumented, or differing from the documentation), what relies on it, what happens if it is wrong, how to check it and when it was last confirmed. Local tools (uv, git, Python) are out of scope: the install requirements cover them. The register lives only in this repo; `factory-init` installs nothing from it, and no brief or skill grows.

The policy that keeps it useful:

- **Rank by how quietly it fails, not by how likely it is to change.** A loud refusal is cheap: someone notices and nothing unsafe happens. A hard stop is costly but obvious, so the remedy is a warning before it happens. A silent failure is the dangerous kind, so those entries are checked first.
- **Design so that either behaviour works, where you can.** Where an assumption is uncertain, prefer the design that works whether or not it holds, so the entry can be retired rather than watched. Launching long work detached and reporting on it in a later dispatch works whether or not nested agents run in the background. This protects most and costs nothing to keep.
- **Detect in the running factory where the plugin touches an undocumented interface.** Follow `usage.py`: check the reply has the expected shape, say so plainly when it doesn't, and fail in the deliberate direction (open for usage, closed for the gate). This decision adds no new detection; it records the pattern for later changes.
- **Review when something prompts it, not on a calendar.** Claude Code releases too often to check every version. The prompts are each factory analysis, each milestone of this repo, and each plugin release or update of the installed plugin that runs this repo. At each, check the silent entries and any entry whose area the release notes touch.
- **Tie the register to the code.** A script comment naming the entry (`# relies on CC-06`) marks each place that depends on it. Briefs and skills get no markers, because agents read them on every dispatch; the entry's "Relied on by" field lists them. A PR that adds reliance on a dependency's behaviour adds or updates an entry, as rule 3 in `CLAUDE.md` does for rules (`docs/REVIEW.md` carries the pattern).

## Why

A list the owner can read after an upgrade or a surprise is cheap, and it turns "something changed in Claude Code" into a set of named things to try. Ranking by how quietly an assumption fails puts the effort where the analysis lost most: the three costly frictions were all silent until someone read the transcripts. Marking code, not briefs, keeps agents' context small (the owner's rule against instruction bloat).

## Alternatives

- **`factory-doctor` checks for the silent entries**, for example a warning when the running Claude Code is newer than the version they were confirmed on. Not taken for now: the register should first show which entries matter and how often they change. Revisit after the first review cycle.
- **A scheduled task that scans the Claude Code and GitHub changelogs against the register.** Not taken: extra cost and moving parts before the register has shown its worth.
- **Tests of a dependency's behaviour.** Not possible under the no-network rule, and fixtures only freeze the plugin's picture of a dependency, not the dependency itself.
- **A section in `docs/ARCHITECTURE.md`.** It would be buried among the design; a separate document can be searched and reviewed on its own.
- **Review on a calendar, or at every Claude Code version.** Too frequent for the cost, and unrelated to what changed.
- **Markers in briefs and skills.** They would be read on every dispatch and cost words in every agent's context.

## The cost

Another document to keep current, and a review step at each milestone and analysis. Entries marked "not yet confirmed" give less assurance than they look: they say what to check, not that it holds. The register is only as complete as the searches that built it, and a dependency the plugin starts to rely on without anyone noticing stays unlisted until a review or an analysis finds it.

## Revisit

After the first review cycle (the next milestone), to decide whether the silent entries justify `factory-doctor` checks, and whether the confirmed dates show any entry that changes often enough to deserve one.
