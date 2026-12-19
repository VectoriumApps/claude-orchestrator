#!/usr/bin/env python3
"""Full export for a hand-over to any AI or person (/hx): one folder to continue the work from.

  export.py --session ID --project DIR [--out-root DIR] [--tested] [--no-copy] [--max-copy-mb 25] [--history auto|yes|no]

Writes OUT-ROOT/<project name>-<YYYYMMDD-HHMMSS>/ (OUT-ROOT defaults to DIR/handover-export):
  START.md          how to continue, in plain words for any AI or person
  HANDOFF.md        a copy of DIR/HANDOFF.md (the chat writes it, and with --tested says a fresh reader tested it)
  conversation.md   this chat as plain text: every message the user typed (also those sent while the AI was working),
                    every reply and every helper's report in full, and one line per tool call (what it ran or which
                    file it touched); hidden reasoning, tool output and the instructions the app adds are left out
  files.txt         the project's files at export time: sha256 (or why not), size in bytes, path
  project.zip       a copy of those files, unless --no-copy, they come to more than --max-copy-mb, or the list was cut;
                    files whose names look like secrets (.env, keys, credentials) are left out of it
  repo.bundle       the project's whole git history (`git bundle --all`: every branch, also files deleted since), when it
                    is a git repository of that size or less and no file in that history is named like a secret
                    (--history yes puts it in all the same, --history no never)
  .gitignore        "*", so a later "git add" in the project leaves the export out
The text files are masked: keys, tokens and passwords of the common shapes become [masked]. The copy and the
bundle are raw. It is built in a hidden ".partial" folder and renamed only when complete. It reads only the
chat's own saved log and the project folder, and sends nothing anywhere.
"""
import argparse
import glob
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import zipfile
from datetime import datetime

# print as UTF-8 everywhere: Windows' Python otherwise prints in its code page and fails on other characters
for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass

CONFIG = os.environ.get("CLAUDE_CONFIG_DIR") or os.path.expanduser("~/.claude")
GIT_ENV = {**os.environ, "GIT_NO_LAZY_FETCH": "1"}        # listing the history must fetch nothing
SKIP_DIRS = {".git", "node_modules", "vendor", "__pycache__", ".venv", "venv", ".scratch", "handover-export", ".cache"}
MAX_FILES, HASH_MAX = 20000, 200 * 1024 * 1024
SECRET_NAME = re.compile(r"(^|/)(\.env(\..*)?|.*\.(pem|key|p12|pfx|jks|keystore|kdbx)|id_(rsa|dsa|ecdsa|ed25519)(\.pub)?|"
                         r".*credential.*|.*secret.*|\.netrc|\.pgpass|.*token.*\.json)$", re.I)
