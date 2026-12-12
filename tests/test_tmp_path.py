"""The suite's `tmp_path` catches a path put into a shell command without quoting."""

from __future__ import annotations

import shlex
import subprocess
from pathlib import Path


def bash(command: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["bash", "-c", command], check=False, capture_output=True, text=True
    )


def test_the_folder_name_has_a_backslash_and_a_space_and_its_parent_a_backslash(
    tmp_path: Path,
) -> None:
    assert "\\" in tmp_path.name and " " in tmp_path.name
    assert "\\" in tmp_path.parent.name


def test_an_unquoted_path_fails_and_a_quoted_one_works(tmp_path: Path) -> None:
    log = tmp_path / "ran.log"
    assert bash(f"echo x >> {log}").returncode != 0
    assert not log.exists()
    assert bash(f"echo x >> {shlex.quote(str(log))}").returncode == 0
    assert log.exists()
