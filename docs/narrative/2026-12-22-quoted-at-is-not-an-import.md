## 2026-12-22: A quoted @ in the operating notes no longer needs the owner

The merge gate sent any change that added an `@` to `docs/OPERATING.md` to the owner, because Claude Code reads `@path` there as an instruction to load another file into every agent's context. PR #533 went to the owner only because its note quotes the comment `@codex review` in a code span, and the owner called that out.

An `@` that is certainly inside a code span on its own line is now Tier B like the rest of the notes. The gate reads the whole file to decide, and anything in doubt still goes to the owner. It also catches the reverse: a stray backtick added above a quoted `@` that would turn it into a real import. See [decision record 0079](decisions/0079-a-quoted-at-is-not-an-import.md), and register entry CC-22, which quotes the Claude Code documentation this relies on: import parsing skips code spans.
