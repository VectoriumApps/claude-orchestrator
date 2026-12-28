"""What may not go to an outside AI: keys, tokens, passwords, personal data and the user's own private words (outside.py calls this
on the exact text that is sent, before anything leaves the computer).

load() reads outside_patterns.json (only the copy this file was made for: PATTERNS_SHA256), the id key and private-words.txt; scan()
finds; verdict() decides. Any trouble (a changed or missing file, control bytes, a check that takes too long) refuses the run. A
refusal names the kind, the place and an id, never the value: a value inside a file name is masked, and the id is a keyed hash
whose key stays on this computer. The patterns are a net, not a guarantee: names and addresses are caught only through
private-words.txt.
"""
import bisect, hashlib, hmac, json, os, re, secrets, stat, time, unicodedata

HERE = os.path.dirname(os.path.realpath(__file__))
PATTERNS = os.path.join(HERE, "outside_patterns.json")
PATTERNS_SHA256 = "3ecf0cd5b9c5634820e40eed3a7063a37c7af8e8040e752fb26764605ff6367a"
SCAN_SECONDS = 120                       # ordinary text takes about 2 s per MB, and 400 KB is the most that goes out
SHOWN = 8                                # findings named in one refusal
ANSI = re.compile(r"\x1b\[[0-?]*[ -/]*[@-~]|\x1b")
NOT_TEXT = re.compile("[\x00-\x08\x0e-\x1a\x1c-\x1f\x7f]")
INVISIBLE = re.compile("[\u00ad\u0600-\u0605\u061c\u06dd\u070f\u0890\u0891\u08e2\u180e\u200b-\u200f\u202a-\u202e"
                       "\u2060-\u2064\u2066-\u206f\ufeff\ufff9-\ufffb\U000110bd\U000110cd\U00013430-\U0001343f"
                       "\U0001bca0-\U0001bca3\U0001d173-\U0001d17a\U000e0001\U000e0020-\U000e007f]")
SAME = str.maketrans({**{c: " " for c in "\u00a0\u1680\u2000\u2001\u2002\u2003\u2004\u2005\u2006\u2007\u2008\u2009\u200a\u202f\u205f\u3000"},
                      **{c: "-" for c in "\u2010\u2011\u2012\u2013\u2014\u2015\u2212\ufe58\ufe63\uff0d"}})


class Refused(Exception):
    """Why nothing may be sent; the message never holds a value."""


def load(state):
    """The patterns, the id key and the private words, ready for scan(). state: the folder with the user's own files."""
    try:
        with open(PATTERNS, "rb") as f:
            raw = f.read()
    except OSError as e:
        raise Refused(f"outside_patterns.json can't be read ({type(e).__name__})")
    if hashlib.sha256(raw).hexdigest() != PATTERNS_SHA256:
        raise Refused("outside_patterns.json is not the copy this package came with; install the package's file again (words of your own go "
                      "into private-words.txt)")
    d = json.loads(raw)
    P = {"names": dict(d["names"], agent=re.compile(d["names"]["agent_pattern"], re.I)),
         "exempt": {k: {x.lower() for x in v} for k, v in d["exempt"].items()},
         "patterns": [(x["class"], x["kind"], x["ok_by_id"], x.get("check"), re.compile(x["regex"])) for x in d["patterns"]],
         "key": _key(os.path.join(state, "id.key"))}
    words = _words(os.path.join(state, "private-words.txt"))
    if words:
        P["patterns"].append(("private", "your own word", False, None, words))
    return P


def _key(path):
    try:
        if not os.path.lexists(path):
            tmp = f"{path}.{os.getpid()}"
            with os.fdopen(os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w") as f:
                f.write(secrets.token_hex(32))
            try:
                os.link(tmp, path)               # whole or not at all, also when two start together
            except FileExistsError:
                pass
            finally:
                os.unlink(tmp)
        with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW)) as f:
            st, k = os.fstat(f.fileno()), f.read().strip()
    except OSError as e:
        raise Refused(f"the id key {path} can't be read or made ({type(e).__name__})")
    if not stat.S_ISREG(st.st_mode) or st.st_mode & 0o077 or not re.fullmatch(r"[0-9a-f]{64}", k):
        raise Refused(f"the id key {path} must be a plain file of 64 hex characters that only you can read")
    return bytes.fromhex(k)


