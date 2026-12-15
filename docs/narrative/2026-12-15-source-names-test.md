# The rule 7 name check became a test

`CLAUDE.md` rule 7 limits where the source project's names may appear, because this repository is public. An agent ran a `grep` by hand before each PR, and in Phase 4B two delivery reviews skipped it. The check is now `tests/test_source_names.py`, so `uv run pytest -q` and CI fail on a forbidden name, naming the file and line. Rule 7's list now also names `CLAUDE.md` itself and the test module, and the "Checks" section no longer carries the `grep`. `claude plugin validate .` remains the one check run by hand.
