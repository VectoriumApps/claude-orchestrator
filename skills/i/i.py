#!/usr/bin/python3 -I
"""/i, "did I get what I asked for": the check's fixed steps. It only reads the thing being checked and writes
only in the check's own folder ($I_HOME, default ~/i-checks).

  i.py new --target PATH [--title WORDS] [--keep NAME ...] [--no-copy [--private]]
        open a check: record the original and make a clean test copy to try things on. The copy leaves out the
        builder's view (.git, HANDOFF, WORKLOG, DEVLOG and similar notes; --keep NAME keeps one) and
        rebuildable folders (node_modules, .venv, __pycache__, .cache); links that lead out of the copy become
        plain notes, and special files are left out. --no-copy: look only (live systems); add --private for
        personal documents (no names kept in the record, no pictures). Paths that match the regular expression in
        $I_PRIVATE (if set) are always private; no folder name is private by itself.
  i.py new --url URL [--title WORDS]       a check of something that only runs elsewhere: nothing is copied
  i.py fresh CHECK                        another clean copy from the original (for rechecking a failure)
  i.py shot CHECK URL_OR_FILE NAME        a picture of a page (headless Chromium) in CHECK/pictures/NAME.png
  i.py done CHECK                         prove the original wasn't changed by the check
  i.py clean CHECK                        delete the check's test copies (the record, pictures and scorecard stay)
  i.py list                               the checks so far

CHECK is a check id or its folder. A check never changes the original: testers work on a copy only.
"""
import hashlib
import json
import os
import pathlib
import re
import shutil
import signal
import stat
import subprocess
import sys
import tempfile
import time

# print as UTF-8 everywhere: Windows' Python otherwise prints in its code page and fails on other characters
for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass

HOME = os.path.realpath(os.path.expanduser("~"))
I_HOME = os.path.realpath(os.environ.get("I_HOME") or os.path.join(HOME, "i-checks"))
# a synced folder (for example a cloud drive), only if I_CLOUD names it: no whole top folder of it is checked
CLOUD = os.path.realpath(os.environ["I_CLOUD"]) if os.environ.get("I_CLOUD") else None
MAX_FILES = int(os.environ.get("I_MAX_FILES", "50000"))
MAX_BYTES = int(os.environ.get("I_MAX_MB", "2048")) * 2**20
RESERVE = 5 * 2**30  # disk kept free
NOT_RECORDED = {".git", "__pycache__"}  # tools change these when only reading (git status, running python)
REBUILT = {"node_modules", ".venv", "venv", "__pycache__", ".cache", ".pytest_cache"}
BUILDER_VIEW = re.compile(r"^(\.git|HANDOFF.*\.md|WORKLOG.*\.md|DEVLOG.*\.md|DONE.*\.md|NOTES?\.md|CHANGES\.md|\.claude)$", re.I)
# private places: only what $I_PRIVATE, --private or the profile marks; no folder name is private by itself
TOPS = {HOME, "/", "/home", "/var/tmp", "/tmp"} | ({CLOUD} if CLOUD else set())


class Bad(Exception):
    pass


def now():
    return time.strftime("%Y-%m-%d %H:%M:%S")


def under(p, root):
    p, root = os.path.normcase(p), os.path.normcase(root)   # Windows: either case, back-slashes
    return p == root or p.startswith(root.rstrip("/" + os.sep) + os.sep)


def is_private(t):
    """Paths that match the user's own pattern in $I_PRIVATE, if set; no folder name is private by itself."""
    extra = os.environ.get("I_PRIVATE")
    try:
        return bool(extra and re.search(extra, t, re.I))
    except re.error:
        raise Bad("I_PRIVATE is not a valid regular expression; correct it or unset it")


def record(root, private=False, limit=None):
    """Every file and folder under root except tool caches: {path: [size, mtime_ns] / "dir" / "link"}.
    For private targets the names are stored as hashes, so the record holds no names."""
    out, errors = {}, []

    def key(rel):
        return hashlib.sha256(rel.encode()).hexdigest()[:24] if private else rel
    if not os.path.isdir(root):
        st = os.lstat(root)
        return {key("."): [st.st_size, st.st_mtime_ns]}, errors
    for d, subs, names in os.walk(root, onerror=lambda e: errors.append(f"can't read {e.filename}: {e.strerror}")):
        subs[:] = [s for s in subs if s not in NOT_RECORDED and not under(os.path.realpath(os.path.join(d, s)), I_HOME)]
        for s in subs:
            p = os.path.join(d, s)
            out[key(os.path.relpath(p, root))] = "link" if os.path.islink(p) else "dir"
        for n in names:
            p = os.path.join(d, n)
            try:
                st = os.lstat(p)
            except OSError as e:
                errors.append(f"can't read {p}: {e.strerror}")
                continue
            out[key(os.path.relpath(p, root))] = "link" if stat.S_ISLNK(st.st_mode) else [st.st_size, st.st_mtime_ns]
        if limit and len(out) > limit:
            raise Bad(f"it holds more than {limit} files and folders; name a smaller part to check")
    return out, errors


