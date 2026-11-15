# Changelog

## Version 2 (2026-11-14)

The first version on GitHub. To update from version 1, follow `INSTALL-WITH-CLAUDE.md`: it backs up what it replaces and keeps your `profile.md` and your other files.

- **New command `/s`:** a short summary of the chat so far, for reading on a phone. It changes nothing.
- **DEEP runs on Fable 5.2** (`model: claude-fable-5-2` in `agents/cl-deep.md`; version 1 named Fable 5.1). The routing-line examples in `/o`, `/op`, `/o1` and `/a` name Fable 5.2 too.
- **`/o`: a review's effort now follows the task's size:** medium at S and M, high at L, xhigh for risky work. The routing-line example shows a review at medium.
- **`/o`, `/op`, `/o1`, `/a`:** wording made general: "personal or confidential data" where version 1 named particular kinds of files; a profile's rules apply only if there is a profile. `/o` creates a new scratch folder and removes only that one, uses `flock` only where it exists, and finds a missing helper's file in `CLAUDE_CONFIG_DIR` when that is set. `/op` reviews personal or confidential data only on the other top model, never on Sonnet. `/o1` checks memory before running its two attempts at once. `/a` says what it does when it is already at max effort. The wording for a plugin is gone: where a tool lists a helper or step with a prefix, the commands use that name. The descriptions of `/op` and `/o1` are valid YAML.
- **`/a`:** the second, repeated pointer to `profile.md` is gone; `/a` still reads it first.
- **The six helpers:** the same general wording (files the brief marks as originals or evidence are read-only; a shared task list or work log only when the brief asks); READ never searches a whole shared or synced folder; a report always goes in the final message.
- **Install and update:** `INSTALL-WITH-CLAUDE.md` works from a downloaded copy of this repository and also updates an older version. Its read-only check, `install-check.sh`, needs the Claude folder's full path, sorts every file into new, up to date, older (version 1 unchanged, by `versions/1.sha256`) or changed, stops at symbolic links until you allow them, and names commands with the same names as these skills. The guide shows the differences, backs up whatever it replaces into a new folder, keeps `profile.md` and your other files, and never creates a `profile.md`.
- **New files:** `install-check.sh`, `skills/o/profile.example.md` (example rules; no command reads it), `VERSION`, `CHANGELOG.md`, `LICENSE` (MIT), `versions/1.sha256`, `.gitattributes`, `.gitignore`.
- **Unchanged:** the four effort steps and `capacity.sh`.

## Version 1 (2026-11-09)

The first release, shared as a zip with `INSTALL-WITH-CLAUDE.md`: `/a` with its four effort steps (`a-medium`, `a-high`, `a-xhigh`, `a-max`), `/o` with its memory check `capacity.sh`, `/op`, `/o1`, and the six helpers (`cl-find`, `cl-read`, `cl-build`, `cl-solve`, `cl-deep`, `cl-check`).
