#!/usr/bin/env python3
"""Hand-over check: is this chat long enough that a fresh chat would be cheaper and safer?

  check.py SESSION_ID            one line for the command it is built into (/a, /o, /op, /o1): `save` when the
                                 chat is due and the hand-over file wasn't saved recently, so the command updates
                                 the project's HANDOFF.md quietly; it never hands over or asks
  check.py --report SESSION_ID   `due` or `not needed` with the figures, for /h, /hf and /hx
  check.py --saved SESSION_ID    record that the hand-over file was just saved (or that there is nothing to save),
                                 so the built-in check stays quiet for the next 80k tokens or 20 hours
  check.py --name SESSION_ID     only the chat's name, the next chat's name and the command it began with

The --report, `save` and --name lines also give the chat's name, read from the first line the user typed (for
example "Website 4." gives "Website 4", so the next chat is "Website 5"), and the mode command
that first message began with (/o, /op, /o1 or /a; a sticky switch there, such as /o-on, is none), for the
copy-paste prompt that starts the next chat. A command at the end of a message never ran, so it doesn't count.

It reads numbers and times from the chat's own saved log (token counts per reply, timestamps, summarizing
marks) and, for the name, only the first message the user typed; it looks whether the label of the
current chat is on (mode-state/label-on), and writes a small state file so the next check reads only what is new. Nothing leaves the machine.

Settings (environment, all optional): H_DUE_TOKENS (300000), H_OLD_TOKENS (120000) with H_OLD_DAYS (2),
H_RESAVE_TOKENS (80000), H_RESAVE_HOURS (20), H_STATE_DIR, H_LOG (a log file to read instead of looking it up).
"""
import glob
import json
import os
import re
import sys
import time
from datetime import datetime, timezone

# print as UTF-8 everywhere: Windows' Python otherwise prints in its code page and fails on other characters
for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass


def env(name, default):
    try:
        return float(os.environ.get(name, default))
    except ValueError:
        return float(default)


DUE, OLD, OLD_DAYS = env("H_DUE_TOKENS", 300000), env("H_OLD_TOKENS", 120000), env("H_OLD_DAYS", 2)
RESAVE_TOKENS, RESAVE_HOURS = env("H_RESAVE_TOKENS", 80000), env("H_RESAVE_HOURS", 20)
PAUSE_MIN = 55          # a gap longer than this before a reply that re-wrote most of the chat is a pause
CONFIG = os.environ.get("CLAUDE_CONFIG_DIR") or os.path.expanduser("~/.claude")


def stamp(s):
    try:
        return datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp()
    except (AttributeError, ValueError):
        return None


def find_log(session):
    if os.environ.get("H_LOG"):
        return os.environ["H_LOG"]
    hits = glob.glob(os.path.join(CONFIG, "projects", "*", session + ".jsonl"))
    return max(hits, key=os.path.getmtime) if hits else None


def scan(path, st):
    """Read the log from where the last check stopped and update the figures in st."""
    size = os.path.getsize(path)
    if size < st.get("offset", 0):           # the file was replaced: start again
        st.clear()
    with open(path, "rb") as f:
        f.seek(st.get("offset", 0))
        for raw in f:
            if not raw.endswith(b"\n"):       # a line still being written: read it next time
                break
            st["offset"] = st.get("offset", 0) + len(raw)
            if b'"compact_boundary"' in raw:
                st["summarized"] = st.get("summarized", 0) + 1
                st["after_summary"] = True
                continue
            if b'"assistant"' not in raw or b'"usage"' not in raw:
                continue
            try:
                d = json.loads(raw)
            except ValueError:
                continue
            m = d.get("message") or {}
            u = m.get("usage") or {}
            if d.get("type") != "assistant" or d.get("isSidechain") or not u or str(m.get("model", "")).startswith("<"):
                continue
            ts = stamp(d.get("timestamp"))
            read, wrote = u.get("cache_read_input_tokens") or 0, u.get("cache_creation_input_tokens") or 0
            held = (u.get("input_tokens") or 0) + read + wrote
            if m.get("id") != st.get("last_id"):          # a new reply (one reply spans several lines)
                st["replies"] = st.get("replies", 0) + 1
                if st.get("first_ts") is None:
                    st["first_ts"], st["start_tokens"] = ts, held
                elif held >= 30000 and wrote >= 0.5 * held:
                    gap = (ts - st["last_ts"]) / 60 if ts and st.get("last_ts") else 0
                    if st.pop("after_summary", False):
                        pass                                # re-written because it was summarized
                    elif gap >= PAUSE_MIN:
                        st["reloads"] = st.get("reloads", 0) + 1
                        st["reload_tokens"] = st.get("reload_tokens", 0) + wrote
                st["after_summary"] = False
                st["last_id"] = m.get("id")
            st["tokens"], st["model"] = held, m.get("model")
            if ts:
                st["last_ts"] = ts
    return st