def copy_clean(src, dst, keep):
    """Copy src to dst for testing. Returns notes on what was left out or changed."""
    notes = {"left out (the builder's view)": [], "left out (rebuilt by tools; not installed in the copy)": [],
             "links that led out of the copy, now plain notes": [], "special files left out": []}
    src = os.path.realpath(src)
    for d, subs, names in os.walk(src):
        rel_d = os.path.relpath(d, src)
        out_d = os.path.join(dst, rel_d) if rel_d != "." else dst
        os.makedirs(out_d, exist_ok=True)
        for s in list(subs):
            r = os.path.normpath(os.path.join(rel_d, s))
            p = os.path.join(d, s)
            if BUILDER_VIEW.match(s) and s not in keep:
                notes["left out (the builder's view)"].append(r + "/")
                subs.remove(s)
            elif s in REBUILT:
                notes["left out (rebuilt by tools; not installed in the copy)"].append(r + "/")
                subs.remove(s)
            elif os.path.islink(p):
                subs.remove(s)
                names.append(s)  # handled as a link below
        for n in names:
            r = os.path.normpath(os.path.join(rel_d, n))
            p, q = os.path.join(d, n), os.path.join(out_d, n)
            st = os.lstat(p)
            if BUILDER_VIEW.match(n) and n not in keep:
                notes["left out (the builder's view)"].append(r)
            elif stat.S_ISLNK(st.st_mode):
                target = os.readlink(p)
                inside = under(os.path.realpath(os.path.join(d, target)), src) and not os.path.isabs(target)
                if inside:
                    try:
                        os.symlink(target, q)
                    except OSError:
                        with open(q, "w", encoding="utf-8") as f:
                            f.write(f"[i.py: this was a link to {target}; this system could not make it here]\n")
                        notes.setdefault("links this system could not make, now plain notes", []).append(r)
                else:
                    with open(q, "w", encoding="utf-8") as f:
                        f.write(f"[i.py: this was a link to {target}, which leads out of the test copy]\n")
                    notes["links that led out of the copy, now plain notes"].append(f"{r} -> {target}")
            elif stat.S_ISREG(st.st_mode):
                shutil.copy2(p, q)
            else:
                notes["special files left out"].append(r)
    return {k: v for k, v in notes.items() if v}


def mentions_original(copy, original):
    """Text files in the copy that name the original's own path (they would act on the original)."""
    hits, seen = [], 0
    needle = original.encode()
    for d, subs, names in os.walk(copy):
        for n in names:
            p = os.path.join(d, n)
            seen += 1
            if seen > 5000 or len(hits) >= 10:
                return hits
            try:
                if os.path.islink(p) or os.path.getsize(p) > 2**20:
                    continue
                if needle in open(p, "rb").read():
                    hits.append(os.path.relpath(p, copy))
            except OSError:
                continue
    return hits


def check_dir(arg):
    """A check's folder: directly inside $I_HOME (after links are resolved), holding check.json."""
    d = os.path.realpath(arg if os.path.isabs(arg) else os.path.join(I_HOME, arg))
    inside = os.path.normcase(os.path.dirname(d)) == os.path.normcase(I_HOME)
    if re.search(r"[/\\]", arg) and not os.path.isabs(arg) or not inside or not os.path.isfile(os.path.join(d, "check.json")):
        raise Bad(f"no check {arg!r} in {I_HOME} (see: i.py list)")
    return d


def load(cd):
    return json.load(open(os.path.join(cd, "check.json"), encoding="utf-8"))


def save(cd, info):
    tmp = os.path.join(cd, "check.json.tmp")
    json.dump(info, open(tmp, "w", encoding="utf-8"), indent=1)
    os.replace(tmp, os.path.join(cd, "check.json"))


def new_copy(cd, info):
    t = info["target"]
    n = 1 + sum(1 for x in os.listdir(cd) if x.startswith("copy"))
    dst = os.path.join(cd, "copy" if n == 1 else f"copy-{n}", os.path.basename(t.rstrip("/")) or "target")
    if os.path.isdir(t):
        notes = copy_clean(t, dst, set(info.get("keep", [])))
    else:
        os.makedirs(os.path.dirname(dst))
        shutil.copy2(t, dst)
        notes = {}
    return dst, notes