def _words(path):
    """private-words.txt as one pattern (one word or phrase per line, # for notes), or None when there is no such file."""
    if not os.path.lexists(path):
        return None
    try:
        with open(path, encoding="utf-8") as f:
            lines = [_plain(x).strip() for x in f.read().splitlines()]
    except (OSError, UnicodeDecodeError) as e:
        raise Refused(f"{path} can't be read ({type(e).__name__})")
    words = [x for x in lines if x and not x.startswith("#")]
    if any(len(x) < 3 for x in words):
        raise Refused(f"{path}: every word needs at least 3 characters")
    if not words:
        return None
    return re.compile(r"(?i)(?<![^\W_])(?:" + "|".join(r"\s+".join(map(re.escape, w.split())) for w in sorted(words, key=len, reverse=True))
                      + r")(?![^\W_])")


def _plain(text):
    """What the patterns read: plain newlines, no colour codes, compatibility forms, odd spaces and dashes as plain ones, no
    invisible characters."""
    t = ANSI.sub("", text.replace("\r\n", "\n").replace("\r", "\n"))
    return t if t.isascii() else INVISIBLE.sub("", unicodedata.normalize("NFKC", t).translate(SAME))


# ---- is a match a real value, or a name, a placeholder, a made-up one? ----

_ARGS = r"(?:\((?:[^()]|\([^()]*\))*\)|\[(?:[^\[\]]|\[[^\[\]]*\])*\])"
_CALL = re.compile(r"[A-Za-z_$][\w$]*(?:\.[A-Za-z_$][\w$]*)*" + _ARGS + r"+(?:\.[A-Za-z_$][\w$]*" + _ARGS + r"*)*")
_OPEN = re.compile(r"(?:[A-Za-z_$][\w$]*(?:\.[A-Za-z_$][\w$]*)*[(\[])+[\w$.]*")
_PLACE = re.compile(r"\{\{.*\}\}|\$\{.*\}|\$\(.*\)|\$[A-Za-z_]\w*|%\(\w+\)[sd]|%[A-Za-z_]\w*%|<[^<>]*>|\[[A-Z _-]+\]"
                    r"|\{[^{}]*\}|(.)\1*|[*\u2022xX.#_-]+")
_FMT = r"%(?:\(\w+\))?+[-+ #0]*+\d*+(?:\.\d++)?+[sdifxr]"
_TEMPLATE = re.compile(r"\{[A-Za-z_][\w.\[\]()]*(?:![rsa])?(?::[^{}]*)?\}|\$\{|(?<![A-Za-z0-9])" + _FMT + "|" + _FMT + r"(?![A-Za-z0-9])")
_WORDS = re.compile(r"(?i)your|example|placeholder|changeme|change[-_]me|redacted|dummy|sample")
_NOT_SECRET = re.compile(
    r"[A-Z]+(?:_[A-Z0-9]+)*|[A-Za-z_$][\w$]*(?:\.[A-Za-z_$][\w$]*)+"                                       # DB_PASSWORD, settings.KEY
    r"|(?:[a-z]++(?:\d{1,3}+[a-z]*+)?+|\d{1,3}+[a-z]++|\d++)?+(?:[-_](?:[a-z]++(?:\d{1,3}+[a-z]*+)?+|\d{1,3}+[a-z]++|\d++)?+)++"   # my-tls-cert
    r"|[A-Za-z][a-z]++(?:[A-Z][a-z]*+)++"                                                                   # userPassword
    r"|(?:~|\.{1,2})?/[\w.@+-]*+(?:/[\w.@+-]++)*+/?"                                                          # a path
    r"|(?:[a-z0-9_@-]++|[A-Z][a-z0-9_@-]*+|[A-Z0-9_-]++)(?:\.[A-Za-z0-9]{1,8}+)?+"
    r"(?:/(?:[a-z0-9_@-]++|[A-Z][a-z0-9_@-]*+|[A-Z0-9_-]++)(?:\.[A-Za-z0-9]{1,8}+)?+)++/?"
    r"|(?i:none|null|nil|true|false|undefined|required|optional|disabled|enabled)")
_COUNTISH = re.compile(r"(?i)(?:^|[_.-])(?:s|counts?|num|len|length|size|max|min|limit|budget|ttl|timeout|expiry|expires|exp|age|ids?"
                       r"|index|idx|version|ver|secs?|seconds|ms|days|hours|port|retries|used|left|total|at|created|updated|modified"
                       r"|time|timestamp|ts|date|epoch)(?=$|[_.-]|(?-i:[A-Z]))")
_NAMEISH = re.compile(r"(?i)(?:^|[_.-])(?:names?|type|kind|label|field|var|env|path|file|header|param|prefix|class|attr|column|col|ref"
                      r"|key_name|id_name)(?=$|[_.-]|(?-i:[A-Z]))")


