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
import shlex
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

STEP = "step"  # the harness's kind for a step call, typed or not
STEP_AGENT = "gc-factory:step"
FELL_BACK = "the step agent type failed; ran as a general agent"
TEST_AUTHOR = "gc-factory:test-author"
WORKER = "gc-factory:worker"
REVIEWER = "gc-factory:reviewer"
JUDGEMENT = "gc-factory:delivery-manager"
USAGE = "gc-factory workflow step --usage"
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


def test_each_fresh_task_runs_its_stages_in_order_with_one_step_agent(
    tmp_path: Path,
) -> None:
    out = run("two_tasks", tmp_path)
    assert [c["kind"] for c in calls(out, task=7)] == [
        TEST_AUTHOR,
        WORKER,
        REVIEWER,
        STEP,
    ]
    assert [c["kind"] for c in calls(out, task=8)] == [WORKER, REVIEWER, STEP]
    for task in (7, 8):
        stages = calls(out, task=task)
        assert all(a["ended"] < b["started"] for a, b in pairwise(stages))
        [step] = calls(out, STEP, task)
        assert step["command"]["deliver"] == 100 + task
        assert not step["command"]["usage"] and step["command"]["free"] == []
        first = stages[0]["prompt"]
        assert first.startswith(f"Run `{USAGE}`")
        assert [c["prompt"] for c in stages if f"`{USAGE}`" in c["prompt"]] == [first]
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
    assert judged["started"] > one(out, "step:7:1")["ended"]
    steps = calls(out, STEP)
    assert len(steps) == 2
    assert steps[1]["started"] > judged["ended"]
    assert steps[1]["command"]["deliver"] == 107
    assert tasks_in(out, "merged") == [7]


def test_a_worktree_left_at_settling_is_noted_and_delivery_goes_on(
    tmp_path: Path,
) -> None:
    out = run("settle_leaves_one", tmp_path)
    settle = one(out, "step:7:1")["command"]["settle"]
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


def test_a_pause_in_the_first_build_agents_reading_starts_no_later_task(
    tmp_path: Path,
) -> None:
    out = run("usage_pause", tmp_path)
    entries = {e["task"]: e for e in out["result"]["notStarted"]}
    assert sorted(entries) == [8, 9]
    assert "92% used" in entries[8]["reason"] and "92% used" in entries[9]["reason"]
    assert [c["kind"] for c in calls(out, task=8)] == [TEST_AUTHOR]
    assert calls(out, task=9) == [] and calls(out, WORKER, 8) == []
    assert one(out, "step:7:1")["command"]["deliver"] == 107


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


def test_a_stopped_delivery_judged_rework_gets_a_second_review_then_delivers_again(
    tmp_path: Path,
) -> None:
    out = run("stopped_then_rework", tmp_path)
    judged = one(out, f"{JUDGEMENT}:7:1")
    rework = one(out, f"{WORKER}:7:2")
    again = one(out, "step:7:2")
    assert judged["ended"] < rework["started"] < rework["ended"] < again["started"]
    assert re.search(r"\b107\b", rework["prompt"])
    assert "Make tests/test_dates.py::test_blank_date pass." in rework["prompt"]
    assert again["command"]["deliver"] == 107
    second = one(out, f"{REVIEWER}:7:2")
    assert rework["ended"] < second["started"] < second["ended"] < again["started"]
    # only the worktrees no earlier step settled
    left = [f"{WORKTREES}/wf_run-{a}-7-2" for a in ("reviewer", "worker")]
    assert sorted(again["command"]["settle"]) == left
    assert tasks_in(out, "merged") == [7]


def test_a_tier_c_pr_judged_mark_ready_is_delivered_again_and_ends_ready(
    tmp_path: Path,
) -> None:
    out = run("tier_c_mark_ready", tmp_path)
    again = one(out, "step:7:2")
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
            assert opts.get("agentType") == STEP_AGENT and "isolation" not in opts
        elif call["kind"] == REVIEWER:
            assert opts.get("model") == "opus" and opts.get("isolation") == "worktree"
            assert re.search(r"\b230\b", call["prompt"])  # the consuming task
        else:
            assert call["kind"] in (TEST_AUTHOR, WORKER)
            assert opts.get("isolation") == "worktree"
            assert (opts.get("model") == "opus") == (call["task"] == 7)


def test_the_delivery_step_runs_as_the_step_agent_type(tmp_path: Path) -> None:
    out = run(one_task({}), tmp_path)
    [step] = calls(out, STEP)
    assert step["command"]["deliver"] == 107
    assert step["opts"].get("agentType") == STEP_AGENT
    assert step["opts"].get("model") == "haiku"
    assert set(step["schema"]["properties"]) == {"usage", "settled", "deliver"}


def test_review_md_lines_run_one_more_item_after_the_others(tmp_path: Path) -> None:
    out = run("review_md_lines", tmp_path)
    delivered = one(out, "step:7:1")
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


