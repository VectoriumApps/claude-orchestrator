"""The sandbox of the outside reviewers (outside.py): bubblewrap with an empty environment and a seccomp filter. Linux only.

What a program sees inside: /usr (without /usr/local), a few files of /etc it needs to start and to reach the internet, made-up
passwd, group and hosts files, its own /proc, /tmp, /var/tmp and host name, and what the caller binds in. No home folder, no
projects, no keys, none of the chat's environment variables, no sudo. The network is shared only when the caller asks (the
review itself); then services listening on this computer's 127.0.0.1 can be reached too. The filter lets a program open plain
internet sockets (TCP, UDP) only, so no local socket: no desktop, no session bus, no other app.
"""
import ctypes, errno, os, re, shutil, signal, socket, stat, subprocess, sys, tempfile, threading, time

VARTMP = "/var/tmp"
ENV = "/usr/bin/env"
BWRAP = shutil.which("bwrap", path="/usr/bin:/bin:/usr/sbin:/usr/local/bin") or ""
NICE = ["/usr/bin/nice", "-n", "10"] if os.path.exists("/usr/bin/nice") else []
ETC_SEEN = ("ld.so.cache", "nsswitch.conf", "host.conf", "gai.conf", "resolv.conf", "ssl/certs", "ssl/cert.pem", "ssl/openssl.cnf",
            "pki/tls/certs", "pki/tls/cert.pem", "pki/tls/openssl.cnf", "pki/ca-trust/extracted", "ca-certificates.conf",
            "crypto-policies", "mime.types", "locale.alias", "alternatives")
OURS = re.compile(r"outside-(?:box|run)\.[a-z0-9_]{8}")
STALE = 6 * 3600                       # a review lasts an hour at most


def socket_filter(path):
    """Write the seccomp program: internet sockets only (families 2 and 10, judged on the whole 64-bit argument), only plain TCP or
    UDP, socket pairs only as unix stream or seqpacket pairs, no io_uring; other architectures are killed (libseccomp's default).
    Returns None, or why it can't."""
    try:
        lib = ctypes.CDLL("libseccomp.so.2", use_errno=True)
    except OSError:
        return "libseccomp is missing (the package is called libseccomp2 or libseccomp)"

    class Cmp(ctypes.Structure):
        _fields_ = [("arg", ctypes.c_uint), ("op", ctypes.c_int), ("a", ctypes.c_uint64), ("b", ctypes.c_uint64)]
    lib.seccomp_init.restype = ctypes.c_void_p
    lib.seccomp_init.argtypes = [ctypes.c_uint32]
    lib.seccomp_syscall_resolve_name.argtypes = [ctypes.c_char_p]
    lib.seccomp_rule_add_array.argtypes = [ctypes.c_void_p, ctypes.c_uint32, ctypes.c_int, ctypes.c_uint, ctypes.POINTER(Cmp)]
    lib.seccomp_export_bpf.argtypes = [ctypes.c_void_p, ctypes.c_int]
    lib.seccomp_release.argtypes = [ctypes.c_void_p]
    LT, EQ, GT, MASKED_EQ = 2, 4, 6, 7                          # SCMP_CMP_*
    refuse, nosys = 0x00050000 | errno.EACCES, 0x00050000 | errno.ENOSYS
    ctx = lib.seccomp_init(0x7fff0000)                          # SCMP_ACT_ALLOW
    if not ctx:
        return "seccomp_init failed"
    try:
        rules = [("socket", refuse, Cmp(0, LT, socket.AF_INET, 0)), ("socket", refuse, Cmp(0, GT, socket.AF_INET6, 0))]
        rules += [("socket", refuse, Cmp(0, EQ, f, 0)) for f in range(socket.AF_INET + 1, socket.AF_INET6)]
        rules += [("socket", refuse, Cmp(1, MASKED_EQ, 0xF, t)) for t in range(16) if t not in (socket.SOCK_STREAM, socket.SOCK_DGRAM)]
        rules += [("socket", refuse, Cmp(2, GT, socket.IPPROTO_UDP, 0))]
        rules += [("socket", refuse, Cmp(2, EQ, p, 0)) for p in range(1, socket.IPPROTO_UDP) if p != socket.IPPROTO_TCP]
        rules += [("socketpair", refuse, Cmp(0, LT, socket.AF_UNIX, 0)), ("socketpair", refuse, Cmp(0, GT, socket.AF_UNIX, 0))]
        rules += [("socketpair", refuse, Cmp(1, MASKED_EQ, 0xF, t)) for t in range(16)
                  if t not in (socket.SOCK_STREAM, socket.SOCK_SEQPACKET)]
        rules += [(n, nosys, None) for n in ("io_uring_setup", "io_uring_enter", "io_uring_register")]
        for name, act, c in rules:
            nr = lib.seccomp_syscall_resolve_name(name.encode())
            cmp = (Cmp * 1)(c) if c else None
            if nr < 0 or lib.seccomp_rule_add_array(ctx, act, nr, 1 if c else 0, cmp) != 0:
                return f"the seccomp rule for {name} failed"
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
        try:
            if lib.seccomp_export_bpf(ctx, fd) != 0:
                return "the seccomp export failed"
        finally:
            os.close(fd)
    finally:
        lib.seccomp_release(ctx)
    return None


