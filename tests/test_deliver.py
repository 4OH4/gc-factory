"""Tests for `gc-factory deliver`: a reviewed PR through the merge check, the Delivery review
and the gate's own merge, or to ready for the owner (no network).

GitHub is faked at `gh.run`, the lowest layer, so `tier`'s own reads, classification and gate
run as they do for `gc-factory tier merge`. The fake keeps each write's side effect: a posted
comment is read back, a label shows on the PR and `gh pr ready` ends the draft. The merge check
is faked at `checks.main`, which the command runs in its own process.
"""

from __future__ import annotations

import json
import subprocess
from dataclasses import dataclass, field
from itertools import pairwise
from pathlib import Path
from typing import Any
from urllib.parse import unquote

import pytest
from gc_factory import checks, cli, deliver, gh, status, tier
from gc_factory import config as config_mod
from support import (
    ADDED_TEST,
    CHECKS_LINE,
    CHECKS_PATH_RE,
    CLEAN_BODY,
    OWNER,
    REPO,
    check_pages,
    check_run,
    checkout_refusal,
    compare_reply,
)

HEAD = "abc1234" + "e" * 33
MOVED = "f00d123" + "9" * 33  # the head after a push during the run
OTHER = "someone-else"
COMMITTED = "2026-12-16T10:00:00Z"
REVIEWED_AT = "2026-12-16T11:00:00Z"
POSTED_AT = "2026-12-16T12:00:00Z"

TIER_A_FILE = "docs/x.md"
TIER_B_FILE = "PROJECT_PLAN.md"
TIER_C_FILE = "scripts/x.py"
EVAL_FILE = "backend/src/app/extract/a.py"  # an evaluation trigger path in the fixture

ONE_ENTRY = "**Confirm later:** Weight 0.25. Reason: x. To undo: change y.\n"
TWO_ENTRIES = (
    "**Confirm later:**\n"
    "- Weight 0.25. Reason: x. To undo: change y.\n"
    "- Kept the alias. Reason: z. To undo: drop it.\n"
)


def tier_b_body(entries: str) -> str:
    return CLEAN_BODY.replace(
        "Closes #70 · Tier A\n", f"Closes #70 · Tier B\n{entries}"
    )


def with_item(item: str) -> str:
    """CLEAN_BODY with this one item in "For human review"."""
    return CLEAN_BODY.replace(
        "- Judgement call: kept the old name as an alias. Recommend merging as is.",
        item,
    )


NEEDS_HUMAN = "- **Needs human:** pick the retention period."
RESOLVED = (
    "- **Needs human:** pick the retention period. **Resolved** in abc1234: 30 days."
)


def comment(
    body: str, login: str = OWNER, when: str = REVIEWED_AT, kind: str = "User"
) -> dict[str, Any]:
    return {
        "body": body,
        "user": {"login": login, "type": kind},
        "created_at": when,
        "html_url": "",
    }


REVIEW = comment(f"## Independent review\nNo defects.\n{CHECKS_LINE}")


def pr_commit(sha: str, message: str, when: str, parent: str) -> dict[str, Any]:
    """A commit as `pulls/<n>/commits` and `commits/<sha>` give it."""
    return {
        "sha": sha,
        "parents": [{"sha": parent}],
        "commit": {"message": message, "committer": {"date": when}},
    }


def delivery_review(sha: str, verdict: str = "merge") -> str:
    return (
        f"## Delivery review\nVerdict: {verdict}\nPR #70: Tier A\nChecked at {sha[:7]}"
    )


# --- The fakes -------------------------------------------------------------------

FIELD_FLAGS = ("-f", "-F", "--field", "--raw-field")


def is_write(args: tuple[str, ...]) -> bool:
    """Anything but a plain `gh api` read: a field, an input, a method other than GET, or a
    command such as `gh pr ready`."""
    if args[0] != "api":
        return True
    for i, arg in enumerate(args):
        if arg in (*FIELD_FLAGS, "--input"):
            return True
        if arg in ("-X", "--method") and args[i + 1].upper() != "GET":
            return True
    return False


def field_value(args: tuple[str, ...], key: str, input_text: str | None) -> list[str]:
    """The values given for `key` as `-f key=...` (or a file for `-F key=@...`) or in
    `--input` JSON."""
    values = []
    for flag, arg in pairwise(args):
        if flag in FIELD_FLAGS and arg.startswith(f"{key}="):
            value = arg.split("=", 1)[1]
            if flag in ("-F", "--field") and value.startswith("@"):
                value = read_source(value[1:], input_text)
            values.append(value)
        if flag == "--input":
            values.append(json.loads(read_source(arg, input_text))[key])
    return values


def read_source(name: str, input_text: str | None) -> str:
    if name == "-":
        return input_text or ""
    return Path(name).read_text(encoding="utf-8")


