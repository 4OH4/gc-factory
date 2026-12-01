"""The optional Claude workflow must never leave a skipped check on a PR's head commit."""

from __future__ import annotations

import re

from gc_factory import config as config_mod
from gc_factory import setup

TEMPLATE = setup.TEMPLATES / "github" / "workflows" / "claude.yml"


def template_text() -> str:
    return TEMPLATE.read_text(encoding="utf-8")


def triggers(text: str) -> list[str]:
    """The event names at two spaces' indentation between `on:` and `jobs:`."""
    lines = text.splitlines()
    start = lines.index("on:") + 1
    end = lines.index("jobs:")
    return [
        m.group(1) for line in lines[start:end] if (m := re.match(r"^  (\w+):", line))
    ]


def test_listens_only_to_issue_events() -> None:
    assert sorted(triggers(template_text())) == ["issue_comment", "issues"]


def test_no_pull_request_event_of_any_kind() -> None:
    assert "pull_request" not in template_text()


def test_condition_requires_mention_and_trusted_author_for_each_event() -> None:
    text = template_text()
    condition = text[text.index("if: |") : text.index("runs-on:")]
    clauses = re.split(r"\) \|\|\n", condition)
    assert len(clauses) == 2
    for event, clause in zip(("issue_comment", "issues"), clauses):
        assert f"github.event_name == '{event}'" in clause
        assert "'@claude'" in clause
        assert '["OWNER","MEMBER","COLLABORATOR"]' in clause
        assert "author_association" in clause


def test_trusted_author_check_reads_the_commenter_not_the_issue_author() -> None:
    text = template_text()
    condition = text[text.index("if: |") : text.index("runs-on:")]
    comment_rule, issues_rule = re.split(r"\) \|\|\n", condition)
    assert "github.event.comment.author_association" in comment_rule
    assert "github.event.issue.author_association" not in comment_rule
    assert "github.event.issue.author_association" in issues_rule


def test_issue_comment_trigger_keeps_created_only() -> None:
    lines = template_text().splitlines()
    start = lines.index("  issue_comment:")
    assert lines[start + 1].strip() == "types: [created]"


def test_file_map_still_installs_the_template() -> None:
    pairs = setup.file_map(config_mod.defaults(), with_action=True)
    assert (TEMPLATE, ".github/workflows/claude.yml") in pairs
