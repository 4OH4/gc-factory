## 2026-12-22: A plugin update no longer needs a restart

After each plugin update the owner had to quit Claude Code and start it again in both projects, because `/clear` keeps the old copy. The owner asked for Claude Code's `/reload-plugins` command to be tried at the next release (#537). It was, on the update from 0.8.0 to 0.8.1: the reload loaded the new scripts, skills and agent briefs in the open session, with no restart.

The update steps in `docs/AUTOMATION.md` and `docs/ADOPTION.md` now use it. They keep the full restart for a release that changes the plugin's hooks, because 0.8.1 changed none and so couldn't show whether a changed hook is picked up. They also check the loaded copy with `type -a gc-factory | tail -1` rather than `gc-factory version`: where the owner's launcher is installed, that command follows the install record, so it prints the new version even in a session still running the old copy. The results are in the dependency register, CC-14.
