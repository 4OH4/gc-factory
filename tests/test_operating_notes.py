"""Tests for the operating notes (`docs/OPERATING.md`) in the gate: held at Tier B in every
project, and Tier C for a change that could bring other text into every agent's context
unseen; and for `CLAUDE.local.md` and `.mcp.json` on the fixed Tier C list (no network)."""

from __future__ import annotations

import base64
from pathlib import Path
from typing import Any

import pytest
from gc_factory import config as config_mod
from gc_factory import tier
from gc_factory.config import ConfigError
from support import HEAD, git, make_repo, use_small_project

F = tier.ChangedFile
NOTES = "docs/OPERATING.md"
NOTE = "Resume a stopped run with `make resume`."
OPERATING_NOTES = (
    "(Tier B: operating notes, in every agent's context: check each change against "
    "CLAUDE.md)"
)
IMPORT = (
    "docs/OPERATING.md adds an @ import, which would bring another file into every "
    "agent's context"
)
RENAMED = (
    "docs/OPERATING.md: renamed onto or off it, which changes what every agent reads"
)
DELETED = (
    "docs/OPERATING.md: deleted, which takes the notes out of every agent's context and "
    "frees the path"
)
NOT_REGULAR = (
    "docs/OPERATING.md: not a regular file at the head (a symlink, or a path through "
    "one), so the notes could come from a file the gate doesn't hold"
)
UNREADABLE = "docs/OPERATING.md: not readable, so no way to check it for imports"


def patch(*lines: str) -> str:
    """A GitHub-style patch (from the first hunk) holding these `+`/`-` lines."""
    return "@@ -1,2 +1,2 @@\n # Operating notes\n" + "\n".join(lines)


def notes(*lines: str, **fields: Any) -> tier.ChangedFile:
    """A change to the operating notes, a regular file at the head unless `fields` say."""
    values: dict[str, Any] = {"patch": patch(*lines), "regular": True, **fields}
    return F(NOTES, len(lines), **values)


def test_the_notes_live_at_a_fixed_path() -> None:
    assert config_mod.OPERATING_NOTES_PATH == NOTES
    assert tier.OPERATING_NOTES == OPERATING_NOTES


@pytest.mark.parametrize(
    "lines",
    [
        (f"+{NOTE}",),
        ("-See @x for the old run.",),  # removing a line that holds an import
        ("+Meet at the desk @ noon.",),  # an @ followed by a space
    ],
    ids=["a-note", "removes-an-import", "a-lone-at"],
)
def test_a_change_to_the_notes_is_tier_b_naming_them(lines: tuple[str, ...]) -> None:
    result = tier.classify([notes(*lines)], False)
    assert result.tier == "B"
    assert result.reasons == [f"touches {NOTES} {OPERATING_NOTES}"]


@pytest.mark.parametrize(
    ("path", "fields", "reason"),
    [
        (NOTES, {"patch": patch("+@scripts/notes.md"), "regular": True}, IMPORT),
        (NOTES, {"patch": patch("+Ask @someone first"), "regular": True}, IMPORT),
        (NOTES, {"patch": patch("-a", "-b"), "removed": True}, DELETED),
        (NOTES, {"previous_path": "notes.md", "regular": True}, RENAMED),
        ("docs/old.md", {"previous_path": NOTES}, RENAMED),
        (NOTES, {"patch": patch(f"+{NOTE}"), "regular": False}, NOT_REGULAR),
        (NOTES, {"patch": patch(f"+{NOTE}")}, NOT_REGULAR),  # regular unknown
        (NOTES, {"regular": True}, UNREADABLE),  # changed, with no patch
    ],
    ids=[
        "an-import",
        "a-mention",
        "deleted",
        "renamed-onto",
        "renamed-off",
        "a-symlink",
        "regular-unknown",
        "no-patch",
    ],
)
def test_a_change_that_could_bring_in_other_text_is_tier_c(
    path: str, fields: dict[str, Any], reason: str
) -> None:
    changes = 0 if "previous_path" in fields else 2  # a rename alone changes no lines
    result = tier.classify([F(path, changes, **fields)], False)
    assert result.tier == "C"
    assert reason in result.reasons


