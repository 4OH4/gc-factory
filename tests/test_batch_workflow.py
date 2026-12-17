"""Scenario tests for the batch workflow (`scripts/workflows/batch.js`).

`tests/workflow_harness.mjs` runs the script under Node with stub Workflow tool functions,
which answer from a scenario in `tests/fixtures/workflow/` (or one given here), and prints
every agent call and the script's result. The harness gives each call a clean answer unless
the scenario says otherwise, and lists anything wrong (an answer the call's schema refuses,
a step command `gc-factory workflow step` would refuse, a label that names no task) in
`problems`, which every test checks is empty.

The tests skip when `node` isn't on PATH, except when the `CI` environment variable is set,
where they fail.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
from collections import Counter
from itertools import pairwise
from pathlib import Path
from typing import Any

import pytest

TESTS = Path(__file__).resolve().parent
HARNESS = TESTS / "workflow_harness.mjs"
SCENARIOS = TESTS / "fixtures" / "workflow"
NODE = shutil.which("node")

pytestmark = pytest.mark.skipif(
    NODE is None and not os.environ.get("CI"), reason="node is not on PATH"
)

STEP = "step"
TEST_AUTHOR = "gc-factory:test-author"
WORKER = "gc-factory:worker"
REVIEWER = "gc-factory:reviewer"
JUDGEMENT = "gc-factory:delivery-manager"
WORKTREES = "/repo/.claude/worktrees"  # the harness's worktree for <agent> <task> <n>:
# {WORKTREES}/wf_run-<agent>-<task>-<n>
RESULT_LISTS = ("merged", "ready", "open", "escalated", "notStarted")
RESULT_KEYS = (*RESULT_LISTS, "confirmLater", "notes", "friction")


def run(scenario: str | dict[str, Any], tmp_path: Path) -> dict[str, Any]:
    """The harness's output for a fixture (by name) or a scenario given here, once it has
    checked that the harness found no problem and that each task in `args` is listed once."""
    if NODE is None:
        pytest.fail("node is not on PATH, and CI is set")
    if isinstance(scenario, str):
        path = SCENARIOS / f"{scenario}.json"
    else:
        path = tmp_path / "scenario.json"
        path.write_text(json.dumps(scenario), encoding="utf-8")
    proc = subprocess.run(
        [NODE, str(HARNESS), str(path)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=60,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    out = json.loads(proc.stdout)
    assert out["problems"] == []
    result = out["result"]
    assert isinstance(result, dict), result
    if "error" not in result:
        assert set(RESULT_KEYS) <= set(result), result
        listed = Counter(e["task"] for name in RESULT_LISTS for e in result[name])
        args = json.loads(path.read_text(encoding="utf-8"))["args"]
        for item in args["tasks"]:
            assert listed[item["task"]] == 1, (item["task"], result)
    return out


def calls(
    out: dict[str, Any], kind: str | None = None, task: int | None = None
) -> list[dict[str, Any]]:
    """The agent calls of that kind and task, in the order they started."""
    return [
        c
        for c in out["calls"]
        if (kind is None or c["kind"] == kind) and (task is None or c["task"] == task)
    ]


def one(out: dict[str, Any], key: str) -> dict[str, Any]:
    """The call keyed `<kind>:<task>:<n>`."""
    found = [c for c in out["calls"] if c["key"] == key]
    assert found, f"no call {key}; calls: {[c['key'] for c in out['calls']]}"
    return found[0]


def tasks_in(out: dict[str, Any], name: str) -> list[int]:
    return [e["task"] for e in out["result"][name]]


def test_each_task_runs_its_stages_in_order_with_two_step_agents(
    tmp_path: Path,
) -> None:
    out = run("two_tasks", tmp_path)
    assert [c["kind"] for c in calls(out, task=7)] == [
        STEP,
        TEST_AUTHOR,
        WORKER,
        REVIEWER,
        STEP,
    ]
    assert [c["kind"] for c in calls(out, task=8)] == [STEP, WORKER, REVIEWER, STEP]
    for task in (7, 8):
        stages = calls(out, task=task)
        assert all(a["ended"] < b["started"] for a, b in pairwise(stages))
        first, last = stages[0]["command"], stages[-1]["command"]
        assert first["usage"] and first["free"] == [] and first["deliver"] is None
        assert last["deliver"] == 100 + task and not last["usage"]
    for build in calls(out, TEST_AUTHOR) + calls(out, WORKER):
        assert "`gc-factory workflow release`" in build["prompt"]
        assert build["prompt"].rstrip().endswith("Put its final output in `release`.")
    merged = {(e["task"], e["pr"]) for e in out["result"]["merged"]}
    assert merged == {(7, 107), (8, 108)}


def test_a_build_agent_that_leaves_work_twice_is_escalated_with_both_worktrees(
    tmp_path: Path,
) -> None:
    out = run("worker_leaves_work_twice", tmp_path)
    workers = calls(out, WORKER)
    assert len(workers) == 2
    assert workers[1]["started"] > workers[0]["ended"]
    for named in ("4e4e4e4", "notes/draft-parser.md", "abc1234"):
        assert named in workers[1]["prompt"]
    assert calls(out, REVIEWER) == []
    [entry] = out["result"]["escalated"]
    assert entry["task"] == 7
    for n in (1, 2):
        assert f"{WORKTREES}/wf_run-worker-7-{n}" in entry["question"]


def test_a_second_review_with_defects_escalates_without_a_third(
    tmp_path: Path,
) -> None:
    out = run("second_review", tmp_path)
    workers, reviewers = calls(out, WORKER), calls(out, REVIEWER)
    assert len(workers) == 2 and len(reviewers) == 2
    judged = one(out, f"{JUDGEMENT}:7:1")
    assert (
        judged["ended"]
        < workers[1]["started"]
        < workers[1]["ended"]
        < reviewers[1]["started"]
    )
    assert "Leave skipped rows out of the batch summary total." in workers[1]["prompt"]
    assert "Second review." in reviewers[1]["prompt"]
    assert "Second review." not in reviewers[0]["prompt"]
    assert tasks_in(out, "escalated") == [7]


def test_a_pr_not_ready_for_delivery_goes_to_the_judgement_call_with_its_stage(
    tmp_path: Path,
) -> None:
    out = run("delivery_not_ready", tmp_path)
    judged = one(out, f"{JUDGEMENT}:7:1")
    assert "needs-review" in judged["prompt"]
    assert judged["started"] > one(out, "step:7:2")["ended"]
    steps = calls(out, STEP)
    assert len(steps) == 3
    assert steps[2]["started"] > judged["ended"]
    assert steps[2]["command"]["deliver"] == 107
    assert tasks_in(out, "merged") == [7]


def test_a_worktree_left_at_settling_is_noted_and_delivery_goes_on(
    tmp_path: Path,
) -> None:
    out = run("settle_leaves_one", tmp_path)
    settle = one(out, "step:7:2")["command"]["settle"]
    agents = ("test-author", "worker", "reviewer")
    assert sorted(settle) == sorted(f"{WORKTREES}/wf_run-{a}-7-1" for a in agents)
    left = f"{WORKTREES}/wf_run-worker-7-1"
    assert any(left in n and "6a6a6a6" in n for n in out["result"]["notes"])
    assert tasks_in(out, "merged") == [7]


def test_parallel_one_holds_the_next_build_until_the_worker_answers(
    tmp_path: Path,
) -> None:
    out = run("parallel_one", tmp_path)
    second_author = one(out, f"{TEST_AUTHOR}:8:1")
    assert second_author["started"] > one(out, f"{WORKER}:7:1")["ended"]
    # a reviewer doesn't count as building
    assert second_author["started"] < one(out, f"{REVIEWER}:7:1")["ended"]


def test_a_usage_pause_leaves_the_task_not_started(tmp_path: Path) -> None:
    out = run("usage_pause", tmp_path)
    [entry] = out["result"]["notStarted"]
    assert entry["task"] == 8
    assert "92% used" in entry["reason"]
    assert [c["kind"] for c in calls(out, task=8)] == [STEP]
    assert one(out, "step:7:2")["command"]["deliver"] == 107


def test_a_carried_rework_frees_its_branch_then_goes_to_the_judgement_call(
    tmp_path: Path,
) -> None:
    out = run("carried_rework", tmp_path)
    first, second = calls(out, task=7)[:2]
    assert first["kind"] == STEP
    assert first["command"]["usage"] and first["command"]["free"] == ["task-7-x"]
    assert first["command"]["settle"] == [] and first["command"]["deliver"] is None
    assert second["kind"] == JUDGEMENT
    [entry] = out["result"]["escalated"]
    assert "blank date" in entry["question"]


def test_a_carried_pr_that_needs_review_starts_at_the_reviewer(
    tmp_path: Path,
) -> None:
    out = run("carried_needs_review", tmp_path)
    first = out["calls"][0]
    assert first["kind"] == REVIEWER
    assert re.search(r"\b40\b", first["prompt"])
    assert calls(out, TEST_AUTHOR) == [] and calls(out, WORKER) == []
    assert [(e["task"], e["pr"]) for e in out["result"]["merged"]] == [(7, 40)]


def test_a_stopped_delivery_judged_rework_runs_a_worker_then_delivers_again(
    tmp_path: Path,
) -> None:
    out = run("stopped_then_rework", tmp_path)
    judged = one(out, f"{JUDGEMENT}:7:1")
    rework = one(out, f"{WORKER}:7:2")
    again = one(out, "step:7:3")
    assert judged["ended"] < rework["started"] < rework["ended"] < again["started"]
    assert re.search(r"\b107\b", rework["prompt"])
    assert "Make tests/test_dates.py::test_blank_date pass." in rework["prompt"]
    assert again["command"]["deliver"] == 107
    # only the worktree no earlier step settled
    assert again["command"]["settle"] == [f"{WORKTREES}/wf_run-worker-7-2"]
    assert len(calls(out, REVIEWER)) == 1
    assert tasks_in(out, "merged") == [7]


def test_a_tier_c_pr_judged_mark_ready_is_delivered_again_and_ends_ready(
    tmp_path: Path,
) -> None:
    out = run("tier_c_mark_ready", tmp_path)
    again = one(out, "step:7:3")
    assert again["started"] > one(out, f"{JUDGEMENT}:7:1")["ended"]
    assert again["command"]["markReady"] and again["command"]["deliver"] == 107
    assert tasks_in(out, "ready") == [7]
    assert out["result"]["merged"] == []


def test_an_escalated_item_ends_and_the_others_carry_on(tmp_path: Path) -> None:
    out = run("escalate_one", tmp_path)
    judged = one(out, f"{JUDGEMENT}:7:1")
    [entry] = out["result"]["escalated"]
    assert entry["task"] == 7
    assert "two-digit years" in entry["question"]
    assert [c for c in calls(out, task=7) if c["started"] > judged["ended"]] == []
    assert tasks_in(out, "merged") == [8]


def test_agents_get_the_models_and_options_their_role_needs(tmp_path: Path) -> None:
    out = run("two_tasks", tmp_path)  # task 7 is high-risk, task 8 isn't
    for call in out["calls"]:
        opts = call["opts"]
        if call["kind"] == STEP:
            assert opts.get("model") == "haiku" and opts.get("effort") == "low"
            assert "agentType" not in opts and "isolation" not in opts
        elif call["kind"] == REVIEWER:
            assert opts.get("model") == "opus" and opts.get("isolation") == "worktree"
            assert re.search(r"\b230\b", call["prompt"])  # the consuming task
        else:
            assert call["kind"] in (TEST_AUTHOR, WORKER)
            assert opts.get("isolation") == "worktree"
            assert (opts.get("model") == "opus") == (call["task"] == 7)


def test_review_md_lines_run_one_more_item_after_the_others(tmp_path: Path) -> None:
    out = run("review_md_lines", tmp_path)
    delivered = one(out, "step:7:2")
    later = [c for c in out["calls"] if c["started"] > delivered["ended"]]
    assert later and later[0]["kind"] == JUDGEMENT
    assert "A stub of a stage runner must give null" in later[0]["prompt"]
    kinds = [
        c["kind"] for c in later if c["kind"] != STEP or c["command"]["deliver"]
    ]  # a usage step may come before the worker
    assert kinds == [JUDGEMENT, WORKER, REVIEWER, STEP]


def test_an_agent_that_returns_null_escalates_naming_the_stage(
    tmp_path: Path,
) -> None:
    out = run("agent_returns_null", tmp_path)
    assert len(calls(out, WORKER)) == 1
    assert calls(out, REVIEWER) == []
    [entry] = out["result"]["escalated"]
    assert entry["task"] == 7
    assert "worker" in entry["question"].lower()


GOOD = {"task": 7, "testFirst": False, "risk": "normal"}


@pytest.mark.parametrize(
    "args",
    [
        {"consuming": [], "parallel": 2},
        {
            "tasks": [{"testFirst": False, "risk": "normal"}],
            "consuming": [],
            "parallel": 2,
        },
        {"tasks": [{**GOOD, "risk": "medium"}], "consuming": [], "parallel": 2},
        {"tasks": [{**GOOD, "testFirst": "yes"}], "consuming": [], "parallel": 2},
        {"tasks": [{**GOOD, "from": "later"}], "consuming": [], "parallel": 2},
        {"tasks": [GOOD], "consuming": []},
    ],
    ids=[
        "no-tasks",
        "no-number",
        "bad-risk",
        "bad-test-first",
        "bad-from",
        "no-parallel",
    ],
)
def test_malformed_args_return_an_error_and_start_no_agent(
    args: dict[str, Any], tmp_path: Path
) -> None:
    out = run({"args": args, "answers": {}}, tmp_path)
    assert out["calls"] == []
    assert isinstance(out["result"].get("error"), str) and out["result"]["error"]


def one_task(answers: dict[str, Any]) -> dict[str, Any]:
    return {
        "args": {"tasks": [GOOD], "consuming": [], "parallel": 2},
        "answers": answers,
    }


DEFECTS = {"verdict": "defects", "defects": ["The total counts skipped rows."]}
SECOND = {"action": "second-review", "instructions": "Fix the total.", "reason": "."}


@pytest.mark.parametrize(
    ("action", "ends"), [("rework", "escalated"), ("accept", "merged")]
)
def test_after_a_failed_second_review_only_accept_deliver_or_escalate_go_on(
    action: str, ends: str, tmp_path: Path
) -> None:
    judged = {"action": action, "instructions": "Fix it.", "reason": "One defect left."}
    out = run(
        one_task(
            {
                f"{REVIEWER}:7:1": DEFECTS,
                f"{JUDGEMENT}:7:1": SECOND,
                f"{REVIEWER}:7:2": DEFECTS,
                f"{JUDGEMENT}:7:2": judged,
            }
        ),
        tmp_path,
    )
    assert len(calls(out, WORKER)) == 2 and len(calls(out, REVIEWER)) == 2
    assert tasks_in(out, ends) == [7]


def test_a_second_review_asked_for_after_two_reviews_escalates(tmp_path: Path) -> None:
    not_ready = {"ran": False, "stage": "needs-review", "outcome": None}
    out = run(
        one_task(
            {
                f"{REVIEWER}:7:1": DEFECTS,
                f"{JUDGEMENT}:7:1": SECOND,
                "step:7:2": {"deliver": not_ready},
                f"{JUDGEMENT}:7:2": SECOND,
            }
        ),
        tmp_path,
    )
    assert len(calls(out, REVIEWER)) == 2 and len(calls(out, WORKER)) == 2
    assert tasks_in(out, "escalated") == [7]


def test_a_pr_found_at_the_same_stage_again_escalates_without_another_judgement(
    tmp_path: Path,
) -> None:
    not_ready = {"ran": False, "stage": "needs-review", "outcome": None}
    deliver = {"action": "deliver", "instructions": "", "reason": "."}
    out = run(
        one_task(
            {
                "step:7:2": {"deliver": not_ready},
                f"{JUDGEMENT}:7:1": deliver,
                "step:7:3": {"deliver": not_ready},
            }
        ),
        tmp_path,
    )
    assert len(calls(out, JUDGEMENT)) == 1 and len(calls(out, STEP)) == 3
    [entry] = out["result"]["escalated"]
    assert "needs-review" in entry["question"]


def test_a_build_agent_with_no_release_is_settled_then_started_again(
    tmp_path: Path,
) -> None:
    first = f"{WORKTREES}/wf_run-worker-7-1"
    left = {
        "worktree": first,
        "state": "left",
        "branch": None,
        "files": ["src/total.py"],
        "unpushed": [],
        "leftover": "7c7c7c7c7c7c7c7c7c7c7c7c7c7c7c7c7c7c7c7c",
    }
    out = run(
        one_task({f"{WORKER}:7:1": {"release": None}, "step:7:2": {"settled": [left]}}),
        tmp_path,
    )
    assert one(out, "step:7:2")["command"]["settle"] == [first]
    again = one(out, f"{WORKER}:7:2")
    assert "7c7c7c7" in again["prompt"] and "src/total.py" in again["prompt"]
    assert first not in one(out, "step:7:3")["command"]["settle"]
    assert tasks_in(out, "merged") == [7]


@pytest.mark.parametrize(
    "task",
    [
        {**GOOD, "from": "rework"},  # no pr
        {**GOOD, "from": "tests-committed", "pr": 40},  # no branch
        {**GOOD, "branch": "task-7 x"},
    ],
    ids=["rework-no-pr", "tests-committed-no-branch", "branch-with-space"],
)
def test_a_carried_item_missing_what_its_stage_needs_is_an_error(
    task: dict[str, Any], tmp_path: Path
) -> None:
    out = run({"args": {"tasks": [task], "consuming": [], "parallel": 2}}, tmp_path)
    assert out["calls"] == [] and out["result"]["error"]


def test_a_task_listed_twice_is_an_error(tmp_path: Path) -> None:
    out = run(
        {"args": {"tasks": [GOOD, GOOD], "consuming": [], "parallel": 2}}, tmp_path
    )
    assert out["calls"] == [] and out["result"]["error"]