def one_task(answers: dict[str, Any], **item: Any) -> dict[str, Any]:
    return {
        "args": {"tasks": [{**GOOD, **item}], "consuming": [], "parallel": 2},
        "answers": answers,
    }


def judged(action: str, instructions: str = "") -> dict[str, str]:
    return {"action": action, "instructions": instructions, "reason": "As judged."}


def not_ready(stage: str) -> dict[str, Any]:
    return {"deliver": {"ran": False, "stage": stage, "outcome": None}}


def kinds(out: dict[str, Any]) -> list[str]:
    return [c["kind"] for c in out["calls"]]


DEFECTS = {"verdict": "defects", "defects": ["The total counts skipped rows."]}
SECOND = judged("second-review", "Fix the total.")


@pytest.mark.parametrize(
    ("action", "ends"),
    [("rework", "escalated"), ("review", "escalated"), ("accept", "merged")],
)
def test_after_a_failed_second_review_only_accept_deliver_or_escalate_go_on(
    action: str, ends: str, tmp_path: Path
) -> None:
    out = run(
        one_task(
            {
                f"{REVIEWER}:7:1": DEFECTS,
                f"{JUDGEMENT}:7:1": SECOND,
                f"{REVIEWER}:7:2": DEFECTS,
                f"{JUDGEMENT}:7:2": judged(action, "Fix it."),
            }
        ),
        tmp_path,
    )
    assert len(calls(out, WORKER)) == 2 and len(calls(out, REVIEWER)) == 2
    assert tasks_in(out, ends) == [7]


@pytest.mark.parametrize("action", ["second-review", "rework", "review"])
def test_a_third_review_is_escalated_after_two_clean_ones(
    action: str, tmp_path: Path
) -> None:
    out = run(
        one_task(
            {
                "step:7:1": not_ready("needs-review"),
                f"{JUDGEMENT}:7:1": SECOND,
                "step:7:2": not_ready("rework"),
                f"{JUDGEMENT}:7:2": judged(action, "Resolve the conflict."),
            }
        ),
        tmp_path,
    )
    assert len(calls(out, REVIEWER)) == 2 and len(calls(out, WORKER)) == 2
    [entry] = out["result"]["escalated"]
    assert "a third review is the lead's" in entry["question"]


def test_rework_after_a_review_gets_a_second_review_before_delivery(
    tmp_path: Path,
) -> None:
    out = run(
        one_task(
            {
                f"{REVIEWER}:7:1": DEFECTS,
                f"{JUDGEMENT}:7:1": judged("rework", "Leave skipped rows out."),
            }
        ),
        tmp_path,
    )
    again = [JUDGEMENT, WORKER, REVIEWER, STEP]
    assert kinds(out) == [WORKER, REVIEWER, *again]
    assert "Leave skipped rows out." in one(out, f"{WORKER}:7:2")["prompt"]
    assert one(out, f"{REVIEWER}:7:2")["prompt"].startswith("Second review.")
    assert tasks_in(out, "merged") == [7]


def test_rework_before_any_review_runs_the_worker_then_the_first_review(
    tmp_path: Path,
) -> None:
    instructions = "No test author: create the branch yourself"
    blocked = {"status": "blocked", "branch": None, "sha": None, "note": "Docs only."}
    answers = {
        f"{TEST_AUTHOR}:7:1": blocked,
        f"{JUDGEMENT}:7:1": judged("rework", instructions),
    }
    out = run(one_task(answers, testFirst=True), tmp_path)
    assert kinds(out) == [TEST_AUTHOR, JUDGEMENT, WORKER, REVIEWER, STEP]
    assert instructions in one(out, f"{WORKER}:7:1")["prompt"]
    assert "Second review." not in one(out, f"{REVIEWER}:7:1")["prompt"]


def test_a_review_action_starts_a_reviewer_with_no_worker(tmp_path: Path) -> None:
    out = run(
        one_task(
            {
                "step:7:1": not_ready("needs-review"),
                f"{JUDGEMENT}:7:1": judged("review"),
            }
        ),
        tmp_path,
    )
    assert kinds(out) == [WORKER, REVIEWER, STEP, JUDGEMENT, REVIEWER, STEP]
    assert one(out, f"{REVIEWER}:7:2")["prompt"].startswith("Second review.")
    assert tasks_in(out, "merged") == [7]


def test_a_delivery_refused_before_it_ran_is_judged_as_a_stop(tmp_path: Path) -> None:
    line = "gc-factory: not merging PR #107: this gc-factory runs from a checkout"
    stage = "ready-for-delivery-review"
    refused = {"ran": False, "stage": stage, "outcome": "stopped", "lastLine": line}
    out = run(
        one_task(
            {
                "step:7:1": {"deliver": refused},
                f"{JUDGEMENT}:7:1": judged("deliver"),
                "step:7:2": {"deliver": refused},
            }
        ),
        tmp_path,
    )
    [call] = calls(out, JUDGEMENT)  # refused again with no new work: no second call
    assert f"stage `stopped: {line}`" in call["prompt"]
    assert f"stage `{stage}`" not in call["prompt"]
    [entry] = out["result"]["escalated"]
    assert line in entry["question"]


