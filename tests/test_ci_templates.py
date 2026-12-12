"""The two CI workflow templates: one `checks` job, the commands read from `[checks]`."""

from __future__ import annotations

import re
import subprocess
import textwrap
from pathlib import Path

import pytest
from gc_factory import setup
from support import fixture_config

WORKFLOWS = setup.TEMPLATES / "github" / "workflows"
TEMPLATES = {"ci.yml": WORKFLOWS / "ci.yml", "ci-local.yml": WORKFLOWS / "ci-local.yml"}
STEP_NAME = "setup, lint and test, as [checks] in .factory/config.toml"


def rendered(name: str) -> str:
    text = TEMPLATES[name].read_text(encoding="utf-8")
    return setup.render(text, {"{{DEFAULT_BRANCH}}": "main"})


def triggers(text: str) -> list[str]:
    """The event names at two spaces' indentation between `on:` and the next top-level key."""
    block = text.split("\non:\n", 1)[1]
    block = re.split(r"^\S", block, maxsplit=1, flags=re.MULTILINE)[0]
    return re.findall(r"^  (\w+):", block, re.MULTILINE)


def jobs(text: str) -> list[str]:
    block = text.split("\njobs:\n", 1)[1]
    return re.findall(r"^  ([\w-]+):\s*$", block, re.MULTILINE)


def step_script() -> str:
    """The shell text of the step that runs the commands, from either template."""
    texts = {name: step_run(rendered(name)) for name in TEMPLATES}
    assert texts["ci.yml"] == texts["ci-local.yml"]
    return texts["ci.yml"]


def step_run(text: str) -> str:
    lines = text.splitlines()
    start = next(i for i, line in enumerate(lines) if STEP_NAME in line)
    run = next(i for i in range(start, len(lines)) if re.match(r"\s+run: \|", lines[i]))
    indent = len(lines[run]) - len(lines[run].lstrip())
    body = []
    for line in lines[run + 1 :]:
        if line.strip() and not line.startswith(" " * (indent + 1)):
            break
        body.append(line)
    return textwrap.dedent("\n".join(body))


@pytest.mark.parametrize("name", TEMPLATES)
def test_one_checks_job_with_a_cached_uv_and_no_python_version(name: str) -> None:
    text = rendered(name)
    assert jobs(text) == ["checks"]
    assert re.search(r"^    name: checks\s*$", text, re.MULTILINE)
    assert "timeout-minutes: 30" in text
    assert re.search(r"setup-uv@v6\n\s+with:\n\s+enable-cache: true", text)
    assert "python-version" not in text
    if name == "ci.yml":
        # Only the Actions template has an expression (its concurrency group), so only there
        # does the check below read text that has expressions in it.
        assert "${{" in text
    assert not setup.PLACEHOLDER_RE.findall(text)
    assert "GPU" in text


def test_actions_template_runs_on_prs_nightly_and_on_request_and_cancels_old_runs() -> (
    None
):
    text = rendered("ci.yml")
    assert triggers(text) == ["pull_request", "schedule", "workflow_dispatch"]
    assert "cancel-in-progress: true" in text
    assert re.search(r"group: ci-\$\{\{ github\.event\.pull_request\.number", text)
    assert re.search(r'cron: "\d+ \d+ \* \* \*"', text)


def test_local_template_runs_nightly_and_on_request_only() -> None:
    text = rendered("ci-local.yml")
    assert triggers(text) == ["schedule", "workflow_dispatch"]
    assert re.search(r'cron: "(?!0 )\d+ \d+ \* \* \*"', text)


def test_the_checks_job_name_is_the_required_check() -> None:
    assert setup.UV_CHECKS == ["checks"]


@pytest.mark.parametrize(
    ("python", "where", "source"),
    [
        (True, "local", "ci-local.yml"),
        (True, "actions", "ci.yml"),
        (True, None, "ci.yml"),
    ],
)
def test_file_map_installs_the_template_for_the_mode(
    python: bool, where: str | None, source: str
) -> None:
    extra = {} if where is None else {"checks_where": where}
    pairs = setup.file_map(fixture_config(), False, python, **extra)
    assert (WORKFLOWS / source, setup.CI_TARGET) in pairs
    other = {WORKFLOWS / n for n in TEMPLATES} - {WORKFLOWS / source}
    assert not other & {p for p, _ in pairs}


def test_file_map_installs_no_workflow_for_a_project_that_is_not_python() -> None:
    pairs = setup.file_map(fixture_config(), False, False, checks_where="local")
    assert setup.CI_TARGET not in [t for _, t in pairs]


def run_script(
    tmp_path: Path, config: str | None, newline: str = "\n"
) -> subprocess.CompletedProcess[str]:
    if config is not None:
        (tmp_path / ".factory").mkdir()
        data = config.replace("\n", newline).encode()
        (tmp_path / ".factory" / "config.toml").write_bytes(data)
    return subprocess.run(
        ["bash", "-c", step_script()],
        check=False,
        cwd=tmp_path,
        capture_output=True,
        text=True,
        timeout=60,
    )


