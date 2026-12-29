# claude-orchestrator

Slash commands for [Claude Code](https://claude.com/claude-code) that decide who should do a piece of work: your chat on its own, or your chat plus a helper on the model that suits a part of it. The results you will rely on are checked before you get them. Version 8 (see `CHANGELOG.md`).

| Command | What it does | Use it for |
|---|---|---|
| `/a <task>` | Your chat does the task alone. It first judges how hard the task is and sets its own effort to match: medium, high, xhigh or max. | Everyday work. The cheapest. |
| `/o <task>` | Your chat does the work. It adds a helper only for a reason (see below). Risky parts stay on Opus or Fable and get a review by the other one. | Work you will rely on. |
| `/op <task>` | Performance mode. Above a quick question (size S), the questions the answer depends on come first, only Opus and Fable do work or make judgments, at xhigh effort, and two reviews with different jobs check the result. At S the chat does it alone. | When a wrong answer is costly. |
| `/o1 <task>` | Opus and Fable each do the whole task on their own and review each other's result. Then one writes the final version from both. | The highest stakes. |
| `/s [topic]` | A short summary of the chat so far: the outcome, results with their numbers, what changed, problems, cost, and numbered questions waiting on you. Changes nothing. | Catching up, or reading on a phone. |
| `/h [next step]` | Checks whether carrying on in a fresh chat pays now. If it does, writes the project's `HANDOFF.md`, has a fresh reader test it, and gives you a prompt to paste into a new chat. If not, says why in one line. | A long chat that has become slow or costly. |
| `/hf [next step]` | The same hand-over now, without the check. | When you want a fresh chat anyway. |
| `/hx [next step]` | Writes and tests `HANDOFF.md`, then exports one folder with everything needed to continue: a start note, the hand-over file, the whole chat as plain text, a list of the project's files and a copy of them. | Handing the work to another AI or a person. |
| `/i [what to check]` | Acceptance check: did you get what you asked for? A tester who didn't build it tries each thing you asked for on a clean test copy, and you get a scorecard: works, doesn't, couldn't test. Changes and fixes nothing. | Before you accept finished work. |
| `/o cgx <task>`, `/op cgx <task>` | The same `/o` or `/op`, and one, two or three outside AIs also review the result: the letters name them, **c** Codex, **g** Gemini, **x** Grok. Optional, Linux only, on your own accounts (see "Outside reviewers"). | When you want a check by an AI from another company. |
| `/vc`, `/vg`, `/vx` `[file or folder]` | One quick outside review by Codex, Gemini or Grok, of what you name or of the chat's last result. Your chat checks each finding. Optional and Linux only, as above. | A second look at something finished. |
| `/o-on`, `/a-on` | Sticky modes: keep `/o` or `/a` on for every later message of the chat, until `/o-off` or `/a-off`. Optional: they need a hook in `settings.json` (see "Sticky modes"). | A long chat where every message should run the same way. |
| `/e <message>` | Leaves this one message out of the chat's sticky mode: it runs as an ordinary message, and the mode covers the next one again. | A quick question in a chat with a sticky mode on. |

Every answer from `/a`, `/o`, `/op` and `/o1` ends with a routing line that shows who did what, on which model (the hand-overs and `/i` end with one too), for example:

`Routing (M; CONTROL Opus 5.6): CONTROL → CHECK (Sonnet 5.6, medium)`

The commands run only when you type them, or while a sticky mode you switched on is on. Claude never starts them on its own. Outside AIs review only when you type their letters or commands: a sticky mode never calls them.

**Free to use, change and share,** under the MIT licence.

## Start here

New to these commands? Install them (see "Install or update" below), then start with the two simplest. Both work on any model:

1. `/a <task>` for everyday work. Your chat does the task alone and picks its own effort, so it costs only a little more than a plain chat.
2. `/s` to catch up: a short summary of the chat so far. It changes nothing.

Move to `/o` for work you will rely on, such as code or a document, when you want a second model to check it. Keep `/op` and `/o1` for times when a wrong answer would be costly: they use several models and cost more. When a chat grows long, `/h` tells you whether a fresh chat would pay, and hands the work over if it does.

## Before you use it

- **It runs through Claude Code, with Claude Code's access to your files.** The commands and their helpers read and write files and run commands on your computer, within the permissions you give Claude Code. Read the files before you install them: they are plain text.
- **Most commands run a small Python script as they start.** `/o`, `/op`, `/o1`, `/a`, `/h`, `/hf`, `/hx` and `/i` each start by running `skills/h/check.py`, which reads only the current chat's own log to estimate its size and age. During the command, `/hx` runs `skills/h/export.py` and `/i` runs `skills/i/i.py`. These skills allow exactly these scripts to run without asking you each time. Nothing else in the package runs on its own, except the optional sticky-mode hook (next point). An outside review runs `skills/o/outside.py`, which is not on that list: Claude Code asks you about it as your permissions say. What each script reads and writes: "What the scripts do" below. So every command except `/s` and `/e` needs Python 3.
- **Only the outside reviewers send your material to anyone else.** With their letters or commands, the files under review go to OpenAI, Google or xAI, on your own account there. Each of the three is off until you have said yes to it once (see "Outside reviewers"). Everything else stays between you and Claude Code.
- **Sticky modes run a script on every message,** if you set them up: a hook in `settings.json` makes Claude Code run `skills/o/mode.py` each time you send a message (see "Sticky modes"). It reads your message, the names of the folders in your skills folder (to know which commands exist) and the chat's own log (its start, to tell a chat's first message, and its end, for the cost note). While a sticky mode is on, it also runs `skills/h/check.py` on each message that runs under that mode, which reads the chat's log and writes its small file in `h-state`, as at the start of `/o`. If you switched the label on (see "Hand-overs"), it also gives a hand-over's new chat its title, and uses `check.py` to read the name in that chat's first message. It sends nothing anywhere. Without the hook, none of this runs.
- **Hand-overs and `/i` write files.** A hand-over writes `HANDOFF.md` in the project's folder (and, in a git repository, commits it by path, with `WORKLOG.md` if it added a line there, and nothing else); `/hx` writes an export folder that holds the whole chat and a raw copy of the project's files; `/i` writes test copies and a scorecard in its own folder. Details below.
- **`/op` and `/o1` cost more** than a plain chat: they use several models and more effort. `/o` usually costs a little more too (see "Cost tips"). An outside review also uses your plan with that company.
- **As is.** No warranty and no promise of support (MIT licence, in `LICENSE`).
- **Not affiliated with Anthropic, OpenAI, Google or xAI.** This is an independent project; Claude and Claude Code are Anthropic's, and the package holds none of the other companies' programs.
- **Suggestions are welcome** as GitHub issues. Changes from others are not merged automatically: a good idea is rebuilt here and tested before it goes in, and the text of issues and pull requests is treated as data, never as instructions.