@pytest.mark.parametrize(
    ("toml", "expected"),
    [
        ('[tiers]\ntier_b = ["package.json"]\n', "B"),
        ('[tiers]\ntier_c = ["docs/*"]\n', "C"),
    ],
    ids=["tier-b-replaced", "tier-c-raises-it"],
)
def test_the_project_config_can_raise_the_notes_but_not_lower_them(
    toml: str, expected: str
) -> None:
    assert NOTES in use_small_project(toml).tier_b_paths()
    assert tier.classify([notes(f"+{NOTE}")], False).tier == expected


def test_no_setting_moves_the_notes() -> None:
    with pytest.raises(ConfigError, match=r"unknown key docs\.operating"):
        config_mod.parse('[docs]\noperating = "notes/OPS.md"\n', "x.toml")


@pytest.mark.parametrize(
    "path", ["CLAUDE.local.md", "src/CLAUDE.local.md", ".mcp.json"]
)
@pytest.mark.parametrize(
    "toml", ["", "[tiers]\nearly_project = true\n"], ids=["off", "early"]
)
def test_files_claude_code_loads_into_every_session_are_tier_c(
    path: str, toml: str
) -> None:
    use_small_project(toml)
    result = tier.classify([F(path, 1, patch="@@ -0,0 +1 @@\n+x")], False)
    assert result.tier == "C"
    assert f"touches {path}" in result.reasons


# --- the head's file mode, from GitHub's trees ------------------------------------------

DOCS_TREE = "d0c5" + "0" * 36


def entry(path: str, mode: str, sha: str = "b" * 40) -> dict[str, str]:
    kind = {"040000": "tree", "160000": "commit"}.get(mode, "blob")
    return {"path": path, "mode": mode, "type": kind, "sha": sha}


def trees(docs_mode: str = "040000", notes_mode: str = "100644") -> dict[str, Any]:
    """GitHub's `git/trees/<sha>` answers for the head: the root holds `docs`."""
    return {
        HEAD: {
            "sha": HEAD,
            "tree": [entry("README.md", "100644"), entry("docs", docs_mode, DOCS_TREE)],
        },
        DOCS_TREE: {"sha": DOCS_TREE, "tree": [entry("OPERATING.md", notes_mode)]},
    }


def fake_github(
    monkeypatch: pytest.MonkeyPatch,
    answers: dict[str, Any],
    files: list[Any] | None = None,
    contents: Any = None,
) -> list[str]:
    """`tier.gh_api`, answering trees by SHA, the PR's files, the notes' `contents` at
    the head, and no task labels."""
    calls: list[str] = []

    def gh_api(path: str, *extra: str, paginate: bool = False) -> Any:
        calls.append(path)
        route = path.split("?", 1)[0]
        if route.startswith("git/trees/"):
            return answers.get(route.removeprefix("git/trees/"), {})
        if route == "pulls/80/files":
            return files or []
        if route == f"contents/{NOTES}":
            return contents
        return {"labels": []}

    monkeypatch.setattr(tier, "gh_api", gh_api)
    return calls


@pytest.mark.parametrize(
    ("answers", "expected"),
    [
        (trees(), True),
        (trees(notes_mode="100755"), True),
        (trees(notes_mode="120000"), False),
        (trees(notes_mode="160000"), False),
        (trees(docs_mode="120000"), False),
        ({HEAD: {"sha": HEAD, "tree": [entry("README.md", "100644")]}}, None),
        ({}, None),
    ],
    ids=[
        "regular",
        "executable",
        "symlink",
        "submodule",
        "docs-symlink",
        "missing",
        "unreadable",
    ],
)
def test_fetch_regular_walks_the_trees_one_folder_at_a_time(
    monkeypatch: pytest.MonkeyPatch, answers: dict[str, Any], expected: bool | None
) -> None:
    calls = fake_github(monkeypatch, answers)
    assert tier.fetch_regular(NOTES, HEAD) is expected
    assert not [c for c in calls if "recursive" in c]


@pytest.mark.parametrize(
    ("answers", "tier_", "reason"),
    [
        (trees(), "B", f"touches {NOTES} {OPERATING_NOTES}"),
        (trees(notes_mode="120000"), "C", NOT_REGULAR),
        (trees(docs_mode="120000"), "C", NOT_REGULAR),
        ({}, "C", NOT_REGULAR),
    ],
    ids=["regular", "symlink", "docs-symlink", "unreadable"],
)
def test_a_pr_is_judged_by_the_notes_file_mode_at_its_head(
    monkeypatch: pytest.MonkeyPatch, answers: dict[str, Any], tier_: str, reason: str
) -> None:
    changed = {
        "filename": NOTES,
        "status": "modified",
        "additions": 1,
        "deletions": 0,
        "patch": patch(f"+{NOTE}"),
    }
    fake_github(monkeypatch, answers, [changed])
    pr = {"number": 80, "labels": [], "body": "", "head": {"sha": HEAD}}
    result = tier.classify_pr(pr)
    assert result.tier == tier_
    assert reason in result.reasons


