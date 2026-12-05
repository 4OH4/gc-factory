# Project narrative

The major stages in the project's life: pivots, changes of plan or design, and the decisions behind them. This is the one place for history. Every other document describes the project as it is now, and links here when the reason for something is in the past.

Add an entry when something major changes, as a new file `docs/narrative/<YYYY-MM-DD>-<slug>.md` holding one entry exactly as it will read here: a `## <date>: <title>` heading, then what changed, why, and a link to its decision record in `docs/decisions/` if there is one. The agent that makes the change adds the file in the same PR, so parallel PRs never edit the same file. At each milestone the lead checks that the phase's major changes are recorded, then runs `gc-factory narrative fold`, which appends the files to this document in name order and deletes them. Between milestones, the newest entries are in `docs/narrative/`.

## {{TODAY}}: the factory adopted

{{ADOPTION_ENTRY}}
