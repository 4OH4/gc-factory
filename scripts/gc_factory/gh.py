"""Thin wrappers round the GitHub CLI, shared by the scripts.

REST only, because REST has its own allowance and GraphQL's 5,000 points an hour are shared
by every agent.
"""

from __future__ import annotations

import json
import subprocess
import sys
from typing import Any

TIMEOUT = 120


def run(*args: str, input_text: str | None = None) -> subprocess.CompletedProcess[str]:
    try:
        return subprocess.run(
            ["gh", *args],
            input=input_text,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=TIMEOUT,
            check=False,
        )
    except subprocess.TimeoutExpired:
        sys.exit(f"timed out after {TIMEOUT}s: gh {' '.join(args[:3])} ...")
    except FileNotFoundError:
        sys.exit("gh is not installed: see https://cli.github.com")


def api(repo: str, path: str, *extra: str, paginate: bool = False) -> Any:
    """Call `gh api repos/<repo>/<path>` and return the parsed JSON.

    With `paginate`, every page is read: an endpoint whose pages are lists gives one joined
    list, and one whose pages are objects (such as `commits/<sha>/check-runs`) gives the list
    of page objects.
    """
    if not repo:
        sys.exit(
            "no repository: set [project] repo in .factory/config.toml, or add an origin remote"
        )
    args = ["api", f"repos/{repo}/{path}", *extra]
    if paginate:
        args[1:1] = ["--paginate", "--slurp"]
    result = run(*args)
    if result.returncode != 0:
        sys.exit(f"failed: gh {' '.join(args)}\n{result.stderr.strip()}")
    data = json.loads(result.stdout) if result.stdout.strip() else None
    if (
        paginate
        and isinstance(data, list)
        and all(isinstance(page, list) for page in data)
    ):
        return [item for page in data for item in page]
    return data
