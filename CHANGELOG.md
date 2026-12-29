# Changelog

## Version 8 (2026-12-29)

To update from any older version, follow `INSTALL-WITH-CLAUDE.md`: it backs up what it replaces and keeps your `profile.md` and your other files.

- **Changed: which model reviews.** Until now `/o` took the reviewer from the size of the task, and only work of size R got the other top model, so other risky work was reviewed by Sonnet. Now one rule, "Which model reviews" in `skills/o/SKILL.md`, decides it for each part by what a missed mistake would do:
  - **Top review** (Fable for Opus work, Opus for Fable work, at `xhigh`): size R; parts where a mistake does lasting harm or goes unnoticed (sign-ins and keys, data sent out or deleted, payments, alarms); and parts that no test can prove right.
  - **Normal review** (Sonnet for Opus or Fable work): everything else.
  - **Only the part that needs it** gets the top review. The rule also says what happens when that model can't be used, and who looks again after a fix.
- **Cost:** more reviews can run on Fable than before. To be asked first, copy the line about it from `skills/o/profile.example.md` into your own `profile.md`; without that, Claude doesn't ask.
- **`/op`:** at size S the same rule picks the reviewer. On private data, its two reviews now run on two different models, so neither checks its own work. Otherwise its reviews stay as they were, and `/o1` is unchanged.
- **Install and update:** still 43 package files in twenty-one skill folders, three of them changed; `versions/7.sha256` holds version 7's checksums, so the check sorts an unchanged version 7 file as OLDER.
- **Unchanged:** every other command, the outside reviewers and the six helpers.

## Version 7 (2026-12-29)

To update from any older version, follow `INSTALL-WITH-CLAUDE.md`: it backs up what it replaces and keeps your `profile.md` and your other files. Apart from one small fix (below), nothing changes in how the commands work until you switch the label on.

- **New: a label for the chat that carries the work now** (optional, off until you switch it on). After a hand-over with `/h` or `/hf`, the new chat is titled with its name and `, current` ("Website 5, current"); the chat that handed over loses the label and is archived. An archived chat can be opened again.
  - **Switch it** with `skills/o/mode.py label on` or `label off`; the easy install asks. It needs the sticky-mode hook.
  - **Only the right chat:** the old chat writes its own app id into `HANDOFF.md`, and only that chat is renamed and archived, never one with a similar name. It stays open if it runs in a git worktree or has side chats of its own, because the app would archive those too. If you or a permission check refuses the archiving, Claude doesn't try again.
  - **The desktop app does it all;** in a terminal the new chat only gets its plain name. Tested on Linux, not yet on Windows and macOS.
