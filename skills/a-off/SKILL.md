---
name: a-off
description: Turns sticky /a off for this chat (set by /a-on); /a then covers only the message it is typed with, as before. Runs any task typed with it as an ordinary message. Runs only when the user types /a-off.
argument-hint: [task]
disable-model-invocation: true
---

# /a-off: sticky solo mode off

The mode hook switched sticky /a off when this message was sent, and its note in this message gives the result. If no such note is here, the sticky modes are not set up (they need the mode hook in settings.json, which the install sets up on request): say so in one line, and do any task typed with it as an ordinary message.

The task typed with it, if any:

$ARGUMENTS

- **No task above:** answer in one line with the note's result, for example "Sticky /a is off; /a covers one message again."
- **A task above:** do it as an ordinary message, without the /a rules.
