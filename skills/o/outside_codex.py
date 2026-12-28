"""Codex (OpenAI) as an outside reviewer: called by outside.py only.

The brief and the files go to Codex in its prompt, so it needs no tool. Its shell, web search, apps, plugins, browser, hooks and
the like are switched off, its own read-only sandbox stays on, and it runs in ours (outside_box.py) with an empty home that holds
only the sign-in file, read-only. Before each review Codex shows, without a network, which tools it would offer (`codex debug
prompt-input`); a tool this file doesn't know means no review until the user accepts its name. While it runs, its event stream
and its own session file are watched: the first tool call stops the run, and such a run is never used.
The sign-in: the runner reads its type and two times (last renewal, end of the access token), because a renewal inside the
sandbox would be lost; Codex itself reads the file to sign in. Nothing of it is printed, logged or copied.
"""
import base64, json, os, re, shutil, stat, tempfile, threading, time
from datetime import datetime

REAL_HOME = os.path.realpath(os.environ.get("CODEX_HOME") or os.path.join(os.path.expanduser("~"), ".codex"))
AUTH = os.path.join(REAL_HOME, "auth.json")
HOME = "/home/reviewer"
WORK = HOME + "/work"
INSIDE = "/opt/codex"                    # where the program is bound
FAMILIES = ("astra", "sol")              # OpenAI's strongest family first
NAME = re.compile(r"gpt-([0-9]{1,3})(?:\.([0-9]{1,3}))?-([a-z]{2,20})")
RENEW_DAYS = 7                           # Codex renews a ChatGPT sign-in about 8 days after the last renewal
SESSIONS_MAX = 64 * 1024 * 1024
SIGN_IN = "the user signs in with `codex login` in a terminal"
SIGNED_OUT = re.compile(r"not (?:logged|signed) in|please (?:log|sign) in|log out and sign in|sign in again|codex login|unauthori[sz]ed"
                        r"|(?:status|http|code|error)\W{0,3}401\b|token (?:has )?expired|refresh token (?:has expired|was already used"
                        r"|was revoked|is invalid)|could not be refreshed|re-?authenticate", re.I)
OFF = ("shell_tool unified_exec code_mode_host multi_agent multi_agent_v2 apps plugins remote_plugin plugin_discovery_prefetch browser_use "
       "browser_use_external browser_use_full_cdp_access computer_use in_app_browser image_generation view_image hooks tool_suggest "
       "skill_search skill_mcp_dependency_install workspace_dependencies goals sleep_tool memories shell_snapshot in_app_local_automation "
       "daemon_auto_start unbounded_connection_retries guardian_approval plugin_sharing tool_call_mcp_elicitation auth_elicitation "
       "code_mode_host_grpc model_catalog_lookup statsig_gates incremental_exec_tools daemon_updates external_agent_memory_import").split()
# What Codex can't switch off (0.166 to 0.180). None of it can do anything in a review: the JavaScript runner has no host to run
# in, the rest are messages to the user and helper agents, and a call to any of them stops the run.
TOOLS = {"functions", "functions.exec", "functions.wait", "functions.request_user_input", "functions.request_user_input_async",
         "functions.send_message_to_user_async", "collaboration", "collaboration.followup_task", "collaboration.interrupt_agent",
         "collaboration.list_agents", "collaboration.send_message", "collaboration.spawn_agent", "collaboration.wait_agent"}
GROUPS = {"message_user"}                # groups of tools Codex only names, without showing them
QUIET = {"agent_message", "assistant_message", "reasoning", "error"}
ITEMS_OK = {"message", "reasoning", "compaction", "compaction_summary", "ghost_snapshot", "configuration_update"}
TOOL_TYPE = re.compile(r"call(?:_?output)?$|_output$|call_?(?:begin|end)$|^(?:command_?execution|file_?change|web_?search|image_?view"
                       r"|image_?generation|local_?shell|exec_?command|patch_?apply|apply_?patch|mcp_?tool|mcp_approval|mcp_list_tools"
                       r"|tool_?search|dynamic_?tool|sub_?agent)", re.I)