def option_value(args: tuple[str, ...], input_text: str | None) -> str:
    """The body `gh pr comment` was given, by `--body` or `--body-file`."""
    for flag, arg in pairwise(args):
        if flag in ("--body", "-b"):
            return arg
        if flag in ("--body-file", "-F"):
            return read_source(arg, input_text)
    raise AssertionError(f"no body in {args}")


def reply(data: Any) -> subprocess.CompletedProcess[str]:
    return subprocess.CompletedProcess(["gh"], 0, json.dumps(data), "")


@dataclass
class FakeGitHub:
    """`gh.run` for the repository and PR #70."""

    pr: dict[str, Any]
    files: list[dict[str, Any]]
    comments: list[dict[str, Any]]
    review_comments: list[dict[str, Any]] = field(default_factory=list)
    move_to: str | None = None  # where a push moves the head when the tier label is set
    commits: list[dict[str, Any]] | None = None  # the PR's commits; None: one, the head
    calls: list[tuple[str, ...]] = field(default_factory=list)
    posted: list[str] = field(default_factory=list)  # the bodies of posted comments

    def __call__(
        self, *args: str, input_text: str | None = None
    ) -> subprocess.CompletedProcess[str]:
        self.calls.append(args)
        if args[0] != "api":
            return self.command(args, input_text)
        at = next(i for i, a in enumerate(args) if a.startswith("repos/"))
        path = args[at].removeprefix(f"repos/{REPO}/")
        if is_write(args):
            return reply(self.write(path, args[at + 1 :], input_text))
        return reply(self.read(path, "--paginate" in args))

    def read(self, path: str, paginate: bool) -> Any:
        def listed(items: list[dict[str, Any]]) -> Any:
            return (
                [items] if paginate else items
            )  # `--paginate --slurp`: a list of pages

        route = path.split("?", 1)[0]
        if route == "pulls/70":
            return self.pr
        if route == "pulls":
            return listed([self.pr])
        if route == "pulls/70/files":
            return listed(self.files)
        if route == "issues/70":
            return {"number": 70, "labels": [], "user": {"login": OWNER}}
        if route == "issues/70/comments":
            return listed(self.comments)
        if route == "pulls/70/comments":
            return listed(self.review_comments)
        if route == "pulls/70/reviews":
            return listed([])
        if route == "pulls/70/commits":
            return listed(self.pr_commits())
        if route.startswith("commits/") and route.count("/") == 1:
            sha = route.split("/", 1)[1]
            return next(c for c in self.pr_commits() if c["sha"] == sha)
        if found := CHECKS_PATH_RE.match(path):
            runs = [check_run(n) for n in tier.cfg().get("checks", "required")]
            items = runs if found.group(2) == "check-runs" else []
            return check_pages(found.group(2), items, paginate)
        if route.startswith("compare/"):  # a rework after the review only adds a test
            return compare_reply([ADDED_TEST])
        return listed([]) if paginate else {}

    def pr_commits(self) -> list[dict[str, Any]]:
        """The PR's commits, oldest first: `commits` if set, else one commit at the head."""
        if self.commits is not None:
            return self.commits
        head = self.pr["head"]["sha"]
        return [pr_commit(head, "feat: x", COMMITTED, "0" * 40)]

    def write(self, path: str, extra: tuple[str, ...], input_text: str | None) -> Any:
        labels = self.pr["labels"]
        if path == "issues/70/comments":
            for body in field_value(extra, "body", input_text):
                self.posted.append(body)
                self.comments.append(comment(body, when=POSTED_AT))
            return {}
        if path == "issues/70/labels":
            for name in field_value(extra, "labels[]", input_text):
                if name not in {lb["name"] for lb in labels}:
                    labels.append({"name": name})
                if name.startswith("tier:") and self.move_to:
                    self.pr["head"]["sha"] = self.move_to
            return labels
        if path.startswith("issues/70/labels/"):
            name = unquote(path.rsplit("/", 1)[1])
            self.pr["labels"] = [lb for lb in labels if lb["name"] != name]
            return self.pr["labels"]
        if path == "pulls/70/merge":
            self.pr.update(state="closed", merged=True)
            return {"merged": True}
        return {}

    def command(
        self, args: tuple[str, ...], input_text: str | None
    ) -> subprocess.CompletedProcess[str]:
        if args[:2] == ("pr", "ready"):
            self.pr["draft"] = "--undo" in args
        elif args[:2] in (("pr", "comment"), ("issue", "comment")):
            body = option_value(args, input_text)
            self.posted.append(body)
            self.comments.append(comment(body, when=POSTED_AT))
        return subprocess.CompletedProcess(["gh"], 0, "", "")

    @property
    def writes(self) -> list[tuple[str, ...]]:
        return [c for c in self.calls if is_write(c)]

    def requests(self, path: str) -> list[tuple[str, ...]]:
        """The arguments after the path of every `gh api` call to `path`."""
        target = f"repos/{REPO}/{path}"
        return [c[c.index(target) + 1 :] for c in self.calls if target in c]

    @property
    def marked_ready(self) -> bool:
        return any(c[:2] == ("pr", "ready") and "--undo" not in c for c in self.calls)


