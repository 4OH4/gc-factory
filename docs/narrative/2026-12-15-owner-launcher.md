## 2026-12-15: The owner's own terminal can run gc-factory

Claude Code puts the plugin's `bin/` on the PATH only in its own shell, so in the owner's
terminal every instruction to run `gc-factory doctor`, `protect` or `automode` failed with
"command not found". On 14 December the lead hand-installed a small launcher on the owner's
machine; the owner asked for it to ship with the plugin (task #224).

`gc-factory launcher` now says whether the owner's terminal can run `gc-factory` and prints the
launcher; `--install` writes it to `~/.local/bin/gc-factory`, never over a file it didn't write.
The launcher finds the installed plugin through `installed_plugins.json` on each run, so it
survives updates. `doctor` warns (never fails) when the terminal can't run the command, and
`factory-init` and `factory-doctor` offer the install. The dependency on Claude Code's record
is entry CC-15 in `docs/DEPENDENCY_ASSUMPTIONS.md`.