TOOL_EVENT = re.compile(r"^(?:exec_command|exec_approval|terminal_interaction|view_image|request_permissions|request_user_input|dynamic_tool"
                        r"|elicitation|apply_patch|patch_apply|turn_diff|plan_update|hook_|collab_|sub_agent|mcp_tool|web_search"
                        r"|image_generation)|tool_call|_call(?:_|$)", re.I)
GROUP_HINT = re.compile(r"deferred[\W_]{0,3}(?:[a-z]+[\W_]{1,3}){0,2}(?:tool|namespace)|(?:tool|namespace)s?[\W_]{1,3}(?:[a-z]+[\W_]{1,3}){0,3}deferred", re.I)
GROUP_LINE = re.compile(r"(?m)^[ \t]*- ([A-Za-z_][A-Za-z0-9_.-]{0,99})(?=[ \t]*(?:\(|:|$))")


# ---- the program and the sign-in ----

def _elf(p):
    try:
        with open(p, "rb") as f:
            return f.read(4) == b"\x7fELF"
    except OSError:
        return False


def program():
    """(what to bind, where, the program's place inside) of the installed Codex, or None. The npm package's codex is a small
    script beside the real program; the standalone install has the program itself."""
    arch = os.uname().machine
    plat, triple = {"x86_64": ("linux-x64", "x86_64-unknown-linux-musl"), "aarch64": ("linux-arm64", "aarch64-unknown-linux-musl")}.get(arch, ("", ""))
    for c in (shutil.which("codex"), os.path.join(REAL_HOME, "packages", "standalone", "current", "bin", "codex")):
        p = os.path.realpath(c) if c else ""
        if os.path.basename(p) == "codex.js" and triple:
            root = os.path.dirname(os.path.dirname(p))
            p = next((x for x in (f"{root}/node_modules/@openai/codex-{plat}/vendor/{triple}/bin/codex",
                                  f"{root}/../codex-{plat}/vendor/{triple}/bin/codex", f"{root}/vendor/{triple}/bin/codex") if _elf(x)), "")
        if not p or not _elf(p):
            continue
        tree = os.path.dirname(os.path.dirname(os.path.realpath(p)))
        own = os.path.basename(os.path.dirname(p)) == "bin" and (os.path.exists(tree + "/codex-package.json") or os.path.basename(tree) == triple)
        return (tree, INSIDE, INSIDE + "/bin/codex") if own else (p, INSIDE + "/codex", INSIDE + "/codex")
    return None


def sign_in(minutes):
    """None when the sign-in lasts the review, else why not."""
    renew = "a review can't renew it: start Codex once yourself (or run `codex login`), then try again"
    try:
        with open(AUTH, encoding="utf-8") as f:
            a = json.load(f)
    except (OSError, ValueError):
        return (f"no sign-in file ({AUTH}); {SIGN_IN} (a sign-in kept in the system's keyring can't be used here: Codex's setting "
                'cli_auth_credentials_store must be "file")')
    if not isinstance(a, dict) or a.get("auth_mode") != "chatgpt" or not isinstance(a.get("tokens"), dict):
        return f"not signed in with a ChatGPT plan (reviews never use an API key, which costs per use); {SIGN_IN}"
    try:
        age = (time.time() - datetime.fromisoformat(str(a["last_refresh"])[:26].rstrip("Z") + "+00:00").timestamp()) / 86400
        part = str(a["tokens"]["access_token"]).split(".")[1]
        end = float(json.loads(base64.urlsafe_b64decode(part + "=" * (-len(part) % 4)))["exp"])
    except (KeyError, IndexError, ValueError, TypeError):
        return f"the sign-in's times can't be read, and {renew}"
    if age > RENEW_DAYS:
        return f"the sign-in is due for renewal, and {renew}"
    if end < time.time() + minutes * 60 + 900:
        return f"the sign-in ends before a review would, and {renew}"
    return None


# ---- Codex in the sandbox ----

def call(prog, args, secs, stdin=None, sessions=None, net=False, watch=None, poll=None):
    """One codex command in the sandbox; no network but for the review itself."""
    import outside_box
    env = {"PATH": "/usr/bin:/bin", "HOME": HOME, "CODEX_HOME": HOME + "/.codex", "USER": "reviewer", "LOGNAME": "reviewer", "TERM": "dumb",
           "NO_COLOR": "1", "LANG": "C.UTF-8", "TZ": "UTC"}
    binds = [("ro", prog[0], prog[1]), ("ro", os.path.realpath(AUTH), HOME + "/.codex/auth.json")]
    if sessions:
        binds.append(("rw", sessions, HOME + "/.codex/sessions"))
    with outside_box.Box() as b:
        return b.run(b.args(env, binds, WORK, net) + [prog[2]] + args, secs, stdin, watch, poll)


