---
name: o-on
description: Sticky orchestrator. Keeps /o on for every later message of this chat until /o-off, turns sticky /a off, and runs any task typed with it under /o. Runs only when the user types /o-on.
argument-hint: [task]
disable-model-invocation: true
---

# /o-on: sticky orchestrator

The mode hook switched sticky /o on when this message was sent, and its note in this message gives the result. If no such note is here, the sticky modes are not set up (they need the mode hook in settings.json, which the install sets up on request): say so in one line, do any task typed with it once, as /o would, and stop.

From the user's next message on, the mode hook asks for each message to run under the /o rules, until the user types /o-off. A message that starts with its own command (/op, /o1, /a, /s and so on) runs that command, and /o resumes with the next message. `/e` at the start or the end of a message leaves just that message out of sticky /o.

The task typed with it, if any:

$ARGUMENTS

- **No task above:** answer in one line, for example "Sticky /o is on for this chat until /o-off." Nothing else.
- **A task above:** do it now as if the user had typed /o with it: read `../o/SKILL.md` (relative to this skill's folder) and follow it. End the reply with a last line holding only `/o on`, so the user sees the mode.
