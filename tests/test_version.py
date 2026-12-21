"""The plugin's version lives in five places, and they must agree.

The fifth is the marketplace entry's `ref`: the tag an update installs, `v<version>`.
"""

from __future__ import annotations

import json
import re
import tomllib
from pathlib import Path
from urllib.parse import urlparse

import pytest
from gc_factory import setup

ROOT = Path(__file__).resolve().parent.parent

MANIFEST = ".claude-plugin/plugin.json"
PACKAGE = "scripts/gc_factory/__init__.py"
PYPROJECT = "pyproject.toml"
TEMPLATE = "templates/docs/AUTOMATION.md"
MARKETPLACE = ".claude-plugin/marketplace.json"
PLACES = (MANIFEST, PACKAGE, PYPROJECT, TEMPLATE, MARKETPLACE)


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
        MARKETPLACE: pinned_version(plugin_entry(root)),
    }


def pinned_version(entry: dict) -> str:
    """The version the entry's source is pinned to by tag, or `(not pinned)`."""
    source = entry.get("source")
    if not isinstance(source, dict) or source.get("source") != "github":
        return "(not pinned)"
    ref = source.get("ref")
    if not isinstance(ref, str) or not ref.startswith("v"):
        return "(not pinned)"
    return ref.removeprefix("v")


def pin_problem(entry: dict) -> str | None:
    """Why the entry's source is not a pin of this repo by tag, or None if it is."""
    source = entry.get("source")
    if not isinstance(source, dict) or source.get("source") != "github":
        return f"the source is not a github object: {source!r}"
    repo = urlparse(entry.get("homepage", "")).path.strip("/")
    if source.get("repo") != repo:
        return f"the source's repo {source.get('repo')!r} is not the homepage's {repo!r}"
    if "sha" in source:
        return "the source has a sha: an update would install that commit, not the tag"
    return None


def disagreement(versions: dict[str, str]) -> str:
    """The failure message: every place and its version, one per line."""
    listing = "\n".join(f"  {place}: {value}" for place, value in versions.items())
    return f"Versions disagree:\n{listing}"


def copy_places(root: Path) -> None:
    for place in PLACES:
        target = root / place
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text((ROOT / place).read_text(encoding="utf-8"), encoding="utf-8")


def plugin_entry(root: Path) -> dict:
    data = json.loads((root / MARKETPLACE).read_text(encoding="utf-8"))
    return next(p for p in data["plugins"] if p["name"] == "gc-factory")


def set_source(root: Path, source: object) -> None:
    path = root / MARKETPLACE
    data = json.loads(path.read_text(encoding="utf-8"))
    for plugin in data["plugins"]:
        if plugin["name"] == "gc-factory":
            plugin["source"] = source
    path.write_text(json.dumps(data), encoding="utf-8")


def test_the_five_versions_agree() -> None:
    versions = plugin_versions(ROOT)
    assert set(versions) == set(PLACES)
    assert len(set(versions.values())) == 1, disagreement(versions)


def test_a_disagreement_is_reported_with_every_place(tmp_path: Path) -> None:
    copy_places(tmp_path)
    manifest = tmp_path / MANIFEST
    current = plugin_versions(ROOT)[MANIFEST]
    manifest.write_text(
        manifest.read_text(encoding="utf-8").replace(current, "9.9.9"),
        encoding="utf-8",
    )
    versions = plugin_versions(tmp_path)
    assert versions[MANIFEST] == "9.9.9"
    assert versions[MARKETPLACE] == current
    assert len(set(versions.values())) == 2
    assert set(versions) == set(PLACES)
    message = disagreement(versions)
    for place, value in versions.items():
        assert f"  {place}: {value}" in message


@pytest.mark.parametrize(
    "source", ["./", {"source": "github", "repo": "someone/plugin", "ref": "main"}]
)
def test_a_marketplace_source_not_pinned_to_a_tag_reads_not_pinned(
    tmp_path: Path, source: object
) -> None:
    copy_places(tmp_path)
    set_source(tmp_path, source)
    assert plugin_versions(tmp_path)[MARKETPLACE] == "(not pinned)"


@pytest.mark.parametrize("problem", ["path source", "other repo", "sha"])
def test_a_source_that_is_not_a_tag_pin_of_this_repo_is_a_problem(
    problem: str,
) -> None:
    entry = plugin_entry(ROOT)
    repo = urlparse(entry["homepage"]).path.strip("/")
    pin = {"source": "github", "repo": repo, "ref": "v1.2.3"}
    source = {
        "path source": "./",
        "other repo": {**pin, "repo": "someone/else"},
        "sha": {**pin, "sha": "0" * 40},
    }[problem]
    assert pin_problem({**entry, "source": pin}) is None
    assert pin_problem({**entry, "source": source})


def test_the_real_marketplace_entry_is_a_tag_pin_of_this_repo() -> None:
    assert pin_problem(plugin_entry(ROOT)) is None