def features(prog):
    """The names of the features the installed Codex has; it refuses to start when told to switch off one it doesn't know."""
    rc, out, err, why = call(prog, ["features", "list"], 60)
    return {x.split()[0] for x in out.splitlines() if x.split()} if rc == 0 and not why else set()


def config(model, effort, known):
    c = ["-c", 'web_search="disabled"', "-c", 'approval_policy="never"', "-c", 'sandbox_mode="read-only"', "-c",
         "agents.max_concurrent_threads_per_session=1", "-c", f'model="{model}"', "-c", f'model_reasoning_effort="{effort}"']
    for f in OFF:
        c += ["--disable", f] if f in known else []
    return c


def tool_names(tools, pre=""):
    """Every name in a tool list, groups and what is in them. An entry without a name counts by its type."""
    names = set()
    for t in tools if isinstance(tools, list) else [None]:
        if not isinstance(t, dict) or not isinstance(t.get("name") or t.get("type"), str):
            return names | {"an entry that can't be read"}
        names.add(pre + (t.get("name") or t["type"]))
        if "tools" in t:
            names |= tool_names(t["tools"], pre + (t.get("name") or t["type"]) + ".")
    return names


def group_names(item):
    """The groups of tools a message of Codex's own names. The model's words and the material say nothing about tools."""
    if item.get("role") in ("assistant", "user"):
        return set()
    content, names = item.get("content"), set()
    for p in content if isinstance(content, list) else [content]:
        t = p.get("text") if isinstance(p, dict) else p
        if isinstance(t, str) and GROUP_HINT.search(t) and "No deferred tool namespaces remain" not in t:
            names |= set(GROUP_LINE.findall(t)) or {"a group that can't be read"}
    return names


def offered(prog, model, effort, known, ok):
    """None when every tool Codex would offer this model is known or accepted, else why not (Codex's own preview, no network)."""
    rc, out, err, why = call(prog, ["debug", "prompt-input"] + config(model, effort, known) + ["Review."], 120)
    try:
        items = json.loads(out[out.index("["):])
        lists = [i["tools"] for i in items if i.get("type") == "additional_tools"]
        groups = set().union(*(group_names(i) for i in items if i.get("type") == "message"))
    except (ValueError, KeyError, TypeError, AttributeError):
        return f"Codex can't show which tools it would offer ({why or f'exit {rc}'}: {' '.join((err or out[:200]).split())[-160:]})"
    if not lists:
        return "Codex's preview shows no tool list, so nobody can tell what the model would get; this version of Codex can't be used"
    new = sorted((set().union(*map(tool_names, lists)) - TOOLS | groups - GROUPS) - ok)
    return "Codex offers tools this runner doesn't know: " + ", ".join(new[:8]) + "; see \"A new tool in Codex\" in reviewers.md" if new else None


def _models(text):
    return {m["slug"]: m for m in json.loads(text)["models"] if isinstance(m, dict) and isinstance(m.get("slug"), str)}


def choose(prog, effort, known, ok):
    """(model, effort) for this review: the newest of the strongest family that the program knows, the account sees and the tool check
    passes. Raises ValueError with the reason."""
    rc, out, err, why = call(prog, ["debug", "models", "--bundled"], 60)
    try:
        mine = _models(out)
    except (ValueError, KeyError, TypeError):
        raise ValueError("the installed Codex's list of models can't be read; update Codex")
    try:
        with open(os.path.join(REAL_HOME, "models_cache.json"), encoding="utf-8") as f:
            seen = _models(f.read())                 # what this account is offered; Codex refreshes it
    except (OSError, ValueError, KeyError, TypeError):
        seen = mine
    cand = []
    for slug, m in seen.items():
        n = NAME.fullmatch(slug)
        if n and slug in mine and n.group(3) in FAMILIES and m.get("visibility") == "list":
            levels = [e.get("effort") for e in m.get("supported_reasoning_levels") or [] if isinstance(e, dict)]
            cand.append((-FAMILIES.index(n.group(3)), int(n.group(1)), int(n.group(2) or 0), slug, effort if effort in levels else "high"))
    if not cand:
        raise ValueError(f"no model of the {' or '.join(FAMILIES)} family is known to both the installed Codex and the account; update Codex")
    first = None
    for *_, slug, e in sorted(cand, reverse=True)[:3]:
        why = offered(prog, slug, e, known, ok)
        if why is None:
            return slug, e
        first = first or why
    raise ValueError(first)


