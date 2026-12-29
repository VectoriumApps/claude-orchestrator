#!/usr/bin/env python3
"""Sticky modes for claude-orchestrator: /o-on, /o-off, /a-on and /a-off.

/o and /a normally cover only the message they are typed with. /o-on (or "/o on") keeps /o on for every later
message of the chat until /o-off ("/o off"); /a-on and /a-off do the same for /a. Only one mode sticks at a time.
A message that starts with its own command (/op, /o1, /a, /s, ...) runs that command, and the sticky mode resumes
with the next message. A command typed at the end of a message doesn't run (Claude Code runs a command only at the
very start of a message), so that message runs under the sticky mode. A hand-over (/h, /hf) carries sticky /o into
the new chat (its prompt starts with /o-on); sticky /a is not carried.

/e leaves one message out of the sticky mode: at the message's start ("/e what is this") or as its last word ("what is
this /e"), the hook says to handle that message as an ordinary one; the mode stays on for the next message.

  mode.py hook                      UserPromptSubmit hook: reads the hook's JSON on stdin, applies a switch the
                                    message asks for, and prints the note for the chat
  mode.py statusline                status line: reads its JSON on stdin and prints "/o on", "/a on" or nothing
  mode.py get CHAT_ID               prints o, a or nothing
  mode.py set o|a CHAT_ID           turns sticky /o or /a on by hand (the other one goes off); prints the new state
  mode.py off o|a|any CHAT_ID       turns it off by hand (o or a: only that one); prints the new state
  mode.py label [on|off]            the label of the current chat (below), for all chats: switches it, or prints its state

Who switches: the hook, which runs on every message the user sends. A message that starts with a switch command
(/o-on, /o-off, /a-on, /a-off, "/o on", "/o off", "/a on", "/a off", lower case) switches, and the command's skill
then reports the hook's note. A switch that ends the user's typed text, on its own last line or after text on that
line ("fix the login page /o-on"), switches too, in any case (never inside a paste); so does, in the chat's first
message only, a line "/o-on" anywhere, also in a paste. A hand-over prompt starts with /o-on: as a chat's first
message (typed, pasted, or given to a new chat by a tool) it also gets the full note that hands the message to /o, so
the new chat works even where the client didn't run /o-on as a skill; a chat's first message that starts with /o,
/op, /o1 or /a gets a short note naming that command's skill file, for the same reason. Messages that aren't the
user's (a helper's report, a system note: they come wrapped in a tag such as <task-notification>) get no note and
never switch anything.

The label, off until the user switches it on ("mode.py label on"): when a chat's first message is a hand-over prompt, the
hook titles that chat with its name and ", current" ("Website 5, current"), and its note has the new chat take the label
off the chat that handed over and archive it, found by the app id in HANDOFF.md's line "Handed over by" and never by its
name. Only the Claude desktop app has the tools for that; anywhere else the hook gives the chat its plain name, because
nothing there could take the label off again, and leaves a name the user gave the chat as it is.

What else it reads and runs: the names of the folders in the skills folder (which commands exist), the start of the
chat's transcript (whether a message is the chat's first) and its end (the cold-resume note below); and under a
sticky mode, on each message it hands to /o or /a, the hand-over check h/check.py, which reads the chat's transcript
and writes its own small file in the Claude folder's h-state folder. With the label on, it reads the chat's name from its
first message with that script's own rule, whether the chat already holds a reply (from its transcript), and the
variable CLAUDE_CODE_ENTRYPOINT (is this the desktop app).

State: one small file per chat, mode-state/<chat id>.json in the Claude folder ($CLAUDE_CONFIG_DIR if it is set,
otherwise ~/.claude), holding only the mode and when it was set; and, while the label is on, an empty file there named
label-on. MODE_STATE_DIR names another folder (tests). Under a
sticky mode the note also carries the hand-over check's line (h/check.py in the skills folder; H_CHECK names another
script, for tests), so the chat still saves its hand-over file when it grows large. The hook and the status line
never fail loudly: any error prints nothing, exit 0. Nothing is sent anywhere.

Cold-resume note: with or without a sticky mode, when the user's message reaches a chat that holds at least 200k
tokens and whose last request is more than 55 minutes old (the prompt cache has expired, so the whole chat is written
again at the cache-write price), the hook adds a note: if the message starts a new topic, the reply begins with one
plain line saying so and that a new chat is cheaper for new work; an answer to the chat's own questions or a
continuation gets no such line; a switch or a hand-over command (/h, /hf, /hx) gets no note at all. It never blocks.
MODE_COLD_TOKENS and MODE_COLD_MIN change the two limits.
"""
import contextlib
import importlib.util
import io
import json
import os
import re
import subprocess
import sys
import time
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
SKILLS = os.path.dirname(HERE)
CONFIG = os.environ.get("CLAUDE_CONFIG_DIR") or os.path.join(os.path.expanduser("~"), ".claude")
STATE = os.environ.get("MODE_STATE_DIR") or os.path.join(CONFIG, "mode-state")
H_CHECK = os.environ.get("H_CHECK") or os.path.join(SKILLS, "h", "check.py")   # the hand-over check
SID = re.compile(r"[0-9a-f][0-9a-f-]{7,63}")                       # used with fullmatch: no newline, no other character
MODES = {"o": "/o", "a": "/a"}
SWITCHES = {"o-on", "o-off", "a-on", "a-off"}
EXEMPT = "e"                                                         # /e: this one message without the sticky mode
EXEMPT_LEAD = re.compile(r"/e(?=\s|$)", re.I)                         # /e at the start of what the user typed
EXEMPT_END = re.compile(r"(?:^|\s)/e[.!]?$", re.I)                    # its last word; "/e?" is a question about /e
LEAD_MODES = ("o", "op", "o1", "a")                                 # mode commands a hand-over prompt can start with
CARRY = re.compile(r"/o[ -]+on[.!]?", re.I)                        # a hand-over prompt's mode line (fullmatch)
SWITCH_LINE = re.compile(r"/(o|a)[ -]+(on|off)[.!]?", re.I)         # a last line that is only a switch (fullmatch)
SWITCH_END = re.compile(r"\S.*\s/(o|a)-(on|off)[.!]?", re.I)        # a switch ending a line of text (fullmatch)
TAG = re.compile(r"<([\w-]+)")
USER_TAGS = {"pasted_content", "command-message", "command-name", "command-args"}   # the user's own text, wrapped
SYSTEM_TAGS = {"task-notification", "system-reminder", "agent-message", "cross-session-message", "side-sessions-event",
               "ci-monitor-event", "webhook-payload", "teammate-message", "child-session-event", "bash-input",
               "bash-stdout", "bash-stderr", "local-command-stdout", "local-command-stderr", "local-command-caveat",
               "user-prompt-submit-hook", "wake", "event"}
