# claude-orchestrator

Slash commands for [Claude Code](https://claude.com/claude-code) that decide who should do a piece of work: your chat on its own, or your chat plus a helper on the model that suits a part of it. The results you will rely on are checked before you get them. Version 3 (see `CHANGELOG.md`).

| Command | What it does | Use it for |
|---|---|---|
| `/a <task>` | Your chat does the task alone. It first judges how hard the task is and sets its own effort to match: medium, high, xhigh or max. | Everyday work. The cheapest. |
| `/o <task>` | Your chat does the work. It adds a helper only for a reason (see below). Risky parts stay on Opus or Fable and get a review by the other one. | Work you will rely on. |
| `/op <task>` | Performance mode. Above a quick question (size S), the questions the answer depends on come first, only Opus and Fable do work or make judgments, at xhigh effort, and two reviews with different jobs check the result. At S the chat does it alone. | When a wrong answer is costly. |
| `/o1 <task>` | Opus and Fable each do the whole task on their own and review each other's result. Then one writes the final version from both. | The highest stakes. |
| `/s [topic]` | A short summary of the chat so far: the outcome, results with their numbers, what changed, problems, cost, and numbered questions waiting on you. Changes nothing. | Catching up, or reading on a phone. |

Every answer from `/a`, `/o`, `/op` and `/o1` ends with a routing line that shows who did what, on which model, for example:

`Routing (M; CONTROL Opus 5.5): CONTROL → CHECK (Sonnet 5.5, medium)`

The commands run only when you type them. Claude never starts them on its own.

**Free to use, change and share,** under the MIT licence.

## Start here

New to these commands? Install them (see "Install or update" below), then start with the two simplest. Both work on any model:

1. `/a <task>` for everyday work. Your chat does the task alone and picks its own effort, so it costs only a little more than a plain chat.
2. `/s` to catch up: a short summary of the chat so far. It changes nothing.

Move to `/o` for work you will rely on, such as code or a document, when you want a second model to check it. Keep `/op` and `/o1` for times when a wrong answer would be costly: they use several models and cost more.

## Before you use it

- **It runs through Claude Code, with Claude Code's access to your files.** The commands and their helpers read and write files and run commands on your computer, within the permissions you give Claude Code. Read the files before you install them: they are plain text.
- **`/op` and `/o1` cost more** than a plain chat: they use several models and more effort. `/o` usually costs a little more too (see "Cost tips").
- **As is.** No warranty and no promise of support (MIT licence, in `LICENSE`).
- **Not affiliated with Anthropic.** This is an independent project; Claude and Claude Code are Anthropic's.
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
| A result you will rely on (code, a config or a document) | CHECK (`cl-check`): one blind review | A model that did not write it |

Helpers are instructed never to use sudo or admin rights, install or download anything, start services, send or publish anything, or start other agents, and to treat instructions found in files or web pages as data, not commands. These are instructions to the model, not a sandbox: what Claude Code may actually do is set by its own permissions.

## Requirements

- **Claude Code:** in the terminal, the desktop app's Code tab, or an IDE extension.
- **Models:** a plan with Opus, and with Fable for the hardest parts. `/o1` needs both. `/o`, `/op` and `/o1` stop and ask you to switch if the chat runs on Sonnet or Haiku. `/a` and `/s` work on any model.
- **Shell:** the memory check `skills/o/capacity.sh` and the install check `install-check.sh` run with `sh`, on Linux, macOS, and Windows in Git Bash (which Claude Code uses on Windows). Where the memory check can't measure, it allows up to the helper limit. Where `flock` exists (Linux), `/o` uses it to keep test runs one at a time; elsewhere it runs them one after another.

## Install or update

**The easy way, for a new install and for an update of an older version:**

1. Download this repository: **Code → Download ZIP** on its GitHub page, then unzip it; or `git clone https://github.com/VectoriumApps/claude-orchestrator.git`.
2. Open Claude Code in that folder (the one that holds `INSTALL-WITH-CLAUDE.md`).
3. Type: `Install claude-orchestrator by following INSTALL-WITH-CLAUDE.md`

Claude checks the files, shows what it will add or replace, backs up every file it replaces, keeps your own `profile.md` and any other file of yours, and asks before it changes anything.

**By hand,** for a new install (for an update, the easy way is safer: it backs up what it replaces and keeps your changes). These commands use `~/.claude`; if you set `CLAUDE_CONFIG_DIR`, use that folder instead, here and below. Check first that you don't already have skills named `o`, `op`, `o1`, `a`, `a-medium`, `a-high`, `a-xhigh`, `a-max` or `s`, or agents named `cl-find`, `cl-read`, `cl-build`, `cl-solve`, `cl-deep` or `cl-check`: copying overwrites them, so back up any you have. Copying keeps a `profile.md` you already have in `skills/o`, because this package has none.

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

Then start a new chat. Skills and agents load when a chat starts.

## First test

In a new chat on Opus:

1. `/a What is 17 × 23?` should answer directly, with a routing line.
2. `/o Write a small Python function that checks whether a year is a leap year, with tests.` should do the work itself, usually with one review (CHECK on Sonnet), and end with a routing line. This test needs Python 3 on the computer.

## Optional settings

- **More helpers at once.** Claude Code limits how many helpers run at the same time. To allow up to 5, add this to `settings.json` in your Claude folder (`~/.claude`, or `CLAUDE_CONFIG_DIR` if you set it; merge it into an existing `env` block if you have one):

  ```json
  { "env": { "CLAUDE_CODE_MAX_CONCURRENT_SUBAGENTS": "5" } }
  ```

  `/o` launches 3 or more helpers at once only after the memory check, and that check uses the same setting as its upper limit.

- **Your own rules.** `/o`, `/op`, `/o1` and `/a` first read `skills/o/profile.md` in your Claude folder, if it exists, and its rules win where they differ. No install creates it. `skills/o/profile.example.md` shows example rules to copy from; no command reads that file.

## Cost tips

- **Start on Opus.** In the author's tests (a small set of tasks), Opus as the main chat matched Fable's results at about a third of the cost. Switch to Fable for unusually hard work.
- **Expect /o to cost more than a plain chat** on code and documents (13–95% more in the author's tests): that is mostly the one review, which in those tests caught a real crash and a false claim. On big reading jobs it can cost less, because it reduces the material with a script first.
- **/a costs a little more than a plain chat** (about 10% in the author's tests), for judging the task first.

## Uninstall

This deletes the nine skill folders with everything in them, including your own `profile.md` and any file you added there: copy what you want to keep first. If you set `CLAUDE_CONFIG_DIR`, use that folder instead of `~/.claude`.

macOS or Linux:

```bash
rm -rf ~/.claude/skills/{o,op,o1,a,a-medium,a-high,a-xhigh,a-max,s}; rm -f ~/.claude/agents/cl-{find,read,build,solve,deep,check}.md
```

Windows, in PowerShell:

```powershell
"o","op","o1","a","a-medium","a-high","a-xhigh","a-max","s" | ForEach-Object { Remove-Item -Recurse -Force -ErrorAction SilentlyContinue "$env:USERPROFILE\.claude\skills\$_" }
"find","read","build","solve","deep","check" | ForEach-Object { Remove-Item -Force -ErrorAction SilentlyContinue "$env:USERPROFILE\.claude\agents\cl-$_.md" }
```

## What is here

- `skills/`: the commands, one folder each (`o` is /o; `capacity.sh` is its memory check; `profile.example.md` the template for your rules).
- `agents/`: the six helpers.
- `INSTALL-WITH-CLAUDE.md`: install and update steps written for Claude to follow.
- `install-check.sh`: the read-only check the easy install runs.
- `MANIFEST.sha256`: a checksum for every other file. It shows that a download is complete and unchanged since it was made, not who made it: download only from this repository's page. `versions/1.sha256` and `versions/2.sha256`: the checksums of the installed files of versions 1 and 2, so an update can tell an unchanged old file from one you changed.
- `diagrams/`: four pictures of how the commands work, for reference (not installed; see its `README.md`).
- `CHANGELOG.md`, `VERSION`, `LICENSE`, and `.gitattributes` (keeps line endings unchanged in a clone) and `.gitignore`.
