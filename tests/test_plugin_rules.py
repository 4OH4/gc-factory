"""The plugin's rules 1 and 2 (`CLAUDE.md`), checked over the tree. Neither check has a list of
exempt files: a list in a test would let one PR add a forbidden value and exempt its own file."""

from __future__ import annotations

import ast
import sys
from pathlib import Path

from gc_factory import config

ROOT = Path(__file__).resolve().parents[1]
BRIEF_FOLDERS = ("agents", "skills", "hooks", "scripts", "templates")
HOME_PATHS = ("/home/", "/Users/", "C:\\Users\\")


def is_import_module_call(node: ast.AST) -> bool:
    """True for `importlib.import_module("<name>")` and `import_module("<name>")` with a literal name."""
    if not (isinstance(node, ast.Call) and node.args):
        return False
    func = node.func
    name = func.attr if isinstance(func, ast.Attribute) else getattr(func, "id", "")
    first = node.args[0]
    return (
        name == "import_module"
        and isinstance(first, ast.Constant)
        and isinstance(first.value, str)
    )


def third_party_imports(root: Path) -> list[str]:
    """Each `<file>: <module>` under `root/scripts` that imports outside the standard library
    and the package's own modules (the top-level modules and packages in `root/scripts`)."""
    scripts = root / "scripts"
    own = {p.stem for p in scripts.iterdir() if p.suffix == ".py" or p.is_dir()}
    found = []
    for path in sorted(scripts.rglob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                names = [alias.name for alias in node.names]
            elif isinstance(node, ast.ImportFrom) and node.level == 0:
                names = [node.module or ""]
            elif is_import_module_call(node):
                names = [node.args[0].value]
            else:
                continue
            for name in names:
                top = name.split(".")[0]
                if top not in sys.stdlib_module_names and top not in own:
                    found.append(f"{path.relative_to(root)}: {name}")
    return found


def project_values(root: Path, values: list[str]) -> list[str]:
    """Each `<file>: <value>` found in a file under the brief, skill, hook, script and template
    folders of `root`, for each of `values` and for a home-folder path."""
    found = []
    for folder in BRIEF_FOLDERS:
        for path in sorted((root / folder).rglob("*")):
            if not path.is_file() or "__pycache__" in path.parts:
                continue
            text = path.read_bytes().decode("utf-8", errors="replace").casefold()
            found += [
                f"{path.relative_to(root)}: {value}"
                for value in [*values, *HOME_PATHS]
                if value and value.casefold() in text
            ]
    return found


def make_tree(tmp_path: Path, files: dict[str, str]) -> Path:
    for name, text in files.items():
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    for folder in BRIEF_FOLDERS:
        (tmp_path / folder).mkdir(exist_ok=True)
    return tmp_path


def test_third_party_import_is_named(tmp_path: Path) -> None:
    root = make_tree(tmp_path, {"scripts/gc_factory/a.py": "import requests\n"})
    assert third_party_imports(root) == ["scripts/gc_factory/a.py: requests"]


def test_third_party_from_import_is_named(tmp_path: Path) -> None:
    root = make_tree(
        tmp_path, {"scripts/gc_factory/a.py": "from yaml import safe_load\n"}
    )
    assert third_party_imports(root) == ["scripts/gc_factory/a.py: yaml"]


def test_standard_library_and_own_imports_pass(tmp_path: Path) -> None:
    source = "import os\nfrom pathlib import Path\nfrom . import b\nfrom gc_factory import b\n"
    root = make_tree(
        tmp_path,
        {"scripts/gc_factory/a.py": source, "scripts/gc_factory/b.py": "import json\n"},
    )
    assert third_party_imports(root) == []


def test_owner_in_a_skill_is_named(tmp_path: Path) -> None:
    root = make_tree(tmp_path, {"skills/x/SKILL.md": "Ask octocat first.\n"})
    assert project_values(root, ["octocat"]) == ["skills/x/SKILL.md: octocat"]


def test_repository_in_a_template_is_named(tmp_path: Path) -> None:
    root = make_tree(tmp_path, {"templates/a.md": "see octocat/hello\n"})
    assert project_values(root, ["octocat", "octocat/hello"]) == [
        "templates/a.md: octocat",
        "templates/a.md: octocat/hello",
    ]


def test_home_path_in_a_brief_is_named(tmp_path: Path) -> None:
    root = make_tree(tmp_path, {"agents/b.md": "Run /home/someone/bin/x\n"})
    assert project_values(root, []) == ["agents/b.md: /home/"]


def test_owner_in_another_case_is_named(tmp_path: Path) -> None:
    root = make_tree(tmp_path, {"skills/x/SKILL.md": "Ask OctoCat first.\n"})
    assert project_values(root, ["octocat"]) == ["skills/x/SKILL.md: octocat"]


def test_file_that_is_not_utf8_is_checked(tmp_path: Path) -> None:
    root = make_tree(tmp_path, {})
    (root / "agents").joinpath("b.md").write_bytes(b"\xff\xfe octocat \xff")
    assert project_values(root, ["octocat"]) == ["agents/b.md: octocat"]


def test_import_module_of_third_party_is_named(tmp_path: Path) -> None:
    source = 'import importlib\nimportlib.import_module("requests")\n'
    root = make_tree(tmp_path, {"scripts/gc_factory/a.py": source})
    assert third_party_imports(root) == ["scripts/gc_factory/a.py: requests"]


def test_import_module_of_standard_library_passes(tmp_path: Path) -> None:
    source = 'import importlib\nimportlib.import_module("json")\n'
    root = make_tree(tmp_path, {"scripts/gc_factory/a.py": source})
    assert third_party_imports(root) == []


def test_windows_home_path_is_named(tmp_path: Path) -> None:
    root = make_tree(tmp_path, {"agents/b.md": "Run C:\\Users\\x\\bin\n"})
    assert project_values(root, []) == ["agents/b.md: C:\\Users\\"]


def test_clean_tree_passes(tmp_path: Path) -> None:
    root = make_tree(tmp_path, {"agents/b.md": "Run gc-factory tier classify.\n"})
    assert project_values(root, ["octocat"]) == []


def test_this_repository_follows_rules_1_and_2() -> None:
    assert third_party_imports(ROOT) == []
    cfg = config.parse(
        (ROOT / config.CONFIG_PATH).read_text(encoding="utf-8"), "config.toml"
    )
    assert cfg.owner and cfg.repo
    assert project_values(ROOT, [cfg.owner, cfg.repo]) == []


def goal_paragraph(text: str) -> str:
    """The paragraph that opens "The goal is", without bold markers or wrapping."""
    for paragraph in text.split("\n\n"):
        plain = paragraph.replace("**", "").strip()
        if plain.startswith("The goal is"):
            return " ".join(plain.split())
    return ""


def test_goal_paragraph_is_found_with_bold_and_wrapping() -> None:
    text = "Intro\n\n**The goal is to\ndo well.**\n\nMore"
    assert goal_paragraph(text) == "The goal is to do well."


def test_goal_in_the_concept_matches_the_method() -> None:
    concept = goal_paragraph((ROOT / "docs/PROJECT_CONCEPT.md").read_text("utf-8"))
    method = goal_paragraph((ROOT / "templates/docs/AUTOMATION.md").read_text("utf-8"))
    assert concept
    assert concept == method