- **Changed for it:** `skills/o/mode.py` (the switch and the title), `skills/h/check.py` (says when the label is on, and then leaves it out of a chat's name) and `skills/h/handover.md` (the line for the new chat).
- **Fixed: chats that `/hf` opens by itself** in the desktop app. The app puts background text before the prompt there, so the mode command at its start (`/o-on`, `/o`, `/op` or `/o1`) did nothing, and the hand-over check didn't know the chat's name. With the sticky-mode hook the mode now works, and the check finds the name.
- **Install and update:** still 43 package files in twenty-one skill folders; `versions/6.sha256` holds version 6's checksums, so the check sorts an unchanged version 6 file as OLDER.
- **Unchanged:** every other command, the outside reviewers and the six helpers.

## Version 6 (2026-12-28)

To update from any older version, follow `INSTALL-WITH-CLAUDE.md`: it backs up what it replaces and keeps your `profile.md` and your other files. Nothing changes in how `/o` and `/op` work until you use the new letters.

- **New: outside reviewers.** An AI from another company can review a result before you rely on it: Codex (OpenAI), Gemini (Google) or Grok (xAI), on your own account there. Optional, Linux only, and each AI is off until you have said yes to it once. `OUTSIDE-REVIEWERS.md` is the guide: set-up, what is sent to whom, what it costs, how to switch it off.
  - **Letters:** `/o cx <task>` runs `/o` as always, and Codex and Grok each review the result too (**c** Codex, **g** Gemini, **x** Grok, in any order). `/op` takes them as well. They count only right after a typed `/o` or `/op`, for that one task; a sticky mode never calls an outside AI, and a hand-over leaves them out of the new chat's name and prompt.
  - **`/vc`, `/vg` and `/vx`:** one quick review by Codex, Gemini or Grok, of a file, a folder or the chat's last result.
  - Every outside review is blind and read-only, and a failed one is never repeated by itself. Claude checks each finding before it reports or fixes anything.
- **New: `skills/o/outside.py`** and its parts (`outside_box.py`, `outside_check.py`, `outside_patterns.json`, `outside_codex.py`, `outside_gemini.py`, `outside_grok.py`), with their rules in `skills/o/reviewers.md`. It is the only script here that sends your material to anyone else: the files under review and a brief (what you asked for, in your words; with `/op` its fact sheet too), to the one AI you asked for. Before that it looks for keys, tokens, passwords and personal data and refuses if it finds any (a net, not a guarantee), it runs the AI's program in a sandbox without your other files, and it hides anything like a key in the report. It needs Python 3.11 or newer, `bubblewrap` and `libseccomp`. It keeps its settings and a log without your text in the `outside-reviews` folder of your Claude folder.
- **`/op`:** when you name outside reviewers, its fact sheet goes to them too, within what may go out.
- **README:** the uninstall command for Windows left out `/e`'s folder; it now removes every folder.
- **Install and update:** 43 package files in twenty-one skill folders (32 in eighteen in version 5); `versions/5.sha256` holds version 5's checksums, so the check sorts an unchanged version 5 file as OLDER. The install copies the outside reviewers' files but switches none on.
- **Unchanged:** `/o1`, `/a`, `/s`, `/e`, `/i`, the sticky modes, `capacity.sh` and the six helpers; the hand-overs too, but for the reviewer letters, which they leave out of a chat's name (`skills/h/check.py`, `skills/h/handover.md`).

## Version 5 (2026-12-23)

To update from any older version, follow `INSTALL-WITH-CLAUDE.md`: it backs up what it replaces and keeps your `profile.md` and your other files. If you set up the sticky modes in version 4, their hook stays as it is.

- **New: `/e` leaves one message out of a sticky mode.** In a chat with sticky `/o` or `/a` on, type `/e` at the start of a message or as its last word: that message runs as an ordinary one, and the mode covers the next message again. The reply ends with `/o on (not for this message)` (or `/a on ...`), so you see both. With no sticky mode on, `/e` changes nothing. It uses the same hook as the sticky modes (`skills/o/mode.py`).
- **Claude Opus 5.6 and Sonnet 5.6.** SOLVE and CHECK now name `claude-opus-5-6` and BUILD names `claude-sonnet-5-6` (`agents/cl-solve.md`, `cl-check.md`, `cl-build.md`); the routing-line examples name them too. DEEP stays on Fable 5.2, FIND and READ on Haiku 5.5: these are still the newest of their kind. Anthropic's documentation asks for Claude Code 2.1.354 or later with the 5.6 models, and on an Enterprise plan an admin must first allow them (see "Requirements" in the README).
- **Install and update:** 32 package files in eighteen skill folders (31 in seventeen in version 4); `versions/4.sha256` holds version 4's checksums, so the check sorts an unchanged version 4 file as OLDER.
- **Unchanged:** what `/o`, `/op`, `/o1`, `/a`, `/s`, `/h`, `/hf`, `/hx` and `/i` do, their scripts, and `capacity.sh`.

## Version 4 (2026-12-18)

To update from version 1, 2 or 3, follow `INSTALL-WITH-CLAUDE.md`: it backs up what it replaces and keeps your `profile.md` and your other files.

- **New: sticky modes.** `/o-on` keeps `/o` on for every later message of a chat, until `/o-off`; `/a-on` and `/a-off` do the same for `/a`. `/o on`, `/o off`, `/a on` and `/a off` work too, and so does a switch at the end of a message. A message that starts with its own command runs that command, and the mode carries on with the next one; a command at the end of a message doesn't run, so that message runs under the mode. Each reply in a sticky chat ends with a line `/o on` or `/a on`.
- **New: `skills/o/mode.py`,** the script behind the sticky modes. They need a hook in `settings.json` (and, if you have no status line yet, optionally a status line); the install asks before it adds them, and the README shows them for a setup by hand. The script reads your message, the chat's own log and the names of the folders in your skills folder, keeps one small file per chat in the Claude folder's `mode-state` folder, runs the size check `skills/h/check.py` on each message while a sticky mode is on, and sends nothing anywhere. It needs Python 3. The same hook adds a one-line cost note when you start a new topic in a large chat after more than 55 minutes away.
- **`/o`: a safety flag stops its part.** When a model's safeguards flag a message, or a safety classifier stops a response, on the chat or on a helper, that part stops at the first flag: no retry, rewording, escalation, review or second attempt. It is noted (date, model, request IDs, a one-line topic, never the flagged text) where your profile says, or else in the answer, and comes back only on your decision. `/op`, `/o1` and `/a` follow the same rule; `/o1` also stops the other attempt.
- **`/o` and `/a`:** `on` or `off` as the whole task is the sticky switch.
- **New: hand-overs `/h`, `/hf` and `/hx`.** A long chat gets slow and costly, because every step re-reads all of it. `/h` checks whether a fresh chat pays now (from about 300k tokens, or 120k once a chat is two days old) and whether it is a good time (nothing half done, enough work left, a clear next step). If so, it writes the project's `HANDOFF.md`, has a fresh reader on Sonnet test it, fills the gaps and gives a prompt to paste into a new chat; it opens none. `/hf` hands over now, without the check, and opens the new chat itself where the app can and your profile allows it. `/hx` writes and tests `HANDOFF.md`, then exports one folder for any AI or person: a start note, the hand-over file, the whole chat as plain text, a list of the project's files, and, when they are small enough and nothing in them is named like a secret, a copy of the files and the git history. Common shapes of keys, tokens and passwords are masked in its text files.
- **New: `/i`, an acceptance check:** did you get what you asked for? The chat lists your requirements in your words; a tester with a fresh context, on a model that didn't build the work, tries each one on a clean test copy; the chat takes pictures where a look is needed, rechecks every failure on a second clean copy and proves the original unchanged. You get a scorecard: works, doesn't, couldn't test. It changes and fixes nothing. Its checks go in `~/i-checks` (`I_HOME` names another folder); pictures need Chromium or Chrome. Private material is only looked at; what is private is what you mark: paths that match your regular expression in `I_PRIVATE`, a check started with `--private`, or what your profile says. No folder name is private by itself.
- **`/o`, `/op`, `/o1` and `/a` save the hand-over file as you go.** They run a size check as they start; when the chat is large, they do the task first and then update the project's `HANDOFF.md` without asking, so it is ready if the chat stops. In a git repository they also commit it, by path, together with `WORKLOG.md` if they added a line to it, and nothing else; if other changes are already staged, they commit nothing and say so. The hand-overs commit the same way. They may suggest a hand-over, but never hand over by themselves. `/i` does the same.
- **The hand-over prompt starts with the mode command** the chat began with (`/o`, `/op`, `/o1` or `/a`), then the chat's next name, because Claude Code runs a command only at the start of a message. **Sticky `/o` carries over:** when it is on, the prompt starts with `/o-on`, so the new chat has it on from its first message. Sticky `/a` is not carried over.
- **Python 3 for every command except `/s`.** `/o`, `/op`, `/o1`, `/a`, `/h`, `/hf`, `/hx` and `/i` run `skills/h/check.py` as they start: it reads only the current chat's own log and keeps one small file per chat in the Claude folder's `h-state` folder. `/hx` runs `skills/h/export.py` and `/i` runs `skills/i/i.py`. Each skill allows exactly these scripts to run without asking; nothing else in the package runs on its own, except the optional sticky-mode hook: it runs `mode.py` on each message and, while a sticky mode is on, `check.py` too (in version 3, no command ran a script as it started). The README's "What the scripts do" says what each one reads and writes.
- **Install and update:** 31 package files (17 in version 3), in seventeen skill folders; `versions/3.sha256` holds version 3's checksums, so the check sorts an unchanged version 3 file as OLDER. The guide checks Python first; on Windows it explains the Microsoft Store placeholder and, on your yes, can add a two-line `python3` launcher in `$HOME/bin`. It has a new optional step for the sticky modes' hook, which uses the Python it found and keeps any hooks and status line you already have.
- **`profile.example.md`:** examples for where hand-over files and exports go, what may not be exported, and whether `/hf` may open the new chat itself.
- **Unchanged:** `/s`, the four effort steps, `capacity.sh` and the six helpers.

## Version 3 (2026-12-02)

To update from version 1 or 2, follow `INSTALL-WITH-CLAUDE.md`: it backs up what it replaces and keeps your `profile.md` and your other files.

- **`/op`: a fact sheet before the first brief.** Above size S, before briefing a helper, the chat writes down the facts that would change the answer: the current situation, what has ended or been ruled out, the user's own premises and goals in their words, and the state of related work. Each line is marked *user said*, *seen in files* or *my inference*. A gap the user could fill in seconds becomes a short question before the work starts, not an "unknown". Every brief, a review's included, carries the whole sheet, minus what /o's rules on personal or confidential data keep from that helper. Why: a brief that left out decisive facts led to confident answers built on the wrong premise.
- **`/o1`: the same fact sheet**, at every size; both attempts, both reviews and the final writer get it.
- **`/o`: a helper that stops without a report** is first asked once for its report from what it has, with no more tools, before its part is rerun.
- **README:** a "Start here" section for new users.
- **Install and update:** `versions/2.sha256` holds version 2's checksums, so the check sorts an unchanged version 2 file as OLDER, and says which version it is.
- **`diagrams/`** (added on 2026-12-02, just before this version): four pictures of how the commands work, for reference. They are not installed.
- **Unchanged:** `/a` and its four effort steps, `/s`, `capacity.sh`, `profile.example.md` and the six helpers.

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
