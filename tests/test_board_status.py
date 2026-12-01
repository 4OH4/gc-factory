"""Tests for task status worked out from GitHub (T28): `board show` reads issues, branches
and PRs over REST on every call, and nothing stores the status. Offline: every `gh` call is
answered from recorded data, and a call to the real `gh` fails the test."""

from __future__ import annotations

import re
import subprocess
from pathlib import Path
from typing import Any

import pytest

from gc_factory import board, bootstrap, config as config_mod, doctor, gh
from gc_factory.config import Config
from support import CLEAN_BODY, REPO, fixture_config
from test_tier_queue import HEAD_SHA, Recorded, delivery, review

ROOT = Path(__file__).resolve().parent.parent
OPEN_PR_BODY = CLEAN_BODY.replace("Closes #70", "Closes #12")


def issue(
    n: int, *labels: str, state: str = "open", body: str = "", **extra: Any
) -> dict[str, Any]:
    return {
        "number": n,
        "title": f"Issue {n}",
        "state": state,
        "body": body,
        "labels": [{"name": name} for name in labels],
        **extra,
    }


class FakeGitHub:
    """Answers the REST paths `board show` may use, from recorded issues, branches and PRs."""

    def __init__(
        self, issues: list[dict[str, Any]], branches: tuple[str, ...] = (), prs: tuple[Recorded, ...] = ()
    ) -> None:
        self.issues = issues
        self.branches = branches
        self.prs = {p.number: p for p in prs}
        self.paths: list[str] = []

    def api(self, repo: str, path: str, *extra: str, paginate: bool = False) -> Any:
        self.paths.append(path)
        assert repo == REPO
        if re.fullmatch(r"issues(\?.*)?", path):
            return self.issues  # a real listing would also hold PRs; these carry no marker
        if found := re.fullmatch(r"issues/(\d+)", path):
            return next(i for i in self.issues if i["number"] == int(found.group(1)))
        if re.fullmatch(r"branches(\?.*)?", path):
            return [{"name": b} for b in self.branches]
        if found := re.match(r"git/(?:matching-refs|refs)/heads/([^?]*)", path):
            return [
                {"ref": f"refs/heads/{b}"} for b in self.branches if b.startswith(found.group(1))
            ]
        if re.fullmatch(r"pulls(\?.*)?", path):
            return [p.pr for p in self.prs.values()]
        if found := re.match(r"pulls/(\d+)(?:/(\w+))?", path):
            rec = self.prs[int(found.group(1))]
            return {
                None: rec.pr,
                "files": [{"filename": rec.filename, "additions": 3, "deletions": 1}],
                "commits": rec.commits,
            }[found.group(2)]
        if found := re.match(r"issues/(\d+)/comments", path):
            return self.prs[int(found.group(1))].comments
        if found := re.match(r"commits/(\w+)/check-runs", path):
            rec = next(p for p in self.prs.values() if p.pr["head"]["sha"] == found.group(1))
            return {
                "check_runs": [
                    {"name": n, "conclusion": c, "status": s, "started_at": "t1"}
                    for n, (c, s) in rec.checks.items()
                ]
            }
        if found := re.match(r"commits/(\w+)", path):
            return next(c for p in self.prs.values() for c in p.commits if c["sha"] == found.group(1))
        raise AssertionError(f"unexpected REST path: {path}")


@pytest.fixture(autouse=True)
def no_real_gh(monkeypatch: pytest.MonkeyPatch) -> None:
    """Fail any test that would run the real `gh` (and so reach the network)."""
    real_run = subprocess.run

    def refuse(cmd: Any, *args: Any, **kwargs: Any) -> Any:
        assert Path(str(cmd[0])).name != "gh", f"real gh called: {cmd}"
        return real_run(cmd, *args, **kwargs)

    monkeypatch.setattr(subprocess, "run", refuse)


@pytest.fixture
def github(monkeypatch: pytest.MonkeyPatch) -> list[FakeGitHub]:
    """Route `gh.api` to the fake GitHub that a test appends (`show` does)."""
    served: list[FakeGitHub] = []
    monkeypatch.setattr(gh, "api", lambda *a, **k: served[-1].api(*a, **k))
    return served


def show(
    github: list[FakeGitHub], capsys: pytest.CaptureFixture[str], config: Config, fake: FakeGitHub
) -> dict[int, str]:
    """Run `board show`; return each listed task number's status heading."""
    github.append(fake)
    board.main(["--quiet", "show"], config)
    status, found = "", {}
    for line in capsys.readouterr().out.splitlines():
        if line and not line.startswith(" ") and line.endswith(":"):
            status = line[:-1]
        elif found_number := re.match(r"\s+#(\d+)\b", line):
            found[int(found_number.group(1))] = status
    return found