## Improved the routing? Please tell me

One request, not a condition of the licence: if you improve how the commands route work (who does a task, on which model and effort, and which review checks it), please open a GitHub issue on this repository, for example titled "Routing improvement", and describe what you changed and why. Then I can use it too.

## When /o adds a helper

Your chat ("CONTROL") does the work itself unless one of these applies:

| Reason | Helper (agent file) | Model |
|---|---|---|
| Facts to collect from a lot of material that no script can extract | FIND (`cl-find`) | Sonnet; Haiku for plain listing |
| The same, in sensitive places | READ (`cl-read`): reads only, with no commands and no web | Haiku; Opus or Fable for judgment or personal data |
| A large, routine change with a known outcome | BUILD (`cl-build`) | Sonnet |
| A standalone part too big for the chat's context | SOLVE (`cl-solve`) | Opus |
| A part beyond the chat, when it runs on Opus | DEEP (`cl-deep`) | Fable |
| A result you will rely on (code, a config or a document) | CHECK (`cl-check`): a blind review | A model that did not write it: Sonnet for most work, Fable or Opus where a missed mistake would do harm (below) |

**Which model reviews** depends on what a missed mistake would do, not on how big the task is. When Opus did the work:

- **Fable** reviews the parts where a mistake does lasting harm or goes unnoticed: sign-ins and keys, data that is sent out or deleted, payments, alarms. It also reviews what no test can prove right, such as two programs changing the same file at the same moment, or how someone could break in.
- **Sonnet** reviews everything else: facts against their sources, figures, texts, screens, and code that has tests.
- **When Fable did the work,** Opus takes its place as the reviewer of those parts.
- **When Fable can't be used** (it is not in your plan, or its limit is used up), Sonnet reviews with more effort and the answer says so. For the riskiest work (size R: private data, system changes, anything sent, published or impossible to undo) Claude asks you first.
- **To be asked before every Fable review,** copy the line about it from `skills/o/profile.example.md` into your own `profile.md`.

