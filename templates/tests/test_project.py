"""A first test, written by factory-init so the merge check has a test to run from the start.

Without any test, pytest exits with an error and the merge check fails. Delete
this file once the project has its own tests.
"""

import tomllib
from pathlib import Path


def test_pyproject_names_the_project() -> None:
    root = Path(__file__).resolve().parent.parent
    data = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))
    name = data["project"]["name"]
    assert isinstance(name, str) and name.strip()