class Box:
    """One sandbox: `with Box() as b: b.run(b.args(...) + [program, ...], secs)`. Its files (passwd, group, hosts, the filter) live in
    a private folder that goes when the block ends."""

    def __enter__(self):
        self.dir, self.fd = tempfile.mkdtemp(prefix="outside-box.", dir=VARTMP), None
        try:
            uid, gid = os.getuid(), os.getgid()
            for name, text in (("passwd", f"root:x:0:0::/root:/bin/sh\nreviewer:x:{uid}:{gid}::/home/reviewer:/bin/sh\n"),
                               ("group", f"root:x:0:\nreviewer:x:{gid}:\n"), ("hosts", "127.0.0.1 localhost\n::1 localhost\n")):
                with open(os.path.join(self.dir, name), "w", encoding="utf-8") as f:
                    f.write(text)
            why = socket_filter(os.path.join(self.dir, "filter"))
            if why:
                raise OSError(f"the sandbox's kernel filter can't be built: {why}")
            self.fd = os.open(os.path.join(self.dir, "filter"), os.O_RDONLY)
        except BaseException:
            self.__exit__()
            raise
        return self

    def __exit__(self, *exc):
        if self.fd is not None:
            os.close(self.fd)
        shutil.rmtree(self.dir, ignore_errors=True)

    def args(self, env, binds, cwd, net=False, extra=(), tty=False):
        """The command line up to the program. binds: ("ro" | "rw", source, place inside), in order. extra: more bubblewrap
        arguments (the offline test's). tty: keep the terminal (a sign-in the person does)."""
        a = [ENV, "-i"] + [f"{k}={v}" for k, v in env.items()]
        a += [BWRAP, "--seccomp", str(self.fd), "--ro-bind", "/usr", "/usr", "--tmpfs", "/usr/local"]
        for x in ("/bin", "/lib", "/lib64", "/sbin"):
            if os.path.islink(x):
                a += ["--symlink", os.readlink(x), x]
            elif os.path.isdir(x):
                a += ["--ro-bind", x, x]
        for f in ETC_SEEN:
            e = "/etc/" + f
            if os.path.exists(e):               # bound as what it is; a link's target may lie outside what the sandbox shows
                a += ["--ro-bind", os.path.realpath(e), e]
        for f in ("passwd", "group", "hosts"):
            a += ["--ro-bind", os.path.join(self.dir, f), "/etc/" + f]
        a += ["--dev", "/dev", "--tmpfs", "/dev/shm", "--proc", "/proc"]
        for t in ("/tmp", "/var/tmp", "/home", "/run"):
            a += ["--tmpfs", t]
        for how, src, dst in binds:
            a += ["--ro-bind" if how == "ro" else "--bind", src, dst]
        a += list(extra) + ["--dir", cwd, "--remount-ro", "/", "--unshare-all"] + (["--share-net"] if net else [])
        return a + ["--unshare-user", "--hostname", "localhost", "--die-with-parent"] + ([] if tty else ["--new-session"]) + ["--chdir", cwd]

    def run(self, cmd, secs, stdin=None, watch=None, poll=None):
        """(exit code, stdout, stderr, why it was stopped or None). watch sees every line of stdout, poll is called every second; what
        either returns, if true, is the reason the run is stopped for. If this process dies, the sandbox dies with it."""
        os.lseek(self.fd, 0, os.SEEK_SET)        # an earlier run of this box has read it to its end
        p = subprocess.Popen(NICE + cmd, stdin=subprocess.PIPE if stdin is not None else subprocess.DEVNULL, stdout=subprocess.PIPE,
                             stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="replace", pass_fds=(self.fd,), start_new_session=True)
        stopped, out, err, ended = [], [], [], threading.Event()

        def end(why):
            stopped.append(why)
            try:
                os.killpg(p.pid, signal.SIGKILL)
            except OSError:
                pass

        def feed():
            try:
                p.stdin.write(stdin)
                p.stdin.close()
            except (OSError, ValueError):
                pass

        def look():
            try:
                while not ended.wait(1):
                    why = poll()
                    if why:
                        return end(why)
            except BaseException as e:           # the watch must never just end
                end(f"the watch on the run failed ({type(e).__name__})")
        jobs = [threading.Thread(target=lambda: err.append(p.stderr.read()), daemon=True)]
        jobs += [threading.Thread(target=feed, daemon=True)] if stdin is not None else []
        jobs += [threading.Thread(target=look, daemon=True)] if poll else []
        clock = threading.Timer(secs, end, (f"no answer within {round(secs / 60)} minutes" if secs >= 60 else f"no answer within {secs} s",))
        clock.daemon = True
        for t in jobs + [clock]:
            t.start()
        try:
            for line in p.stdout:
                out.append(line)
                why = watch(line) if watch and not stopped else None
                if why:
                    end(why)
            p.wait()
        except BaseException:                    # this runner is being stopped: the run goes first
            end("stopped from outside")
            p.wait()
            raise
        finally:
            clock.cancel()
            ended.set()
        for t in jobs:
            t.join(30)
        if any(t.is_alive() for t in jobs) and not stopped:
            stopped.append("the run didn't end cleanly")
        return p.returncode, "".join(out), "".join(err), stopped[0] if stopped else None