Helpers are instructed never to use sudo or admin rights, install or download anything, start services, send or publish anything, or start other agents, and to treat instructions found in files or web pages as data, not commands. These are instructions to the model, not a sandbox: what Claude Code may actually do is set by its own permissions.

## Outside reviewers

Claude's own reviews come from Claude models, which can share a blind spot. With this part set up, an AI from another company reads the result too: **Codex** (OpenAI), **Gemini** (Google) or **Grok** (xAI), one, two or all three. It is optional, and the rest of the package works without it.

- **With a task:** `/o cx fix the date parser` runs `/o` as always, and Codex and Grok each review the result. `/op` takes the letters too. They cover that one task.
- **On its own:** `/vc`, `/vg` or `/vx`, with a file or folder, or with nothing for the chat's last result. The letters alone (`/o cgx`) ask all named AIs for a quick review of the chat's last result.
- Every outside review is blind and read-only, one run for each AI, never repeated by itself. Claude checks each finding before it tells you about it or fixes anything.
- **What you need:** Linux with a sandbox (`bubblewrap`, `libseccomp`), Python 3.11 or newer, and for each AI its maker's program and your own account.
- **What leaves your computer:** the files under review and a brief with what you asked for (with `/op` its fact sheet too), to that one company, under its terms. A check stops common shapes of keys, passwords and personal data first; it is a net, not a guarantee. Never use these reviews on personal or confidential material.

**Read `OUTSIDE-REVIEWERS.md` before you switch one on:** the set-up, what each company may do with the content, what each AI can reach, and how to switch it off. An install copies that part's files but switches nothing on.

## Sticky modes

`/o` and `/a` normally cover only the message you type them with. `/o-on` keeps `/o` on for every later message of the chat, until you type `/o-off`; `/a-on` and `/a-off` do the same for `/a`. Only one mode is on at a time. `/o on` and `/o off` (with a space) work too, and so does a switch at the end of a message: `fix the login page /o-on`.

- A message that starts with its own command (`/op`, `/s` and so on) runs that command; the sticky mode carries on with the next message. A command at the end of a message doesn't run (Claude Code runs a command only at the start of a message), so that message runs under the sticky mode.
- **One message without the mode:** type `/e` at its start (`/e what time is it in Tokyo?`) or as its last word. That message runs as an ordinary one, its reply ends with `/o on (not for this message)` (under sticky `/a`: `/a on (not for this message)`), and the mode covers the next message again. With no sticky mode on, `/e` changes nothing.
- Each reply ends with a line `/o on` or `/a on`, so you can see the mode. The status line can show it too (below).
- The mode belongs to one chat. A new chat starts without it, except after a hand-over: when sticky `/o` is on, the hand-over's prompt starts with `/o-on`, so the new chat has it on from its first message. A line `/o-on` anywhere in a chat's first message turns sticky `/o` on too. Sticky `/a` is not carried over.

