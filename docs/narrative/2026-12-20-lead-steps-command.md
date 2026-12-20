## 2026-12-20: the lead's how-to for rare cases moves into `gc-factory steps`

The rules review (`docs/RULES_REVIEW.md`, group 3) found that about 1,400 of the lead start skill's words describe one particular case: an escalation of a given type, a rare waiter exit, or a usage pause. Most sessions meet none of them, yet each session reads them all.

- A new command, `gc-factory steps <topic>`, prints the steps for one case. For a usage pause, `--reset` takes the reset time and the output includes the one-shot check's `CronCreate` call, with the minute worked out and kept off :00 and :30.
- The waiter ends its output with a `do:` line for each rare kind of line it printed (`stalled:`, `hung:`, `needs-human:`, `unreachable:`), so the lead is told which topic to read.
- The skill keeps each case's purpose and every limit that guards a failure that matters, and names the topic. The lead's count falls from 5,532 to 4,520 words.
- Four smaller cuts: the Phase Log note carries no time; the lead names its cost-of-failure line only when it refers something to the owner; idle shutdown is one paragraph; and step 2 is shorter. Each `Waived:` note goes under "Decisions to confirm".
- The batch workflow retries once, with a fresh agent, when a usage, settle or reviewer step or a judgement call returns nothing, and escalates on a second empty answer. A test author, worker or delivery step that returns nothing still escalates at once, because its partial work or half-finished merge needs the lead's look. A retried usage reading keeps its first sequence number, so a first build agent started in between can outrank it; the next reading corrects that.
