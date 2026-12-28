"""Grok (xAI) as an outside reviewer: called by outside.py only.

Grok gets the brief and the checked files in one message, and no file, shell or web tool and no helpers. It runs
in our sandbox (outside_box.py) with its own strict sandbox inside. Of the user's files the program sees only its own folder,
~/.grok: the sign-in (which it renews itself), its programs and caches. The user's config.toml is replaced by CONFIG for the run, and every other folder in there (earlier sessions, logs, hooks, plugins, skills, memory) is covered by an empty one made for
this run, and this run's session goes when it ends. Only the policy files (FIXED), which a company may have set, stay in force.
A review that reaches the time limit or the turn cap is resumed once, for a quick report from what it had already read.
"""
import json, os, re, shutil, time, uuid

GROK_HOME = os.path.realpath(os.environ.get("GROK_HOME") or os.path.join(os.path.expanduser("~"), ".grok"))
WORK = "/work/material"
BRIEF = "/run/grok/brief.md"
PROGRAMS = ("bin", "bundled", "bundles", "vendor", "docs", "downloads", "sandbox-bwrap-sentinel")     # folders that stay, read-only
FIXED = ("sandbox.toml", "managed_config.toml", "requirements.toml", "trusted_folders.toml")
CONFIG = """[features]
telemetry = false
feedback = false

[ui]
permission_mode = "ask"

[tools]
respect_gitignore = false
"""
TURNS, WRAP_TURNS, WRAP_SECS, GRACE = 40, 3, 600, 30
# No file, shell or web tool. Grok's own sandbox lets its file tools open ~/.grok, where its sign-in is, and its rules about paths can't
# close that: they judge a path as written, but the tools first drop blanks and quotes around it (seen 2026-12-28). So the files go in
# the message, passed on whole (--verbatim), the three file tools --tools leaves are taken away again (an empty --tools would leave every
# tool), and the rules without a path refuse every call of any tool. tests: the real program, offline, with a made-up sign-in.
NO_TOOLS = ["--tools", "read_file,grep,list_dir", "--disallowed-tools", "read_file,grep,list_dir", "--deny", "Read", "--deny", "Grep", "--deny", "MCPTool", "--deny", "*", "--verbatim"]
SIGN_IN = "the user signs in with `grok login` in a terminal"
SIGNED_OUT = re.compile(r"not authenticated|not (?:logged|signed) in|please (?:log|sign) in|run `?grok login|unauthori[sz]ed|\b401\b", re.I)
WRAP = ("Your limit for this task has been reached ({why}). You have only a few minutes left: don't call any more tools, keep your thinking "
        "short, and don't start the task over. Write your answer now, in at most about 500 words, in the form the first message asked for, "
        "from what you have already read and worked out: start with `Ran on:` and your model, then a line starting `Partial:` that names what "
        "you didn't finish, then every finding you have, most severe first, also the ones you didn't get to confirm, each of those marked "
        "`unconfirmed`; if you found nothing, what you checked.\n")


def program():
    p = shutil.which("grok") or os.path.join(GROK_HOME, "bin", "grok")
    p = os.path.realpath(p)
    return p if os.path.isfile(p) and os.access(p, os.X_OK) else None


def call(args, secs, run, material=False, net=True):
    """One grok command in the sandbox. run: this run's folder, which holds what covers the user's (home/) and, for a review
    (material), the brief and an empty folder to start in."""
    import outside_box
    os.makedirs(os.path.join(run, "home"), mode=0o700, exist_ok=True)
    p = program()
    home = os.path.dirname(GROK_HOME) if os.path.basename(GROK_HOME) == ".grok" else "/home/reviewer"
    env = {"PATH": "/usr/bin:/bin", "HOME": home, "GROK_HOME": GROK_HOME, "USER": "reviewer", "LOGNAME": "reviewer", "TERM": "dumb", "NO_COLOR": "1",
           "LANG": "C.UTF-8", "TZ": "UTC", "GROK_MEMORY": "0"}
    binds = [("rw", GROK_HOME, GROK_HOME)]
    for n in sorted(set(os.listdir(GROK_HOME)) | {"sessions", "config.toml"}):
        x, own = os.path.join(GROK_HOME, n), os.path.join(run, "home", n)
        if os.path.islink(x):
            continue
        if n in ("config.toml", "hooks-paths") or n.endswith(".md") and os.path.isfile(x):      # our settings; no hooks or standing instructions of the user's
            with open(own, "w", encoding="utf-8") as f:
                f.write(CONFIG if n == "config.toml" else "")
            binds.append(("ro", own, x))
        elif n in PROGRAMS or n in FIXED:
            binds.append(("ro", x, x))
        elif os.path.isdir(x) or n == "sessions":
            os.makedirs(own, mode=0o700, exist_ok=True)
            binds.append(("rw", own, x))
    if not p.startswith("/usr/") or p.startswith("/usr/local/"):                 # the program itself, wherever it was installed; nothing beside it
        binds.append(("ro", p, p))
    if material:
        binds += [("ro", os.path.join(run, "brief"), "/run/grok"), ("ro", os.path.join(run, "material"), WORK)]
    # Grok itself gets TERM at its limit, so it can save its session and end its answer; the sandbox ends later
    stop = ["/usr/bin/timeout", "--foreground", "-s", "TERM", "-k", str(GRACE), str(secs)]
    with outside_box.Box() as b:
        return b.run(b.args(env, binds, WORK if material else "/work", net) + stop + [p] + args, secs + 2 * GRACE + 15)


