# The hand-over

A hand-over compresses this chat into one file, `HANDOFF.md`, from which a fresh chat can continue: every step there is cheaper, and nothing is lost if this chat stops. Who continues depends on the command:

- **/h**: a new Claude chat, but only when "Is it a good time?" below says yes. Steps 1 to 7 and 9 below: the user gets the copy-paste prompt and opens the new chat themselves; this chat opens none and keeps any claim it holds.
- **/hf**: a new Claude chat now, without the check. Steps 1 to 9 below. This chat opens the new one only where step 8 can (a tool that starts a new chat is available and the profile allows it); otherwise the user gets the prompt to paste into a new chat.
- **/hx**: any AI, or a person. Steps 1 to 5 here, then `export.md` in this folder.
- **The check built into /a, /o, /op and /o1, when it says `save`**: "Save only" below. It may recommend a hand-over and give the prompt, but never hands over by itself.

Hand over only when the user typed one of these commands. If a job of yours is still running, let it finish first, or say in the file what is running and where its output goes.

## Is it a good time?

The check's `due` means only that the chat is big or old enough for a fresh chat to be cheaper. A hand-over is a good idea now only if all three also hold:

1. **Nothing is half done.** No job, helper or test of yours is running whose result only this chat would see (one that writes its result to a file is fine: name the file), and no change is half made (edited but not yet tested, installed but not yet checked).
2. **Enough is left.** Writing and reading the hand-over costs about as much as 50k tokens of work. If the task will be finished in a few more steps, finish it here first, then look again.
3. **The next step is clear,** so a fresh chat can start on it without asking.

If one fails, say in one plain line which and when it will be a good time (for example "after the test run finishes"), that `/hf` hands over anyway, and carry on with what the user typed.

## The prompt

Every hand-over to a new chat ends with this prompt, in a code block of its own so it can be copied in one piece:

```
<the mode command, if any> <next name>.
Read <absolute path>/HANDOFF.md and continue with its next step.
```