MODE = re.compile(r"^/(o1|op|o|a)(?![\w/-])")      # a mode command as a line's first word
SWITCH = re.compile(r"^/[oa]-o(?:n|ff)(?![\w/-])")   # a sticky switch as a line's first word
CHAT_ID = re.compile(r"[0-9a-f][0-9a-f-]{7,63}")      # a chat id (fullmatch), as the mode hook checks it
LETTERS = re.compile(r"^(?!(\w)\w?\1|\w(\w)\2)[cgx]{1,3}(?:\s+|$)", re.I)   # reviewer letters, each at most once


def user_text(d):
    """What the user typed in this log line, or None (tool results, injected lines, command output)."""
    if d.get("type") == "attachment":
        a = d.get("attachment") or {}
        if a.get("type") == "queued_command" and (a.get("origin") or {}).get("kind") == "human":
            return str(a.get("prompt") or "")
        return None
    if d.get("type") != "user" or d.get("isMeta") or d.get("isSidechain"):
        return None
    c = (d.get("message") or {}).get("content")
    if isinstance(c, list):
        if any(isinstance(b, dict) and b.get("type") == "tool_result" for b in c):
            return None
        c = "\n".join(b.get("text", "") for b in c if isinstance(b, dict) and b.get("type") == "text")
    if not isinstance(c, str):
        return None
    c = re.sub(r"<system-reminder>.*?</system-reminder>", "", c, flags=re.S).strip()
    m = re.search(r"<command-name>(/[^<]+)</command-name>.*?<command-args>(.*?)</command-args>", c, re.S)
    if m:
        return (m.group(1) + " " + m.group(2)).strip()
    if c.lstrip().startswith(("<local-command", "<command-", "<task-notification", "<system-reminder", "[Request interrupted",
                              "This session is being continued", "Caveat:")):
        return None
    return c or None


def first_text(path, limit=3000):
    """The first thing the user typed in this chat (read from the top of the log, stopping there)."""
    with open(path, encoding="utf-8", errors="replace") as f:
        for i, line in enumerate(f):
            if i >= limit:
                break
            if '"user"' not in line and '"queued_command"' not in line:
                continue
            try:
                t = user_text(json.loads(line))
            except (ValueError, AttributeError):
                continue
            if t:
                return t
    return None


# a chat that /hf opened itself: the app puts background text before the prompt and a note on a shared folder after it
BRIEF = re.compile(r"\ABackground \(from the session that started this one\):\n.*?\n\nTask:\n(.*?)"
                   r"(?:\n\nShared notes folder for this group of sessions\b.*)?\Z", re.S)


def chat_name(first):
    """(name, next name, mode command) from the first message; name is None when its first line isn't a name."""
    first = BRIEF.sub(r"\1", (first or "").strip())
    lines = [l.strip() for l in (first or "").splitlines() if l.strip()]
    mode = None
    # only the first line's first word: Claude Code runs a command only at the very start of a message
    sw = SWITCH.match(lines[0]) if lines else None
    m = MODE.match(lines[0]) if lines and not sw else None
    if sw or m:
        mode = "/" + m.group(1) if m else None   # "/o-on Website 5.": sticky /o (the mode hook's); the name follows
        lines[0] = lines[0][(sw or m).end():].strip()
        if mode in ("/o", "/op"):                # reviewer letters ("/o cx Website 5.") belong to one task, never to the name
            lines[0] = LETTERS.sub("", lines[0])
    lines = [l for l in lines if l]
    if not lines:
        return None, None, mode
    head, more = lines[0], len(lines) > 1
    m = re.match(r"^(.{1,40}?)[.:]\s+(?:Read|read|Continue|continue)\b", head)
    if m:
        head, more = m.group(1), True
    head = re.sub(r"\s+", " ", head).strip(" .:;,!-")
    if label_on():                               # a label in the app's title ("Website 5, current"), no part of the name
        head = re.sub(r"[\s.:;!-]*,\s*current$", "", head, flags=re.I)
    if not head or not more or len(head) > 40 or len(head.split()) > 5 or head.endswith("?") or head.startswith(("/", "@", "<")):
        return None, None, mode
    n = re.search(r"(\d+)$", head)
    nxt = head[: n.start()] + str(int(n.group(1)) + 1).zfill(len(n.group(1))) if n else head + " 2"
    return head, nxt, mode


def label_on():
    """Did the user switch on the label of the current chat (mode.py label on)?"""
    return os.path.isfile(os.path.join(os.environ.get("MODE_STATE_DIR") or os.path.join(CONFIG, "mode-state"), "label-on"))


def label_line():
    """With the label on, the hand-over rules have a part for it."""
    return ' The label ", current" is on ("The label" in handover.md).' if label_on() else ""


def name_line(log):
    return chat_names(log) + label_line()