DONE_DEP = issue(11, "agent-ready", state="closed")
TASK = issue(12, "agent-ready", body="Depends on #11")
BRANCH = "task-12-parse-dates"


def tier_c_pr(**kwargs: Any) -> Recorded:
    # Built at collection time too, before the fixture config is in force, so name the
    # fixture's required checks rather than letting Recorded read whatever config is loaded.
    checks = {n: ("success", "completed") for n in fixture_config().get("checks", "required")}
    return Recorded(301, body=OPEN_PR_BODY, filename="scripts/x.py", checks=checks, **kwargs)


@pytest.mark.parametrize(
    ("name", "issues", "branches", "prs", "expected"),
    [
        ("ready: agent-ready, dependencies closed, no branch", [DONE_DEP, TASK], (), (), "Ready"),
        ("backlog: a dependency is still open", [issue(11, "agent-ready"), TASK], (), (), "Backlog"),
        ("backlog: not agent-ready", [DONE_DEP, issue(12, body="Depends on #11")], (), (), "Backlog"),
        ("in progress: a pushed branch, no PR", [DONE_DEP, TASK], (BRANCH,), (), "In progress"),
        (
            "in progress even if a dependency is open (the branch matches first)",
            [issue(11, "agent-ready"), TASK],
            (BRANCH,),
            (),
            "In progress",
        ),
        (
            "agent review: an open PR awaiting review",
            [DONE_DEP, TASK],
            (BRANCH,),
            (Recorded(301, body=OPEN_PR_BODY, comments=[]),),
            "Agent review",
        ),
        (
            "agent review: an open PR with failing CI",
            [DONE_DEP, TASK],
            (BRANCH,),
            (Recorded(301, body=OPEN_PR_BODY, checks={"lint": ("failure", "completed")}),),
            "Agent review",
        ),
        (
            "agent review: Tier C, reviewed but not yet delivery-reviewed",
            [DONE_DEP, TASK],
            (BRANCH,),
            (tier_c_pr(),),
            "Agent review",
        ),
        (
            "human review: Tier C waiting only for the owner",
            [DONE_DEP, TASK],
            (BRANCH,),
            (tier_c_pr(comments=[review(HEAD_SHA), delivery(HEAD_SHA)]),),
            "Human review",
        ),
        (
            "human review: held",
            [DONE_DEP, TASK],
            (BRANCH,),
            (Recorded(301, body=OPEN_PR_BODY, labels=("hold",)),),
            "Human review",
        ),
        (
            "done: the issue is closed, whatever branch is left",
            [DONE_DEP, issue(12, "agent-ready", state="closed", body="Depends on #11")],
            (BRANCH,),
            (),
            "Done",
        ),
    ],
    ids=lambda v: v if isinstance(v, str) and ":" in v else None,
)
def test_status_is_worked_out_from_github(
    github: list[FakeGitHub],
    capsys: pytest.CaptureFixture[str],
    project_config: Config,
    name: str,
    issues: list[dict[str, Any]],
    branches: tuple[str, ...],
    prs: tuple[Recorded, ...],
    expected: str,
) -> None:
    found = show(github, capsys, project_config, FakeGitHub(issues, branches, prs))
    assert found[12] == expected, name


def test_github_mode_reaches_ready_and_done_with_nothing_run_after_a_merge(
    github: list[FakeGitHub], capsys: pytest.CaptureFixture[str], project_config: Config
) -> None:
    """Nothing moves a task after a merge (there is no `promote`): closing the issue alone makes
    it Done, and makes the task that depends on it Ready, on the next `board show`."""
    assert project_config.tracking == "github"
    before = show(github, capsys, project_config, FakeGitHub([issue(11, "agent-ready"), TASK]))
    after = show(github, capsys, project_config, FakeGitHub([DONE_DEP, TASK]))
    assert (before[11], before[12]) == ("Ready", "Backlog")
    assert (after[11], after[12]) == ("Done", "Ready")


def test_a_branch_with_a_similar_number_is_another_tasks(
    github: list[FakeGitHub], capsys: pytest.CaptureFixture[str], project_config: Config
) -> None:
    fake = FakeGitHub([issue(12, "agent-ready"), issue(120, "agent-ready")], ("task-120-other",))
    found = show(github, capsys, project_config, fake)
    assert (found[12], found[120]) == ("Ready", "In progress")


def test_show_reads_over_rest_only(
    github: list[FakeGitHub], capsys: pytest.CaptureFixture[str], project_config: Config
) -> None:
    fake = FakeGitHub([DONE_DEP, TASK], (BRANCH,), (Recorded(301, body=OPEN_PR_BODY),))
    show(github, capsys, project_config, fake)
    assert fake.paths and not any("graphql" in p.lower() for p in fake.paths)