def github(
    monkeypatch: pytest.MonkeyPatch,
    path: str = TIER_A_FILE,
    body: str = CLEAN_BODY,
    *,
    additions: int = 3,
    draft: bool = False,
    labels: tuple[str, ...] = (),
    author: str = OWNER,
    comments: list[dict[str, Any]] | None = None,
    review_comments: list[dict[str, Any]] | None = None,
    move_to: str | None = None,
) -> FakeGitHub:
    """A PR otherwise ready to deliver: open, clean, green, reviewed at its head."""
    pr = {
        "number": 70,
        "title": "feat: x",
        "state": "open",
        "merged": False,
        "draft": draft,
        "user": {"login": author},
        "base": {"ref": "main"},
        "head": {"sha": HEAD, "repo": {"full_name": REPO}},
        "labels": [{"name": n} for n in labels],
        "mergeable_state": "clean",
        "body": body,
    }
    fake = FakeGitHub(
        pr,
        [{"filename": path, "additions": additions, "deletions": 0}],
        [REVIEW] if comments is None else comments,
        review_comments or [],
        move_to,
    )
    monkeypatch.setattr(gh, "run", fake)
    return fake


@dataclass
class MergeCheck:
    """`checks.main`: records each argv, prints its lines as the real one does, then exits."""

    code: int = 0
    lines: tuple[str, ...] = (
        "lint: success",
        "test: success",
        f"merge check: GitHub checks green at {HEAD[:7]}",
    )
    argvs: list[list[str]] = field(default_factory=list)

    def __call__(self, argv: list[str] | None = None) -> None:
        self.argvs.append(list(argv or []))
        for line in self.lines:
            print(line, flush=True)
        raise SystemExit(self.code)


@pytest.fixture(autouse=True)
def merge_check(monkeypatch: pytest.MonkeyPatch) -> MergeCheck:
    """A passing merge check, and the fixture config wherever the config is loaded, so no
    test reads this repo's own config."""
    fake = MergeCheck()
    monkeypatch.setattr(checks, "main", fake)
    monkeypatch.setattr(config_mod, "load_for_gate", lambda *a, **k: tier.cfg())
    monkeypatch.setattr(config_mod, "load", lambda *a, **k: tier.cfg())
    return fake


@pytest.fixture(autouse=True)
def rebase_check(monkeypatch: pytest.MonkeyPatch) -> list[bool]:
    """`tier.rebase_unchanged`, which runs git and may fetch: it answers the list's one value,
    False unless a test sets it."""
    answer = [False]
    monkeypatch.setattr(tier, "rebase_unchanged", lambda *a, **k: answer[0])
    return answer


def run(capsys: pytest.CaptureFixture[str], *argv: str | int) -> tuple[Any, list[str]]:
    """`gc-factory deliver <argv>`: its exit code and the lines it printed."""
    try:
        deliver.main([str(a) for a in argv])
        code: Any = 0
    except SystemExit as exit_info:
        code = 0 if exit_info.code is None else exit_info.code
    return code, capsys.readouterr().out.strip().splitlines()


# --- Tier A and B ------------------------------------------------------------------


@pytest.mark.parametrize(
    ("entries", "confirm"),
    [
        (ONE_ENTRY, ["Weight 0.25. Reason: x. To undo: change y."]),
        (
            TWO_ENTRIES,
            [
                "Weight 0.25. Reason: x. To undo: change y.",
                "Kept the alias. Reason: z. To undo: drop it.",
            ],
        ),
    ],
    ids=["one-entry", "a-list-of-two"],
)
def test_a_passing_tier_b_pr_is_checked_reviewed_once_and_merged_through_the_gate(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    merge_check: MergeCheck,
    entries: str,
    confirm: list[str],
) -> None:
    fake = github(monkeypatch, TIER_B_FILE, tier_b_body(entries))
    code, lines = run(capsys, 70)
    assert code == 0
    assert merge_check.argvs == [["70"]]
    assert len(fake.posted) == 1
    review = fake.posted[0].splitlines()
    assert review[0] == "## Delivery review"
    assert "Verdict: merge" in review
    assert review[-1] == f"Checked at {HEAD[:7]}"
    # The gate's own merge: pinned to the checked head, then labelled agent-merged.
    assert fake.requests("pulls/70/merge") == [
        ("-X", "PUT", "-f", "merge_method=merge", "-f", f"sha={HEAD}")
    ]
    assert ("-X", "POST", "-f", "labels[]=agent-merged") in fake.requests(
        "issues/70/labels"
    )
    tail = ["merged PR #70 (Tier B)", *(f"confirm later: {e}" for e in confirm)]
    assert lines[-len(tail) :] == tail


