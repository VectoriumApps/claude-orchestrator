---
name: hf
description: Forced hand-over to a fresh Claude chat. Compresses this chat into the project's HANDOFF.md now, without checking or asking, tests it, and opens or names the new chat. Runs only when the user types /hf.
argument-hint: [what the new chat should do next]
disable-model-invocation: true
allowed-tools: Bash(python3 "${CLAUDE_SKILL_DIR}/../h/check.py":*)
---

# /hf: hand this chat over to a fresh Claude chat now

The next task for the new chat, if the user gave one:

$ARGUMENTS

This chat's figures: !`python3 "${CLAUDE_SKILL_DIR}/../h/check.py" --report "${CLAUDE_SESSION_ID}"`

The user asked for a hand-over, so don't check or ask. Follow `../h/handover.md` (relative to this skill's folder), steps 1 to 9, now. Give the chat's figures in one line of your answer.
