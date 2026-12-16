# The lead's context

Two parts of how the lead copes as its context fills. Projects carry the working rule (§11 of their `docs/AUTOMATION.md`); the open question and the hook's internals belong to the plugin, so they live here.

## Open questions: how the lead keeps working as its context fills

**Status: not fully resolved.** §11 of the method document describes the current approach, which is a working choice and not a settled answer. Each project reviews it at its first mid-batch compaction, and at its first milestone at the latest, with the evidence in the Phase Log.

The problem: the lead's context grows with every batch, and most of the growth is its own work. Automatic compaction summarises the context at an unplanned moment, and a large context uses the usage limits faster, because every turn re-sends it. The lead can't clear or compact its own context, and a timer can't either: scheduled prompts run skills, but built-in commands reach the model as plain text. So a timer can resume work in the same session, but it can't empty the context.

| Option | For | Against |
|---|---|---|
| **Checkpoint and carry on, with a recovery hook (current)** | Unattended work continues, no new infrastructure, and little depends on the summary | Compaction can land mid-batch, and the context stays large between compactions, which costs more usage |
| **Stop at a threshold and wait for the human** | A clean handoff at a chosen moment, and a small context | Ends unattended work after a few batches, against the aim in §1 of the method document. Rejected, though the human can still choose to restart when present |
| **Restart from outside the session** | Clean restarts with no human, and the only unattended way to keep context small | Needs a spike: a headless `claude -p` session waits only a limited time for background agents, a permission prompt has nobody to answer it, the human can't follow the session in the chat, and the machine must stay on. Cloud scheduled tasks lack the local state a project may need |
| **Leave compaction to happen unaided** | The simplest | Nothing makes sure the record is fresh, or brings the lead back to its open work |
| **Use less lead context per batch** | Delays the problem, and also saves usage | Moves decisions away from the agent keeping the overview, and doesn't remove the limit |

Still unknown:

- whether recovery works when automatic compaction lands mid-batch, which only a real case can show (a manual `/compact` mid-batch leaves the delivery manager, its agents and the lead's waiter running);
- whether scheduled checks always survive compaction, on which the docs are silent;
- how much usage a large context really costs;
- whether 150k tokens is the right checkpoint for a given project.

If compaction proves costly, the next step is a spike on restarting from outside the session.

## The compaction hooks

§11 of the method document explains why these exist. The plugin ships them in `hooks/hooks.json`, so a project needs to add nothing.

**1. The hooks.** The `PreCompact` hook's output goes to the model that writes the summary, as instructions. The `SessionStart` hook's output is added to the context after compaction. The file also holds the clean-tree hooks.

```json
{
  "hooks": {
    "PreCompact": [
      {
        "hooks": [
          {
            "type": "command",
            "command": "echo 'Compaction instructions. If this conversation ran /gc-factory:lead-start, the summary must keep: the phase and the batch in progress; each running delivery manager and the batch it runs; questions from agents not yet answered; scheduled checks (the waiter and its --since time, and any usage check), and any usage pause with its reset time; PRs waiting on the lead; and decisions made since the handoff note was last written. If it did not, summarise as usual.'"
          }
        ]
      }
    ],
    "SessionStart": [
      {
        "matcher": "compact",
        "hooks": [
          {
            "type": "command",
            "command": "echo 'Context was just compacted. If this session ran /gc-factory:lead-start, follow its After compaction section before anything else. Subagents and any other session: ignore this.'"
          }
        ]
      }
    ],
    "PreToolUse": [
      {
        "matcher": "SubagentHandback",
        "hooks": [
          {
            "type": "command",
            "command": "\"${CLAUDE_PLUGIN_ROOT}/bin/gc-factory\" hook clean-tree"
          }
        ]
      }
    ],
    "SubagentStop": [
      {
        "matcher": "^gc-factory:",
        "hooks": [
          {
            "type": "command",
            "command": "\"${CLAUDE_PLUGIN_ROOT}/bin/gc-factory\" hook clean-tree"
          }
        ]
      }
    ]
  }
}
```

**2. The recovery steps.** The "After compaction" section of `/gc-factory:lead-start` has them: read the handoff note and the Phase Log; check the running delivery managers (`ListAgents`) against the batches in the handoff note, and start no second one for a batch; start the waiter again, which refuses a second one, and re-create any usage-pause check that is gone (`CronList`); and check the open PRs for anything waiting on the lead. If the handoff is out of date, the board and GitHub win. Another orchestrating session that keeps its state outside the conversation can reuse the pattern with its own start skill and steps.

**To test it,** start a new session, because hooks load at session start, run `/gc-factory:lead-start`, then run `/compact`. The session should follow the steps. Other sessions should ignore the message. After a `/compact` in the middle of a batch, compare the summary with the handoff note: it should list the running delivery manager, open questions and waiting PRs.

**Limits.** The `PreCompact` hook can only guide the summary: a model still writes it, so it may leave things out. The hook must not block compaction, because Claude Code doesn't retry a blocked one, and work would stop. The `SessionStart` hook needs `SessionStart` with the `compact` matcher, because `PostCompact` can't add to the context. It fires only when compaction happens, and neither the model nor a timer can trigger that. It tells the session where to look, so it helps only if the state there is current.
