"""Read `docs/BACKLOG.md`, the task list in `backlog` tracking mode.

Each task is a level-2 heading `## T<n>: <title>`, then its fields as a list
(`- **Status:** agent-ready`), then its sections (`### Context`, `### Task` and so on, as in
the agent-task issue template). Any other level-2 heading ends the task above it, so the
file can open with its own explanation.

Status holds one or more labels, separated by commas: `triage`, `agent-ready`,
`needs-human`, `blocked`, `done` or `dropped`. A task that agents build but the owner
merges carries both `agent-ready` and `needs-human`, as an issue would carry both labels.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

TASK_RE = re.compile(r"^##[^\S\n]+([Tt]\d+)[^\S\n]*:[^\S\n]*(.+?)[^\S\n]*$")
OTHER_H2_RE = re.compile(r"^##[^\S\n]")
FIELD_RE = re.compile(r"^[-*][^\S\n]+\*\*([A-Za-z][A-Za-z ]*?)\s*:\*\*[^\S\n]*(.*)$")
TASK_ID_RE = re.compile(r"\bT\d+\b")
LABELS = ("triage", "agent-ready", "needs-human", "blocked", "done", "dropped")
CLOSED = frozenset({"done", "dropped"})


@dataclass
class Task:
    id: str
    title: str
    fields: dict[str, str] = field(default_factory=dict)
    body: str = ""  # everything under the heading, fields included
    line: int = 0  # 1-based line of the heading, for messages

    @property
    def labels(self) -> set[str]:
        raw = self.fields.get("status", "")
        return {part.strip().lower() for part in raw.split(",") if part.strip()}

    @property
    def closed(self) -> bool:
        return bool(self.labels & CLOSED)

    @property
    def depends_on(self) -> list[str]:
        return TASK_ID_RE.findall(self.fields.get("depends on", ""))

    @property
    def phase(self) -> str:
        return self.fields.get("phase", "")


@dataclass
class Backlog:
    tasks: list[Task]
    problems: list[str] = field(default_factory=list)

    def by_id(self) -> dict[str, Task]:
        return {t.id: t for t in self.tasks}

    def get(self, task_id: str) -> Task | None:
        return self.by_id().get(task_id.upper())


def parse(text: str) -> Backlog:
    """Every task in the file, plus any problems a doctor should report."""
    tasks: list[Task] = []
    current: Task | None = None
    lines: list[str] = []
    in_fields = False

    def close() -> None:
        if current is not None:
            current.body = "\n".join(lines).strip("\n")
            tasks.append(current)

    for number, line in enumerate(text.splitlines(), start=1):
        heading = TASK_RE.match(line)
        if heading:
            close()
            current = Task(heading.group(1).upper(), heading.group(2), line=number)
            lines = []
            in_fields = True
            continue
        if OTHER_H2_RE.match(line):
            close()
            current, lines = None, []
            continue
        if current is None:
            continue
        lines.append(line)
        if in_fields:
            found = FIELD_RE.match(line)
            if found:
                current.fields[found.group(1).strip().lower()] = found.group(2).strip()
            elif line.startswith("#"):
                in_fields = False
    close()
    return Backlog(tasks, check(tasks))


def check(tasks: list[Task]) -> list[str]:
    """Duplicate IDs, unknown statuses and dependencies on tasks that don't exist."""
    problems: list[str] = []
    seen: dict[str, int] = {}
    for task in tasks:
        if task.id in seen:
            problems.append(f"{task.id} appears twice (lines {seen[task.id]} and {task.line})")
        seen.setdefault(task.id, task.line)
        if "status" not in task.fields:
            problems.append(f"{task.id} has no Status")
        unknown = task.labels - set(LABELS)
        if unknown:
            problems.append(f"{task.id} has an unknown status: {', '.join(sorted(unknown))}")
        if "depends on" not in task.fields:
            problems.append(f"{task.id} has no 'Depends on' line (write 'none' if it has none)")
    ids = {t.id for t in tasks}
    for task in tasks:
        missing = [d for d in task.depends_on if d not in ids]
        if missing:
            problems.append(f"{task.id} depends on {', '.join(missing)}, which don't exist")
        if task.id in task.depends_on:
            problems.append(f"{task.id} depends on itself")
    return problems


def next_id(backlog: Backlog) -> str:
    """The next free ID. IDs are never reused."""
    numbers = [int(t.id[1:]) for t in backlog.tasks]
    return f"T{max(numbers, default=0) + 1}"
