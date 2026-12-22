## 2026-12-22: This repo's confirmed allow rules

`.factory/config.toml` now has a `[permissions] confirmed_allow` list naming the two allow rules the owner added on the lead's request: `Bash(claude plugin validate:*)` (decision record 0074) and `Bash(gh release create:*)` (#358). The settings snippet has neither, so `gc-factory doctor` warned about both on every run, although there was nothing left to confirm. The owner's merge of the config change is the confirmation. A rule that is added later and not listed still draws the warning.