def test_the_worker_is_told_the_branch_the_test_author_answered_with(
    tmp_path: Path,
) -> None:
    answers = {f"{TEST_AUTHOR}:7:1": {"branch": "task-7-blank-dates"}}
    out = run(one_task(answers, testFirst=True), tmp_path)
    assert "task-7-blank-dates" in one(out, f"{WORKER}:7:1")["prompt"]


def test_a_first_reading_below_args_parallel_holds_the_next_start(
    tmp_path: Path,
) -> None:
    # task 7's agent answers at once with parallel 1; task 8's is still building then
    answers = {f"{WORKER}:7:1": {"usage": {"parallel": 1}}}
    scenario = one_task(answers)
    scenario["args"]["tasks"] += [{**GOOD, "task": 8}, {**GOOD, "task": 9}]
    scenario["delays"] = {f"{WORKER}:7:1": 1, f"{WORKER}:8:1": 6}
    out = run(scenario, tmp_path)
    third = one(out, f"{WORKER}:9:1")
    assert one(out, f"{WORKER}:8:1")["started"] < one(out, f"{WORKER}:7:1")["ended"]
    assert third["started"] > one(out, f"{WORKER}:8:1")["ended"]  # neither is building
    assert third["started"] > one(out, f"{WORKER}:7:1")["ended"]


def test_a_first_build_agent_with_no_reading_notes_it_and_keeps_the_limit(
    tmp_path: Path,
) -> None:
    scenario = one_task({f"{WORKER}:7:1": {"usage": None}})
    scenario["args"]["tasks"].append({**GOOD, "task": 8})
    scenario["args"]["parallel"] = 2
    scenario["delays"] = {f"{WORKER}:7:1": 6}
    out = run(scenario, tmp_path)
    assert any(
        "task 7" in f and "gave no reading" in f for f in out["result"]["friction"]
    )
    # the limit stayed 2, so task 8 starts while task 7's agent is still building
    assert one(out, f"{WORKER}:8:1")["started"] < one(out, f"{WORKER}:7:1")["ended"]
    assert calls(out, STEP, 7)[0]["command"]["deliver"] == 107


def test_a_carried_task_keeps_its_usage_step_with_free_before_its_first_build(
    tmp_path: Path,
) -> None:
    out = run(one_task({}, branch="task-7-x", **{"from": "tests-committed"}), tmp_path)
    first, build = calls(out, task=7)[:2]
    assert first["kind"] == STEP and first["command"]["usage"]
    assert first["command"]["free"] == ["task-7-x"]
    assert build["kind"] == WORKER and f"`{USAGE}`" not in build["prompt"]


PAUSE = {
    "pause": True,
    "parallel": 0,
    "unavailable": False,
    "line": "pause: five-hour window 92% used",
}


def carried(task: int, **item: Any) -> dict[str, Any]:
    return {**GOOD, "task": task, "branch": f"task-{task}-x", **item}


def test_a_carried_usage_step_that_pauses_holds_the_pr_open_and_starts_no_later_task(
    tmp_path: Path,
) -> None:
    scenario = one_task(
        {"step:7:1": {"usage": PAUSE}}, pr=40, **{"from": "tests-committed"}
    )
    scenario["args"]["tasks"] += [carried(8, **{"from": "tests-committed"})]
    scenario["args"]["tasks"][0]["branch"] = "task-7-x"
    scenario["args"]["parallel"] = 1
    out = run(scenario, tmp_path)
    [entry] = out["result"]["open"]
    assert (entry["task"], entry["pr"]) == (7, 40)
    assert "92% used" in entry["stage"]
    assert calls(out, WORKER, 7) == []
    # the later task takes no usage step and no agent: the pause is already known
    assert calls(out, task=8) == []
    assert tasks_in(out, "notStarted") == [8]


def test_a_carried_usage_step_that_lowers_the_limit_requeues_a_start_over_it(
    tmp_path: Path,
) -> None:
    lower = {"usage": {"parallel": 1}}
    scenario = one_task({"step:7:1": lower, "step:8:1": lower})
    scenario["args"]["tasks"] = [
        carried(7, **{"from": "tests-committed"}),
        carried(8, **{"from": "tests-committed"}),
    ]
    scenario["delays"] = {"step:8:1": 3, f"{WORKER}:8:1": 4}
    out = run(scenario, tmp_path)
    # both hold a slot when the first reading lowers the limit to 1, so task 7 waits its turn
    assert one(out, f"{WORKER}:7:1")["started"] > one(out, f"{WORKER}:8:1")["ended"]
    assert sorted(tasks_in(out, "merged")) == [7, 8]


