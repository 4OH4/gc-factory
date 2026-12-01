#!/usr/bin/env python3
"""Entry point for the `gc-factory` launcher. Python puts this file's folder first on
sys.path, so the package beside it is the one imported, whatever the current directory."""

import sys

if sys.version_info < (3, 11):  # noqa: UP036 - the check is for a system python3 older than the minimum
    sys.exit(
        "gc-factory needs Python 3.11 or later (it reads TOML with the standard library)"
    )

from gc_factory.cli import main

if __name__ == "__main__":
    main()
