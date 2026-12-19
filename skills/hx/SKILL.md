---
name: hx
description: Full export for a hand-over to any AI or person. Writes and tests the project's HANDOFF.md, then exports one folder with a start note, the hand-over file, this whole chat as plain text, a list of the project's files and a copy of them. Runs only when the user types /hx.
argument-hint: [what the next one should do]
disable-model-invocation: true
allowed-tools: Bash(python3 "${CLAUDE_SKILL_DIR}/../h/check.py":*), Bash(python3 "${CLAUDE_SKILL_DIR}/../h/export.py":*)
---

# /hx: export everything for any AI

The next task, if the user gave one:

$ARGUMENTS

This chat's figures: !`python3 "${CLAUDE_SKILL_DIR}/../h/check.py" --report "${CLAUDE_SESSION_ID}"`

This chat's id, for the export: `${CLAUDE_SESSION_ID}`. The export script: `${CLAUDE_SKILL_DIR}/../h/export.py`.

The user asked for an export, so don't check or ask. Follow `../h/export.md` (relative to this skill's folder) now, with what they typed as the next step.
