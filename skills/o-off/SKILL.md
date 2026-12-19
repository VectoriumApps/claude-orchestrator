---
name: o-off
description: Turns sticky /o off for this chat (set by /o-on); /o then covers only the message it is typed with, as before. Runs any task typed with it as an ordinary message. Runs only when the user types /o-off.
argument-hint: [task]
disable-model-invocation: true
---

# /o-off: sticky orchestrator off

The mode hook switched sticky /o off when this message was sent, and its note in this message gives the result. If no such note is here, the sticky modes are not set up (they need the mode hook in settings.json, which the install sets up on request): say so in one line, and do any task typed with it as an ordinary message.

The task typed with it, if any:

$ARGUMENTS

- **No task above:** answer in one line with the note's result, for example "Sticky /o is off; /o covers one message again."
- **A task above:** do it as an ordinary message, without the /o rules.
