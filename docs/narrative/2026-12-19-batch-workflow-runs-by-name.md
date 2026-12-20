## 2026-12-19: The batch workflow runs by name

The first real batch run showed that Claude Code refuses a `scriptPath` inside the installed plugin's folder. The lead had to copy the script to its scratch folder. Claude Code's documentation offers a better route: a plugin registers workflows through its manifest's `workflows` field and the lead runs one by name. Task #217 had found the opposite, but on a CLI 13 releases older, and without running a named workflow. A live check on 2.1.353 showed a named plugin workflow starting with no refusal.

The plugin now registers `scripts/workflows`, the script is named `batch`, and the lead-start skill calls `gc-factory:batch`, with the copy route as a fallback. The skill's waiter examples also show `--batch` IDs comma-separated, since the waiter rejects spaces. See [record 0064](decisions/0064-the-batch-workflow-is-a-named-plugin-workflow.md).