def missing():
    """None when the sandbox can be used on this computer, else one plain reason."""
    if not sys.platform.startswith("linux"):
        return "outside reviews work on Linux only (their sandbox needs it); every other command of this package works here"
    if sys.version_info < (3, 11):
        return f"outside reviews need Python 3.11 or newer as python3 (this is {sys.version_info[0]}.{sys.version_info[1]})"
    if not BWRAP:
        return "bubblewrap is not installed (the package is called bubblewrap)"
    try:
        with Box() as b:
            rc, _, err, why = b.run(b.args({"PATH": "/usr/bin:/bin"}, [], "/home/reviewer") + ["/usr/bin/env", "true"], 30)
    except OSError as e:
        return str(e)[:200]
    if rc == 0 and not why:
        return None
    return f"the sandbox can't start on this computer ({why or ' '.join(err.split())[:160] or f'exit {rc}'}); see \"If the sandbox can't start\" in reviewers.md"


def temp():
    """A private folder for one run (the caller removes it)."""
    return tempfile.mkdtemp(prefix="outside-run.", dir=VARTMP)


def sweep():
    """Remove what a killed runner left: our own folders in /var/tmp in which nothing changed for STALE seconds."""
    for n in os.listdir(VARTMP):
        p = os.path.join(VARTMP, n)
        try:
            st = os.lstat(p)
            if not OURS.fullmatch(n) or not stat.S_ISDIR(st.st_mode) or st.st_uid != os.getuid():
                continue
            newest = max([st.st_mtime] + [os.lstat(os.path.join(r, x)).st_mtime for r, ds, fs in os.walk(p) for x in ds + fs])
            if time.time() - newest > STALE:
                shutil.rmtree(p, ignore_errors=True)
        except OSError:
            continue
