#!/usr/bin/env bash
# Shared set-up for the gc-factory eval cases. Run by each case's setup.sh, in the run's
# empty workspace: copy the fixture project, commit it as the base, then apply the case's
# overlay (a planted change, if any) and write its diff to change.diff.
set -euo pipefail
case_dir="$1"
evals="$(cd "$case_dir/.." && pwd)"
cp -R "$evals/fixture-project/." .
git_q() { git -c user.name="Fixture" -c user.email="fixture@example.invalid" -c init.defaultBranch=main "$@" >/dev/null; }
git_q init -q
git_q add -A
git_q commit -q -m "base"
if [ -d "$case_dir/overlay" ]; then
  cp -R "$case_dir/overlay/." .
  git_q add -A
  git -c core.pager=cat diff --cached > change.diff
  git_q commit -q -m "the change under review"
fi