def print_copy(dst, notes, original):
    print(f"Test copy: {dst}  (testers work only here)")
    for k, v in notes.items():
        print(f"  {k}: {', '.join(v[:8])}{' ...and ' + str(len(v) - 8) + ' more' if len(v) > 8 else ''}")
    hits = mentions_original(dst, original) if os.path.isdir(dst) else []
    if hits:
        print(f"  WARNING: these files in the copy name the original's path, so running them could act on the original: "
              f"{', '.join(hits)}. Tell the tester not to run them, or test them by reading only.")


def cmd_new(target, url, title, copy, keep, private_flag=False):
    if bool(target) == bool(url):
        raise Bad("give either --target PATH or --url URL")
    os.makedirs(I_HOME, exist_ok=True)
    slug = re.sub(r"[^a-z0-9]+", "-", (title or os.path.basename((target or "").rstrip("/")) or "check").casefold()).strip("-")[:30] or "check"
    info = {"title": title or "", "created": now(), "target": None, "url": url, "copy": None, "keep": keep}
    t = None
    if target:
        t = os.path.realpath(target)
        if not os.path.exists(t):
            raise Bad(f"{target} doesn't exist")
        if t in TOPS or (CLOUD and (under(CLOUD, t) or (under(t, CLOUD) and os.sep not in os.path.relpath(t, CLOUD)))):
            raise Bad(f"{t} is a whole top folder; name the thing itself")
        if under(t, I_HOME) or under(I_HOME, t):
            raise Bad("the target and the checks' folder overlap; name the thing itself")
        private = private_flag or is_private(t)
        if private and copy:
            raise Bad(f"{t} is private (it matches I_PRIVATE, or --private was given): check it with --no-copy --private "
                      "(look only; nothing is copied, no names kept, no pictures)")
        info.update(target=t, private=private)
    cid = time.strftime("%Y%m%d-%H%M%S-") + slug
    while os.path.exists(os.path.join(I_HOME, cid)):
        cid += "x"
    cd = os.path.join(I_HOME, cid)
    os.makedirs(os.path.join(cd, "pictures"))
    try:
        if t:
            rec, errors = record(t, private=info["private"], limit=MAX_FILES)
            size = sum(v[0] for v in rec.values() if isinstance(v, list))
            if copy:
                if size > MAX_BYTES:
                    raise Bad(f"{t} is too big to copy for a test ({size // 2**20} MB); name a smaller part, or --no-copy")
                if shutil.disk_usage(I_HOME).free - size < RESERVE:
                    raise Bad("not enough free disk for a test copy (5 GB are kept free)")
            json.dump({"target": "(private: names not kept)" if info["private"] else t, "recorded": now(),
                       "files": rec, "errors": len(errors)}, open(os.path.join(cd, "before.json"), "w", encoding="utf-8"))
            if copy:
                dst, notes = new_copy(cd, info)
                info.update(copy=dst, copy_notes=notes)
        info["check"] = cid
        save(cd, info)
    except BaseException:
        shutil.rmtree(cd, ignore_errors=True)  # no half-made check is left behind
        raise
    print(f"I CHECK: {cid}\nCheck folder: {cd}")
    if info.get("copy"):
        print_copy(info["copy"], info["copy_notes"], t)
        print(f"Original: {t}  (recorded; never written)")
    elif t:
        print(f"Original: {t}  (recorded; look only, no copy)")
    else:
        print(f"URL: {url}  (look only: nothing is copied or recorded)")
    print(f"Pictures go in {cd}/pictures; the scorecard in {cd}/scorecard.md.")
    return 0


def cmd_fresh(cd):
    info = load(cd)
    if not info.get("copy"):
        raise Bad("this check has no test copy (look only); recheck by looking again")
    dst, notes = new_copy(cd, info)
    print_copy(dst, notes, info["target"])
    return 0


def browser():
    for name in ("chromium", "chromium-browser", "google-chrome"):
        p = shutil.which(name)
        if p:
            return p
    return None


