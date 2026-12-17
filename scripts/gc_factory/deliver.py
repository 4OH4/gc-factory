"""Take a reviewed PR through the merge check, the Delivery review and the merge.

  gc-factory deliver 70                # check, classify, post the Delivery review, merge
  gc-factory deliver 70 --dry-run      # print the steps; run, post, label and merge nothing
  gc-factory deliver 70 --mark-ready   # Tier C: mark it ready for the owner once settled

In order, stopping at the first step that doesn't pass: the PR (open, opened by the owner's
account), the evaluation (a PR that touches its trigger paths needs its scores), the merge
check (`gc-factory checks <P>`, run here), the classification (`tier classify --label`), a
second read of the PR (its head must not have moved), "For human review" and the
independent review as the gate reads them (the latest must cover the head), the Delivery
review (never two for one head), then the gate's own merge for Tier A or B (`tier merge`),
or for Tier C the `hold` label and the comment counts, then with --mark-ready `gh pr ready`
and the `merge-now` label. A dry run of Tier A or B ends where the gate would stop, its CI
results aside.

The last line says what it did, or where it stopped and why. Exit codes: 0 merged, marked
ready or a dry run that reached the end; 1 stopped at a step; 2 refused or a usage error.
The judgement at each stop (whose fault a failed merge check is, whether an owner comment
was acted on) stays with the caller. Nothing here checks a gate condition of its own.
"""

from __future__ import annotations

import argparse
import contextlib
import io
import sys
from collections.abc import Callable
from typing import Any

from . import checks, gh, provenance, tasks, tier


class _Tee(io.TextIOBase):
    """Standard output that is shown as it is written and also kept."""

    def __init__(self, stream: Any) -> None:
        self.stream, self.kept = stream, io.StringIO()

    def write(self, text: str) -> int:
        self.stream.write(text)
        self.kept.write(text)
        return len(text)

    def flush(self) -> None:
        self.stream.flush()


def _run_shown(step: Callable[[], None]) -> tuple[int, list[str]]:
    """Run a command's body here, its output shown as it runs: its exit code and lines. An
    exit with a message counts as code 1, with the message as its last line."""
    tee = _Tee(sys.stdout)
    code: Any = 0
    with contextlib.redirect_stdout(tee):
        try:
            step()
        except SystemExit as exit_info:
            code = exit_info.code
    lines = [ln for ln in tee.kept.getvalue().splitlines() if ln.strip()]
    if isinstance(code, str):
        print(code, file=sys.stderr)
        lines, code = [*lines, code], 1
    return (0 if code is None else int(code)), lines


def open_review_items(body: str) -> list[str]:
    """What keeps "For human review" open, as the gate reads it: a missing, doubled or
    pending section, and each **Defect:** or **Needs human:** line not marked Resolved."""
    section = tier.human_review_section(body)
    if section is None:
        return ["no '## For human review' section"]
    items = []
    if len(tier.SECTION_HEADING_RE.findall(body)) > 1:
        items.append("more than one 'For human review' section")
    if "pending independent review" in section.lower():
        items.append("'For human review' is still pending")
    marked = tier.unresolved(section, tier.DEFECT_RE)
    marked += tier.unresolved(section, tier.NEEDS_HUMAN_RE)
    lines = (tier.LIST_BULLET_RE.sub("", ln.strip()) for ln in marked)
    return items + list(dict.fromkeys(lines))


def has_delivery_review(comments: list[dict[str, Any]], head: str) -> bool:
    """True if an owner-account comment headed "Delivery review" with `Verdict: merge`
    names `head[:7]`, as the gate looks for it."""
    for c in comments:
        body = c.get("body") or ""
        if (
            tier.is_owner(c)
            and tier.heading(body).lower().startswith("delivery review")
            and head[:7] in body
            and tier.VERDICT_RE.search(body)
        ):
            return True
    return False