The check line gives the chat's name, the next chat's name (the same name with its number raised by one, or " 2" added) and the mode command the chat began with (/o, /op, /o1 or /a). If you don't have a check line with the name, get it: `python3 <this folder>/check.py --name <chat id>`. Correct an obvious typing slip in the name (as "Webiste" for "Website"); if the check found no name, or the first line is a heading rather than a name (as "GOAL"), pick a short name for the work and add " 2". The mode command starts the first line, followed by one space and the name (for example `/o Website 5.`), because Claude Code runs a command only at the very start of a message; if the chat began with no mode command, the first line is the name alone. Sticky /o goes with the hand-over: when the mode hook's note on the message that started this hand-over says sticky /o is on (an older note doesn't count), the first line starts with `/o-on` (in place of the mode command, or before the name when the chat began with none), so the new chat runs its first message under /o and keeps sticky /o on. Reviewer letters (`/o cx`) never go into the prompt: they were for one task, and the check leaves them out of the name. If a name itself begins with a word made only of the letters c, g and x, begin it with another word, so the new chat doesn't take it for letters. Sticky /a is not carried over.

## The label

Only when the check line says that the label is on (the user switched it on with `../o/mode.py label on`). In the desktop app's list, the chat that carries the work now then has `, current` after its name, as `Website 5, current`. The label stands only in the app's title, never in the prompt or the file. The new chat takes care of it, as the mode hook's note tells it: it labels itself, takes the label off this chat's title and archives this chat (an archived chat can be opened again; it stays open if it runs in a git worktree or has side chats of its own), found by the app id in the file's "Handed over by" line (step 2). This chat never renames or archives itself at a hand-over.

## Save only

The built-in check said `save`: the chat is large, and the file should be ready in case it stops. Do the command's task first. Then, before your answer and without asking anyone, do steps 1 to 3 below. If the work has no folder of its own, skip them and the rest of this section: end with one short line that /h would make a folder for it and hand it over. Otherwise judge "Is it a good time?" above:

- **Good time:** also do steps 4 and 5 (the reader test; in /a, which uses no helpers, skip them and say that /h tests the file), and in "Next step" of the file say which claim on a shared task list this chat still holds, if the profile uses one, and that the new chat releases it first (reason "Continued in <next name>") and then claims afresh. End your answer with one line, for example "This chat is large (about 320k tokens) and this is a good point to continue in a fresh chat: paste this into a new chat when you are ready", and the prompt (above). Open no new chat and release no claim: the user decides.
- **Not a good time:** end your answer with one short line, for example: "This chat is large (about 320k tokens); its hand-over file is up to date. A fresh chat will pay after <what is left>; /h checks again."

Either way, record it with the `--saved` command the check line gives, so the check stays quiet for a while.

## The steps

1. **Where.** The hand-over file is `HANDOFF.md` in the project's own folder, the folder the work lives in. If the work has no folder of its own, make one, `<date>-<short name>`, in the folder the profile names for hand-overs (or else in `handoffs/` under the current working folder), and say where in your answer; in "Save only", skip instead. If the file exists, update it: keep what is still true, and the user's decisions word for word.
2. **Write it**, compressing this chat to what the next one needs: the state and the decisions, not the story of how you got there (the chat's own log keeps that). A reader who knows nothing else, Claude or another AI, must be able to continue from it. Sections, in this order:
   - **What this is:** the project in two lines, and where its files are, as absolute paths.
   - **State now:** what is done and working, what is half done, what is running.
   - **Next step:** exactly what to do next. If the user typed a task, put it here in their words.
   - **Handed over by:** only when the label is on, and not for /hx: one line, so the new chat can archive this one and no other: `Handed over by: <this chat's name> (app id <sessionId>), to <next name>.` The id is the `sessionId` (`local_...`) that `mcp__ccd_session_mgmt__get_session` gives for `self` (load it with ToolSearch if it is only listed); replace an older chat's line. Archiving takes a chat's finished side chats along and can delete files in a git worktree for good, so if get_session shows that this chat runs in a git worktree, or `mcp__ccd_session_mgmt__list_sessions` with `linked` true shows a chat that this one started (`startedBy` or `nestedUnder` is this chat's id), end the line with `Leave it open: <git worktree, or side chats>.`, and if list_sessions is missing or refused, with `Leave it open: side chats not checked.` With the label off, for /hx, or without that tool, write no such line and delete an older one.
   - **Parked:** each part a safety flag stopped, one line each: the date, the model, the request IDs and a one-line topic, never the flagged request text. A parked part is never a next step, and no other chat or AI takes it up: it returns only on the user's decision.
   - **The user's decisions:** each one with the user's words and the date.
   - **Open questions:** what waits for the user, and what you are unsure of.
   - **How to check it:** the commands or pages that show it works.
   - **Don't touch:** what must stay as it is, and why.

   Keep every decision with its date, every cause found and every open question. A file over about 2,000 words is usually too long: move the history to the work log.

   Write in plain words: name files, commands and decisions, not this tool's own features. Where a step needs one of them, say what it does, so another AI can do the same its own way. Leave out passwords, keys, personal data and confidential details: name where they are kept instead.
3. **Save it.** Add a line to `WORKLOG.md` if the project keeps one. If the folder is a git repository, commit only these files, by path: first run `git diff --cached --name-only`; if it lists any other file (changes someone already staged), commit nothing and say so in your answer. Otherwise run `git add -- HANDOFF.md` and `git commit -m "<a short message>" -- HANDOFF.md`, with `WORKLOG.md` added to both if you added a line to it. Never `git commit -a` or `git add .`. Do first what the profile (`../o/profile.md`) wants before a change on this machine, if it says anything (such as claiming the work on a shared task list).
4. **Test it with a fresh reader.** Launch one READ helper with the Agent tool, and set all three on the call itself: `subagent_type: cl-read`, `model: sonnet` and `effort: medium` (`model: opus` or `fable` if the file must name personal or confidential details). An effort named only in the brief changes nothing: the helper then runs at its own default. It gets the file's path and nothing else, and may open no other file. It answers five questions from the file alone, each in one to three lines with the line numbers it used, or "can't tell from the file":
   1. What is this project, and where are its files?
   2. What is the state now?
   3. What exactly is the next step?
   4. What has the user decided?
   5. What is still open or risky?

   It ends with anything it would have to guess in order to continue.
5. **Fill the gaps.** For every "can't tell", wrong answer or guess, fix the file, and save it again. Test again only if more than two answers failed.
6. **Hand the work over on this machine,** as the profile says. With /hf, release your own claim on the shared task list, if the profile uses one, with a reason that names the file, so the new chat can claim it. With /h, keep the claim (the user may still go on here): say in the file's "Next step" which claim this chat holds and that the new chat releases it first (reason "Continued in <next name>") and then claims afresh, and save the file again. If you hold none, skip this.
7. **The prompt.** Give the user the copy-paste prompt (see "The prompt" above) in a code block of its own.
8. **/hf only: open the new chat, where the app can.** If a tool that starts a new chat is available (in the Claude desktop app, `mcp__ccd_session__start_session`; load it with ToolSearch if it is only listed) and the profile allows it, start one new chat in the project's folder with a fresh context, the prompt above word for word as its `prompt` and nothing else in it, and as its `background` one or two plain sentences (which chat hands over, and that `HANDOFF.md` holds the state); tell the user it is open. Otherwise say that the prompt is to be pasted into a new chat. With /h, skip this step: the user pastes the prompt into a new chat when ready.
9. **Stop here.** Tell the user in two or three lines: where the file is, what the reader's test found and what you fixed, and that this chat can rest; if you wrote the line "Handed over by", also that the new chat archives it, or says why it stays open (with /h: that they can also go on here, since this chat still holds any claim it made). End with one routing line that names the reader with the model and effort you set on its call, for example `Routing (hand-over; CONTROL Opus 5.6): CONTROL → READ (Sonnet 5.6, medium)`. If the profile names a routing log, append one line to it: `YYYY-MM-DD HH:MM | hand-over | <route> | <outcome> | <note>`, with the time from `date '+%F %H:%M'` and generic words only. Don't go on working on the project in this chat, unless after /h the user tells you to.