SYSTEM_SUFFIXES = ("-notification", "-event", "-message", "-reminder", "-payload")
PASTE_LINE = re.compile(r"</?pasted_content\b[^>]*>")
# the hand-over prompt of h/handover.md: a name, then "Read <absolute path>HANDOFF.md and continue", on the next line or the same
# one; the path starts with "/", a Windows drive ("C:\", "C:/") or a network share ("\\server")
# a hand-over's first message; every run of blanks is bounded, so a long message can't slow the hook down
HANDOVER_READ = re.compile(r"\A(?:/\S{1,40}\s{1,40})?[^\n]{1,60}?\s{1,40}Read\s{1,9}[\"'`]?(?:/|[A-Za-z]:[\\/]|\\\\)"
                           r"[^\n]{0,1000}?HANDOFF\.md[\"'`]? and continue\b")
# a chat that another one opened (/hf in the desktop app): the app puts background text before the prompt, a note after it
BRIEF = re.compile(r"\ABackground \(from the session that started this one\):\n.*?\n\nTask:\n(.*?)"
                   r"(?:\n\nShared notes folder for this group of sessions\b.*)?\Z", re.S)
IDE_TAGS = re.compile(r"\A(?:\s*<(ide_[a-z_]+)>.*?</\1>)+\s*", re.S)   # an IDE puts the open file or the selection before the message
LABEL = ", current"                                                  # in the app's title only; h/check.py keeps it out of the name