def cmd_shot(cd, what, name):
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,60}", name or ""):
        raise Bad("a picture name is letters, digits, - and _ (up to 60)")
    info = load(cd)
    if info.get("private"):
        raise Bad("this check is of private material: no pictures")
    if re.match(r"^(https?|file)://", what):
        url = what
    else:
        if not os.path.exists(what):
            raise Bad(f"{what} doesn't exist")
        url = pathlib.Path(os.path.realpath(what)).as_uri()
    exe = browser()
    if not exe:
        raise Bad("no Chromium on this machine, so no pictures")
    out = os.path.join(cd, "pictures", name + ".png")
    prof = tempfile.mkdtemp(prefix=".browser-profile-", dir=cd)
    try:
        proc = subprocess.Popen([exe, "--headless=new", "--disable-gpu", "--no-first-run", "--hide-scrollbars",
                                 "--virtual-time-budget=5000", f"--user-data-dir={prof}", "--window-size=1280,1600",
                                 f"--screenshot={out}", url], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                                encoding="utf-8", errors="replace", start_new_session=True)
        try:
            so, se = proc.communicate(timeout=90)
        except subprocess.TimeoutExpired:
            os.killpg(proc.pid, signal.SIGKILL) if hasattr(os, "killpg") else proc.kill()  # the browser's helpers too
            proc.communicate()
            raise Bad("the browser took more than 90 s and was stopped")
    finally:
        shutil.rmtree(prof, ignore_errors=True)
    if not os.path.isfile(out) or os.path.getsize(out) == 0:
        why = [l for l in (se or so or "").splitlines() if "ERROR" in l or "rror" in l][-1:] or ["no reason given"]
        raise Bad(f"no picture was made ({why[0][-200:]})")
    print(f"I SHOT: {out}")
    return 0


def cmd_done(cd):
    info = load(cd)
    if not info.get("target"):
        info.update(done=now())
        save(cd, info)
        print("I DONE: nothing was recorded for this check (a URL): there is no original here to compare.")
        return 0
    before = json.load(open(os.path.join(cd, "before.json"), encoding="utf-8"))
    after, _ = record(info["target"], private=info.get("private", False))
    b = before["files"]
    added, gone = sorted(set(after) - set(b)), sorted(set(b) - set(after))
    changed = sorted(k for k in set(b) & set(after) if b[k] != after[k])
    info.update(done=now(), original_unchanged=not (added or gone or changed))
    save(cd, info)
    if info["original_unchanged"]:
        print(f"I DONE: the original is unchanged - all {len(b)} entries as recorded at {before['recorded']} "
              "(tool caches such as .git and __pycache__ aren't compared).")
        return 0
    print(f"I DONE: THE ORIGINAL CHANGED during the check ({len(added)} new, {len(gone)} gone, {len(changed)} changed)"
          + (":" if not info.get("private") else " (private: names not shown)."))
    if not info.get("private"):
        for k in added[:10] + gone[:10] + changed[:10]:
            print(f" - {k}: {'new' if k in added else 'gone' if k in gone else 'changed'}")
    print("It may be someone else's work going on at the same time; say so in the scorecard.")
    return 1


def cmd_clean(cd):
    gone = [x for x in os.listdir(cd) if x == "copy" or x.startswith("copy-")]
    for x in gone:
        shutil.rmtree(os.path.join(cd, x))
    print(f"I CLEAN: removed {len(gone)} test cop{'y' if len(gone) == 1 else 'ies'}; the record, pictures and scorecard stay in {cd}.")
    return 0


def cmd_list():
    if not os.path.isdir(I_HOME):
        print("No checks yet.")
        return 0
    for n in sorted(os.listdir(I_HOME)):
        try:
            i = json.load(open(os.path.join(I_HOME, n, "check.json"), encoding="utf-8"))
        except (OSError, ValueError):
            continue
        sc = "scorecard" if os.path.isfile(os.path.join(I_HOME, n, "scorecard.md")) else "no scorecard yet"
        print(f"{n}  {'(private)' if i.get('private') and not i.get('copy') else i.get('target') or i.get('url')}  {sc}")
    return 0


def main(a):
    def opt(name, many=False):
        v = [a[i + 1] for i, x in enumerate(a) if x == name and i + 1 < len(a)]
        return v if many else (v[-1] if v else None)
    try:
        if a[:1] == ["new"]:
            return cmd_new(opt("--target"), opt("--url"), opt("--title"), "--no-copy" not in a, opt("--keep", True),
                           "--private" in a)
        if a[:1] == ["fresh"] and len(a) == 2:
            return cmd_fresh(check_dir(a[1]))
        if a[:1] == ["shot"] and len(a) == 4:
            return cmd_shot(check_dir(a[1]), a[2], a[3])
        if a[:1] == ["done"] and len(a) == 2:
            return cmd_done(check_dir(a[1]))
        if a[:1] == ["clean"] and len(a) == 2:
            return cmd_clean(check_dir(a[1]))
        if a[:1] == ["list"]:
            return cmd_list()
        print(__doc__)
        return 2
    except Bad as e:
        print(f"I: refused - {e}")
        return 2
    except Exception as e:  # one plain line, never a traceback
        print(f"I: failed - {type(e).__name__}: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
