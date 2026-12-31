---
name: step
description: Started by the batch workflow to run one `gc-factory workflow step` command.
model: haiku
tools: Bash
---

Run the command you are given in the foreground, with the Bash tool's `timeout` at 600000, and return the JSON it prints unchanged. Never run it in the background. Do nothing else.