def env_num(name, default):
    try:
        return float(os.environ.get(name) or default)
    except ValueError:                                               # a bad value must not take the hook down
        return default


COLD_TOKENS = env_num("MODE_COLD_TOKENS", 200000)                    # a chat this big or bigger ...
COLD_MIN = env_num("MODE_COLD_MIN", 55)                              # ... whose last request is older than this (minutes)
HANDOVERS = {"h", "hf", "hx"}                                       # commands that already hand over the chat
COLD_TAIL = 4 * 1024 * 1024                                          # bytes read from the end of the transcript
# Claude Code's bundled skills, which reach the chat but aren't folders in the skills folder (its local commands, such
# as clear or model, never reach the chat). Any other command the hook doesn't know is covered by the note's "that
# command wins" sentence.
BUILTIN = {"loop", "schedule", "simplify", "code-review", "review", "init", "security-review", "run", "ship", "steward",
           "ultrareview", "fewer-permission-prompts", "update-config", "keybindings-help", "claude-api",
           "workflow-authoring", "plugin-authoring", "batch", "debug", "insights"}


def path(sid):
    return os.path.join(STATE, sid + ".json")


def valid(sid):
    return isinstance(sid, str) and SID.fullmatch(sid) is not None


def get(sid):
    if not valid(sid):
        return None
    try:
        with open(path(sid), encoding="utf-8") as f:
            m = json.load(f).get("mode")
        return m if isinstance(m, str) and m in MODES else None
    except (OSError, ValueError, AttributeError):
        return None


def put(sid, mode):
    if not valid(sid):
        raise ValueError("not a chat id")
    if mode is None:
        try:
            os.remove(path(sid))
        except FileNotFoundError:
            pass
        return
    os.makedirs(STATE, mode=0o700, exist_ok=True)
    tmp = path(sid) + ".tmp%d" % os.getpid()
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump({"mode": mode, "since": time.strftime("%Y-%m-%d %H:%M")}, f)
    os.replace(tmp, path(sid))


def describe(sid):
    m = get(sid)
    return f"sticky {MODES[m]} on" if m else "no sticky mode"


def label_file():
    return os.path.join(STATE, "label-on")                           # no chat id: it can't meet a chat's own file


def label_on():
    return os.path.isfile(label_file())


def set_label(on):
    if on:
        os.makedirs(STATE, mode=0o700, exist_ok=True)
        with open(label_file(), "w", encoding="utf-8"):
            pass
    else:
        with contextlib.suppress(FileNotFoundError):
            os.remove(label_file())


def desktop_app():
    """True in a chat of the Claude desktop app, the only place with tools that rename and archive another chat."""
    return os.environ.get("CLAUDE_CODE_ENTRYPOINT", "").startswith("claude-desktop")


def switch(sid, mode, on):
    """Apply a switch; returns the line to show."""
    now = get(sid)
    if on:
        put(sid, mode)
        was = f" (sticky {MODES[now]} is off now)" if now and now != mode else ""
        return f"sticky {MODES[mode]} on for this chat until {MODES[mode]}-off{was}"
    if now == mode:
        put(sid, None)
        return f"sticky {MODES[mode]} off for this chat"
    return f"sticky {MODES[mode]} was not on; {describe(sid)}"


def skill_names():
    """The commands installed as skills (folder names with a SKILL.md), plus /o."""
    names = {"o"}
    try:
        for d in os.listdir(SKILLS):
            if os.path.isfile(os.path.join(SKILLS, d, "SKILL.md")):
                names.add(d)
    except OSError:
        pass
    return names


def user_text(prompt):
    """The message without the lines Claude Code wraps a paste in."""
    return "\n".join(l for l in prompt.splitlines() if not PASTE_LINE.fullmatch(l.strip())).strip()