def test_a_failed_merge_check_stops_with_its_last_line_and_writes_nothing(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    merge_check: MergeCheck,
) -> None:
    last = f"merge check: test failed at {HEAD[:7]} with main at c0ffee1"
    merge_check.code = 1
    merge_check.lines = ("lint: passed (3s)", "test: failed (exit 1)", last)
    fake = github(monkeypatch)
    code, lines = run(capsys, 70)
    assert code == 1
    assert "test: failed (exit 1)" in lines  # its output is shown
    assert lines[-1] == f"stopped at merge check: {last}"
    assert fake.writes == []


def test_a_pr_classify_blocks_for_its_size_stops_at_classify(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    fake = github(monkeypatch, "backend/src/app/big.py", additions=450)
    code, lines = run(capsys, 70)
    assert code == 1
    assert lines[-1] == (
        "stopped at classify: merge blocked: 450 source lines added (limit 400): split it"
    )
    assert fake.posted == []
    assert fake.requests("pulls/70/merge") == []


def test_a_gate_refusal_stops_with_the_failures_tier_merge_prints(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    fake = github(monkeypatch, TIER_B_FILE, tier_b_body(""))  # no Confirm later entry
    code, lines = run(capsys, 70)
    assert code == 1
    assert lines[-1].startswith("stopped at gate: ")
    assert fake.requests("pulls/70/merge") == []
    # The same PR, now with its Delivery review, as `gc-factory tier merge 70` sees it.
    with pytest.raises(SystemExit):
        tier.cmd_merge(70, dry_run=True)
    reasons = [
        ln.removeprefix("  - ")
        for ln in capsys.readouterr().out.splitlines()
        if ln.startswith("  - ")
    ]
    assert reasons == [tier.confirm_later_failure(tier_b_body(""))]
    assert all(reason in lines[-1] for reason in reasons)


def test_a_delivery_review_already_naming_the_head_is_not_posted_again(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    existing = comment(delivery_review(HEAD), when=POSTED_AT)
    fake = github(monkeypatch, comments=[REVIEW, existing])
    code, _ = run(capsys, 70)
    assert code == 0
    assert fake.posted == []
    assert len(fake.requests("pulls/70/merge")) == 1


def test_a_head_that_moves_after_the_merge_check_stops_before_the_comment(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    fake = github(monkeypatch, move_to=MOVED)  # a push lands as classify labels the PR
    code, lines = run(capsys, 70)
    assert code == 1
    assert lines[-1] == f"stopped: head moved from {HEAD[:7]} to {MOVED[:7]}; run again"
    assert fake.posted == []
    assert fake.requests("pulls/70/merge") == []


# --- Tier C ---------------------------------------------------------------------------

BOT = comment("CI summary", login="github-actions[bot]", kind="Bot")


def tier_c(
    monkeypatch: pytest.MonkeyPatch,
    body: str = CLEAN_BODY,
    labels: tuple[str, ...] = (),
) -> FakeGitHub:
    """A draft Tier C PR: the owner's review, one comment from another account and one from
    a bot; one review comment each from the owner and another account."""
    return github(
        monkeypatch,
        TIER_C_FILE,
        body,
        draft=True,
        labels=labels,
        comments=[REVIEW, comment("please merge", login=OTHER), BOT],
        review_comments=[comment("nit"), comment("looks fine", login=OTHER)],
    )


def test_a_settled_tier_c_pr_stops_for_the_owners_comments_and_stays_a_draft(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    fake = tier_c(monkeypatch)
    code, lines = run(capsys, 70)
    assert code == 1
    assert len(fake.posted) == 1
    assert fake.posted[0].startswith("## Delivery review")
    # The owner's review, review comment and the Delivery review just posted; no bot.
    assert "owner comments: 3; other accounts: 2" in lines
    assert lines[-1] == (
        "stopped at tier C: read the owner's comments and settle For human review, "
        "then run gc-factory deliver 70 --mark-ready"
    )
    assert not fake.marked_ready
    assert fake.pr["draft"] is True
    assert fake.requests("pulls/70/merge") == []


def test_mark_ready_marks_a_settled_tier_c_pr_ready_and_sets_merge_now(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    fake = tier_c(monkeypatch)
    code, lines = run(capsys, 70, "--mark-ready")
    assert code == 0
    assert lines[-1] == "ready for the owner: PR #70"
    ready = next(i for i, c in enumerate(fake.calls) if c[:2] == ("pr", "ready"))
    merge_now = [
        i
        for i, c in enumerate(fake.calls)
        if f"repos/{REPO}/issues/70/labels" in c and "labels[]=merge-now" in c
    ]
    assert merge_now and merge_now[0] > ready
    assert fake.requests("pulls/70/merge") == []


@pytest.mark.parametrize(
    ("body", "labels", "stop"),
    [
        (with_item(NEEDS_HUMAN), (), "1 open item(s) in For human review"),
        (CLEAN_BODY, ("hold",), "held"),
    ],
    ids=["needs-human", "hold"],
)
def test_a_tier_c_pr_that_is_not_settled_is_not_marked_ready(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    body: str,
    labels: tuple[str, ...],
    stop: str,
) -> None:
    fake = tier_c(monkeypatch, body, labels)
    code, lines = run(capsys, 70, "--mark-ready")
    assert code == 1
    assert lines[-1] == f"stopped at tier C: {stop}"
    assert not fake.marked_ready
    assert fake.requests("pulls/70/merge") == []


# --- Refusals, dry runs and the evaluation -----------------------------------------


def test_a_pr_opened_by_another_account_is_refused_before_anything_else(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    merge_check: MergeCheck,
) -> None:
    fake = github(monkeypatch, author=OTHER)
    code, _ = run(capsys, 70)
    assert code == 2
    assert fake.writes == []
    assert merge_check.argvs == []
    read = {c[-1] for c in fake.calls}
    assert read == {f"repos/{REPO}/pulls/70"}


def test_a_dry_run_runs_no_merge_check_and_writes_nothing(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    merge_check: MergeCheck,
) -> None:
    fake = github(monkeypatch, TIER_B_FILE, tier_b_body(ONE_ENTRY))
    code, lines = run(capsys, 70, "--dry-run")
    assert code == 0
    assert lines  # the steps it would take
    assert merge_check.argvs == []
    assert fake.writes == []


def test_deliver_from_a_checkout_of_the_project_refuses_before_anything_else(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    merge_check: MergeCheck,
    code_in_checkout: Path,
) -> None:
    fake = github(monkeypatch, TIER_B_FILE, tier_b_body(ONE_ENTRY))
    code, lines = run(capsys, 40)
    assert code == 2
    assert checkout_refusal("merging PR #40", code_in_checkout) in lines
    assert fake.calls == []
    assert merge_check.argvs == []


def test_a_dry_run_from_a_checkout_of_the_project_prints_its_steps(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    merge_check: MergeCheck,
    code_in_checkout: Path,
) -> None:
    fake = github(monkeypatch, TIER_B_FILE, tier_b_body(ONE_ENTRY))
    code, lines = run(capsys, 70, "--dry-run")
    assert code == 0
    assert lines and not [ln for ln in lines if "not merging PR" in ln]
    assert merge_check.argvs == []
    assert fake.writes == []


def test_a_pr_with_no_evaluation_scores_stops_before_the_merge_check(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    merge_check: MergeCheck,
) -> None:
    fake = github(monkeypatch, EVAL_FILE)
    code, lines = run(capsys, 70)
    assert code == 1
    assert lines[-1] == "stopped at evaluation: ask the lead to run the evaluation"
    assert merge_check.argvs == []
    assert fake.writes == []


# --- The helpers and the launcher ------------------------------------------------------


@pytest.mark.parametrize(
    ("comments", "expected"),
    [
        ([comment(delivery_review(HEAD))], True),
        ([comment(delivery_review(HEAD), login=OWNER.upper())], True),
        ([comment(delivery_review(HEAD), login=OTHER)], False),
        ([comment(delivery_review(MOVED))], False),
        ([comment(delivery_review(HEAD, verdict="hold"))], False),
        (
            [comment(f"## Independent review\nVerdict: merge\nChecked at {HEAD[:7]}")],
            False,
        ),
        ([], False),
    ],
    ids=[
        "owner-at-head",
        "owner-login-in-another-case",
        "another-account",
        "an-older-head",
        "no-merge-verdict",
        "not-a-delivery-review",
        "none",
    ],
)
def test_has_delivery_review_counts_only_the_owners_merge_verdict_at_the_head(
    comments: list[dict[str, Any]], expected: bool
) -> None:
    assert deliver.has_delivery_review(comments, HEAD) is expected


@pytest.mark.parametrize(
    ("body", "count"),
    [
        (CLEAN_BODY, 0),
        (with_item(RESOLVED), 0),
        (with_item(NEEDS_HUMAN), 1),
        (with_item(f"{NEEDS_HUMAN}\n- **Defect:** the timeout is never read."), 2),
        (with_item("Pending independent review."), 1),
        ("Closes #70 · Tier C\n\n## Summary\nNo section.\n", 1),
    ],
    ids=["settled", "resolved", "needs-human", "and-a-defect", "pending", "missing"],
)
def test_open_review_items_lists_what_keeps_for_human_review_open(
    body: str, count: int
) -> None:
    assert len(deliver.open_review_items(body)) == count


def test_the_launcher_lists_deliver_and_hands_it_the_arguments(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    cli.main(["help"])
    assert "gc-factory deliver" in capsys.readouterr().out
    seen: list[list[str]] = []
    monkeypatch.setattr(deliver, "main", lambda argv: seen.append(argv))
    cli.main(["deliver", "70", "--mark-ready"])
    assert seen == [["70", "--mark-ready"]]


# --- The worker's own cases ----------------------------------------------------------


@pytest.mark.parametrize(
    ("header", "entries"),
    [
        (
            "**Confirm later:** A. Undo: x.\n\n**Confirm later:** B. Undo: y.\n",
            ["A. Undo: x.", "B. Undo: y."],
        ),
        ("**Confirm later:** A · **Merge after:** any order\n", ["A"]),
        ("**Confirm later:**\nA, which\nwraps.\n- B.\n\nC is not an entry.\n", None),
        ("**Confirm later:** n/a\n", []),
    ],
    ids=["two-markers", "header-line", "wrapped-then-bullet", "placeholder"],
)
def test_confirm_later_entries_reads_each_form_past_prs_use(
    header: str, entries: list[str] | None
) -> None:
    body = f"Closes #70 · Tier B\n{header}\n## Context\n**Confirm later:** below.\n"
    expected = ["A, which wraps.", "B."] if entries is None else entries
    assert deliver.confirm_later_entries(body) == expected


def test_a_merge_check_that_exits_with_a_message_stops_with_that_message(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    merge_check: MergeCheck,
) -> None:
    def refuses(argv: list[str] | None = None) -> None:
        raise SystemExit("PR #70 moved during the check: run it again")

    monkeypatch.setattr(checks, "main", refuses)
    fake = github(monkeypatch)
    code, lines = run(capsys, 70)
    assert code == 1
    assert lines[-1] == (
        "stopped at merge check: PR #70 moved during the check: run it again"
    )
    assert fake.writes == []


def test_a_dry_run_of_mark_ready_on_tier_c_writes_nothing(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    merge_check: MergeCheck,
) -> None:
    fake = tier_c(monkeypatch)
    code, lines = run(capsys, 70, "--dry-run", "--mark-ready")
    assert code == 0
    assert lines[-1] == "would mark PR #70 ready and refresh merge-now"
    assert merge_check.argvs == []
    assert fake.writes == []


# --- Rework: reads after the merge check, nothing posted early, the dry run's gate --------

ITEM = "- Judgement call: kept the old name as an alias. Recommend merging as is."


def changes_during_the_merge_check(
    monkeypatch: pytest.MonkeyPatch, fake: FakeGitHub, change: Any
) -> None:
    """A merge check that passes, while someone changes the PR on GitHub."""

    def merge_check(argv: list[str] | None = None) -> None:
        change(fake.pr)
        print(f"merge check: GitHub checks green at {HEAD[:7]}")
        raise SystemExit(0)

    monkeypatch.setattr(checks, "main", merge_check)


@pytest.mark.parametrize(
    ("change", "stop", "posts"),
    [
        (lambda pr: pr["labels"].append({"name": "hold"}), "held", 1),
        (
            lambda pr: pr.update(body=with_item(NEEDS_HUMAN)),
            "1 open item(s) in For human review",
            0,
        ),
    ],
    ids=["hold-added", "needs-human-added"],
)
def test_a_tier_c_pr_is_judged_as_it_stands_after_the_merge_check(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    change: Any,
    stop: str,
    posts: int,
) -> None:
    fake = tier_c(monkeypatch)
    changes_during_the_merge_check(monkeypatch, fake, change)
    code, lines = run(capsys, 70, "--mark-ready")
    assert code == 1
    assert lines[-1] == f"stopped at tier C: {stop}"
    assert len(fake.posted) == posts
    assert not fake.marked_ready
    assert fake.pr["draft"] is True


@pytest.mark.parametrize(
    ("path", "body", "comments", "stop"),
    [
        (
            TIER_B_FILE,
            tier_b_body(ONE_ENTRY).replace(ITEM, "Pending independent review."),
            [REVIEW],
            "tier B: 1 open item(s) in For human review",
        ),
        (
            TIER_A_FILE,
            with_item("- **Defect:** the timeout is never read."),
            [REVIEW],
            "tier A: 1 open item(s) in For human review",
        ),
        (
            TIER_A_FILE,
            CLEAN_BODY,
            [],
            "tier A: no 'Independent review' comment from the owner account",
        ),
        (
            TIER_C_FILE,
            CLEAN_BODY,
            [comment("## Independent review\nNo defects.", login=OTHER)],
            "tier C: no 'Independent review' comment from the owner account",
        ),
    ],
    ids=["pending-tier-b", "defect-tier-a", "no-review-tier-a", "others-review-tier-c"],
)
def test_no_delivery_review_is_posted_before_the_review_is_in_and_settled(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    path: str,
    body: str,
    comments: list[dict[str, Any]],
    stop: str,
) -> None:
    fake = github(monkeypatch, path, body, comments=comments)
    code, lines = run(capsys, 70, "--mark-ready")
    assert code == 1
    assert lines[-1] == f"stopped at {stop}"
    assert fake.posted == []
    assert fake.requests("pulls/70/merge") == []
    assert not fake.marked_ready


def test_a_dry_run_ends_where_the_gate_would_stop_and_writes_nothing(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    fake = github(monkeypatch, TIER_B_FILE, tier_b_body(""))  # no Confirm later entry
    code, lines = run(capsys, 70, "--dry-run")
    assert code == 1
    assert lines[-1] == (
        f"stopped at gate: {tier.confirm_later_failure(tier_b_body(''))}"
    )
    assert fake.writes == []


def test_a_dry_run_counts_the_planned_delivery_review_and_leaves_ci_to_the_merge_check(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    merge_check: MergeCheck,
) -> None:
    from support import fixture_config

    # In local mode no `gc-factory/checks` status is on the head until the merge check runs.
    monkeypatch.setattr(tier, "_CONFIG", fixture_config(checks__where="local"))
    fake = github(monkeypatch, TIER_B_FILE, tier_b_body(ONE_ENTRY))
    code, lines = run(capsys, 70, "--dry-run")
    assert code == 0
    assert "would post the Delivery review at abc1234" in lines
    assert lines[-1] == "would merge through the gate: gc-factory tier merge 70"
    assert merge_check.argvs == []
    assert fake.writes == []


def test_a_pr_that_is_not_open_is_refused_before_anything_else(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    merge_check: MergeCheck,
) -> None:
    fake = github(monkeypatch)
    fake.pr.update(state="closed", merged=True)
    code, lines = run(capsys, 70)
    assert code == 2
    assert lines[-1] == "refused: PR #70 is not open"
    assert merge_check.argvs == []
    assert fake.writes == []


def test_open_review_items_names_a_doubled_section() -> None:
    body = f"{CLEAN_BODY}\n## For human review\n- Another note.\n"
    assert "more than one 'For human review' section" in deliver.open_review_items(body)


def test_open_review_items_gives_each_item_without_its_list_bullet() -> None:
    assert deliver.open_review_items(with_item(NEEDS_HUMAN)) == [
        "**Needs human:** pick the retention period."
    ]


def test_a_failed_gh_pr_ready_stops_and_sets_no_merge_now(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    fake = tier_c(monkeypatch)

    def refuses_ready(
        *args: str, input_text: str | None = None
    ) -> subprocess.CompletedProcess[str]:
        if args[:2] == ("pr", "ready"):
            fake.calls.append(args)
            return subprocess.CompletedProcess(["gh"], 1, "", "not allowed\n")
        return fake(*args, input_text=input_text)

    monkeypatch.setattr(gh, "run", refuses_ready)
    code, lines = run(capsys, 70, "--mark-ready")
    assert code == 1
    assert lines[-1] == "stopped at tier C: gh pr ready failed: not allowed"
    assert fake.pr["draft"] is True
    assert not any("labels[]=merge-now" in c for c in fake.calls)


@pytest.mark.parametrize(
    "statement",
    [
        "**No second review:** test-only rework",
        "**No second review:** test-only rework, two `test:` commits since 1234567",
    ],
)
def test_a_rework_statement_wakes_no_lead_and_is_read_by_no_gate_check(
    statement: str,
) -> None:
    """The delivery manager posts these, as the owner's account, before `deliver` runs."""
    snapshot = status.Snapshot(
        merged=[],
        items=[
            ("comment", "https://x/pr/70#c1", POSTED_AT, tier.heading(statement), False)
        ],
        open_prs=[],
        stages=[],
        triage=[],
    )
    assert status.news(snapshot, set()) == []
    first = tier.heading(statement).lower()
    assert not first.startswith(
        ("delivery review", "independent review", "evaluation scores")
    )
    assert not deliver.has_delivery_review(
        [comment(f"{statement} at {HEAD[:7]}")], HEAD
    )


# --- The review must cover the head; the "No second review" statement -----------------

EARLIER = "e4e4e4e" + "8" * 33  # the commit a review checked, before a rework
OLD_HEAD = "01dbead" + "9" * 33  # the head a review checked, before a rebase
REWORKED_AT = "2026-12-16T11:30:00Z"  # after the review
UNCOVERED = (
    f"the latest 'Independent review' doesn't cover the head {HEAD[:7]}: "
    "the commits since need a second review"
)


def checked_at(sha: str) -> dict[str, Any]:
    return comment(
        f"## Independent review\nChecked at {sha}\nNo defects.\n{CHECKS_LINE}"
    )


@pytest.mark.parametrize("flags", [(), ("--dry-run",)], ids=["run", "dry-run"])
def test_a_head_the_latest_review_does_not_cover_stops_before_the_delivery_review(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    flags: tuple[str, ...],
) -> None:
    """PR #251 before its second review: reviewed at an earlier commit, then a `fix:`
    commit that no **Resolved** line names."""
    body = tier_b_body(ONE_ENTRY)
    fake = github(monkeypatch, TIER_B_FILE, body, comments=[checked_at(EARLIER)])
    fake.commits = [
        pr_commit(EARLIER, "feat: x", "2026-12-16T09:00:00Z", "0" * 40),
        pr_commit(HEAD, "fix: address review", REWORKED_AT, EARLIER),
    ]
    code, lines = run(capsys, 70, *flags)
    assert code == 1
    assert lines[-1] == f"stopped at tier B: {UNCOVERED}"
    assert fake.posted == []
    assert fake.requests("pulls/70/merge") == []


def test_a_review_a_rebase_kept_is_delivered_and_merged(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    rebase_check: list[bool],
) -> None:
    rebase_check[0] = (
        True  # the head is the reviewed head rebased, its commits unchanged
    )
    body = tier_b_body(ONE_ENTRY)
    fake = github(monkeypatch, TIER_B_FILE, body, comments=[checked_at(OLD_HEAD)])
    fake.commits = [pr_commit(HEAD, "feat: x", REWORKED_AT, "0" * 40)]
    code, lines = run(capsys, 70)
    assert (code, lines[-2]) == (0, "merged PR #70 (Tier B)")
    assert len(fake.posted) == 1
    assert len(fake.requests("pulls/70/merge")) == 1


def test_a_no_second_review_statement_is_not_read_as_a_review(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """The delivery manager posts it, as the owner's account, before `deliver` runs."""
    statement = comment("**No second review:** test-only rework", when=POSTED_AT)
    fake = github(monkeypatch, comments=[REVIEW, statement])
    tier_a = tier.Classification("A")
    green = {n: "success" for n in tier.cfg().get("checks", "required")}
    commits = fake.pr_commits()
    stage, _ = tier.queue_stage(
        fake.pr, tier_a, green, fake.comments, commits, lambda: fake.pr
    )
    assert stage == "ready-for-delivery-review"
    missing = (
        f"no 'Delivery review' with 'Verdict: merge' naming the head SHA {HEAD[:7]}"
    )
    gate = tier.gate_failures(fake.pr, tier_a, green, fake.comments, commits=commits)
    assert missing in gate
    code, _ = run(capsys, 70)
    assert code == 0
    assert [body.splitlines()[0] for body in fake.posted] == ["## Delivery review"]


def test_a_review_a_rebase_kept_lets_a_dry_run_end_where_a_real_run_merges(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    rebase_check: list[bool],
) -> None:
    """The dry run's own gate check is given the rebase comparison too."""
    rebase_check[0] = (
        True  # the head is the reviewed head rebased, its commits unchanged
    )
    body = tier_b_body(ONE_ENTRY)
    fake = github(monkeypatch, TIER_B_FILE, body, comments=[checked_at(OLD_HEAD)])
    fake.commits = [pr_commit(HEAD, "feat: x", REWORKED_AT, "0" * 40)]
    code, lines = run(capsys, 70, "--dry-run")
    assert (code, lines[-1]) == (
        0,
        "would merge through the gate: gc-factory tier merge 70",
    )
    assert fake.writes == []


def test_a_test_only_rework_resolved_at_the_head_is_delivered_on_the_first_review(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """`deliver` reads the PR's "For human review" section for the **Resolved** line, as
    the gate does."""
    body = with_item(RESOLVED).replace(
        "Closes #70 · Tier A\n", f"Closes #70 · Tier B\n{ONE_ENTRY}"
    )
    fake = github(monkeypatch, TIER_B_FILE, body, comments=[checked_at(EARLIER)])
    fake.commits = [
        pr_commit(EARLIER, "feat: x", "2026-12-16T09:00:00Z", "0" * 40),
        pr_commit(HEAD, "test: cover the empty case", REWORKED_AT, EARLIER),
    ]
    code, lines = run(capsys, 70)
    assert (code, lines[-2]) == (0, "merged PR #70 (Tier B)")
    assert len(fake.requests("pulls/70/merge")) == 1
