"""The plugin's version lives in four places, and they must agree."""

from __future__ import annotations

import json
import re
import tomllib
from pathlib import Path

from gc_factory import setup

ROOT = Path(__file__).resolve().parent.parent

MANIFEST = ".claude-plugin/plugin.json"
PACKAGE = "scripts/gc_factory/__init__.py"
PYPROJECT = "pyproject.toml"
TEMPLATE = "templates/docs/AUTOMATION.md"


def plugin_versions(root: Path) -> dict[str, str]:
    """Each place's version, keyed by its path relative to root."""
    manifest = json.loads((root / MANIFEST).read_text(encoding="utf-8"))
    init = (root / PACKAGE).read_text(encoding="utf-8")
    found = re.search(r'^__version__\s*=\s*"([^"]+)"', init, re.MULTILINE)
    pyproject = tomllib.loads((root / PYPROJECT).read_text(encoding="utf-8"))
    template = (root / TEMPLATE).read_text(encoding="utf-8")
    return {
        MANIFEST: manifest["version"],
        PACKAGE: found.group(1) if found else "(not found)",
        PYPROJECT: pyproject["project"]["version"],
        TEMPLATE: setup.method_version(template) or "(not found)",
    }


def disagreement(versions: dict[str, str]) -> str:
    """The failure message: every place and its version, one per line."""
    listing = "\n".join(f"  {place}: {value}" for place, value in versions.items())
    return f"Versions disagree:\n{listing}"


def test_the_four_versions_agree() -> None:
    versions = plugin_versions(ROOT)
    assert len(set(versions.values())) == 1, disagreement(versions)


def test_a_disagreement_is_reported_with_every_place(tmp_path: Path) -> None:
    for place in (MANIFEST, PACKAGE, PYPROJECT, TEMPLATE):
        target = tmp_path / place
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text((ROOT / place).read_text(encoding="utf-8"), encoding="utf-8")
    manifest = tmp_path / MANIFEST
    current = plugin_versions(ROOT)[MANIFEST]
    manifest.write_text(
        manifest.read_text(encoding="utf-8").replace(current, "9.9.9"),
        encoding="utf-8",
    )
    versions = plugin_versions(tmp_path)
    assert versions[MANIFEST] == "9.9.9"
    assert len(set(versions.values())) == 2
    assert set(versions) == {MANIFEST, PACKAGE, PYPROJECT, TEMPLATE}
    message = disagreement(versions)
    for place, value in versions.items():
        assert f"  {place}: {value}" in message