def checks_config(**keys: str) -> str:
    lines = "".join(f'{k} = "{v}"\n' for k, v in keys.items())
    return f'[project]\nowner = "x"\n\n[checks]\nwhere = "local"\n{lines}'


def ran(tmp_path: Path) -> list[str]:
    log = tmp_path / "ran.txt"
    return log.read_text(encoding="utf-8").split() if log.exists() else []


def record(name: str, then: str = "true") -> str:
    return f"echo {name} >> ran.txt; {then}"


def test_script_runs_setup_lint_test_in_order_and_names_the_failing_one(
    tmp_path: Path,
) -> None:
    config = checks_config(
        setup=record("setup"), lint=record("lint"), test=record("test", "false")
    )
    result = run_script(tmp_path, config)
    assert result.returncode != 0
    assert ran(tmp_path) == ["setup", "lint", "test"]
    assert "test" in result.stdout + result.stderr
    assert "Traceback" not in result.stderr


def test_script_passes_when_all_three_pass(tmp_path: Path) -> None:
    config = checks_config(
        setup=record("setup"), lint=record("lint"), test=record("test")
    )
    assert run_script(tmp_path, config).returncode == 0
    assert ran(tmp_path) == ["setup", "lint", "test"]


@pytest.mark.parametrize("empty", ["lint", "test"])
def test_script_refuses_an_empty_lint_or_test_and_names_the_key(
    tmp_path: Path, empty: str
) -> None:
    keys = {"setup": record("setup"), "lint": record("lint"), "test": record("test")}
    keys[empty] = ""
    result = run_script(tmp_path, checks_config(**keys))
    assert result.returncode != 0
    assert empty in result.stdout + result.stderr
    assert "Traceback" not in result.stderr
    if empty == "lint":
        assert ran(tmp_path) == ["setup"]


def test_script_stops_at_a_failing_setup(tmp_path: Path) -> None:
    config = checks_config(
        setup=record("setup", "false"), lint=record("lint"), test=record("test")
    )
    result = run_script(tmp_path, config)
    assert result.returncode != 0
    assert ran(tmp_path) == ["setup"]
    assert "setup" in result.stdout + result.stderr


def test_script_gives_a_clear_failure_for_an_unset_key_or_windows_line_endings(
    tmp_path: Path,
) -> None:
    # No lint key: a named failure, not a traceback.
    result = run_script(tmp_path, checks_config(test=record("test")))
    assert result.returncode != 0
    assert "lint" in result.stdout + result.stderr
    assert "Traceback" not in result.stderr
    # CRLF line endings still parse and run.
    other = tmp_path / "crlf"
    other.mkdir()
    config = checks_config(lint=record("lint"), test=record("test"))
    result = run_script(other, config, newline="\r\n")
    assert result.returncode == 0, result.stderr
    assert ran(other) == ["lint", "test"]


def output(result: subprocess.CompletedProcess[str]) -> str:
    return result.stdout + result.stderr


@pytest.mark.parametrize("config", [None, "[checks\n"], ids=["missing", "invalid"])
def test_script_reports_an_unreadable_config_without_a_traceback(
    tmp_path: Path, config: str | None
) -> None:
    result = run_script(tmp_path, config)
    assert result.returncode != 0
    assert "cannot read .factory/config.toml" in output(result)
    assert "Traceback" not in result.stderr


def test_script_refuses_a_checks_value_that_is_not_a_table(tmp_path: Path) -> None:
    result = run_script(tmp_path, 'checks = "x"\n')
    assert result.returncode != 0
    assert "[checks]" in output(result)
    assert "is not a table" in output(result)
    assert "Traceback" not in result.stderr


def test_script_refuses_a_value_that_is_not_text_and_runs_nothing_after_setup(
    tmp_path: Path,
) -> None:
    config = checks_config(setup=record("setup"), test=record("test")) + "lint = 5\n"
    result = run_script(tmp_path, config)
    assert result.returncode != 0
    assert "[checks] lint" in output(result)
    assert "Traceback" not in result.stderr
    assert ran(tmp_path) == ["setup"]


def test_script_refuses_a_whitespace_only_command_after_setup_and_lint_ran(
    tmp_path: Path,
) -> None:
    config = checks_config(setup=record("setup"), lint=record("lint"), test="   ")
    result = run_script(tmp_path, config)
    assert result.returncode != 0
    assert "[checks] test" in output(result)
    assert ran(tmp_path) == ["setup", "lint"]


def test_script_reports_the_exit_code_of_a_failing_lint_and_skips_test(
    tmp_path: Path,
) -> None:
    config = checks_config(lint=record("lint", "exit 3"), test=record("test"))
    result = run_script(tmp_path, config)
    assert result.returncode != 0
    assert "lint failed (exit 3)" in output(result)
    assert ran(tmp_path) == ["lint"]


@pytest.mark.parametrize("name", list(TEMPLATES))
def test_the_header_says_which_settings_apply_only_to_gc_factory_checks(
    name: str,
) -> None:
    header: list[str] = []
    for line in TEMPLATES[name].read_text(encoding="utf-8").splitlines():
        if not line.startswith("#"):
            break
        header.append(line)
    text = "\n".join(header)
    assert "wrapper" in text and "timeout_minutes" in text
