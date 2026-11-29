#!/usr/bin/env python3
"""Entry point for the `gc-factory` launcher. Python puts this file's folder first on
sys.path, so the package beside it is the one imported, whatever the current directory."""

import sys

if sys.version_info < (3, 11):
    sys.exit("gc-factory needs Python 3.11 or later (it reads TOML with the standard library)")

from gc_factory.cli import main  # noqa: E402

if __name__ == "__main__":
    main()
