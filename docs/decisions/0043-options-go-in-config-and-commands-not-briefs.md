# 0043: Options go in config and commands, not in briefs, and each role's word count is committed

- **Status:** Accepted; superseded in part by [0052](0052-word-count-change-computed-not-committed.md)
- **Date:** 2026-12-05
- **Related:** supersedes in part [0020](0020-briefs-are-complete-by-themselves.md); task 95; open task 89 (when a rule earns its place), to be read together with this record; `CLAUDE.md` rules 4 and 5; `docs/REVIEW.md` "Agent briefs and skills"

## Context

Every agent reads its own brief and the project's `CLAUDE.md` on every dispatch, and the lead reads its start skill every session. The cost is attention more than tokens: about 95% of a run's tokens are cheap cache reads, but the longer the text, the less reliably an agent follows each rule, and the more likely two rules contradict each other.

A project built by the factory showed both failures. Its own `CLAUDE.md` grew by a rule after each incident, to over 200 lines. Where a project rule contradicted a brief, the agents saw both and fell back on "`CLAUDE.md` wins". In the plugin, an option written as prose costs words in every brief that mentions it, in every project, for ever: the milestone sign-off setting is mentioned eight times across the lead's two skills.

## Decision

**Where a new option or one-off case goes, in order of preference:**

1. A setup question that `factory-init` asks once, with a recommended default, stored in `.factory/config.toml`.
2. A `gc-factory` command that reads the config and does the branching, so every brief says the same thing in every project.
3. Where an agent must act differently, the instruction for its case only: the command prints the one instruction that applies, or the lead's dispatch message carries it as one line. A brief never holds both versions.
4. A rarely run skill (setup, milestone, doctor), not a brief or `CLAUDE.md`.
5. For a lesson, a document agents don't read (the "Project-specific" section of `docs/AUTOMATION.md`, the Phase Log, a decision record), unless every agent must act on it every time.

Prose in a brief or in the `CLAUDE.md` template is the exception. It is used when every agent in every project must act on it and no command can carry it.

**A limited loosening of rule 4.** Record 0020 says each brief carries every rule its role needs. From now on, text that a `gc-factory` command prints at the moment it applies counts as part of the brief, provided the brief names the command at that step. Nothing else may stand in for brief text: not `docs/AUTOMATION.md`, not another document, not another brief. The rest of 0020 stands.

**The word-count file.** `tests/word_counts.toml` holds the word count of what each role reads on every dispatch: its brief (for the lead, `skills/lead-start/SKILL.md`) plus the `CLAUDE.md` template, which every agent also reads. So each role's line shows a total, and a change to the template shows in every line. `tests/test_word_counts.py` fails when the file and the files disagree, and prints the file as it should read, so the fix is a paste. A PR that adds words therefore shows the increase in its diff, and says in its description why the text couldn't go in config, a command or a rarely run skill. The count is `len(text.split())` on the whole file, which is what `wc -w` gives, so anyone can check it.

**The report on a project's own `CLAUDE.md`.** A plugin test can't see a project's `CLAUDE.md`, and that is where the growth happened. So `gc-factory doctor` reports its size: total words, words outside the factory's marked sections, and the template's words for comparison. It warns when the whole file exceeds 1.5 times the template, because the whole file is what every agent loads: at that point the file is half as long again as the factory alone needs, and the project's rules compete with the factory's for attention. The project-section count is shown so the owner can see where the growth is. The factor is a constant in `doctor.py`, not a config key. At each milestone, the lead gives the line against the last milestone's and lists each project rule that didn't come into play, with a status in the table: address means remove it.

## Alternatives weighed

- **A hard word limit per brief.** Rejected: it would block a needed rule rather than make its cost visible and argued for.
- **Counting tokens.** Rejected: it needs a tokenizer, and words track attention well enough.
- **A reviewer rule alone.** Rejected: an increase in length is invisible in the diff.

## Consequences

- A PR that lengthens a brief shows it in `tests/word_counts.toml`, and the reviewer asks why the text couldn't go elsewhere.
- Briefs may point to a command for the case-specific instruction, so the same brief serves every project.
- The word-count test measures; it doesn't limit. Shortening the briefs is separate work.
- A command that prints instructions adds a place where brief text lives, so such a command's output is reviewed as part of the brief.