def confirm_later_entries(body: str) -> list[str]:
    """Each `**Confirm later:**` entry in the header (above the first `## ` heading): the
    rest of the marker's line, up to a `·`, or, when that is empty, the lines below it up to
    a blank line, one entry per list bullet. Placeholders are left out."""
    text = tier.HTML_COMMENT_RE.sub("", body)
    first = tier.FIRST_SECTION_RE.search(text)
    header = text[: first.start()] if first else text
    entries: list[str] = []
    for marker in tier.CONFIRM_LATER_RE.finditer(header):
        line, _, rest = header[marker.end() :].partition("\n")
        if line.split("·", 1)[0].strip():
            entries.append(line.split("·", 1)[0].strip())
            continue
        below: list[str] = []
        for ln in rest.splitlines():
            if not ln.strip() or tier.CONFIRM_LATER_RE.search(ln):
                break
            text_ln = tier.LIST_BULLET_RE.sub("", ln.strip()).strip()
            if tier.LIST_BULLET_RE.match(ln.strip()) or not below:
                below.append(text_ln)
            else:
                below[-1] = f"{below[-1]} {text_ln}"
        entries += below
    return [e for e in entries if e and not tier.is_placeholder(e)]


def comment_counts(number: int) -> tuple[int, int]:
    """The owner's comments, review comments and reviews, and other accounts' (bots aside):
    the reads `gc-factory pr comments` makes."""
    owner = tier.cfg().owner
    mine = theirs = 0
    for kind in ("issues/{}/comments", "pulls/{}/comments", "pulls/{}/reviews"):
        items = tier.gh_api(f"{kind.format(number)}?per_page=100", paginate=True)
        mine += sum(1 for i in items if tasks.is_owner(i, owner))
        theirs += tasks.others(items, owner)
    return mine, theirs


def dry_run_gate(
    pr: dict[str, Any],
    result: tier.Classification,
    comments: list[dict[str, Any]],
    commits: list[dict[str, Any]],
) -> list[str]:
    """What the gate would refuse with these comments and commits: `tier.gate_failures`,
    less the CI results, which the merge check a real run starts with decides."""
    left_to_check = set(tier.check_failures({}, {}, None, pr["number"]))
    failures = tier.gate_failures(
        pr,
        result,
        {},
        comments,
        {},
        None,
        commits=commits,
        unchanged=tier.rebase_unchanged,
    )
    return [f for f in failures if f not in left_to_check]


