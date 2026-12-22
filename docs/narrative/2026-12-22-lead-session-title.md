## 2026-12-22: the lead's session is named after its repository

The owner runs the factory in more than one project at a time, and the lead sessions were hard to tell apart in Claude Code's session list, because Claude Code makes up each title from the conversation. A new `UserPromptSubmit` hook, `gc-factory hook session-title`, names the session "<repository> lead" when `/gc-factory:lead-start` is typed. It leaves every other prompt alone, including a lead started in plain words, as the owner asked.

The hook runs on every prompt in every project where the plugin is enabled, so no failure of it may block one: it swallows every error, and its command ends in `|| true`, because exit status 2 would block the prompt. What it assumes about Claude Code is register entry CC-33, not yet confirmed by a live run.