def test_a_fresh_pause_for_an_item_carried_with_a_pr_only_ends_open_with_the_pr(
    tmp_path: Path,
) -> None:
    answers = {
        f"{JUDGEMENT}:7:1": judged("rework", "Fix the total."),
        f"{WORKER}:7:1": {"status": "paused", "usage": PAUSE},
    }
    out = run(one_task(answers, pr=40, **{"from": "rework"}), tmp_path)
    [entry] = out["result"]["open"]
    assert (entry["task"], entry["pr"]) == (7, 40)
    assert calls(out, REVIEWER) == [] and calls(out, STEP) == []


def test_a_known_pause_holds_an_item_carried_with_a_pr_only_open_with_the_pr(
    tmp_path: Path,
) -> None:
    answers = {
        f"{WORKER}:7:1": {"status": "paused", "usage": PAUSE},
        f"{JUDGEMENT}:8:1": judged("rework", "Fix the total."),
    }
    scenario = one_task(answers)
    scenario["args"]["tasks"].append({**GOOD, "task": 8, "pr": 40, "from": "rework"})
    scenario["args"]["parallel"] = 1
    out = run(scenario, tmp_path)
    assert tasks_in(out, "notStarted") == [7]
    [entry] = out["result"]["open"]
    assert (entry["task"], entry["pr"]) == (8, 40)
    assert calls(out, WORKER, 8) == []


@pytest.mark.parametrize("role", [WORKER, TEST_AUTHOR])
def test_a_paused_answer_without_a_pause_reading_is_escalated(
    role: str, tmp_path: Path
) -> None:
    scenario = one_task(
        {f"{role}:7:1": {"status": "paused"}}, testFirst=role == TEST_AUTHOR
    )
    out = run(scenario, tmp_path)
    [entry] = out["result"]["escalated"]
    assert "paused without a reading" in entry["question"]
    assert len(calls(out, role)) == 1 and calls(out, REVIEWER) == []