def deliver(
    number: int,
    *,
    dry_run: bool = False,
    mark_ready: bool = False,
    out: Callable[[str], None] = print,
) -> int:
    """Run the steps for PR `number`; the exit code. The last line `out` gets says what was
    done, or where it stopped and why."""

    def stop(where: str) -> int:
        out(f"stopped at {where}")
        return 1

    pr = tier.fetch_pr(number)
    if pr.get("state") != "open" or pr.get("merged"):
        out(f"refused: PR #{number} is not open")
        return 2
    if not tier.is_owner(pr):
        out(f"refused: PR #{number} was not opened by the owner's account")
        return 2
    head = pr["head"]["sha"]
    if dry_run:
        out(f"PR #{number} at {head[:7]}: dry run, nothing is run, posted or merged")

    result = tier.classify_pr(pr)
    if result.touches_evaluation:
        comments = tier.fetch_comments(number)
        owned = [c.get("body") or "" for c in comments if tier.is_owner(c)]
        if tier.evaluation_failure(owned, head):
            return stop("evaluation: ask the lead to run the evaluation")

    checked = ""
    if dry_run:
        out(f"would run the merge check: gc-factory checks {number}")
    else:
        code, lines = _run_shown(lambda: checks.main([str(number)]))
        checked = lines[-1] if lines else f"exit {code}"
        if code != 0:
            return stop(f"merge check: {checked}")

    out(f"PR #{number}: Tier {result.tier}")
    tier.print_classification(result)
    if result.blocks:
        return stop(f"classify: merge blocked: {'; '.join(result.blocks)}")
    if dry_run:
        out(f"would set the label tier:{result.tier}")
    else:
        labels = {lb["name"] for lb in pr["labels"]}
        tier.set_tier_label(number, result.tier, labels)
        out(f"label tier:{result.tier} set")
        # The merge check can take many minutes: the head, labels and body are read again.
        pr = tier.fetch_pr(number)
        if pr["head"]["sha"] != head:
            now = pr["head"]["sha"]
            out(f"stopped: head moved from {head[:7]} to {now[:7]}; run again")
            return 1

    # Nothing is posted until the review is in and "For human review" is settled, as the
    # gate reads them, so a Delivery review never stands ahead of either.
    if items := open_review_items(pr.get("body") or ""):
        for item in items:
            out(f"  - {item}")
        return stop(
            f"tier {result.tier}: {len(items)} open item(s) in For human review"
        )
    comments = tier.fetch_comments(number)
    commits = tier.fetch_commits(number)
    section = tier.human_review_section(pr.get("body") or "")
    if problem := tier.review_failure(
        comments, head, commits, section, tier.rebase_unchanged
    ):
        return stop(f"tier {result.tier}: {problem}")

    review = "\n".join(
        line
        for line in (
            "## Delivery review",
            "Verdict: merge",
            checked,
            f"PR #{number}: Tier {result.tier}",
            f"Checked at {head[:7]}",
        )
        if line
    )
    if has_delivery_review(comments, head):
        out(f"Delivery review: one already names {head[:7]}")
    elif dry_run:
        out(f"would post the Delivery review at {head[:7]}")
        comments = [*comments, {"user": {"login": tier.cfg().owner}, "body": review}]
    else:
        tier.gh_api(f"issues/{number}/comments", "-X", "POST", "-f", f"body={review}")
        out(f"Delivery review posted at {head[:7]}")

    if result.tier in ("A", "B"):
        if dry_run:
            if failures := dry_run_gate(pr, result, comments, commits):
                return stop(f"gate: {'; '.join(failures + result.size_notes)}")
            out(f"would merge through the gate: gc-factory tier merge {number}")
            return 0
        code, lines = _run_shown(lambda: tier.cmd_merge(number, dry_run=False))
        if code != 0:
            # `tier merge` prints each failure as "  - <reason>"; an error, one line.
            reasons = [ln[4:] for ln in lines if ln.startswith("  - ")] or lines[-1:]
            return stop(f"gate: {'; '.join(reasons) or f'exit {code}'}")
        out(f"merged PR #{number} (Tier {result.tier})")
        for entry in confirm_later_entries(pr.get("body") or ""):
            out(f"confirm later: {entry}")
        return 0

    if tier.HOLD_LABEL in {lb["name"] for lb in pr["labels"]}:
        return stop("tier C: held")
    mine, theirs = comment_counts(number)
    out(f"owner comments: {mine}; other accounts: {theirs}")
    if not mark_ready:
        return stop(
            "tier C: read the owner's comments and settle For human review, then run "
            f"gc-factory deliver {number} --mark-ready"
        )
    if dry_run:
        out(f"would mark PR #{number} ready and refresh {tier.MERGE_NOW_LABEL}")
        return 0
    if pr.get("draft"):
        done = gh.run("pr", "ready", str(number), "--repo", tier.cfg().repo)
        if done.returncode != 0:
            return stop(f"tier C: gh pr ready failed: {done.stderr.strip()}")
    pr = tier.fetch_pr(number)
    for change in tier.sync_merge_now([pr], tier.records_for([pr])):
        out(change)
    out(f"ready for the owner: PR #{number}")
    return 0


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        prog="gc-factory deliver",
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("pr", help="the PR number")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="print the steps; run no merge check, post, label or merge nothing",
    )
    parser.add_argument(
        "--mark-ready",
        action="store_true",
        help="Tier C: mark the PR ready and refresh merge-now, once it is settled",
    )
    args = parser.parse_args(argv)
    number = args.pr.lstrip("#")
    if not number.isdigit():
        parser.error(f"expected a PR number, not {args.pr!r}")
    if not args.dry_run:
        provenance.refuse_from_checkout(f"merging PR #{number}", tier.cfg().repo)
    tier.print_warnings()
    code = deliver(int(number), dry_run=args.dry_run, mark_ready=args.mark_ready)
    sys.stdout.flush()
    sys.exit(code)