def ready(R, minutes, effort):
    if not program():
        raise R.NotReady("Codex is not installed (or its program can't be found); see OUTSIDE-REVIEWERS.md")
    why = sign_in(minutes)
    if why:
        raise R.NotReady(why)


# ---- the watch on the run ----

class Sessions:
    """Codex's own record of the run: every model item, tool calls included, and the tool list the run itself offers."""

    def __init__(self, folder, ok):
        self.dir, self.ok, self.pos, self.rest = folder, ok, {}, {}
        self.why, self.tools, self.lists, self.answers, self.model, self.moved, self.odd = None, [], 0, 0, None, None, set()
        self.lock = threading.Lock()

    def poll(self):
        """Read what is new; returns why the run must stop, or None."""
        with self.lock:
            try:
                self._scan()
            except Exception as e:               # whatever goes wrong, the check fails closed
                self.why = self.why or f"Codex's record of the run can't be read ({type(e).__name__})"
        return self.why or ("Codex started a tool (" + ", ".join(sorted(set(self.tools))[:8]) + "), which a review never allows" if self.tools else None)

    def _scan(self):
        found = {}
        for root, _, files in os.walk(self.dir):
            for n in files:
                p = os.path.join(root, n)
                st = os.lstat(p)
                if not stat.S_ISREG(st.st_mode) or not n.endswith(".jsonl"):
                    raise ValueError
                found[p] = st.st_size
        if set(self.pos) - set(found) or sum(found.values()) > SESSIONS_MAX or any(found[p] < at for p, at in self.pos.items()):
            raise ValueError
        for p in sorted(found):
            with open(p, "rb") as f:
                f.seek(self.pos.get(p, 0))
                data = f.read()
            self.pos[p] = self.pos.get(p, 0) + len(data)
            *lines, self.rest[p] = (self.rest.get(p, b"") + data).split(b"\n")
            for x in lines:
                self._line(x)

    def _line(self, raw):
        if not raw.strip():
            return
        e = json.loads(raw)
        todo = [e]
        while todo:                              # a tool call or result as the kind of any part of the record
            v = todo.pop()
            if isinstance(v, dict) and isinstance(v.get("type"), str) and TOOL_TYPE.search(v["type"]):
                self.tools.append(v["type"])
            todo += [w for w in (v.values() if isinstance(v, dict) else v) if isinstance(w, (dict, list))]
        top, pl = e.get("type"), e.get("payload") if isinstance(e.get("payload"), dict) else {}
        kind = str(pl.get("type") or "")
        if top == "response_item":
            self._item(pl, kind)
        elif top == "event_msg":
            if TOOL_EVENT.search(kind):
                self.tools.append(kind)
            if kind == "model_reroute":
                self.moved = str(pl.get("to_model"))
            if kind == "raw_response_item":
                item = pl.get("item") if isinstance(pl.get("item"), dict) else {}
                self._item(item, str(item.get("type") or ""), again=True)
        elif top == "turn_context":
            self.model = pl.get("model") if isinstance(pl.get("model"), str) else self.model
        elif top == "world_state":
            st = pl.get("state") if isinstance(pl.get("state"), dict) else {}
            self._names(set(st.get("tools") or {}) - GROUPS | set(st.get("top_level_tools") or {}) - TOOLS)
        elif top == "compacted":
            for x in pl.get("replacement_history") or []:
                self._names(group_names(x) - GROUPS if isinstance(x, dict) else set())
        elif top not in ("session_meta", "token_usage_record"):
            self.odd.add(str(top))

    def _item(self, pl, kind, again=False):
        if kind == "additional_tools":
            self.lists += not again
            self._names(tool_names(pl.get("tools")) - TOOLS)
        elif kind == "message":
            self.answers += pl.get("role") == "assistant"
            self._names(group_names(pl) - GROUPS)
        elif kind not in ITEMS_OK and not kind.endswith(("_call", "_output")):
            self._names({kind or "an item without a kind"})

    def _names(self, new):
        new = sorted(new - self.ok)
        if new:
            self.why = self.why or ("the run holds tools or records this runner doesn't know: " + ", ".join(new[:8])
                                    + "; see \"A new tool in Codex\" in reviewers.md")

    def end(self):
        """After the run: the last line too, and whether the record shows what it must."""
        self.poll()
        try:
            for p in sorted(self.rest):
                self._line(self.rest[p])
        except Exception as e:
            self.why = self.why or f"Codex's record of the run can't be read ({type(e).__name__})"
        self.rest = {}
        if not self.why and not (self.lists and self.answers):
            self.why = "Codex's record of the run is incomplete, so nobody can tell which tools it had"
        return self.poll()