def typed_text(prompt):
    """What the user typed: the message without its pastes (the lines between the paste tags)."""
    out, inside = [], False
    for l in prompt.splitlines():
        t = l.strip()
        if PASTE_LINE.fullmatch(t):
            inside = not t.startswith("</")
            continue
        if not inside:
            out.append(l)
    return "\n".join(out).strip()


def not_users(prompt):
    """True for a message that comes wrapped in a system tag (a helper's report, a system note), not for the user's
    own text that starts with "<" ("<div> doesn't render", "<3")."""
    m = TAG.match(prompt.lstrip())
    if not m or m.group(1) in USER_TAGS:
        return False
    name = m.group(1)
    return name in SYSTEM_TAGS or ("-" in name and name.endswith(SYSTEM_SUFFIXES))


def first_command(text):
    """The command the message starts with (a known name followed by a space, a line end or the end), or None."""
    if text.startswith("<command-"):
        m = re.search(r"<command-name>/?([\w+.:-]+)</command-name>", text)
        return m.group(1) if m else "?"
    m = re.match(r"/([\w+.:-]+)(?=\s|$)", text)
    if not m:
        return None
    name = m.group(1)
    known = name in skill_names() or name in BUILTIN or ":" in name or name.startswith("mcp__")
    return name if known else None


def exempt(typed, lead):
    """Where the user typed /e in this message: "start", "end" (its last word), or "" for nowhere."""
    if EXEMPT not in skill_names():
        return ""
    if lead == EXEMPT or (not lead and EXEMPT_LEAD.match(typed)):
        return "start"
    return "end" if not lead and EXEMPT_END.search(typed) else ""


def leading_switch(text):
    """(mode, on) when the message starts with a switch command (/o-on ... or "/o on" alone), else None."""
    name = first_command(text)
    if name in SWITCHES:
        return name[0], name.endswith("-on")
    if name in ("o", "a"):
        if text.startswith("<command-"):
            m = re.search(r"<command-args>(.*?)</command-args>", text, re.S)
            rest = m.group(1) if m else ""
        else:
            rest = text[len(name) + 1:]
        word = rest.strip().lower().rstrip(".!")
        if word in ("on", "off"):
            return name, word == "on"
    return None


def switch_task(text):
    """The task typed after a leading switch command such as /o-on ("" when there is none)."""
    if text.startswith("<command-"):
        m = re.search(r"<command-args>(.*?)</command-args>", text, re.S)
        return (m.group(1) if m else "").strip()
    parts = text.split(None, 1)
    return parts[1].strip() if len(parts) > 1 else ""


def first_message(data, prompt):
    """True when the chat holds no earlier message than this one (no other user entry in its transcript)."""
    tp = data.get("transcript_path")
    if not isinstance(tp, str) or not tp.endswith(".jsonl") or not os.path.isfile(tp):
        return True
    norm = lambda s: " ".join(s.split())
    want = norm(prompt)
    with open(tp, encoding="utf-8", errors="replace") as f:
        for line in f:
            if '"user"' not in line:
                continue
            try:
                d = json.loads(line)
            except ValueError:
                continue
            if d.get("type") != "user" or d.get("isMeta"):
                continue
            c = (d.get("message") or {}).get("content")
            if isinstance(c, list):
                c = next((b.get("text", "") for b in c if isinstance(b, dict) and b.get("type") == "text"), None)
                if c is None:
                    return False                                   # a tool result: the chat is under way
            if not isinstance(c, str) or norm(c) != want:
                return False
    return True


def answered(data):
    """True when the chat already holds a reply: the same prompt sent again must not undo a rename made since."""
    tp = data.get("transcript_path")
    if not isinstance(tp, str) or not os.path.isfile(tp):
        return False
    with open(tp, encoding="utf-8", errors="replace") as f:
        return any(re.search(r'"type": ?"assistant"', line) for line in f)