def test_the_usage_instruction_is_in_the_first_prompt_only_not_the_restart(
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
    answers = {f"{WORKER}:7:1": {"release": None}, "step:7:1": {"settled": [left]}}
    out = run(one_task(answers), tmp_path)
    assert f"`{USAGE}`" in one(out, f"{WORKER}:7:1")["prompt"]
    again = one(out, f"{WORKER}:7:2")["prompt"]
    assert USAGE not in again and "7c7c7c7" in again


def test_an_item_carried_in_at_rework_counts_as_reviewed_once(tmp_path: Path) -> None:
    answers = {
        f"{JUDGEMENT}:7:1": SECOND,
        f"{REVIEWER}:7:1": DEFECTS,
        f"{JUDGEMENT}:7:2": SECOND,
    }
    out = run(one_task(answers, pr=40, **{"from": "rework"}), tmp_path)
    [review] = calls(out, REVIEWER)
    assert review["prompt"].startswith("Second review.")
    assert tasks_in(out, "escalated") == [7]


@pytest.mark.parametrize(
    "found",
    [{"defects": ["The total is wrong."]}, {"needsHuman": ["Keep blank dates?"]}],
    ids=["defect", "needs-human"],
)
def test_a_clean_verdict_that_lists_an_open_item_is_judged_not_delivered(
    found: dict[str, Any], tmp_path: Path
) -> None:
    answers = {
        f"{REVIEWER}:7:1": {"verdict": "clean", **found},
        f"{JUDGEMENT}:7:1": judged("escalate"),
    }
    out = run(one_task(answers), tmp_path)
    assert kinds(out) == [WORKER, REVIEWER, JUDGEMENT]


def test_an_item_never_settled_is_escalated_after_six_judgement_calls(
    tmp_path: Path,
) -> None:
    stopped = {"deliver": {"outcome": "stopped", "lastLine": "head moved"}}
    answers = {f"step:7:{n}": stopped for n in range(1, 9)}
    answers |= {f"{JUDGEMENT}:7:{n}": judged("deliver") for n in range(1, 9)}
    out = run(one_task(answers), tmp_path)
    assert len(calls(out, JUDGEMENT)) == 6
    assert tasks_in(out, "escalated") == [7]


def test_a_review_judged_before_there_is_a_pr_is_escalated(tmp_path: Path) -> None:
    blocked = {"status": "blocked", "branch": None, "sha": None, "note": "Unclear."}
    answers = {f"{TEST_AUTHOR}:7:1": blocked, f"{JUDGEMENT}:7:1": judged("review")}
    out = run(one_task(answers, testFirst=True), tmp_path)
    assert kinds(out) == [TEST_AUTHOR, JUDGEMENT]
    [entry] = out["result"]["escalated"]
    assert "there is no PR to review" in entry["question"]


def test_mark_ready_after_a_failed_second_review_is_escalated(tmp_path: Path) -> None:
    answers = {
        f"{REVIEWER}:7:1": DEFECTS,
        f"{JUDGEMENT}:7:1": SECOND,
        f"{REVIEWER}:7:2": DEFECTS,
        f"{JUDGEMENT}:7:2": judged("mark-ready"),
    }
    out = run(one_task(answers), tmp_path)
    assert calls(out, STEP) == []  # no usage step, and nothing was delivered
    assert tasks_in(out, "escalated") == [7]


def test_a_delivery_that_found_the_pr_unready_is_judged_by_its_stage(
    tmp_path: Path,
) -> None:
    answers = {
        "step:7:1": not_ready("ci-failing"),
        f"{JUDGEMENT}:7:1": judged("escalate"),
    }
    out = run(one_task(answers), tmp_path)
    assert "stage `ci-failing`" in one(out, f"{JUDGEMENT}:7:1")["prompt"]


def test_work_left_but_not_saved_is_escalated_without_a_restart(tmp_path: Path) -> None:
    release = {"clean": False, "files": ["notes.md"], "leftover": None}
    out = run(one_task({f"{WORKER}:7:1": {"release": release}}), tmp_path)
    assert kinds(out) == [WORKER]
    [entry] = out["result"]["escalated"]
    assert "none of it was saved as a commit" in entry["question"]


def test_a_worker_that_opens_a_pr_without_its_number_is_escalated(
    tmp_path: Path,
) -> None:
    out = run(one_task({f"{WORKER}:7:1": {"pr": None}}), tmp_path)
    assert kinds(out) == [WORKER]
    assert tasks_in(out, "escalated") == [7]


@pytest.mark.parametrize("state", ["left", "locked", "refused"])
def test_a_worktree_that_was_not_removed_is_noted(state: str, tmp_path: Path) -> None:
    path = f"{WORKTREES}/wf_run-worker-7-1"
    kept = {"worktree": path, "state": state, "branch": None, "leftover": None}
    settled = [{**kept, "files": [], "unpushed": []}]
    out = run(one_task({"step:7:1": {"settled": settled}}), tmp_path)
    assert any(path in n and state in n for n in out["result"]["notes"])


def test_a_worktree_path_with_a_space_is_one_settle_path(tmp_path: Path) -> None:
    worker, reviewer = (f"/repo/jo's work/wf_run-{a}" for a in ("worker", "reviewer"))
    answers = {
        # no release, so a settle step takes the worker's path; delivery takes the reviewer's
        f"{WORKER}:7:1": {"worktree": worker, "release": None},
        f"{REVIEWER}:7:1": {"worktree": reviewer},
    }
    out = run(one_task(answers), tmp_path)
    assert one(out, "step:7:1")["command"]["settle"] == [worker]
    assert one(out, "step:7:2")["command"]["settle"] == [reviewer]


@pytest.mark.parametrize(
    "words",
    [
        "'a b'",
        '"a b"',
        r"a\ b",
        "'jo'\\''s work'",
        r'''"a \"b\" \c"''',
        "'a b",
        '"a b',
        "a\\",
    ],
)
def test_the_harness_splits_a_step_command_as_a_shell_does(
    words: str, tmp_path: Path
) -> None:
    if NODE is None:
        pytest.fail("node is not on PATH, and CI is set")
    prompt = f"Run `gc-factory workflow step --settle {words}`"
    opts = {"label": "task 7", "schema": {"type": "object"}}
    script, scenario = tmp_path / "script.js", tmp_path / "scenario.json"
    script.write_text(
        "export const meta = {}\n"
        f"await agent({json.dumps(prompt)}, {json.dumps(opts)})\n",
        encoding="utf-8",
    )
    scenario.write_text("{}", encoding="utf-8")
    command = [NODE, str(HARNESS), str(scenario), str(script)]
    out = json.loads(subprocess.check_output(command, text=True, timeout=60))
    try:
        expected = shlex.split(words)
    except ValueError:
        assert "unbalanced quote" in " ".join(out["problems"])
    else:
        assert out["problems"] == []
        assert out["calls"][0]["command"]["settle"] == expected


def test_a_pr_found_at_the_same_stage_again_escalates_without_another_judgement(
    tmp_path: Path,
) -> None:
    out = run(
        one_task(
            {
                "step:7:1": not_ready("needs-review"),
                f"{JUDGEMENT}:7:1": judged("deliver"),
                "step:7:2": not_ready("needs-review"),
            }
        ),
        tmp_path,
    )
    assert len(calls(out, JUDGEMENT)) == 1 and len(calls(out, STEP)) == 2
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
        one_task({f"{WORKER}:7:1": {"release": None}, "step:7:1": {"settled": [left]}}),
        tmp_path,
    )
    assert one(out, "step:7:1")["command"]["settle"] == [first]
    again = one(out, f"{WORKER}:7:2")
    assert "7c7c7c7" in again["prompt"] and "src/total.py" in again["prompt"]
    assert first not in one(out, "step:7:2")["command"]["settle"]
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