def tool_item(line):
    """The kind of a tool item in one line of Codex's event stream, else None."""
    try:
        e = json.loads(line)
        kind = str((e.get("item") or {}).get("type") or "an item without a kind")
        return kind if str(e.get("type", "")).startswith("item.") and kind not in QUIET else None
    except (ValueError, AttributeError):
        return None


def review(R, text, brief, files, minutes, effort):
    import outside_box
    prog, ok = program(), set(R.setting("accept", "codex") or [])
    known = features(prog)
    if "shell_tool" not in known:
        raise R.NotReady("the installed Codex doesn't list the features a review has to switch off; update Codex or this package")
    try:
        model, effort = choose(prog, effort, known, ok)
    except ValueError as e:
        raise R.NotReady(str(e))
    folder = outside_box.temp()
    try:
        ses, used = Sessions(folder, ok), []

        def watch(line):
            kind = tool_item(line)
            if kind:
                used.append(kind)
                return f"Codex started a tool ({kind}), which a review never allows"
        args = ["exec", "--ignore-user-config", "--ignore-rules", "-s", "read-only", "-m", model] + config(model, effort, known)
        rc, out, err, why = call(prog, args + ["--skip-git-repo-check", "--json", "-C", WORK, "-"], minutes * 60, text, folder, True, watch, ses.poll)
        problem = ses.end()
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    msgs, said, usage, done = [], [], {}, False
    for line in out.split("\n"):                # not splitlines(): a message may hold other line marks (U+2028)
        try:
            e = json.loads(line)
            t, item = str(e.get("type")), e.get("item") or {}
            if t == "item.completed" and item.get("type") in ("agent_message", "assistant_message"):
                msgs.append(str(item.get("text") or ""))
            if t in ("turn.failed", "error") or item.get("type") == "error":
                said.append(json.dumps(e)[:2000])
            if t == "turn.completed":
                done, usage = True, e.get("usage") or {}
            done = done and t != "turn.failed"
        except (ValueError, AttributeError):
            continue
    good = rc == 0 and done and not why and bool("".join(msgs).strip())
    firm = bool(used or ses.why and (good or why == ses.why) or ses.tools)
    notes = []
    if ses.moved or ses.model and ses.model != model:
        notes.append(f"NOT the model asked for ({model})" + (": OpenAI moved the run" if ses.moved else ""))
    if ses.odd:
        notes.append("records of a new kind, no tools: " + ", ".join(sorted(ses.odd)[:4]))
    if re.search(r"refresh(?:ed|ing)? (?:the )?(?:access |auth )?token|could not be refreshed|persist(?:ing)? (?:auth|credentials)", err + "".join(said), re.I):
        notes.append("WARNING: Codex tried to renew its sign-in, which a review can't save; if Codex asks to sign in again, run `codex login`")
    tokens = f"{usage['input_tokens']} tokens in, {usage['output_tokens']} out" if {"input_tokens", "output_tokens"} <= set(usage) else ""
    bad = (used and why) or (problem if firm or good else None) or (None if good else why or f"Codex ended without a review (exit {rc})")
    return R.Result("\n\n".join(msgs), bad, firm, "\n".join(said) + "\n" + err, err + "\n".join([""] + said), ses.moved or ses.model or model,
                    tokens, notes, timed_out=bool(why and why.startswith("no answer within")), effort=effort)