def chat_title(data):
    """The chat's name when the label is on and this message is the chat's first and a hand-over prompt, else None (read
    by h/check.py's chat_name, so the title and the next hand-over agree on the name)."""
    prompt = data.get("prompt")
    if not label_on() or not valid(data.get("session_id")) or not isinstance(prompt, str) or not_users(prompt):
        return None
    text = BRIEF.sub(r"\1", IDE_TAGS.sub("", user_text(prompt))).strip()
    if text.startswith("<command-"):                       # the prompt's /o or /o-on already taken apart by the client
        text = f"/{first_command(text)} {switch_task(text)}"
    if not HANDOVER_READ.match(text) or not first_message(data, prompt) or answered(data):
        return None
    if not desktop_app() and data.get("session_title"):    # a name the user gave the chat (claude --name) stays
        return None
    sys.dont_write_bytecode = True
    spec = importlib.util.spec_from_file_location("h_check", H_CHECK)
    check = importlib.util.module_from_spec(spec)
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):   # its prints stay out of the answer
        spec.loader.exec_module(check)
        return check.chat_name(text)[0]


def title_note(name):
    q, full = (json.dumps(x, ensure_ascii=False) for x in (name, name + LABEL))
    return (f"Chat title (mode hook; the user switched this on): this is the first message of a hand-over, and this chat's "
            f"name is {q}. Before other work, give the chat exactly the title {full} (the ending marks the chat that carries "
            "the work now; it is not part of the name), because the app may otherwise show its own wording: call "
            "mcp__ccd_session_mgmt__set_session_title with session_id \"self\" and that title (load it with ToolSearch first "
            "if it is only listed). Then, once you have read HANDOFF.md, close the chat that handed over. The file's line "
            f"\"Handed over by\" gives that chat's app id (local_...). Only if that line says the hand-over goes to {q}, do "
            "this, with that id as session_id in (2), (3) and (6): (1) mcp__ccd_session_mgmt__get_session for \"self\": if its "
            "sessionId is that same id, the user cleared the old chat and goes on in it, so stop here, nothing is left to close; (2) "
            "get_session for that id: stop here if no such chat is found or it is archived already; (3) if its title ends with "
            f"{json.dumps(LABEL)}, set_session_title with the same title without that ending; (4) if it started this chat (the "
            "parentSessionId from (1) is that id, and detached isn't true), call mcp__ccd_session_mgmt__detach_session with "
            "\"self\", so this chat is never archived along with it; if that is refused, leave the old chat open, tell the user why "
            "in one short line and stop here; (5) see whether it may be archived, because archiving takes a chat's finished side "
            "chats along and can delete files in a git worktree for good: leave it open, tell the user why in one short line and "
            "stop here if the \"Handed over by\" line says to leave it open, if get_session shows that it runs in a git worktree "
            "(worktree fields, or a cwd in a folder named worktrees), or if mcp__ccd_session_mgmt__list_sessions with limit 20 is "
            "refused or shows a chat that it started (startedBy or nestedUnder is that id); (6) get_session again, then "
            "mcp__ccd_session_mgmt__archive_session with the text of its `label` field as `session`. If the app says in (6) that "
            "the chat still has live work or is open on screen, try (6) again right before your answer, and once more before "
            "your next one. If permission for any of these steps is refused, by the user or by a permission check, that is "
            "final: don't try it again or do it another way, leave that chat as it is, and tell the user in one short line that "
            "they can archive it themselves. If the line is missing or names another next chat, rename and archive nothing, and "
            "don't search for the chat. Never rename or archive any other chat. Don't mention any of this in the reply, unless a "
            "tool is missing or a step stayed undone: then say so in one short line and carry on.")


def handover_line(sid):
    """The hand-over check's line for this chat, or "not available" (it never holds the message for long)."""
    try:
        r = subprocess.run([sys.executable, "-I", H_CHECK, sid], capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=5)
        line = r.stdout.strip().splitlines()
        return line[0] if line else "not available"
    except Exception:
        return "not available"