def test_an_item_carried_in_at_ready_for_delivery_review_counts_as_reviewed_once(
    tmp_path: Path,
) -> None:
    answers = {
        "step:7:2": not_ready("rework"),
        f"{JUDGEMENT}:7:1": SECOND,
        "step:7:3": not_ready("rework"),
        f"{JUDGEMENT}:7:2": judged("review"),
    }
    item = {"pr": 40, "branch": "task-7-x", "from": "ready-for-delivery-review"}
    out = run(one_task(answers, **item), tmp_path)
    [review] = calls(out, REVIEWER)
    assert review["prompt"].startswith("Second review.")
    [entry] = out["result"]["escalated"]
    assert "a third review is the lead's" in entry["question"]


def test_a_pr_at_the_same_unready_stage_after_a_worker_ran_is_judged_again(
    tmp_path: Path,
) -> None:
    answers = {
        "step:7:1": not_ready("rework"),
        f"{JUDGEMENT}:7:1": SECOND,
        "step:7:2": not_ready("rework"),
        f"{JUDGEMENT}:7:2": judged("escalate"),
    }
    out = run(one_task(answers), tmp_path)
    assert len(calls(out, WORKER)) == 2 and len(calls(out, JUDGEMENT)) == 2
    [entry] = out["result"]["escalated"]
    assert "still at rework" not in entry["question"]


def test_the_manifest_registers_a_folder_holding_the_batch_workflow() -> None:
    root = TESTS.parent
    manifest = json.loads((root / ".claude-plugin/plugin.json").read_text("utf-8"))
    folder = manifest.get("workflows")
    assert isinstance(folder, str) and not folder.startswith("/")
    assert (root / folder / "batch.js").is_file()


def test_the_batch_workflow_is_named_batch_so_the_lead_runs_gc_factory_batch() -> None:
    script = (TESTS.parent / "scripts/workflows/batch.js").read_text(encoding="utf-8")
    meta = script.split("export const meta", 1)[1].split("};", 1)[0]
    assert re.search(r"\bname:\s*'batch'", meta)


REVIEW_MD_LINES = [
    "Line 49 (range-diff after a rebase): run, and the rebase is clean.",
    "No new pattern to add.",
]
REVIEW_MD_KEY = "gc-factory:delivery-manager:review-md:1"


def with_review_md(
    lines: list[str],
    judgement: Any = ...,
) -> dict[str, Any]:
    answers: dict[str, Any] = {"gc-factory:reviewer:7:1": {"reviewMdLines": lines}}
    if judgement is not ...:
        answers[REVIEW_MD_KEY] = judgement
    return one_task(answers)


def test_review_md_lines_that_are_no_new_pattern_become_a_note_not_an_escalation(
    tmp_path: Path,
) -> None:
    reason = "every line repeats an existing pattern"
    judgement = {"action": "accept", "instructions": "", "reason": reason}
    out = run(with_review_md(REVIEW_MD_LINES, judgement), tmp_path)
    assert out["result"]["escalated"] == []
    notes = [
        n
        for n in out["result"]["notes"]
        if n.startswith("REVIEW.md lines: no task opened:")
    ]
    assert len(notes) == 1
    assert reason in notes[0]
    assert all(line in notes[0] for line in REVIEW_MD_LINES)
    asked = one(out, "gc-factory:delivery-manager:review-md:1")
    assert not [c for c in out["calls"] if c["started"] > asked["ended"]]


@pytest.mark.parametrize("judgement", [judged("escalate"), None])
def test_review_md_lines_judged_escalate_or_unanswered_escalate_with_the_lines(
    tmp_path: Path, judgement: dict[str, str] | None
) -> None:
    out = run(with_review_md(REVIEW_MD_LINES, judgement), tmp_path)
    (entry,) = out["result"]["escalated"]
    assert entry["task"] is None
    assert all(line in entry["question"] for line in REVIEW_MD_LINES)
    if judgement:
        assert judgement["reason"] in entry["question"]


@pytest.mark.parametrize("lines", [[], [""], ["  ", "\n\t"]])
def test_empty_or_blank_review_md_lines_start_no_judgement_call(
    tmp_path: Path, lines: list[str]
) -> None:
    out = run(with_review_md(lines), tmp_path)
    assert not [c for c in out["calls"] if "review-md" in c["key"]]
    assert out["result"]["escalated"] == []


def test_the_reviewer_is_told_to_leave_review_md_lines_empty_unless_a_new_pattern(
    tmp_path: Path,
) -> None:
    out = run(one_task({}), tmp_path)
    (review,) = calls(out, REVIEWER, 7)
    assert "leave `reviewMdLines` empty" in review["prompt"]


def four_tasks(answers: dict[str, Any], delays: dict[str, int]) -> dict[str, Any]:
    scenario = one_task(answers)
    scenario["args"]["tasks"] += [{**GOOD, "task": n} for n in (8, 9, 10)]
    scenario["delays"] = delays
    return scenario