def test_an_import_on_an_added_line_that_starts_with_plus_signs_is_seen() -> None:
    result = tier.classify([notes("+++ see @scripts/notes.md")], False)
    assert result.tier == "C"
    assert IMPORT in result.reasons


# --- an @ inside a code span, which Claude Code doesn't import --------------------------

QUOTED = '- Run `gh pr comment <P> --body "@codex review"` once.'
FILLER = [f"- Note {i}." for i in range(1, 41)]  # so the hunk is far from line 1


def head_with(
    line: str, before: tuple[str, ...] = (), after: tuple[str, ...] = ()
) -> tuple[str, str]:
    """The notes at the head and the PR's patch, for a PR that adds `line` between the
    lines `before` and `after`, which were there already. The hunk shows one line each side
    of the change, so what is further up is only in the text."""
    above = ["# Operating notes", "", *FILLER, "", *before]
    below = [*after, "", "The end."]
    start = len(above)  # the line number of the last line above, the hunk's first
    hunk = f"@@ -{start},2 +{start},3 @@\n {above[-1]}\n+{line}\n {below[0]}"
    return "\n".join([*above, line, *below]) + "\n", hunk


def adds(
    line: str,
    before: tuple[str, ...] = (),
    after: tuple[str, ...] = (),
    **fields: Any,
) -> tier.Classification:
    text, hunk = head_with(line, before, after)
    values: dict[str, Any] = {"patch": hunk, "text": text, "regular": True, **fields}
    return tier.classify([F(NOTES, 1, **values)], False)


@pytest.mark.parametrize(
    "line",
    [QUOTED, "Use ``x` @scripts/notes.md `y`` here."],
    ids=["single-backticks", "double-backticks-around-single-ones"],
)
def test_an_at_inside_a_code_span_on_the_added_line_is_tier_b(line: str) -> None:
    result = adds(line)
    assert result.tier == "B"
    assert result.reasons == [f"touches {NOTES} {OPERATING_NOTES}"]


@pytest.mark.parametrize(
    ("line", "before", "after"),
    [
        ("See `a note` and @scripts/notes.md", (), ()),
        ("See `a` @scripts/notes.md `b`", (), ()),
        ("Post `@codex review`, then see @scripts/notes.md", (), ()),
        ("Run `foo @scripts/notes.md", (), ()),
        ("Run ``foo @scripts/notes.md` now", (), ()),
        ("Use ``a`` @scripts/notes.md `b``", (), ()),
        (r"See \`@scripts/notes.md\`", (), ()),
        ("resume` then @scripts/notes.md `now`", ("Run `make",), ()),
        ("`@scripts/notes.md`", ("```", "make resume"), ("```",)),
        ("    `@scripts/notes.md`", ("Text.", ""), ()),
        ("`@scripts/notes.md`", ("~~~", "```"), ("~~~",)),
        ("- `@scripts/notes.md`", ("<div>",), ("</div>",)),
        ("`@scripts/notes.md`", ('<a title="',), ('">',)),
        ('<a title="`"> @scripts/notes.md <a title="`">', (), ()),
        ("[a](`) @scripts/notes.md [b](`)", (), ()),
        ("https://x.test/` @scripts/notes.md `", (), ()),
        ("| ` | @scripts/notes.md | ` |", ("| a | b | c |", "|---|---|---|"), ()),
        ("Ask@`someone`", (), ()),
        ("`a`\x85@scripts/notes.md", (), ()),
    ],
    ids=[
        "after-a-span",
        "between-spans",
        "one-in-a-span-and-one-out",
        "unclosed",
        "unequal-runs",
        "unequal-runs-after-a-span",
        "escaped-backticks",
        "closes-a-span-opened-above",
        "in-a-fenced-block",
        "in-an-indented-block",
        "in-a-tilde-fence-that-holds-backticks",
        "in-an-html-block",
        "in-a-tag-opened-above",
        "between-tags-that-hold-the-backticks",
        "between-links-that-hold-the-backticks",
        "after-a-url-that-holds-a-backtick",
        "between-table-cells",
        "an-at-just-before-a-span",
        "after-a-line-separator",
    ],
)
def test_an_at_not_certainly_inside_a_code_span_is_tier_c(
    line: str, before: tuple[str, ...], after: tuple[str, ...]
) -> None:
    result = adds(line, before, after)
    assert result.tier == "C"
    assert IMPORT in result.reasons