def menu():
    """(model, efforts) of Grok's frontier model in its own list, or (None, [])."""
    try:
        with open(os.path.join(GROK_HOME, "models_cache.json"), encoding="utf-8") as f:
            ms = json.load(f)["models"]
        items = [(k, v.get("info", v)) for k, v in (ms.items() if isinstance(ms, dict) else [(m["id"], m) for m in ms])]
        name, info = next((x for x in items if "frontier" in str(x[1].get("description", "")).lower()), items[0])
        return name, [e.get("value") if isinstance(e, dict) else e for e in info.get("reasoning_efforts") or []]
    except (OSError, ValueError, KeyError, TypeError, AttributeError, IndexError):
        return None, []


def ready(R, minutes, effort):
    if not program() or not os.path.isdir(GROK_HOME):
        raise R.NotReady("Grok is not installed; see OUTSIDE-REVIEWERS.md")
    if GROK_HOME.split("/")[1] == WORK.split("/")[1]:
        raise R.NotReady(f"its folder {GROK_HOME} is under /work, the name the sandbox gives to the copy, so it can't be used")
    if os.path.islink(os.path.join(GROK_HOME, "config.toml")):
        raise R.NotReady(f"{GROK_HOME}/config.toml is a link, so a review can't put its own settings in its place; make it a plain file")
    import outside_box
    run = outside_box.temp()
    try:
        for _ in (1, 2):                         # a sign-in that ran out is renewed by the first call, which still says "signed out"
            rc, out, err, why = call(["models"], 60, run)
            if not SIGNED_OUT.search(out + err):
                break
        else:
            raise R.NotReady("signed out; " + SIGN_IN)
    finally:
        shutil.rmtree(run, ignore_errors=True)
    if why or rc != 0 or "model" not in (out + err).lower():
        raise R.NotReady(f"its state is unknown (`grok models`: {why or f'exit {rc}'}); try later")


def answer(out):
    """Grok's answer: the last JSON object on stdout."""
    for x in reversed(out.strip().split("\n")):
        try:
            d = json.loads(x)
            if isinstance(d, dict):
                return d
        except ValueError:
            continue
    try:
        d = json.loads(out)
        return d if isinstance(d, dict) else {}
    except ValueError:
        return {}


def strict(run):
    """Did Grok's own strict sandbox hold in this run? From its record in the run's session folder; None: not recorded."""
    try:
        with open(os.path.join(run, "home", "sessions", "sandbox-events.jsonl"), encoding="utf-8") as f:
            seen = [bool(e.get("enforced")) for e in map(json.loads, f) if e.get("profile") == "strict"]
        return all(seen) if seen else None
    except (OSError, ValueError, AttributeError):
        return None


def review(R, text, brief, files, minutes, effort):
    import outside_box
    run, sid = outside_box.temp(), str(uuid.uuid4())
    model, offered = menu()
    pick = lambda want: next((e for e in (want, "high", "medium", "low") if e in offered), None)

    def grok(eff, secs, resume=False):
        a = ["--prompt-file", BRIEF, "--sandbox", "strict", "--output-format", "json", "--resume" if resume else "-s", sid, "--no-plan", "--no-auto-update",
             "--disable-web-search", "--no-subagents", "--max-turns", str(WRAP_TURNS if resume else TURNS)] + NO_TOOLS
        t = time.time()
        rc, out, err, why = call(a + (["-m", model] if model else []) + (["--effort", eff] if eff else []), secs, run, True)
        d = answer(out)
        done = d.get("stopReason") == "end_turn" and bool(str(d.get("text") or "").strip())
        return d, done and (rc == 0 or rc in (124, 137)), rc, err, why, rc in (124, 137) and time.time() - t >= secs - 2

    def put(name, s):
        p = os.path.join(run, name)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", encoding="utf-8") as f:
            f.write(s)
    try:
        os.makedirs(os.path.join(run, "material"))
        put("brief/brief.md", text)
        first, good, rc, err, why, late = grok(pick(effort), minutes * 60)
        d, partial, spent = first, None, [first]
        capped = first.get("stopReason") == "max_turn_requests" or first.get("subtype") == "error_max_turns" or "Error: max turns reached" in err
        if not good and not why and (late or capped):
            partial = f"it reached its {minutes}-minute limit" if late else f"it reached its {TURNS}-turn cap"
            put("brief/brief.md", WRAP.format(why=partial.replace("it reached its", "the")))
            d, good, rc, err2, why, _ = grok(pick("low"), WRAP_SECS, True)
            err += "\n--- the quick report after the limit ---\n" + err2
            spent.append(d)
            why = why or (None if good else f"{partial}, and no report came from what it had read")
        held = strict(run)
    finally:
        shutil.rmtree(run, ignore_errors=True)
    if not good and not why:
        why = f"it stopped before its answer was complete ({d.get('stopReason') or f'exit {rc}'})"
    costs = [x.get("total_cost_usd") for x in spent]
    cost = f"{sum(costs):.2f} USD by Grok's count" if all(isinstance(c, (int, float)) for c in costs) else ""
    used = ", ".join(sorted(set().union(*[x.get("modelUsage") or {} for x in spent]))) or model or "model not named"
    notes = [] if held else ["Grok's own strict sandbox was " + ("NOT applied" if held is False else "not confirmed") + " (ours held)"]
    said = "" if good else err[-4000:] + "\n" + str(d.get("message") or "")
    return R.Result(str(d.get("text") or "") if good else "", why, False, said, err, used, cost, notes, timed_out=late, effort=pick(effort) or "", partial=partial)
