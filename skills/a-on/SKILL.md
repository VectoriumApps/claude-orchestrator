---
name: a-on
description: Sticky solo mode. Keeps /a on for every later message of this chat until /a-off, turns sticky /o off, and runs any task typed with it under /a. Runs only when the user types /a-on.
argument-hint: [task]
disable-model-invocation: true
---

# /a-on: sticky solo mode

The mode hook switched sticky /a on when this message was sent, and its note in this message gives the result. If no such note is here, the sticky modes are not set up (they need the mode hook in settings.json, which the install sets up on request): say so in one line, do any task typed with it once, as /a would, and stop.

From the user's next message on, the mode hook asks for each message to run under the /a rules, until the user types /a-off. A message that starts with its own command (/o, /op, /s and so on) runs that command, and /a resumes with the next message. `/e` at the start or the end of a message leaves just that message out of sticky /a.

The task typed with it, if any:

$ARGUMENTS

- **No task above:** answer in one line, for example "Sticky /a is on for this chat until /a-off." Nothing else.
- **A task above:** do it now as if the user had typed /a with it: read `../a/SKILL.md` (relative to this skill's folder) and follow it. End the reply with a last line holding only `/a on`, so the user sees the mode.