def _secretish(v, quoted, suffix):
    """A value that looks like a real secret. quoted: a string literal, so its brackets aren't code. suffix: what followed the key's
    name (DB_PASSWORD_PROD, token_count)."""
    v = re.sub(r"(?:\\[nrt])+$", "", v)
    if not quoted:
        v = v.rstrip("`*:.,;")
        extra = min(len(v) - len(v.rstrip(")")), v.count(")") - v.count("("))
        v = v[:-extra] if extra > 0 else v
    if len(v) < 8 or _PLACE.fullmatch(v) or _WORDS.search(v) or _TEMPLATE.search(v) or "://" in v:
        return False
    if v.isdigit():
        return not _COUNTISH.search(suffix)
    if _NAMEISH.search(suffix) and re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*+", v) or _NOT_SECRET.fullmatch(v):
        return False
    if not quoted and (_CALL.fullmatch(v) or _OPEN.fullmatch(v) or v[0] in "([{"):
        return False
    return bool(re.search(r"\d", v) or re.search(r"[^A-Za-z0-9_.-]", v) or len(v) >= 20)


def _luhn(d):
    return sum(n if i % 2 == 0 else n * 2 - 9 if n > 4 else n * 2 for i, n in enumerate(map(int, reversed(d)))) % 10 == 0


def _counts(check, m, ex):
    """False when a match is a known made-up value or fails its check."""
    named = [(k, g) for k, g in sorted(m.groupdict().items()) if g]
    key = next((k for k, _ in named if k.startswith("v")), None)
    value = m.group(key) if key else m.group(0)
    digits = re.sub(r"\D", "", value)
    if check == "ssn":
        return digits[-9:] not in ex["ssn"]
    if check == "luhn":
        return 13 <= len(digits) <= 19 and digits not in ex["cards"] and _luhn(digits)
    if check == "email":
        local, _, dom = value.lower().rpartition("@")
        if m.string[m.end():m.end() + 1] == "(" or dom.partition(".")[0] in ("self", "this", "cls", "super"):
            return False                         # code, not an address
        return not (dom in ex["email_domains"] or any(dom.endswith(s) for s in ex["email_domain_suffixes"]) or local in ex["email_locals"]
                    or dom.rpartition(".")[2] in ex["email_tlds"] or re.match(r"\d+(?:\.\d+)?x\.", dom))
    if check == "phone":
        d = digits[1:] if len(digits) == 11 and digits[0] == "1" else digits
        return len(d) == 10 and d[3:6] not in ex["phone_exchanges"]
    if check == "phone_intl":
        groups = re.findall(r"\d+", value)
        return 8 <= len(digits) <= 15 and (len(groups) == 1 or max(map(len, groups)) <= 6)
    if check == "secret":
        at = m.start(key) if key else m.start()
        return _secretish(value, at > 0 and m.string[at - 1] in "\"'", next((g for k, g in named if k.startswith("s")), ""))
    return True


# ---- scan and verdict ----

def _hits(text, P, deadline=None):
    """(class, kind, may be allowed by id, match) for everything found in text (already plain)."""
    for cls, kind, ok, check, rx in P["patterns"]:
        m = rx.search(text)
        while m:
            if deadline and time.monotonic() > deadline:
                raise Refused(f"the check took longer than {SCAN_SECONDS} s (material built in an unusual way); leave the slow part out")
            good = check is None or _counts(check, m, P["exempt"])
            if good:
                yield cls, kind, ok, m
            m = rx.search(text, m.end() if good else m.start() + 1)     # a match that doesn't count may hide one inside it
        if deadline and time.monotonic() > deadline:
            raise Refused(f"the check took longer than {SCAN_SECONDS} s; leave a part out")


def mask(s, P):
    """A name or path as a message may show it: every match replaced by [hidden]."""
    t, out, at = _plain(s), [], 0
    for a, b in sorted(m.span() for *_, rx in P["patterns"] for m in rx.finditer(t)):
        if b > at:
            out += [t[at:max(a, at)], "[hidden]"]
            at = b
    return "".join(out) + t[at:]


# What follows the first line of a private key, which is all its pattern finds: its headers and body, also quoted, indented, numbered or
# written with \n, up to its last line.
_SEP = r"(?:\\[nrt]|\d{1,5}+[ \t]{0,3}[:|]|-(?!----[A-Z])|[\s\"'`+,;>|*#\\()\[\]])*+"
_HEAD = (r"(?:Proc-Type|DEK-Info|Version|Comment|Hash|Charset|MessageID|Encryption|Public-Lines|Private-Lines|Private-MAC|Private-Hash"
         r"|Key-Derivation|Argon2-\w{1,20}):[^\n]*+")