def chat_names(log):
    try:
        first = first_text(log)
        name, nxt, mode = chat_name(first)
    except Exception:                          # the name must never cost the figures
        return "Chat name: unknown (its first message couldn't be read)."
    began = f"; it began with {mode}" if mode else "; it began with no mode command"
    if name:
        return f'Chat name: "{name}", so the next chat is "{nxt}"{began}.'
    clip = re.sub(r"\s+", " ", first or "").strip()
    clip = clip if len(clip) <= 40 else clip[:39].rstrip() + "…"
    return f'Chat name: none in its first line (it began "{clip}"){began}; choose a short name for the work plus " 2".'


def k(n):
    return f"{n / 1000:.0f}k"


def ago(seconds):
    h = seconds / 3600
    n, unit = (round(h * 60), "minute") if h < 1 else (round(h), "hour") if h < 48 else (round(h / 24), "day")
    return f"{n} {unit}" + ("" if n == 1 else "s")


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    report = "--report" in sys.argv
    if not args or not args[0].strip() or "${" in args[0]:
        print("HANDOVER CHECK: unknown (no chat id was passed).")
        return
    session = args[0].strip()
    if not CHAT_ID.fullmatch(session):         # it goes into a file name and a glob: a chat id only
        print("HANDOVER CHECK: unknown (that is not a chat id).")
        return
    state_dir = os.environ.get("H_STATE_DIR") or os.path.join(CONFIG, "h-state")
    state_file = os.path.join(state_dir, session + ".json")
    if "--saved" in sys.argv:                  # the command saved the file: hold the built-in check back from here
        try:
            st = json.load(open(state_file, encoding="utf-8"))
        except (OSError, ValueError):
            st = {}
        st["saved"] = {"tokens": st.get("tokens", 0), "time": time.time()}
        os.makedirs(state_dir, exist_ok=True)
        json.dump(st, open(state_file, "w", encoding="utf-8"))
        print(f"HANDOVER CHECK: save recorded at about {k(st['saved']['tokens'])} tokens.")
        return
    log = find_log(session)
    if "--name" in sys.argv:
        print("HANDOVER CHECK: " + (name_line(log) if log and os.path.isfile(log) else "Chat name: unknown (no saved log yet)." + label_line()))
        return
    if not log or not os.path.isfile(log):
        print("HANDOVER CHECK: not needed (this chat has no saved log yet, so it is new).")
        return
    try:
        st = json.load(open(state_file, encoding="utf-8"))
    except (OSError, ValueError):
        st = {}
    st = scan(log, st)
    now = time.time()
    tokens, start = st.get("tokens", 0), max(st.get("start_tokens") or 0, 1)
    if not tokens:
        print("HANDOVER CHECK: not needed (this chat has only just started).")
        return
    age = now - (st.get("first_ts") or now)
    facts = f"about {k(tokens)} tokens, {ago(age)} old"
    detail = (f"This chat holds about {k(tokens)} tokens, {tokens / start:.1f} times its starting size ({k(start)}), and every "
              f"step re-reads all of it. It is {ago(age)} old" + (f", has been summarized {st['summarized']} time" + ("s" if st["summarized"] != 1 else "") if st.get("summarized") else "")
              + (f" and has loaded itself again after a pause {st['reloads']} time" + ("s" if st["reloads"] != 1 else "") if st.get("reloads") else "") + ".")
    due = tokens >= DUE or (tokens >= OLD and age >= OLD_DAYS * 86400)
    saved = st.get("saved")
    recent = bool(saved and tokens < saved["tokens"] + RESAVE_TOKENS and now - saved["time"] < RESAVE_HOURS * 3600)
    if report:
        if due:
            print(f"HANDOVER CHECK: due. {detail} A fresh chat would be cheaper for every further step, and a pause of more "
                  f"than an hour makes the next step load all of it again at the higher rate. {name_line(log)}")
        else:
            print(f"HANDOVER CHECK: not needed. {detail} A hand-over starts to pay at about {k(DUE)} tokens, or at {k(OLD)} "
                  f"once a chat is {OLD_DAYS:.0f} days old. {name_line(log)}")
    elif due and not recent:                   # recorded only by --saved, once the save has happened
        print(f"HANDOVER CHECK: save. This chat holds about {k(tokens)} tokens and is {ago(age)} old. After the task, before "
              f"your answer, follow handover.md's \"Save only\": update the project's HANDOFF.md, judge whether a hand-over "
              f"is a good idea now and, if it is, test the file and give the copy-paste prompt (open no new chat); then "
              f"record it with --saved. {name_line(log)}")
    elif due:
        print(f"HANDOVER CHECK: not needed now (the hand-over file was saved {ago(now - saved['time'])} ago at "
              f"{k(saved['tokens'])} tokens; now {k(tokens)}).")
    else:
        print(f"HANDOVER CHECK: not needed ({facts}).")
    try:
        os.makedirs(state_dir, exist_ok=True)
        json.dump(st, open(state_file, "w", encoding="utf-8"))
    except OSError:
        pass                                   # the check still answered; it just reads the whole log next time


if __name__ == "__main__":
    try:
        main()
    except Exception as e:                     # a check must never stop the command it is built into
        print(f"HANDOVER CHECK: unknown ({type(e).__name__}).")