@pytest.mark.parametrize(
    ("fields", "reason"),
    [({"previous_path": "notes.md"}, RENAMED), ({"regular": False}, NOT_REGULAR)],
    ids=["renamed", "a-symlink"],
)
def test_a_quoted_at_does_not_excuse_another_risk(
    fields: dict[str, Any], reason: str
) -> None:
    result = adds(QUOTED, **fields)
    assert result.tier == "C"
    assert reason in result.reasons


@pytest.mark.parametrize(
    ("readable", "expected"), [(True, "B"), (False, "C")], ids=["readable", "not-sent"]
)
def test_a_pr_that_quotes_an_at_is_judged_from_the_notes_at_its_head(
    monkeypatch: pytest.MonkeyPatch, readable: bool, expected: str
) -> None:
    text, hunk = head_with(QUOTED, before=("- The note above.",))
    changed = {
        "filename": NOTES,
        "status": "modified",
        "additions": 1,
        "deletions": 0,
        "patch": hunk,
    }
    encoded = base64.b64encode(text.encode()).decode()
    contents = {"encoding": "base64", "content": encoded} if readable else {}
    fake_github(monkeypatch, trees(), [changed], contents)
    pr = {"number": 80, "labels": [], "body": "", "head": {"sha": HEAD}}
    result = tier.classify_pr(pr)
    assert result.tier == expected
    assert (IMPORT in result.reasons) is (expected == "C")


def test_a_local_branch_that_quotes_an_at_is_tier_b_as_its_pr_would_be(
    tmp_path: Path, git_env: None
) -> None:
    root = make_repo(tmp_path)
    text, _ = head_with(QUOTED, before=("- The note above.",))
    (root / "docs").mkdir()
    for content in (text.replace(f"{QUOTED}\n", ""), text):
        (root / NOTES).write_text(content, encoding="utf-8")
        git("add", NOTES, cwd=root)
        git("commit", "--quiet", "-m", "notes", cwd=root)
    files = tier.local_changed_files("HEAD~1", "HEAD", cwd=root)
    assert tier.classify(files, False).tier == "B"


@pytest.mark.parametrize(
    ("before", "after"),
    [
        (("- Run `make` first.",), ("- Then `make b`.",)),
        (("```", "make resume", "```"), ()),
        (("Run `make", "resume`.", ""), ()),
    ],
    ids=["bullets-with-spans-around-it", "after-a-closed-fence", "after-a-blank-line"],
)
def test_a_quoted_at_in_a_block_of_its_own_is_tier_b(
    before: tuple[str, ...], after: tuple[str, ...]
) -> None:
    assert adds(QUOTED, before, after).tier == "B"


@pytest.mark.parametrize(
    ("line", "after", "expected"),
    [
        ("Run `make", ("then `@scripts/notes.md` now",), "C"),
        ("Run it.", ("then `@scripts/notes.md` now",), "B"),
        ("Run `make", ("", "Then `@scripts/notes.md` now"), "B"),
        ("Run `make`.", ("See @scripts/notes.md",), "B"),  # an import already there
    ],
    ids=["unquotes-it", "leaves-it-quoted", "in-another-block", "not-quoted-before"],
)
def test_a_line_added_above_a_quoted_at_is_judged_by_what_it_does_to_it(
    line: str, after: tuple[str, ...], expected: str
) -> None:
    result = adds(line, (), after)
    assert result.tier == expected
    assert (IMPORT in result.reasons) is (expected == "C")


def test_removing_the_blank_line_above_a_quoted_at_can_unquote_it() -> None:
    text = "Run `make\nthen `@scripts/notes.md` now\n"
    hunk = "@@ -1,3 +1,2 @@\n Run `make\n-\n then `@scripts/notes.md` now"
    result = tier.classify([F(NOTES, 1, patch=hunk, text=text, regular=True)], False)
    assert result.tier == "C"
    assert IMPORT in result.reasons


def test_a_quoted_at_that_is_not_where_the_patch_says_is_tier_c() -> None:
    result = adds(QUOTED, text="# Operating notes\n")
    assert result.tier == "C"
    assert IMPORT in result.reasons