def test_show_prints_no_graphql_allowance(
    github: list[FakeGitHub], capsys: pytest.CaptureFixture[str], project_config: Config
) -> None:
    github.append(FakeGitHub([DONE_DEP, TASK]))
    board.main(["show"], project_config)
    assert "GraphQL" not in capsys.readouterr().err


def test_the_status_follows_the_task_through_its_life(
    github: list[FakeGitHub], capsys: pytest.CaptureFixture[str], project_config: Config
) -> None:
    """The acceptance example: branch, then PR, then owner's turn, then merged and closed."""
    closed_task = issue(12, "agent-ready", state="closed", body="Depends on #11")
    stages = [
        (FakeGitHub([DONE_DEP, TASK]), "Ready"),
        (FakeGitHub([DONE_DEP, TASK], (BRANCH,)), "In progress"),
        (FakeGitHub([DONE_DEP, TASK], (BRANCH,), (tier_c_pr(comments=[]),)), "Agent review"),
        (
            FakeGitHub([DONE_DEP, TASK], (BRANCH,), (tier_c_pr(comments=[review(HEAD_SHA), delivery(HEAD_SHA)]),)),
            "Human review",
        ),
        (FakeGitHub([DONE_DEP, closed_task]), "Done"),
    ]
    assert [show(github, capsys, project_config, fake)[12] for fake, _ in stages] == [
        want for _, want in stages
    ]


# --- what goes -----------------------------------------------------------------------


@pytest.mark.parametrize("argv", [["set", "12", "Ready"], ["promote"], ["promote", "--dry-run"]])
def test_board_has_no_set_or_promote(argv: list[str], project_config: Config) -> None:
    with pytest.raises(SystemExit) as raised:
        board.main(argv, project_config)
    assert raised.value.code == 2  # argparse: not a command


def test_bootstrap_has_no_create_board(
    monkeypatch: pytest.MonkeyPatch, project_config: Config
) -> None:
    monkeypatch.setattr(config_mod, "load", lambda *a, **k: project_config)
    with pytest.raises(SystemExit) as raised:
        bootstrap.main(["--create-board", "--dry-run"])
    assert raised.value.code == 2


def test_the_config_has_no_project_board_keys() -> None:
    for key in ("project_owner", "project_number"):
        assert key not in config_mod.DEFAULTS.get("github", {})


def test_doctor_does_not_check_the_project_scope_or_a_board(
    monkeypatch: pytest.MonkeyPatch, project_config: Config
) -> None:
    def fake_run(*args: str, **_: Any) -> subprocess.CompletedProcess[str]:
        out = "Token scopes: 'repo'" if args[:2] == ("auth", "status") else "[]"
        return subprocess.CompletedProcess(["gh", *args], 0, out, "")

    monkeypatch.setattr(gh, "run", fake_run)
    names = {c.name for c in doctor.check_github(project_config)}
    assert not names & {"gh scopes", "board"}


STORED_STATUS_WORDS = re.compile(
    r"board set|board promote|project_number|project_owner|create-board", re.IGNORECASE
)
SEARCHED = [
    *ROOT.glob("agents/*.md"),
    *ROOT.glob("skills/**/*.md"),
    *ROOT.glob("hooks/**/*"),
    *ROOT.glob("templates/**/*"),
    *ROOT.glob("scripts/**/*.py"),
    # Not docs/AUTOMATION.md: this repo's copy of the method lags the template until the
    # owner's upgrade PR (decision record 0034); templates/docs/AUTOMATION.md is searched.
    *(ROOT / "docs" / n for n in (
        "ARCHITECTURE.md", "CONFIGURATION.md", "DEFERRED_WORK.md", "ADOPTION.md",
    )),
    ROOT / "README.md",
]


def test_nothing_outside_the_history_mentions_the_stored_board() -> None:
    hits = [
        f"{p.relative_to(ROOT)}: {m.group(0)}"
        for p in SEARCHED
        if p.is_file()
        for m in STORED_STATUS_WORDS.finditer(p.read_text(encoding="utf-8", errors="ignore"))
    ]
    assert hits == []


def test_the_briefs_and_template_carry_no_graphql_budget_warning() -> None:
    files = [*ROOT.glob("agents/*.md"), *ROOT.glob("skills/**/*.md"), ROOT / "templates/CLAUDE.md"]
    assert [p.name for p in files if "GraphQL" in p.read_text(encoding="utf-8")] == []


def test_decision_record_0035_says_status_is_worked_out_and_backlog_mode_goes() -> None:
    records = list((ROOT / "docs/decisions").glob("0035-*.md"))
    assert len(records) == 1
    text = records[0].read_text(encoding="utf-8")
    assert "T29" in text and "backlog" in text and "Accepted" in text