WORD = r"(?:password|passwd|passphrase|pwd|secret|api[_-]?key|access[_-]?key|private[_-]?key|client[_-]?secret|token|auth[_-]?token)"
SECRET = [
    (re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----(?:[\s\S]*?-----END [A-Z ]*PRIVATE KEY-----|[A-Za-z0-9+/=\s]*)"), "[private key masked]"),
    (re.compile(r"\b(?:sk|rk|pk)[-_][A-Za-z0-9_-]{16,}"), "[key masked]"),
    (re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{20,}|\bgithub_pat_[A-Za-z0-9_]{20,}|\bglpat-[A-Za-z0-9_-]{20,}"), "[token masked]"),
    (re.compile(r"\bAKIA[0-9A-Z]{16}\b"), "[key masked]"),
    (re.compile(r"\bxox[abprs]-[A-Za-z0-9-]{10,}"), "[token masked]"),
    (re.compile(r"\bAIza[0-9A-Za-z_-]{30,}"), "[key masked]"),
    (re.compile(r"\beyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{5,}"), "[token masked]"),
    (re.compile(r"(?i)\b(authorization\s*:\s*(?:basic|bearer|token|digest)\s+)\S+"), r"\1[masked]"),
    (re.compile(r"(?i)\b(bearer\s+)[A-Za-z0-9._~+/=-]{20,}"), r"\1[masked]"),
    (re.compile(r"\b([a-z][a-z0-9+.-]*://[^\s:/@]+:)[^\s@/]+@"), r"\1[masked]@"),
    # NAME=value, "name": "value", name: value, where the name holds a secret word (also OPENAI_API_KEY, DB_PASSWORD);
    # the value must look like one: a letter and a digit in it, or 16+ characters with a letter, and not a call such as get_token()
    (re.compile(r"(?i)([A-Za-z0-9_.-]*" + WORD + r"[A-Za-z0-9_.-]*[\"']?\s*[:=]\s*[\"']?)"
                r"(?=[^\s\"'`,;()]*[A-Za-z])((?=[^\s\"'`,;()]*\d)[^\s\"'`,;()]{6,}|[^\s\"'`,;()]{16,})(?![\w(])"), r"\1[masked]"),
    (re.compile(r"(?i)\b((?:password|passphrase|pin|passcode)\s+(?:is|was)\s+)(?=\S*[\d!@#$%^&*])\S+"), r"\1[masked]"),
]


def mask(text):
    for rx, sub in SECRET:
        text = rx.sub(sub, text)
    return text


def find_log(session):
    hits = glob.glob(os.path.join(CONFIG, "projects", "*", session + ".jsonl"))
    return max(hits, key=os.path.getmtime) if hits else None


def text_of(c):
    if isinstance(c, str):
        return c
    return "\n".join(b.get("text", "") for b in c or [] if isinstance(b, dict) and b.get("type") == "text")


def clean_user(text):
    """A typed message without what the app adds to it; a slash command as the user typed it."""
    text = re.sub(r"<system-reminder>.*?</system-reminder>", "", text, flags=re.S)
    text = re.sub(r"<(local-command-stdout|local-command-stderr|local-command-caveat)>.*?</\1>", "", text, flags=re.S)
    name = re.search(r"<command-name>(.*?)</command-name>", text, re.S)
    if name:
        args = re.search(r"<command-args>(.*?)</command-args>", text, re.S)
        return (name.group(1).strip() + " " + (args.group(1).strip() if args else "")).strip()
    return re.sub(r"</?command-message>", "", text).strip()


def when(ts):
    try:
        return datetime.fromisoformat(ts.replace("Z", "+00:00")).astimezone().strftime("%Y-%m-%d %H:%M")
    except (AttributeError, ValueError):
        return ""


def tool_line(name, inp):
    inp = inp if isinstance(inp, dict) else {}
    what = inp.get("file_path") or inp.get("path") or inp.get("notebook_path") or inp.get("url") or inp.get("pattern") or \
        inp.get("description") or inp.get("query") or (str(inp.get("command", "")).strip().splitlines() or [""])[0]
    what = str(what)
    return f"{name}: {what[:140]}" + ("…" if len(what) > 140 else "") if what else name


def conversation(log):
    """[(kind, time, value)] in order: kind is user, note, helper, summary or reply."""
    out, replies, seen_cmd, agent_ids = [], {}, set(), set()
    for raw in open(log, encoding="utf-8", errors="replace"):
        try:
            d = json.loads(raw)
        except ValueError:
            continue
        if d.get("isSidechain"):
            continue
        t, ts = d.get("type"), d.get("timestamp", "")
        m = d.get("message") if isinstance(d.get("message"), dict) else {}
        if t == "user":
            c = m.get("content")
            for b in c if isinstance(c, list) else []:          # a helper's report coming back from a call
                if isinstance(b, dict) and b.get("type") == "tool_result" and b.get("tool_use_id") in agent_ids:
                    rep = text_of(b.get("content")).strip()
                    if rep and not rep.startswith("Async agent launched"):
                        out.append(("helper", when(ts), rep))
            text = text_of(c)
            if d.get("isMeta"):
                if "<agent-message" in text:                       # a background helper's report
                    out.append(("helper", when(ts), re.sub(r"</?agent-message[^>]*>", "", text.split("\n", 1)[-1]).strip()))
                continue
            text = clean_user(text)
            if not text:
                continue
            if d.get("isCompactSummary"):
                out.append(("summary", when(ts), text))
            elif text.startswith("[Request interrupted"):
                out.append(("note", when(ts), "The user stopped the AI here."))
            elif not text.startswith("<task-notification"):
                out.append(("user", when(ts), text))
        elif t == "attachment":
            a = d.get("attachment") or {}
            p = clean_user(text_of(a.get("prompt")) if isinstance(a.get("prompt"), list) else str(a.get("prompt") or ""))
            if a.get("type") == "queued_command" and (a.get("origin") or {}).get("kind") == "human" and p \
                    and not p.startswith("<task-notification"):
                key = a.get("source_uuid") or p
                if key not in seen_cmd:
                    seen_cmd.add(key)
                    out.append(("user", when(a.get("timestamp") or ts), p + "\n\n_(sent while the AI was working)_"))
        elif t == "assistant" and not str(m.get("model", "")).startswith("<"):
            mid = m.get("id") or d.get("uuid")
            if mid not in replies:
                replies[mid] = {"text": [], "tools": []}
                out.append(("reply", when(ts), replies[mid]))
            for b in m.get("content") or []:
                if not isinstance(b, dict):
                    continue
                if b.get("type") == "text" and b.get("text", "").strip():
                    replies[mid]["text"].append(b["text"].strip())
                elif b.get("type") == "tool_use":
                    replies[mid]["tools"].append(tool_line(b.get("name", "?"), b.get("input")))
                    if b.get("name") in ("Agent", "Task"):
                        agent_ids.add(b.get("id"))
    return out


def write_conversation(path, items, session):
    lines = [f"# The conversation\n\nChat {session}, exported {datetime.now().strftime('%Y-%m-%d %H:%M')}. Every message the user typed, "
             "every reply and every helper's report, in full and in order, with one line per tool call. Tool output, hidden "
             "reasoning and the instructions the app adds are left out. Keys, tokens and passwords of the common shapes are masked.\n"]
    pending = []

    def flush():
        if pending:
            lines.append("_Tools used:_\n" + "\n".join(f"- {mask(x)}" for x in pending) + "\n")
            pending.clear()

    heads = {"user": "User", "note": "Note", "helper": "Helper's report",
             "summary": "Summary of the earlier part (written when the chat was compacted)"}
    for kind, ts, val in items:
        if kind == "reply":
            if val["text"]:                       # its text first, then the tools it and the replies after it used
                flush()
                lines.append(f"## AI · {ts}\n\n" + mask("\n\n".join(val["text"])) + "\n")
            pending.extend(val["tools"])
        else:
            flush()
            lines.append(f"## {heads[kind]} · {ts}\n\n" + mask(val) + "\n")
    flush()
    open(path, "w", encoding="utf-8").write("\n".join(lines))
    return sum(1 for k, _, _ in items if k == "user")


def project_files(root):
    files = []
    for d, dirs, names in os.walk(root):
        dirs[:] = sorted(x for x in dirs if x not in SKIP_DIRS and not os.path.islink(os.path.join(d, x)))
        for n in sorted(names):
            p = os.path.join(d, n)
            if os.path.islink(p) or not os.path.isfile(p):
                continue
            files.append(p)
            if len(files) >= MAX_FILES:
                return files, True
    return files, False


def sha(p, size):
    if size > HASH_MAX:
        return "(not hashed: over 200 MB)"
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


START = """# Start here

This folder hands a piece of work over to you, from an earlier AI chat. It was exported on {when}.

1. Read `HANDOFF.md` in this folder first. It says what the work is, where its files are, the state now, the next step, what the user decided and what must not be touched. {tested}
2. Use `conversation.md` only where `HANDOFF.md` isn't enough: it is the whole chat, with the user's own words and the helpers' reports. Where the two differ, the user's latest words win; say so to the user.
3. The project's files are at `{project}`. `files.txt` lists them as they were at export (sha256, size, path){copy_line}{bundle_line} Compare before you change anything: a file may have changed since.
4. Then do the next step in `HANDOFF.md`. Keep to the user's decisions and to the rules of the machine you work on. Tell the user what you did, in plain words.

Keep this folder private: the conversation is in it in full, and the copy of the files is not masked.
"""


def git_pieces(cmds, sep, limit):
    """The output of a chain of git commands (each one's output is the next one's input), piece by piece, so that a large
    history is never held in memory. Raises OSError when a command fails or the chain takes longer than `limit` seconds."""
    procs, prev = [], None
    try:
        for c in cmds:
            p = subprocess.Popen(c, stdin=subprocess.DEVNULL if prev is None else prev, stdout=subprocess.PIPE,
                                 stderr=subprocess.DEVNULL, env=GIT_ENV)
            if prev is not None:
                prev.close()
            procs.append(p)
            prev = p.stdout
        timer = threading.Timer(limit, lambda: [p.kill() for p in procs])
        timer.start()
        try:
            buf = b""
            while True:
                chunk = prev.read1(1 << 16)
                if not chunk:
                    break
                *whole, buf = (buf + chunk).split(sep)
                yield from whole
            if buf:
                yield buf
        finally:
            timer.cancel()
        if any(p.wait() != 0 for p in procs):
            raise OSError("git couldn't list the history")
    finally:
        for p in procs:
            if p.poll() is None:
                p.kill()
            p.wait()
            p.stdout.close()


def history_secrets(project, limit=300):
    """The files named like secrets among everything `git bundle create --all` would export, sorted; None when git can't
    list it. The names are every path of every commit on every ref, taken from each commit's own changes, so a file that was
    renamed, copied or deleted later still counts under each name it had; and the files of anything else the bundle carries
    (a folder under a tag). Replace refs are switched off, as they are when git packs the bundle."""
    git = ["git", "--no-replace-objects", "-C", project]
    found, odd = set(), {}
    try:
        for raw in git_pieces([git + ["rev-list", "--all"],
                               git + ["diff-tree", "--stdin", "-r", "-m", "--root", "--no-renames", "--name-only", "-z",
                                      "--no-commit-id"]], b"\0", limit):
            name = raw.decode("utf-8", "replace")
            if SECRET_NAME.search(name):
                found.add(name)
        for raw in git_pieces([git + ["rev-list", "--all", "--objects"]], b"\n", limit):
            obj, _, name = raw.decode("utf-8", "replace").partition(" ")
            if name and name not in found and SECRET_NAME.search(name):
                odd.setdefault(obj, name)
        if odd:                                  # a name seen only in this second list: it counts when it is a file, not a folder
            kinds = subprocess.run(git + ["cat-file", "--batch-check=%(objectname) %(objecttype)"],
                                   input="\n".join(odd).encode() + b"\n", capture_output=True, timeout=limit, env=GIT_ENV)
            if kinds.returncode != 0:
                return None
            for ln in kinds.stdout.decode("utf-8", "replace").split("\n"):
                obj, _, kind = ln.partition(" ")
                if kind == "blob" and obj in odd:
                    found.add(odd[obj])
    except (OSError, subprocess.SubprocessError):
        return None
    return sorted(found)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--session", required=True)
    ap.add_argument("--project", required=True)
    ap.add_argument("--out-root")
    ap.add_argument("--tested", action="store_true", help="a fresh reader tested HANDOFF.md")
    ap.add_argument("--no-copy", action="store_true", help="no project.zip and no repo.bundle")
    ap.add_argument("--history", choices=("auto", "yes", "no"), default="auto",
                    help="repo.bundle: auto = only when no file in the history is named like a secret; yes = also then; no = never")
    ap.add_argument("--max-copy-mb", type=float, default=25)
    a = ap.parse_args()
    project = os.path.abspath(a.project)
    if "${" in a.session or not a.session.strip():
        sys.exit("export: no chat id was passed")
    log = find_log(os.path.basename(a.session.strip()))
    if not log:
        sys.exit(f"export: no saved log for chat {a.session}")
    if not os.path.isfile(os.path.join(project, "HANDOFF.md")):
        sys.exit(f"export: {project}/HANDOFF.md doesn't exist yet: write it first")
    root = os.path.abspath(a.out_root) if a.out_root else os.path.join(project, "handover-export")
    name = f"{os.path.basename(project) or 'project'}-{datetime.now().strftime('%Y%m%d-%H%M%S')}"
    final, part = os.path.join(root, name), os.path.join(root, "." + name + ".partial")
    os.makedirs(part)
    try:
        open(os.path.join(part, ".gitignore"), "w").write("*\n")
        open(os.path.join(part, "HANDOFF.md"), "w", encoding="utf-8").write(
            mask(open(os.path.join(project, "HANDOFF.md"), encoding="utf-8", errors="replace").read()))
        n_user = write_conversation(os.path.join(part, "conversation.md"), conversation(log), os.path.basename(log)[:-6])
        files, cut = project_files(project)
        total, rows, readable = 0, [], []
        for p in files:
            rel = os.path.relpath(p, project)
            try:
                size = os.path.getsize(p)
                rows.append(f"{sha(p, size)}  {size:>10}  {rel}")
                total += size
                readable.append(p)
            except OSError as e:
                rows.append(f"(unreadable: {e.strerror or type(e).__name__})  {'?':>10}  {rel}")
        open(os.path.join(part, "files.txt"), "w", encoding="utf-8").write(
            f"# {len(files)} files under {project}" + (f" (the list stops at {MAX_FILES})" if cut else "")
            + f", {total} bytes; folders left out: {', '.join(sorted(SKIP_DIRS))}\n" + "\n".join(rows) + "\n")
        limit = a.max_copy_mb * 1024 * 1024
        copy_line, left_out = "", []
        if a.no_copy:
            copy_line = "; no copy of them was made"
        elif cut:
            copy_line = f"; there were more than {MAX_FILES}, so no copy was made and they stay where they are"
        elif total > limit:
            copy_line = f"; they came to {total / 1048576:.0f} MB, more than the {a.max_copy_mb:.0f} MB limit, so they stay where they are"
        else:
            with zipfile.ZipFile(os.path.join(part, "project.zip"), "w", zipfile.ZIP_DEFLATED, strict_timestamps=False) as z:
                for p in readable:
                    rel = os.path.relpath(p, project).replace(os.sep, "/")
                    if SECRET_NAME.search(rel):
                        left_out.append(rel)
                        continue
                    try:
                        z.write(p, rel)
                    except OSError:
                        left_out.append(rel)
            copy_line = "; `project.zip` holds a copy of them" + (
                f", without {len(left_out)} file(s) whose names look like secrets or that couldn't be read: "
                + ", ".join(left_out[:10]) + ("…" if len(left_out) > 10 else "") if left_out else "")
        bundle_line, in_history, history, checked = ".", [], "none", True
        if not a.no_copy and os.path.isdir(os.path.join(project, ".git")):
            b = os.path.join(part, "repo.bundle")
            # the bundle is the whole raw history: every branch, files deleted since, folders the copy skips. Its file names are held to
            # the copy's rule: with a file named like a secret anywhere in it, it stays out (--history yes puts it in all the same)
            listed = None if a.history == "no" else history_secrets(project)
            in_history, checked = listed or [], listed is not None
            held = (f"{len(in_history)} file(s) whose names look like secrets: " + ", ".join(in_history[:10])
                    + ("…" if len(in_history) > 10 else ""))
            if a.history == "no":
                history, bundle_line = "left", "; its git history stays in the project's own `.git`."
            elif not checked and a.history != "yes":
                history = "unchecked"
                bundle_line = "; its git history stays in the project's own `.git` (it couldn't be checked for files named like secrets)."
            elif in_history and a.history != "yes":
                history, bundle_line = "named", f"; its git history stays in the project's own `.git`, because it holds {held}."
            else:
                r = subprocess.run(["git", "-C", project, "bundle", "create", b, "--all"], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=600)
                if r.returncode == 0 and os.path.getsize(b) <= limit:
                    history = "in"
                    bundle_line = (", and `repo.bundle` holds its git history (`git clone repo.bundle` restores it). The bundle is the "
                                   "whole history, raw: every branch, and files deleted since or left out of the copy; "
                                   + ("it couldn't be checked for files named like secrets." if not checked
                                      else f"it holds {held}; names were checked, not contents." if in_history
                                      else "no file in it is named like a secret (names were checked, not contents)."))
                else:
                    if os.path.exists(b):
                        os.remove(b)
                    history, bundle_line = "left", "; its git history stays in the project's own `.git`."
        tested = ("It was tested: a reader who knew nothing else answered five questions from it alone." if a.tested
                  else "It was not tested by a separate reader.")
        open(os.path.join(part, "START.md"), "w", encoding="utf-8").write(
            START.format(when=datetime.now().strftime("%Y-%m-%d %H:%M"), project=project, tested=tested,
                         copy_line=copy_line, bundle_line=bundle_line))
        os.rename(part, final)
    except BaseException:
        print(f"export: failed; the unfinished folder {part} was removed", file=sys.stderr)
        shutil.rmtree(part, ignore_errors=True)
        raise
    named = ", ".join(in_history[:10]) + ("…" if len(in_history) > 10 else "")
    print(f"EXPORT: {final}")
    print(f"  START.md, HANDOFF.md, conversation.md ({n_user} messages from the user), files.txt ({len(files)} files, "
          f"{total / 1048576:.1f} MB)" + (", project.zip" if os.path.exists(os.path.join(final, "project.zip")) else "")
          + ((", repo.bundle (the whole raw git history; " + ("it couldn't be checked for files named like secrets" if not checked
                                                              else f"it holds {len(in_history)} file(s) named like secrets: {named}; names were checked, not contents"
                                                              if in_history else "names were checked, not contents") + ")")
             if history == "in" else "")
          + (f"; left out of the copy: {', '.join(left_out[:10])}" if left_out else "")
          + (f"; no repo.bundle: the git history holds {len(in_history)} file(s) named like secrets: {named} "
             "(--history yes puts it in all the same)" if history == "named"
             else "; no repo.bundle: the git history couldn't be checked for files named like secrets (--history yes puts it in all the same)"
             if history == "unchecked" else ""))


if __name__ == "__main__":
    main()