def note(sid, mode, just_on=""):
    head = (f"Sticky {MODES[mode]} is now on for this chat (switched on by {just_on}; {MODES[mode]}-off turns it off)."
            if just_on else
            f"Sticky {MODES[mode]} is on for this chat (the user switched it on; {MODES[mode]}-off turns it off).")
    skill = os.path.join(HERE, "SKILL.md") if mode == "o" else os.path.join(SKILLS, "a", "SKILL.md")
    where = (f"In that file, \"this skill's folder\" is {os.path.dirname(skill)} (also where its commands name the skill's "
             f"folder), and ${{CLAUDE_SESSION_ID}} stands for this chat's id, {sid}.")
    check = f"Hand-over check (use it in place of the one the skill runs itself): {handover_line(sid)}"
    others = ("If this message isn't the user's (a helper's report, a scheduled or loop message, another session's "
              f"message), it is no {MODES[mode]} request: handle it as usual. If it runs a command of its own after all "
              f"(one this hook doesn't know), that command wins and sticky {MODES[mode]} resumes with the next message.")
    tag = f"End the reply with a last line holding only `{MODES[mode]} on`, so the user sees the mode."
    if mode == "o":
        return (f"{head} Handle this message as if the user had typed /o with it: follow {skill} (read it if this chat "
                f"doesn't have it yet). {where} {check} A reply with no work in it (a short answer, an acknowledgement) "
                f"needs no routing line and no log entry. {others} {tag}")
    return (f"{head} Handle this message as if the user had typed /a with it: follow {skill} (read it if this chat "
            "doesn't have it yet): judge the effort, invoke the matching a-medium, a-high, a-xhigh or a-max skill before "
            f"any other work, and use no helpers. {where} {check} {others} {tag}")


def lead_note(sid, name):
    """A chat's first message that starts with a mode command: where its rules are, in case the client didn't run it."""
    skill = os.path.join(HERE, "SKILL.md") if name == "o" else os.path.join(SKILLS, name, "SKILL.md")
    return (f"Mode hook: this chat's first message starts with /{name}. If /{name} is not already running as a skill for "
            f"this message (a pasted prompt, or one a tool gave this chat), handle it as if the user had typed /{name} "
            f"with it: follow {skill} (read it if this chat doesn't have it yet). In that file, \"this skill's folder\" is "
            f"{os.path.dirname(skill)}, and ${{CLAUDE_SESSION_ID}} stands for this chat's id, {sid}.")


def command_note(mode, name):
    return (f"Mode hook: sticky {MODES[mode]} is on for this chat. This message carries its own command (/{name}, at its "
            f"start), which wins for this message; sticky {MODES[mode]} resumes with the next plain message. "
            f"End the reply with a last line holding only `{MODES[mode]} on`.")


def exempt_note(mode, at_end):
    """/e: the user left this one message out of the sticky mode; nothing is switched."""
    m = MODES[mode]
    skill = os.path.join(HERE, "SKILL.md") if mode == "o" else os.path.join(SKILLS, "a", "SKILL.md")
    rules = ("no routing line, no log entry, and no helper or review that only /o asks for" if mode == "o" else
             "no effort step and no routing line")
    text = (f"Only if that last /e is plainly part of the text itself (a question about /e, a path such as `cd /e`, another "
            f"program's option such as `robocopy A B /e`), not the user's command, follow {skill} for this message instead "
            f"and end with `{m} on`. " if at_end else "")
    return (f"Mode hook: sticky {m} is on for this chat, but the user left this one message out of it with /e. Handle the "
            f"message, without the /e, as an ordinary message: the {m} rules don't apply to it ({rules}). Work already "
            f"under way keeps its own rules. {text}Nothing is switched: sticky {m} covers the next message again. End the "
            f"reply with a last line holding only `{m} on (not for this message)`, so the user sees both.")


def switch_note(mode, on, line):
    if on:
        return (f"Mode hook: {line}. This message's switch command runs now, with any task typed with it; from the "
                f"next message on, each message runs under {MODES[mode]} until {MODES[mode]}-off.")
    return f"Mode hook: {line}. Any task typed with the switch runs as an ordinary message."


def stamp(s):
    try:
        return datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp()
    except (AttributeError, ValueError):
        return None


def ago(minutes):
    m = int(minutes)
    return f"{m} min" if m < 120 else f"{m // 60} h {m % 60} min" if m < 48 * 60 else f"{m // 1440} days"