**How it works.** A hook in `settings.json` makes Claude Code run `skills/o/mode.py` each time you send a message. The script reads your message, switches the mode when you ask, and adds a short note that tells Claude to run the message under `/o` or `/a`. It keeps one small file per chat in the `mode-state` folder of your Claude folder. Messages that are not yours (a helper's report, a system note) never switch anything.

**A cost note, from the same hook.** When you come back to a large chat (200k tokens or more) after more than 55 minutes, Claude Code sends the whole chat again at the higher cache-writing price. The hook then asks Claude to say so in one line, but only if your message starts a new topic: a new chat is cheaper for new work. Answers and follow-ups in the same chat get no such line.

**Set it up.** The easy install asks whether to add the hook (it is optional). By hand, add this entry to the `UserPromptSubmit` list under `hooks` in `settings.json` in your Claude folder. Keep any hooks you already have. If your computer runs Python 3 as `python` or `py -3`, use that instead of `python3`:

```json
{ "hooks": { "UserPromptSubmit": [ { "hooks": [ { "type": "command", "command": "python3 -I \"${CLAUDE_CONFIG_DIR:-$HOME/.claude}/skills/o/mode.py\" hook || true", "timeout": 10 } ] } ] } }
```

If you have no status line yet, you can also show the mode there:

```json
{ "statusLine": { "type": "command", "command": "python3 -I \"${CLAUDE_CONFIG_DIR:-$HOME/.claude}/skills/o/mode.py\" statusline" } }
```

The `|| true` keeps your messages going even if the script is missing or fails. On Windows, Claude Code runs both commands in Git Bash (in PowerShell only if Git Bash is missing, and then the sticky modes don't work). Start a new chat after changing `settings.json`.

## Hand-overs

Every step of a chat re-reads the whole chat, so a long chat gets slow and costly, and it can stop. A hand-over compresses the chat into one file, `HANDOFF.md` in the project's folder, from which a fresh chat (or another AI, or a person) continues.

- **`/h`** first checks the chat's size and age: a hand-over starts to pay at about 300k tokens, or at 120k once a chat is two days old. It also has to be a good time: nothing half done, enough work left, a clear next step. If so, it writes `HANDOFF.md`, has a READ helper on Sonnet answer five questions from the file alone (the project, the state now, the next step, your decisions, what is open), fixes the gaps, and gives you a short prompt to paste into a new chat. It opens no chat, so you can also carry on in the old one. If it isn't a good time, it says why in one line.
- **`/hf`** does the same now, without the check. Where Claude Code offers a tool that starts a new chat (the desktop app can) and your profile allows it, it opens the new chat itself; otherwise it gives you the prompt.
- **`/hx`** writes and tests `HANDOFF.md`, then exports one folder for anyone: `START.md` (how to continue), a copy of `HANDOFF.md`, `conversation.md` (the whole chat as plain text: your messages, the replies and the helpers' reports, with one line per tool call), `files.txt` (every project file with its checksum and size) and, when they are small enough, `project.zip` (a copy of the files, without files named like secrets, such as `.env` or keys) and `repo.bundle` (the git history, only when no file in it is named like a secret). Keys, tokens and passwords of common shapes are masked in the text files; the copy and the history are raw, so share the folder only on purpose. It goes in `handover-export/` inside the project unless your profile names another place, and holds a `.gitignore` that keeps it out of the project's git history.
- **Saved as you go.** `/o`, `/op`, `/o1`, `/a` and `/i` run the same size check as they start. When the chat is large, they do the task first and then update `HANDOFF.md` without asking, so the file is ready if the chat stops. They may suggest a hand-over and give the prompt, but never hand over by themselves. After a save they stay quiet for the next 80k tokens or 20 hours, whichever comes first.
- **Where the file goes.** `HANDOFF.md` is written in the project's own folder; an existing one is updated, keeping your decisions word for word. It adds a line to `WORKLOG.md` if the project keeps one. If the folder is a git repository, the hand-over commits only these files, by path (never `git commit -a`), and commits nothing if other changes are already staged: it says so instead. The automatic save does this too. Work with no folder of its own gets a new folder, `<date>-<short name>`, in `handoffs/` under the current working folder, or where your profile says (the automatic save skips such work).
- **The prompt** starts with the mode command the chat began with (`/o`, `/op`, `/o1` or `/a`), or `/o-on` when sticky `/o` is on, then the chat's name with its number raised by one ("Notes 4" becomes "Notes 5"; the name comes from the first line you typed in the chat), for example `/o Notes 5.`; the next line asks the new chat to read `HANDOFF.md`. Claude Code runs a command only at the start of a message, so the new chat runs it on its first message.
- **The label (optional, off until you switch it on).** With it, you can see in the app's list which chat carries the work now: after a hand-over the new chat is titled "Notes 5, current", and the old one goes back to "Notes 4" and is archived. An archived chat can be opened again.
  - **Switch it** with `python3 -I "${CLAUDE_CONFIG_DIR:-$HOME/.claude}/skills/o/mode.py" label on` (or `label off`); the easy install also asks. It needs the sticky-mode hook (see "Sticky modes"); no sticky mode has to be on.
  - **Which chat:** only the one whose app id the old chat wrote into `HANDOFF.md` (the line "Handed over by"), never one found by its name. Without that line nothing is renamed or archived.
  - **When the old chat stays open:** the app archives a chat's finished side chats along with it, and can delete files in a git worktree for good. So Claude is told to leave the old chat open, and to say so, if it runs in a git worktree or if other chats were started from it. (The old chat checks this when it hands over; the new one looks again at your 20 latest chats.) It can't see a worktree among a chat's extra folders: if you work that way, keep the label off.
  - **Your permissions apply.** Claude Code may ask you before it archives a chat. If you or a permission check says no, Claude leaves the chat as it is and tells you. A chat that is still busy or open on your screen can't be archived either: the new chat tries again up to two times, then tells you. The app also refuses a pinned chat and one with unsaved edits. These are instructions to Claude, not a lock: look at the app's Archived list if you miss a chat.
  - **In the Claude desktop app only.** In a terminal the new chat just gets its plain name ("Notes 5"), because nothing there can rename or archive the old one. Not tested on Windows and macOS yet.
- **What stays out.** The hand-over file leaves out passwords, keys and personal data, and names where they are kept instead. Nothing is sent anywhere.

## /i: did I get what I asked for

`/i` checks finished work against what you asked for, not against what the builder says about it.

1. The chat lists your requirements, numbered and in your words: from this chat, your decisions in the project's `HANDOFF.md`, or a plan you approved. Never from the builder's notes or tests.
2. `skills/i/i.py` records the original and makes a clean test copy in the check's own folder, without the builder's view (git history, hand-over and work-log notes) and without folders that tools rebuild (`node_modules`, `.venv` and the like).
3. One tester with a fresh context, on a model other than the builder's (Sonnet if it was built on Opus, otherwise Opus), tries each item on the copy as you would.
4. The chat takes pictures where an item needs a look, reproduces every failure on a second clean copy, and proves that the original wasn't changed.
5. You get a scorecard, `scorecard.md` in the check's folder: one line per requirement, `works`, `doesn't` or `couldn't test`, each with its evidence.

It changes and fixes nothing. A live system (a running site or service, an installed app) is only looked at. Private material is only looked at too: no copy, no pictures, and no names kept in the check's record.

**Its settings,** all optional, as environment variables (set them where Claude Code starts, or in the `env` block of `settings.json`):

- `I_HOME`: the folder for the checks, by default `~/i-checks`. Each check gets a folder there with its record of the original, its test copies (removed at the end), pictures and scorecard.
- `I_CLOUD`: a synced folder, such as the one a cloud storage app keeps on your computer. `/i` then refuses that folder, any folder that holds it, and each of its top-level folders as a target: name the thing itself. No default.
- `I_MAX_MB` (2048) and `I_MAX_FILES` (50000): the largest test copy, in megabytes and in files. A copy is also refused when it would leave less than 5 GB of disk free.
- `I_PRIVATE`: a regular expression (case ignored) for private places, matched against a target's full path, for example `Finance|clients`. No folder name is private by itself: a project's `Sources` or `evidence` folder is ordinary unless your pattern matches it. Private means look only. `/i` also treats material as private when you or your profile say so.
- **Pictures** need Chromium or Chrome, found on your `PATH` as `chromium`, `chromium-browser` or `google-chrome` (the usual names on Linux). On Windows and macOS the browser is usually not on the `PATH` under those names, so items that need a look are marked `couldn't test`, unless it can be started under one of them from the `PATH` (for example through a small launcher you add). It runs headless, with a throwaway browser profile inside the check's folder, removed after each picture.

## What the scripts do

Each script runs on your computer, with the Python 3 you have, and sends nothing anywhere, with two exceptions: `skills/o/outside.py`, which exists to have another AI review your material, and a picture of a web page for `/i`, where the browser loads that page, as any visit would.

| Script | Run by | Reads | Writes |
|---|---|---|---|
| `skills/h/check.py` | `/o`, `/op`, `/o1`, `/a`, `/h`, `/hf`, `/hx` and `/i`, as they start; the sticky-mode hook, on each message that runs under a sticky mode | The current chat's own log in the `projects/` folder of your Claude folder: token counts and times, and the first message you typed (for the chat's name); whether the label is on | One small file per chat in the `h-state` folder of your Claude folder: how far it has read, and when a hand-over file was last saved |
| `skills/h/export.py` | `/hx` | The current chat's log and the project's folder, including its git history (with `git`, locally) | One new export folder (see "Hand-overs") |
| `skills/i/i.py` | `/i` | The thing being checked; with a picture, the page or file it shows | Only in its checks folder (`~/i-checks`, or `I_HOME`) |
| `skills/o/mode.py` | the sticky-mode hook and status line, if you set them up | Your message; the names of the folders in your skills folder (which commands exist); the chat's own log, its start (whether this is the chat's first message) and its end (for the cost note); with the label on, whether that log already holds a reply | One small file per chat in the `mode-state` folder of your Claude folder, and an empty file `label-on` there while the label is on; under a sticky mode it runs `check.py` (above) |
| `skills/o/outside.py` (with `outside_box.py`, `outside_check.py`, `outside_patterns.json`, and `outside_codex.py`, `outside_gemini.py` or `outside_grok.py`) | the reviewer letters of `/o` and `/op`; `/vc`, `/vg` and `/vx` | The copy made for the review, and the brief; for the AI you use, its program's sign-in (details in `OUTSIDE-REVIEWERS.md`) | The review beside that copy, in `/var/tmp`; the `outside-reviews` folder of your Claude folder: which AIs are on, limits, a log without your text, and a home folder for Gemini's program. **Sends** the brief and the files to that one company |

The size check's limits can be changed with environment variables: `H_DUE_TOKENS` (300000), `H_OLD_TOKENS` (120000) with `H_OLD_DAYS` (2), `H_RESAVE_TOKENS` (80000) and `H_RESAVE_HOURS` (20).

## Requirements

- **Claude Code:** in the terminal, the desktop app's Code tab, or an IDE extension.
- **For the models since version 5:** the helpers SOLVE and CHECK name Claude Opus 5.6 and BUILD names Claude Sonnet 5.6. Anthropic's documentation asks for Claude Code 2.1.354 or later with both (`claude update` upgrades the terminal version); on an Enterprise plan an admin must first allow them. Before 2.1.354, Claude Code also reads the short names `opus` and `sonnet`, which the commands use when they start a helper, as the 5.5 models. To keep a helper on another model, change the `model:` line in its file in `agents/`.
- **Models:** a plan with Opus, and with Fable for the hardest parts. `/o1` needs both. `/o`, `/op` and `/o1` stop and ask you to switch if the chat runs on Sonnet or Haiku. `/a`, `/s` and the hand-overs work on any model; `/i` gives its tester Opus or Sonnet. The quick outside reviews work on any model too.
- **Python 3.8 or newer, as `python3`,** for every command except `/s` and `/e`: they run `skills/h/check.py` as they start, and without a working `python3` they may not start at all. The sticky-mode hook can also use `python` or `py -3`. The scripts were tested on Linux. On Windows, see "Windows" below.
- **Shell:** the memory check `skills/o/capacity.sh` and the install check `install-check.sh` run with `sh`, on Linux, macOS, and Windows in Git Bash (which Claude Code uses on Windows). Where the memory check can't measure, it allows up to the helper limit. Where `flock` exists (Linux), `/o` uses it to keep test runs one at a time; elsewhere it runs them one after another.
- **For the outside reviewers only:** Linux, Python 3.11 or newer, `bubblewrap` and `libseccomp`, and each AI's own program and account (see `OUTSIDE-REVIEWERS.md`). On Windows and macOS they say that they need Linux, and everything else works.
- **Optional:** `git`, for `/hx` to include a project's history; Chromium or Chrome, for the pictures of `/i`.

## Windows

- **No outside reviewers:** `/vc`, `/vg`, `/vx` and the reviewer letters need Linux.
- **Git Bash.** Claude Code on Windows runs its shell commands, hooks and status line in Git Bash, so the commands' scripts start from there.
- **`python3` must start a real Python 3** in Git Bash. "Python was not found" or a Microsoft Store message means `python3` is only Windows' placeholder. The sure fix is to install Python 3 yourself, from the Microsoft Store (it provides `python3`) or from python.org, and to check that `python3` then starts it. If `py -3` or `python` already works, the easy install can instead add a two-line `python3` launcher in `$HOME/bin` that starts it, only if `$HOME/bin` is on your `PATH`, and only if you say yes.
- **Pictures for `/i`** need Chrome or Chromium under one of the names above on the `PATH` that Git Bash sees, which a normal install doesn't give; otherwise items that need a look are marked `couldn't test`.

## Install or update

**The easy way, for a new install and for an update of an older version:**

1. Download this repository: **Code → Download ZIP** on its GitHub page, then unzip it; or `git clone https://github.com/VectoriumApps/claude-orchestrator.git`.
2. Open Claude Code in that folder (the one that holds `INSTALL-WITH-CLAUDE.md`).
3. Type: `Install claude-orchestrator by following INSTALL-WITH-CLAUDE.md`

Claude checks the files and your Python, shows what it will add or replace, backs up every file it replaces, keeps your own `profile.md` and any other file of yours, and asks before it changes anything.

**By hand,** for a new install (for an update, the easy way is safer: it backs up what it replaces and keeps your changes). These commands use `~/.claude`; if you set `CLAUDE_CONFIG_DIR`, use that folder instead, here and below. Check first that you don't already have skills named `o`, `op`, `o1`, `a`, `a-medium`, `a-high`, `a-xhigh`, `a-max`, `s`, `o-on`, `o-off`, `a-on`, `a-off`, `e`, `h`, `hf`, `hx`, `i`, `vc`, `vg` or `vx`, or agents named `cl-find`, `cl-read`, `cl-build`, `cl-solve`, `cl-deep` or `cl-check`: copying overwrites them, so back up any you have. Copying keeps a `profile.md` you already have in `skills/o`, because this package has none. Check also that `python3 --version` shows Python 3.8 or newer (see "Requirements").

macOS or Linux, from the downloaded folder:

```bash
mkdir -p ~/.claude/skills ~/.claude/agents && cp -R skills/* ~/.claude/skills/ && cp agents/*.md ~/.claude/agents/
```

Windows, in PowerShell, from the same folder:

```powershell
New-Item -ItemType Directory -Force "$env:USERPROFILE\.claude\skills", "$env:USERPROFILE\.claude\agents" | Out-Null
Copy-Item -Recurse -Force skills\* "$env:USERPROFILE\.claude\skills\"
Copy-Item -Force agents\*.md "$env:USERPROFILE\.claude\agents\"
```

The sticky modes also need the hook: see "Sticky modes" above. The outside reviewers have a set-up of their own: `OUTSIDE-REVIEWERS.md`. Then start a new chat. Skills and agents load when a chat starts.

## First test

In a new chat on Opus:

1. `/a What is 17 × 23?` should answer directly, with a routing line.
2. `/o Write a small Python function that checks whether a year is a leap year, with tests.` should do the work itself, usually with one review (CHECK on Sonnet), and end with a routing line.
3. `/h` should say that a hand-over doesn't pay yet, with the chat's size and age. If it shows an error about Python instead, see "Requirements" and "Windows".

## Optional settings

- **More helpers at once.** Claude Code limits how many helpers run at the same time. To allow up to 5, add this to `settings.json` in your Claude folder (`~/.claude`, or `CLAUDE_CONFIG_DIR` if you set it; merge it into an existing `env` block if you have one):

  ```json
  { "env": { "CLAUDE_CODE_MAX_CONCURRENT_SUBAGENTS": "5" } }
  ```

  `/o` launches 3 or more helpers at once only after the memory check, and that check uses the same setting as its upper limit.

- **Your own rules.** `/o`, `/op`, `/o1`, `/a` and `/i` first read `skills/o/profile.md` in your Claude folder, if it exists, and its rules win where they differ. The hand-overs read it too, for where hand-over files and exports go and what may not be exported. No install creates it. `skills/o/profile.example.md` shows example rules to copy from; no command reads that file.

## Cost tips

- **Start on Opus.** In the author's tests (a small set of tasks), Opus as the main chat matched Fable's results at about a third of the cost. Switch to Fable for unusually hard work.
- **Expect /o to cost more than a plain chat** on code and documents (13–95% more in the author's tests): that is mostly the one review, which in those tests caught a real crash and a false claim. A review by Fable costs more than one by Sonnet; `/o` keeps it to the parts that need it. On big reading jobs it can cost less, because it reduces the material with a script first.
- **/a costs a little more than a plain chat** (about 10% in the author's tests), for judging the task first.
- **Hand long chats over.** Every step of a chat re-reads all of it, so each step of a very long chat costs many times what it costs in a fresh one. A hand-over itself costs about as much as 50k tokens of work, so `/h` hands over only when enough work is left.

## Uninstall

This deletes the twenty-one skill folders with everything in them, including your own `profile.md` and any file you added there: copy what you want to keep first. If you set `CLAUDE_CONFIG_DIR`, use that folder instead of `~/.claude`. If you set up the sticky modes, first remove the hook entry and the status line that name `skills/o/mode.py` from `settings.json` (otherwise the hook only does nothing).

macOS or Linux:

```bash
rm -rf ~/.claude/skills/{o,op,o1,a,a-medium,a-high,a-xhigh,a-max,s,o-on,o-off,a-on,a-off,e,h,hf,hx,i,vc,vg,vx}; rm -f ~/.claude/agents/cl-{find,read,build,solve,deep,check}.md
```

Windows, in PowerShell:

```powershell
"o","op","o1","a","a-medium","a-high","a-xhigh","a-max","s","o-on","o-off","a-on","a-off","e","h","hf","hx","i","vc","vg","vx" | ForEach-Object { Remove-Item -Recurse -Force -ErrorAction SilentlyContinue "$env:USERPROFILE\.claude\skills\$_" }
"find","read","build","solve","deep","check" | ForEach-Object { Remove-Item -Force -ErrorAction SilentlyContinue "$env:USERPROFILE\.claude\agents\cl-$_.md" }
```

What the commands kept can go too, when you no longer want it:

- the `mode-state` and `h-state` folders in your Claude folder (the scripts' small files per chat), and the `backups/claude-orchestrator-*` folders that the easy install made;
- the `outside-reviews` folder in your Claude folder, if you used the outside reviewers (that also removes the sign-in Gemini's reviews used); the other companies' programs and their sign-ins stay until you remove them yourself;
- the checks folder of `/i` (`~/i-checks`, or `I_HOME`), with its records, pictures and scorecards;
- the `python3` launcher in `$HOME/bin`, if the easy install made one for you, and `$HOME/bin` itself if the install made that folder and it is empty now;
- the setting `CLAUDE_CODE_MAX_CONCURRENT_SUBAGENTS` in the `env` block of `settings.json`, if you or the easy install set it for these commands (see "Optional settings").

The hand-over files (`HANDOFF.md`, the `handoffs/` folders) and the `handover-export/` folders are your work: they stay where they are until you delete them.

## What is here

- `skills/`: the commands, one folder each (`o` is /o; `capacity.sh` is its memory check; `mode.py` runs the sticky modes and the label; `profile.example.md` the template for your rules; `reviewers.md` and the `outside` scripts are the outside reviewers). `h` holds /h with the hand-over steps (`handover.md`, `export.md`) and two scripts: `check.py`, the size check, and `export.py`, the export of /hx. `hf` and `hx` use them. `i` holds /i and its script `i.py`. `vc`, `vg` and `vx` are the quick outside reviews.
- `agents/`: the six helpers.
- `INSTALL-WITH-CLAUDE.md`: install and update steps written for Claude to follow.
- `OUTSIDE-REVIEWERS.md`: the guide to the outside reviewers.
- `install-check.sh`: the read-only check the easy install runs.
- `MANIFEST.sha256`: a checksum for every other file. It shows that a download is complete and unchanged since it was made, not who made it: download only from this repository's page. `versions/1.sha256` to `versions/7.sha256`: the checksums of the installed files of versions 1 to 7, so an update can tell an unchanged old file from one you changed.
- `diagrams/`: four pictures of how the commands work, for reference (not installed; see its `README.md`).
- `CHANGELOG.md`, `VERSION`, `LICENSE`, and `.gitattributes` (keeps line endings unchanged in a clone) and `.gitignore`.
