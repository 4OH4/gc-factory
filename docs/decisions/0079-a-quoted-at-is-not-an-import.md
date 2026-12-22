# 0079: An `@` inside a code span in the operating notes is not an import

- **Status:** Accepted. Supersedes in part [0060](0060-operating-notes-in-a-tier-b-file.md) (that any added `@` is Tier C)
- **Date:** 2026-12-22
- **Related:** task #534; PR #533; register entry CC-22; [`scripts/gc_factory/tier.py`](../../scripts/gc_factory/tier.py)

## Context

Claude Code expands `@path` in `docs/OPERATING.md`, so an added import would bring a file the gate doesn't hold into every agent's context. Record 0060 therefore sent every added `@` to the owner. PR #533 went to the owner only because its note quotes a comment to post, `@codex review`, in a code span. An owner's merge should be spent on a real import.

## Decision

An `@` on an added line stays Tier B only when it is certainly inside an inline code span that opens and closes on that line. Any other `@` before a non-space character stays Tier C, with the same reason as before.

- **Doubt is Tier C.** That covers a backtick with no partner of equal length or an escaped one; a table row; a link, HTML tag or bare URL on the line, because each can take a backtick as its own text; a fenced or indented code block; HTML that starts a line anywhere above; and a paragraph with a backtick, link or tag on an earlier line, where a span could still be open. A bullet starts a block of its own, so the bullets above it don't matter.
- **The whole file at the head decides.** The patch shows three lines of context, and a span or fence can open above them. If the file can't be read, or its line differs from the patch's, there is no exemption.
- **A change can't unquote an `@` already there.** A backtick added above a quoted `@` in the same block pairs with its first backtick and leaves the `@` outside. The gate judges the quoted lines in a changed block again, and gives the import reason if one is now in doubt. It doesn't look past that block: an HTML opening that runs past blank lines, such as `<pre>`, added in an earlier block can end a code span further down unseen. The owner accepted that gap by merging PR #535, because the case is rare and nothing shows that Claude Code would then import the file.

## The cost

The exemption rests on Claude Code not expanding an `@` inside a code span. Its [memory page](https://code.claude.com/docs/en/memory), section "Import additional files", read on 2026-12-22, says so: "Import parsing skips Markdown code spans and fenced code blocks. To mention a path in your CLAUDE.md without importing it, wrap it in backticks". CC-22 records it. If a later version did expand one, a Tier B change could import a file unseen. The rule also approximates Claude Code's Markdown parser. It is a safety net against mistakes, as the tiers are, and the reviewer still reads every change to the notes.

Some quoted text still goes to the owner, such as a quoted `@` beside a link. That costs a merge.

Rejected: matching only `@` followed by something like a path. Any file name can be imported, so it would guess at which words are files.

**Confirm later:** the cases above that count as doubt, and judging quoted lines in a changed block again. To undo, make `adds_import` return true for any added line that `IMPORT_RE` matches; every added `@` is then Tier C again.