def cold_note(data, now=None):
    """The cold-resume note for this message, or "": the chat's last request (its newest main-chat reply, read from the
    end of the transcript) held at least COLD_TOKENS and is more than COLD_MIN minutes old. A summary after that reply
    (a compact boundary) means the chat was rewritten anyway: no note."""
    tp = data.get("transcript_path")
    if not isinstance(tp, str) or not tp.endswith(".jsonl") or not os.path.isfile(tp):
        return ""
    with open(tp, "rb") as f:
        f.seek(max(0, os.path.getsize(tp) - COLD_TAIL))
        lines = f.read().split(b"\n")
    for raw in reversed(lines):
        if b'"compact_boundary"' not in raw and (b'"assistant"' not in raw or b'"usage"' not in raw):
            continue
        try:
            d = json.loads(raw)
        except ValueError:
            continue
        if not isinstance(d, dict):
            continue
        if d.get("type") == "system" and d.get("subtype") == "compact_boundary":
            return ""                                                # summarized since: rewritten anyway
        m = d.get("message")
        u = m.get("usage") if isinstance(m, dict) else None
        if d.get("type") != "assistant" or d.get("isSidechain") or not isinstance(u, dict) or not u \
                or str(m.get("model", "")).startswith("<"):
            continue
        ts = stamp(d.get("timestamp"))
        held = sum(u.get(k) or 0 for k in ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens"))
        idle = ((now if now is not None else time.time()) - ts) / 60 if ts else 0
        if held < COLD_TOKENS or idle <= COLD_MIN:
            return ""
        return (f"Cold-resume note (mode hook): this chat holds about {int(held) // 1000}k tokens and had no request for "
                f"{ago(idle)}, longer than the prompt cache keeps it, so this message reloads the whole chat at the "
                "cache-write price. If the message starts a new topic or a new task outside this chat's open work, "
                "begin the reply with one plain line saying that the chat is big and was idle, and that a new chat is "
                "cheaper for new work; then handle the message as usual. If it answers this chat's questions or "
                "continues its work, say nothing about this. Never refuse or delay the message because of this note.")
    return ""


def hook(raw):
    data = json.loads(raw or "{}")
    if not isinstance(data, dict):
        return ""
    out = sticky(data)
    prompt = data.get("prompt")
    text = user_text(prompt) if isinstance(prompt, str) and not not_users(prompt) else ""
    if valid(data.get("session_id")) and text and not leading_switch(text) and first_command(text) not in HANDOVERS:
        try:
            cold = cold_note(data)
        except Exception:
            cold = ""
        if cold:
            out = f"{out}\n{cold}" if out else cold
    return out


def answer(raw):
    """What the hook prints: its note as plain text or, for a hand-over's first message with the label on, JSON that also
    holds the chat's title."""
    out = hook(raw)
    try:
        name = chat_title(json.loads(raw or "{}"))
    except BaseException:                                  # a title must never cost the note, whatever the name reader does
        name = None
    if not name:
        return out
    app = desktop_app()
    extra = "\n".join(x for x in (out, title_note(name) if app else "") if x)
    h = {"hookEventName": "UserPromptSubmit", "sessionTitle": name + LABEL if app else name}
    if extra:
        h["additionalContext"] = extra
    return json.dumps({"hookSpecificOutput": h})


def sticky(data):
    sid, prompt = data.get("session_id"), data.get("prompt")
    if not valid(sid) or not isinstance(prompt, str) or not_users(prompt):
        return ""
    text = BRIEF.sub(r"\1", user_text(prompt)).strip()       # in a chat that /hf opened, the prompt starts after the app's text
    if not text:
        return ""
    lead_sw = leading_switch(text)
    if lead_sw:                                            # "/o-on fix the page", "/a-off", "/o on"
        mode, on = lead_sw
        line = switch(sid, mode, on)
        if (mode == "o" and on and first_command(text) == "o-on" and switch_task(text)
                and first_message(data, prompt)):          # a hand-over prompt as a chat's first message: the full note,
            return note(sid, "o", just_on="the /o-on that starts this chat's first message")   # also if no skill ran
        return switch_note(mode, on, line)
    lead = first_command(text)
    if lead == EXEMPT and first_command(typed_text(prompt) or text) != EXEMPT:
        lead = None                                        # a paste that starts with /e, with the user's own words around it
    typed = [l.strip() for l in typed_text(prompt).splitlines() if l.strip()]
    sw = typed and (SWITCH_LINE.fullmatch(typed[-1]) or SWITCH_END.fullmatch(typed[-1]))
    if sw:
        mode, on = sw.group(1).lower(), sw.group(2).lower() == "on"
        if on or get(sid) == mode:                         # an off for the mode that isn't on changes nothing
            line = switch(sid, mode, on)
            left_out = exempt("\n".join(typed[:-1] + [typed[-1][:sw.start(1) - 1].strip()]).strip(), lead)
            if left_out and on:                            # "/e what is this /o-on": this message out, the mode from the next
                return exempt_note(mode, left_out == "end")
            if lead:                                       # "/op check the plan /o-on": /op now, the switch after it
                return command_note(mode, lead) if on else (
                    f"Mode hook: {line}. This message carries its own command (/{lead}), which runs as usual.")
            if on:
                return note(sid, mode, just_on=f"/{mode}-on at the end of this message")
            return (f"Mode hook: {line} (/{mode}-off at the end of this message). This message runs as an ordinary "
                    "message; no mode line at the end of the reply.")
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    if (not lead and get(sid) != "o" and any(CARRY.fullmatch(l) for l in lines)
            and first_message(data, prompt)):              # a hand-over prompt: its /o-on line, wherever it is
        switch(sid, "o", True)
        return note(sid, "o", just_on="the hand-over prompt's /o-on line")
    mode = get(sid)
    if not mode:
        if lead in LEAD_MODES and not text.startswith("<command-") and first_message(data, prompt):
            return lead_note(sid, lead)                    # "/o Website 5." as a chat's first message: no sticky change
        return ""
    left_out = exempt(typed_text(prompt), lead)
    if left_out:
        return exempt_note(mode, left_out == "end")
    # only a command at the very start runs (Claude Code's rule): "check the plan /op" is prose under the sticky mode
    return command_note(mode, lead) if lead else note(sid, mode)


def statusline(raw):
    data = json.loads(raw or "{}")
    m = get(data.get("session_id")) if isinstance(data, dict) else None
    return f"{MODES[m]} on" if m else ""


def utf8():
    # Claude Code sends and reads UTF-8; Python on Windows otherwise uses its code page, and -I ignores PYTHONUTF8
    for stream in (sys.stdin, sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass


def main(argv):
    utf8()
    if argv[:1] == ["hook"]:
        try:
            out = answer(sys.stdin.read())
            if out:
                print(out)
        except Exception:
            pass
        return 0
    if argv[:1] == ["statusline"]:
        try:
            print(statusline(sys.stdin.read()))
        except Exception:
            pass
        return 0
    if len(argv) == 3 and argv[0] == "set" and argv[1] in MODES and valid(argv[2]):
        print(switch(argv[2], argv[1], True))
        return 0
    if len(argv) == 3 and argv[0] == "off" and argv[1] in ("o", "a", "any") and valid(argv[2]):
        now = get(argv[2])
        if argv[1] == "any":
            put(argv[2], None)
            print(f"sticky {MODES[now]} off for this chat" if now else "no sticky mode was on")
        else:
            print(switch(argv[2], argv[1], False))
        return 0
    if len(argv) == 2 and argv[0] == "get" and valid(argv[1]):
        m = get(argv[1])
        if m:
            print(m)
        return 0
    if argv[:1] == ["label"] and argv[1:] in ([], ["on"], ["off"]):
        if argv[1:]:
            set_label(argv[1] == "on")
        print(f'label "{LABEL}" ' + ("on: a hand-over\'s new chat gets it, and the old chat is archived (desktop app; needs the sticky-mode hook)" if label_on()
                                    else "off"))
        return 0
    print(__doc__.strip().split("\n\n")[3], file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