def test_a_late_older_reading_does_not_raise_the_limit_a_newer_one_set(
    tmp_path: Path,
) -> None:
    # tasks 7 and 8 start in that order; 8's reading (parallel 1) arrives first, 7's (2) later
    answers = {
        f"{WORKER}:7:1": {"usage": {"parallel": 2}},
        f"{WORKER}:8:1": {"usage": {"parallel": 1}},
        f"{WORKER}:9:1": {"usage": {"parallel": 1}},
    }
    delays = {f"{WORKER}:7:1": 3, f"{WORKER}:8:1": 1, f"{WORKER}:9:1": 4}
    out = run(four_tasks(answers, delays), tmp_path)
    assert one(out, f"{WORKER}:9:1")["started"] > one(out, f"{WORKER}:8:1")["ended"]
    # the limit stays 1, so task 10 waits until task 9's worker has answered
    assert one(out, f"{WORKER}:10:1")["started"] > one(out, f"{WORKER}:9:1")["ended"]


def test_a_pause_in_a_late_older_reading_still_pauses_the_batch(
    tmp_path: Path,
) -> None:
    answers = {
        f"{WORKER}:7:1": {"status": "paused", "usage": PAUSE},
        f"{WORKER}:8:1": {"usage": {"parallel": 1}},
    }
    delays = {f"{WORKER}:7:1": 3, f"{WORKER}:8:1": 1}
    out = run(four_tasks(answers, delays), tmp_path)
    assert sorted(tasks_in(out, "notStarted")) == [7, 9, 10]
    assert calls(out, task=9) == [] and calls(out, task=10) == []


def test_a_known_pause_holds_an_item_carried_with_a_branch_and_a_pr_open_with_the_pr(
    tmp_path: Path,
) -> None:
    scenario = one_task({"step:7:1": {"usage": PAUSE}}, **{"from": "tests-committed"})
    scenario["args"]["tasks"][0]["branch"] = "task-7-x"
    scenario["args"]["tasks"].append(carried(8, pr=40, **{"from": "tests-committed"}))
    scenario["args"]["parallel"] = 1
    out = run(scenario, tmp_path)
    [entry] = out["result"]["open"]
    assert (entry["task"], entry["pr"]) == (8, 40)
    assert "92% used" in entry["stage"]
    assert calls(out, task=8) == []  # the pause was already known: no usage step


def test_a_reviewer_that_returns_nothing_is_retried_once_and_the_item_goes_on(
    tmp_path: Path,
) -> None:
    out = run(one_task({f"{REVIEWER}:7:1": None}), tmp_path)
    reviewers = calls(out, REVIEWER)
    assert len(reviewers) == 2
    assert reviewers[1]["prompt"] == reviewers[0]["prompt"]
    assert [r["opts"].get("agentType") for r in reviewers] == [REVIEWER, REVIEWER]
    assert reviewers[1]["started"] > reviewers[0]["ended"]
    assert tasks_in(out, "merged") == [7] and out["result"]["escalated"] == []
    assert any(
        "retried the reviewer once" in f and "task 7" in f
        for f in out["result"]["friction"]
    )


def test_a_reviewer_that_returns_nothing_twice_is_escalated_saying_so(
    tmp_path: Path,
) -> None:
    out = run(one_task({f"{REVIEWER}:7:1": None, f"{REVIEWER}:7:2": None}), tmp_path)
    assert len(calls(out, REVIEWER)) == 2
    [entry] = out["result"]["escalated"]
    assert entry["task"] == 7
    assert "nothing twice" in entry["question"]


@pytest.mark.parametrize("kind", [TEST_AUTHOR, WORKER])
def test_a_build_agent_that_returns_nothing_is_escalated_at_once_with_no_retry(
    kind: str, tmp_path: Path
) -> None:
    out = run(one_task({f"{kind}:7:1": None}, testFirst=kind == TEST_AUTHOR), tmp_path)
    assert len(calls(out, kind)) == 1
    assert calls(out, REVIEWER) == []
    [entry] = out["result"]["escalated"]
    assert entry["task"] == 7 and "twice" not in entry["question"]


@pytest.mark.parametrize(
    ("second", "ends"), [(judged("deliver"), "merged"), (None, "escalated")]
)
def test_a_judgement_that_returns_nothing_is_retried_once_and_only_once(
    second: dict[str, str] | None, ends: str, tmp_path: Path
) -> None:
    out = run(
        one_task(
            {
                "step:7:1": not_ready("needs-review"),
                f"{JUDGEMENT}:7:1": None,
                f"{JUDGEMENT}:7:2": second,
            }
        ),
        tmp_path,
    )
    assert len(calls(out, JUDGEMENT)) == 2
    assert tasks_in(out, ends) == [7]


