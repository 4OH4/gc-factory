# 0022: A recurring status check, and a queue of open PRs

- **Status:** Accepted; the recurring check and the three quiet checks superseded by [0057](0057-the-lead-waits-on-a-local-poller.md)
- **Date:** 2026-11-07
- **Related:** [0012](0012-fixed-batches-with-overlap-at-closing.md), [0013](0013-pace-against-usage-limits.md), [0018](0018-tier-c-drafts-and-owner-comment-checks.md); [case study: missed merges and idle PRs](../case-studies/news-bot.md#missed-merges-and-idle-prs); [`skills/lead-start/SKILL.md`](../../skills/lead-start/SKILL.md); issues [213](https://github.com/4OH4/news-bot/issues/213) and [228](https://github.com/4OH4/news-bot/issues/228)

## Context

Two kinds of finished work went unnoticed. The human merged three PRs and the lead didn't notice until told, so a task waited on a merge that had already happened. The only check then was a single idle check after 45 minutes, which was too slow and ran only when the lead was idle. Separately, PRs with clean reviews and green CI waited from 15 minutes to an hour, because a coordinator working from notifications never saw all the open PRs together. Both were decided on 2026-11-07; the 45-minute idle check was replaced by the recurring check and three quiet checks.

## Decision

- **A recurring status check.** While its session is open, the lead checks GitHub at least every 15 minutes, so a merge or a comment is noticed without the human prompting. It reads whole comments, not only their headings, so a **Needs human:** item isn't missed.
- **Idle shutdown after three quiet checks** in a row, 30 to 45 minutes, because restarting is cheaper than keeping a cold session loaded. A 5-hour usage pause doesn't count as idle: it keeps the checks but starts no new work. A weekly pause deletes the check, leaving the allowance to the owner.
- **A queue of open PRs.** `gc-factory tier queue` lists every open PR's stage and age, read-only. The delivery manager runs it each time it is resumed and finishes its own reviewed PRs, oldest first, before starting new tasks.
- **Prompting.** At each status check the lead runs the queue too, and if a PR has been ready for its Delivery review or for merge for more than 20 minutes, it prompts the delivery manager that owns it, or starts one.

## Consequences

- A finished PR no longer sits unnoticed, and the human's merges and comments are picked up within 15 minutes.
- The checks cost a little usage while the session is open, and they fire only while it is open.
