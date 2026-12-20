# 0067: What the project favours is a setup choice, and `gc-factory pace` prints what it means

- **Status:** Accepted
- **Date:** 2026-12-19
- **Related:** [0012](0012-fixed-batches-with-overlap-at-closing.md) (its "at most two at once" becomes the default of this choice), [0063](0063-a-batch-runs-as-a-workflow-script.md), [0043](0043-options-go-in-config-and-commands-not-briefs.md), [0052](0052-word-count-change-computed-not-committed.md); task #107

## Context

The factory made one trade-off the same way for every project: how much work runs at once against how often the owner gets a milestone to review. The lead could run two batch runs at once, each batch held about 5 to 8 tasks, and a phase could be as large as its design made it. That suits an owner who wants as much done as possible. Another owner may prefer smaller steps and one run at a time. The only way to choose was to ask in chat, which then had to be written into the project's own method.

## Decision

`[pace] priority` is `"parallel"` (the default: today's behaviour) or `"check-ins"`, asked once by `factory-init`. A new command, `gc-factory pace`, which asks GitHub for the default branch and fetches it to read the key (no model turn, no write), prints four lines: the priority, how many runs may go at once, the batch size and the phase size.

| | `parallel` | `check-ins` |
|---|---|---|
| Runs at once | up to 2, the second started at the waiter's `closing:` line | 1; the waiter prints no `closing:` line |
| Batch | about 5 to 8 tasks, about 2 hours | about 3 to 4 tasks, about 1 hour |
| Phase | named epics when it has several distinct features | about ten tasks as one epic; a larger one is split into consecutive phases, listed as a `Confirm later` item |

The lead takes its batch size from the command, the architect its phase size, and `read_snapshot` leaves `closing` empty when one run is allowed, so the lead's "Two at most" rule never fires.

Left alone under both values: the tasks in progress (`parallel:` from `gc-factory usage`, set by `[limits]`), because it protects the usage allowance, not the owner's attention, and a check-ins batch stays below it anyway; and phase overlap, which never happens (building waits for the previous milestone's sign-off).

## Why

- A setup question stored in config, with a command that prints the consequences, keeps both versions out of the briefs and skills (records 0043 and 0052). The lead-start skill and the architect's brief each swap a fixed size for the command's name, so neither grows.
- The key is read from the default branch's config, as `[limits]` is. The default is already the most parallel value, so the only thing an uncommitted edit of the working copy could do is switch a check-ins project back to more parallel work without a PR. Reading the default branch closes that.
- Smaller batches and phases give the owner a batch report or a milestone about twice as often, which is what a check-ins owner asks for. One run at a time gives one batch report to follow.

## Consequences

An existing project changes nothing: no key means `"parallel"`. To undo, remove the key. The values are only these two, matched exactly.