# the first step call of a fresh task is its delivery; of a carried one, its usage reading
STEP_CALLS = [
    pytest.param({}, id="delivery-step"),
    pytest.param({"from": "tests-committed", "branch": "task-7-x"}, id="usage-step"),
]


@pytest.mark.parametrize("answer", [{"$throw": "no such agent type"}, None])
@pytest.mark.parametrize("item", STEP_CALLS)
def test_a_failed_step_agent_type_is_retried_once_as_a_general_agent(
    item: dict[str, str], answer: dict[str, str] | None, tmp_path: Path
) -> None:
    out = run(one_task({"step:7:1": answer}, **item), tmp_path)
    first, second = one(out, "step:7:1"), one(out, "step:7:2")
    assert first["opts"].get("agentType") == STEP_AGENT
    assert "agentType" not in second["opts"]
    assert second["opts"] == {
        k: v for k, v in first["opts"].items() if k != "agentType"
    }
    assert second["prompt"] == first["prompt"]
    assert tasks_in(out, "merged") == [7] and out["result"]["escalated"] == []
    assert any(FELL_BACK in f and "task 7" in f for f in out["result"]["friction"])


@pytest.mark.parametrize("item", STEP_CALLS)
def test_a_step_that_returns_nothing_both_times_is_escalated(
    item: dict[str, str], tmp_path: Path
) -> None:
    out = run(one_task({"step:7:1": None, "step:7:2": None}, **item), tmp_path)
    assert [c["opts"].get("agentType") for c in calls(out, STEP)] == [
        STEP_AGENT,
        None,
    ]
    assert calls(out, JUDGEMENT) == []
    [entry] = out["result"]["escalated"]
    assert entry["task"] == 7 and "step" in entry["question"]


# a delivery that outlasts its step (task 556)

RUNNING = {
    "deliver": {
        "ran": False,
        "stage": "running",
        "outcome": None,
        "lastLine": "PR #107's delivery has been running for 8 minutes",
        "waiting": True,
    }
}


def assert_only_waits(steps: list[dict[str, Any]]) -> None:
    """Each step asks after PR #107's delivery and does nothing else."""
    for call in steps:
        command = call["command"]
        assert command["wait"] and command["deliver"] == 107
        assert command["settle"] == [] and not command["markReady"]


def test_a_delivery_still_running_twice_is_asked_for_again_until_it_merges(
    tmp_path: Path,
) -> None:
    out = run(one_task({"step:7:1": RUNNING, "step:7:2": RUNNING}), tmp_path)
    first, *waits = calls(out, STEP)
    assert first["command"]["settle"] and not first["command"]["wait"]
    assert len(waits) == 2
    assert_only_waits(waits)
    assert calls(out, JUDGEMENT) == []
    assert tasks_in(out, "merged") == [7]


def test_a_wait_after_mark_ready_does_not_mark_ready_again(tmp_path: Path) -> None:
    answers = {
        "step:7:1": {"deliver": {"outcome": "stopped", "lastLine": "Tier C"}},
        f"{JUDGEMENT}:7:1": judged("mark-ready"),
        "step:7:2": RUNNING,
        "step:7:3": {"deliver": {"outcome": "ready"}},
    }
    out = run(one_task(answers), tmp_path)
    _, marked, *waits = calls(out, STEP)
    assert marked["command"]["markReady"] and len(waits) == 1
    assert_only_waits(waits)
    assert tasks_in(out, "ready") == [7]


def test_a_delivery_that_never_ends_is_escalated_after_sixty_waits(
    tmp_path: Path,
) -> None:
    out = run(one_task({f"step:7:{n}": RUNNING for n in range(1, 71)}), tmp_path)
    steps = calls(out, STEP)
    assert len(steps) == 1 + 60
    assert_only_waits(steps[1:])
    # a resumed run replays a call whose prompt it has seen, so each wait's differs
    assert len({c["prompt"] for c in steps}) == len(steps)
    assert calls(out, JUDGEMENT) == []
    assert tasks_in(out, "escalated") == [7]


@pytest.mark.parametrize(
    "unusable",
    [{"deliver": None}, {"deliver": {"ran": True, "outcome": None}}],
    ids=["no-delivery", "ran-with-no-outcome"],
)
def test_a_step_with_no_delivery_result_is_asked_once_more_with_wait(
    unusable: dict[str, Any], tmp_path: Path
) -> None:
    out = run(one_task({"step:7:1": unusable}), tmp_path)
    _, *waits = calls(out, STEP)
    assert len(waits) == 1
    assert_only_waits(waits)
    assert calls(out, JUDGEMENT) == []
    assert tasks_in(out, "merged") == [7]


def test_a_second_step_with_no_delivery_result_is_escalated(tmp_path: Path) -> None:
    nothing = {"deliver": None}
    out = run(one_task({f"step:7:{n}": nothing for n in range(1, 4)}), tmp_path)
    assert len(calls(out, STEP)) == 2
    assert tasks_in(out, "escalated") == [7]
