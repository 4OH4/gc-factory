## 2026-12-22: The weekly usage threshold can be changed on the owner's word

Factory work pauses when 90% of the weekly usage allowance is spent. The owner wanted to use the rest when they had nothing else planned, but asking the lead to carry on led it to start a config PR, because the batch workflow's agents read the threshold from the default branch. The lead can now run `gc-factory usage --threshold 98` on the owner's word: every agent's reading uses it, and it expires at the weekly reset.

The owner also asked for the threshold to rise by itself shortly before the reset, so that a forgotten allowance is mostly used. It goes to 98% in the last five hours (`[limits] weekly_final_pause_at`), and a lead paused earlier schedules a check for that time. This is on by default, so projects get it when they update the plugin.

See `docs/decisions/0078-*.md`.
