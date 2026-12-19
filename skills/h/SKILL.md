---
name: h
description: Hand-over check. Judges whether carrying on in a fresh Claude chat is a good idea now (the chat is big or old, nothing is half done, enough work is left, the next step is clear); if so, compresses the chat into the project's HANDOFF.md, tests it and gives a copy-paste prompt (its mode command first, then the chat's name with the next number), for the user to open the new chat with. If not, says why in one line and carries on. Runs only when the user types /h.
argument-hint: [what to do next]
disable-model-invocation: true
allowed-tools: Bash(python3 "${CLAUDE_SKILL_DIR}/check.py":*)
---

# /h: hand over to a fresh Claude chat, if it's a good idea

What the user typed after /h (the next task, if any):

$ARGUMENTS

The check: !`python3 "${CLAUDE_SKILL_DIR}/check.py" --report "${CLAUDE_SESSION_ID}"`

If that line shows a command instead of a result, run the command first.

- **`due`:** the chat is big enough; now judge "Is it a good time?" in `handover.md` in this skill's folder. If it is, follow that file's steps 1 to 7 and 9 (not 8: open no new chat), with what they typed as the next step, and end with the copy-paste prompt ("The prompt" there), so the user opens the new chat when ready. If it isn't, say in one plain line why and when it will be, that `/hf` hands over anyway, and carry on with what they typed. Give the check's figures in one line of your answer either way.
- **`not needed`:** tell the user in one plain line the chat's size and age, and that a hand-over doesn't pay yet (`/hf` hands over anyway). Then carry on with what they typed, if anything.
- **`unknown`:** say in one line that the check couldn't read this chat's figures (`/hf` hands over anyway), and carry on with what they typed, if anything.
