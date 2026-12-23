---
name: e
description: Leaves this one message out of the chat's sticky mode. With sticky /o or /a on, the message typed with /e runs as an ordinary message, and the mode covers the next message again. Runs only when the user types /e.
argument-hint: <message>
disable-model-invocation: true
---

# /e: this one message without the sticky mode

The message:

$ARGUMENTS

- **Handle it as an ordinary message.** The rules of /o and /a don't apply to it, even if sticky /o or /a is on for this chat: no routing line, no log entry, no effort step, and no helper or review that only those rules ask for. The user's own standing instructions still apply, and work already under way in this chat keeps its own rules.
- **Nothing is switched.** The sticky mode covers the next message again; /o-off or /a-off ends it.
- **The mode line:** if the mode hook's note says a sticky mode is on, end the reply with the line the note asks for. With no such note, no sticky mode is on: do the task and say nothing about modes.
- **No message above:** if the user's message has other text (with `/e` as its last word, for example), that text is the message: handle it. If they typed only `/e`, just answer in one line, for example "Type /e and your message: that one message runs without the sticky mode.", with the mode line under it if the hook's note asks for one.
