# Outside reviewers: Codex, Gemini and Grok

Optional, and Linux only. With this set up, another company's AI can review a result before you rely on it: a reader that didn't write it and doesn't share the writer's blind spots. You use your own account with each company, and you can set up one, two or all three.

| You type | What happens |
|---|---|
| `/o cx <task>` | `/o` does the task as always, and Codex and Grok each review the result. The letters: **c** Codex (OpenAI), **g** Gemini (Google), **x** Grok (xAI, which its own documentation now calls SpaceXSI), in any order. `/op` takes them too. They work only right after `/o` or `/op`. |
| `/vc`, `/vg`, `/vx` | One quick review by Codex, Gemini or Grok of the chat's last result, or of a file or folder you name (`/vg src/parser.py`). |
| `/o cgx` | The letters alone: all three review the chat's last result. |

Claude checks every finding itself before it tells you about it or fixes anything. Nobody but you starts a review: without the letters or one of these commands, no other AI is called.

## Before you switch one on

- **What leaves your computer.** The files under review and a brief that Claude writes go to that one company, on your account and under its terms. The brief holds what the reviewer needs from your chat: what you asked for, in your words, and with `/op` its fact sheet (what you said and what Claude assumes about your goal). Your other files, the rest of the chat and your Claude settings stay here. What is sent can't be called back.
- **What the companies may do with it** depends on your account's settings, so look at them first:
  - **Google (Gemini):** while "Enable Telemetry" is on in its Antigravity program, Google may use the content to improve its products and AI, and its staff may read it. You switch that use off in the program with `/config`; the choice is saved with your account. Google still uses the content then, to provide the service and keep it safe, and its terms don't say that nobody there can read it ([the terms](https://antigravity.google/terms)).
  - **OpenAI (Codex):** on a personal plan, training on your content is on until you switch it off: in ChatGPT, **Settings > Data controls > Improve the model for everyone**. It covers Codex too ([OpenAI's page](https://help.openai.com/en/articles/7730893-data-controls-in-chatgpt)).
  - **xAI (Grok; its help pages now call the company SpaceXSI):** start `grok` and type `/privacy`: it shows and changes what xAI keeps of your use of this program.
- **Don't send** passwords, keys, other people's personal data, or a client's or employer's files you aren't free to share. Before anything goes out, `skills/o/outside_check.py` looks for keys, tokens, passwords, email addresses, and phone, card and US Social Security numbers, and refuses the review if it finds any. That is a net, not a guarantee: it doesn't recognize names, addresses, health details or other account numbers.
- **What it costs.** A review uses your plan's own allowance, like any other use of that AI. The runner never buys credits and never uses an API key. When a company says a limit is reached, the runner notes the time and doesn't ask again before it.
- **Their rules are yours to follow.** OpenAI doesn't allow using its AI's output to develop models that compete with it ([its terms](https://openai.com/policies/terms-of-use/)), and Google doesn't allow using its AI's output to develop AI models or related technology ([its terms](https://policies.google.com/terms)). xAI has terms of its own. Read them if you build AI.
- **Not affiliated** with OpenAI, Google, xAI or Anthropic. This package contains none of their programs: you install each one from its maker.

## What you need

- **Linux,** with `bubblewrap` and `libseccomp` (the sandbox) and **Python 3.11 or newer** as `python3`. The rest of the package needs only Python 3.8. WSL has not been tested; Windows and macOS don't work.
  - With apt (Ubuntu and similar): `sudo apt install bubblewrap libseccomp2 openssl`
  - With dnf (Fedora and similar): `sudo dnf install bubblewrap libseccomp openssl`
  - With pacman (Arch and similar): `sudo pacman -S bubblewrap libseccomp openssl`
- `openssl` is needed for Gemini only: the runner uses it to test Google's program on your computer, without the internet.
- **For each AI you want,** its program and your own account. The addresses are the makers' own pages, as of December 2026:

| AI | Its program | Sign in (you do this yourself, in a terminal) |
|---|---|---|
| Codex | OpenAI's Codex CLI: https://learn.chatgpt.com/docs/codex/cli | `codex login`, with a ChatGPT plan that includes Codex |
| Gemini | Google's Antigravity command `agy`: https://antigravity.google/docs/getting-started?tab=cli | `python3 ~/.claude/skills/o/outside.py login gemini` (reviews have a sign-in of their own, apart from the one you use `agy` with) |
| Grok | xAI's Grok CLI: https://docs.grok.com/build/overview | `grok login`, with a plan that includes it |

## Set it up

1. Install or update this package (see `README.md`), and the programs above.
2. Sign in to each AI you want, as in the table.
3. In a new chat, type `/vc` (or `/vg`, `/vx`) after some small task. Claude says what will be sent and to whom, and asks whether to switch that AI on. After your yes it does its first review.

To see how things stand at any time (this sends nothing for review):

```bash
python3 -I ~/.claude/skills/o/outside.py status cgx
```

Each AI answers `ready`, or says what is missing. If you set `CLAUDE_CONFIG_DIR`, use that folder instead of `~/.claude`.

## What each AI can see and do

Every review runs in a sandbox: an empty environment, none of your other files, and nothing on your computer that it could change, except the folder where the AI's own program keeps its sign-in (Gemini and Grok). The program needs the internet to reach its company, so the sandbox doesn't cut off the network: the program itself could also reach services on your computer or your home network. The AI has no tool that could.

- **Codex** gets the files as text in the message. Its tools (running commands, reading files, web search and so on) are switched off. A few can't be: a review in which one of those starts is stopped and thrown away. Of your files its program can reach only its sign-in, read-only.
- **Gemini** gets the files as text in the message too, and no tools that could do anything (only a list of background tasks, always empty, can't be switched off); a review in which another one starts is thrown away. Its program works in a home folder of its own.
- **Grok** gets the files inside the message too, and its file tools are taken away for the review, so nothing in the files can make it open anything on your computer, its sign-in included. Its program itself can read and write your `~/.grok` folder (under its real path, which usually holds your user name), because it keeps and renews its sign-in there. For the review, the folders in it (earlier sessions, memory, plugins, hooks, logs) are covered by empty ones and your `config.toml` by the review's own settings, so they neither take part nor get sent. Files with rules for the program, such as `requirements.toml` or `managed_config.toml` of a company, stay in force.

**Reports are checked too.** If a report holds something that looks like a key or a password, the runner hides it and warns, before Claude reads the report.

**Your sign-ins stay where they are.** Each company's own program uses its own sign-in; none is copied, stored elsewhere or sent to anyone but that company. For Codex the runner looks into the sign-in file for its type and two dates, because a review can't renew a sign-in that runs out halfway. It shows and keeps none of it.

**New versions.** These programs change often. Before a review, the runner tests what it depends on without sending your material: for Codex, which tools are left switched on; for Gemini, once per version, a complete practice review against a stand-in for Google on your own computer (about 20 seconds). If one of these two behaves differently, the review doesn't start and the line says why. Grok's program has no such test: it always runs with the same fixed settings inside this package's sandbox, and the result line says so when Grok's own second sandbox wasn't confirmed.

## What it keeps on your computer

One folder, `outside-reviews`, in your Claude folder, which only you can open: which AIs are switched on, recorded limits, a log of the reviews (time, AI, size, outcome; none of your text), and Gemini's home folder with its sign-in. You can add `private-words.txt` there: words that must never go out, one per line, found as whole words in capitals or not (a review that holds one is refused, without exceptions), such as a client's name or a project's code name. Each review works in a folder of its own, `/var/tmp/outside-review.…`, which only you can open; Claude removes it when the review is done. If a chat stops halfway, that folder can stay behind: delete it. What the runner itself leaves when it is killed (`outside-run.…`, `outside-box.…`) goes with a later review.

## Switch off or remove

- **One AI:** `python3 -I ~/.claude/skills/o/outside.py off codex` (or `gemini`, `grok`).
- **Everything:** delete the `outside-reviews` folder in your Claude folder. That also removes Gemini's sign-in for reviews from this computer; to end it at Google too, remove its access in your Google account's security settings. Uninstall the companies' programs the way you installed them, and sign out with their own commands.

## If something doesn't work

Type the command again, for example `/vg`: Claude says why that AI isn't ready and what to do. The status line above gives the same reasons. Common cases:

- **"signed out":** sign in again with the command in the table.
- **The sandbox can't start on Ubuntu 23.10 or newer:** Ubuntu limits what `bwrap` may do. Its documentation shows how to allow it for this one program; don't switch the protection off for the whole system.
- **In a container:** most containers don't allow a sandbox inside them. Use Claude Code outside the container for these reviews.
- **Codex uses your system's keyring, or an API key:** reviews need the sign-in of a ChatGPT plan in Codex's own file (`cli_auth_credentials_store = "file"` in Codex's settings, then `codex login`).
- **Grok through a company sign-in or a custom model address** isn't supported.