_BODY = re.compile(r"(?:" + _SEP + r"(?:" + _HEAD + r"|[A-Za-z0-9+/=]{20,}+))*+(?:(?:" + _SEP + r"[A-Za-z0-9+/=]{1,19}+){0,3}+" + _SEP
                   + r"-----END[^\n-]{0,60}-----)?")
_TEXT = re.compile(r"\s{0,8}\"[^\"\n]{0,512}\"?")          # the quoted value after a name
_AFTER = {"private-key": _BODY, "putty-key": re.compile(r"[^\n]*+" + _BODY.pattern), "tunnel-secret": _TEXT}


def _value(m):
    """The secret itself in a match, without the name before it."""
    return next((v for k, v in m.groupdict().items() if k[0] == "v" and v), None) or [x for x in re.split(r"[\s\"'`:=,]+", m.group(0)) if x][-1]


def hide(text, P, sent=""):
    """(text, how many) with every key, token or password in an AI's answer or messages replaced by [hidden], a private key as a whole.
    A password or the like that stood in what was sent stays: the user allowed it. A key of a kind nobody can allow never stays."""
    t, sent = _plain(text), _plain(sent)
    spans = []
    for cls, kind, ok, m in _hits(t, P):
        if cls == "secret" and not (ok and _value(m) in sent):
            spans.append((m.start(), _AFTER[kind].match(t, m.end()).end() if kind in _AFTER else m.end()))
    if not spans:
        return text, 0
    out, at, n = [], 0, 0
    for a, b in sorted(spans):
        if b > at:
            out += [t[at:max(a, at)], "[hidden]"]
            at, n = b, n + 1
    return "".join(out) + t[at:], n


def _id(P, cls, kind, m):
    return hmac.new(P["key"], f"{cls}:{kind}:{m.group(0)}".encode(), hashlib.sha256).hexdigest()[:10]


def scan(text, P, tag):
    """{id: finding} for the text that is sent. The lines `<<<tag path>>>` and `<<<END-tag>>>` open and close the files in it, so a
    place reads path:line."""
    if NOT_TEXT.search(ANSI.sub("", text)):
        raise Refused("the material holds control bytes (a binary file, or UTF-16?), so it can't be checked; leave that file out")
    text, found, deadline = _plain(text), {}, time.monotonic() + SCAN_SECONDS
    lines = [0] + [m.end() for m in re.finditer("\n", text)]
    line = lambda off: bisect.bisect_right(lines, off)
    opens = [(m.start(), line(m.start()), mask(m.group(1), P)) for m in re.finditer(rf"(?m)^<<<{re.escape(tag)} (.*)>>>$", text)]
    starts = [o[0] for o in opens]

    def place(off):
        k = bisect.bisect_right(starts, off) - 1
        n = line(off)
        return f"the brief, line {n}" if k < 0 else f"{opens[k][2]} (its name)" if n == opens[k][1] else f"{opens[k][2]}:{n - opens[k][1]}"
    for cls, kind, ok, m in _hits(text, P, deadline):
        i = _id(P, cls, kind, m)
        f = found.setdefault(i, {"id": i, "what": f"{cls} data ({kind})", "ok": ok, "places": []})
        if len(f["places"]) < 3 and place(m.start()) not in f["places"]:
            f["places"].append(place(m.start()))
    return found


def verdict(found, allow=()):
    """Raises Refused unless every finding is allowed by its id."""
    for a in allow:
        if a not in found:
            raise Refused(f"--allow {a} names nothing found in this material")
        if not found[a]["ok"]:
            raise Refused(f"--allow {a}: {found[a]['what']} can never be allowed")
    left = sorted((f for i, f in found.items() if i not in allow), key=lambda f: (f["ok"], f["places"]))
    if left:
        parts = [f"{f['what']} at {', '.join(f['places'])} [{'id ' + f['id'] if f['ok'] else 'never allowed'}]" for f in left[:SHOWN]]
        raise Refused("the material holds data that must not go out: " + "; ".join(parts) + (f" and {len(left) - SHOWN} more" if len(left) > SHOWN else "")
                      + ". Take it out of the copy or put made-up values in its place"
                      + ("; only if the user confirms that a match with an id is made-up data, run again with --allow <id>" if any(f["ok"] for f in left) else ""))
