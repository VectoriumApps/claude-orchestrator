#!/bin/sh
# install-check.sh: the read-only check that INSTALL-WITH-CLAUDE.md runs. It changes nothing.
#
#   sh install-check.sh <package folder> <Claude folder>
#
#   sh install-check.sh --allow-links <package folder> <Claude folder>   # only after the user said yes to them
#
# It checks the package against MANIFEST.sha256, then sorts each of the 43 package files by what the Claude folder
# holds at the same path: LINK (a symbolic link, or not a plain file), NEW (nothing there), and for a file that is
# there, the first that fits of UP-TO-DATE (the same as the package file), OLDER (the same as version 1, 2, 3, 4, 5, 6 or
# 7, by versions/1.sha256 to versions/7.sha256, or any of these with only its line endings changed) and
# CHANGED (anything else). It also lists profile.md, the other files in the twenty-one skill folders (an install keeps
# them), and commands in the Claude folder's commands/ that have the same names as these skills (CLASH).
# Exit 0: the check is complete; differences are normal and listed. Exit 1: stop; the reason is printed.
set -u
LINKS_OK=0
if [ "${1:-}" = "--allow-links" ]; then LINKS_OK=1; shift; fi
P=${1:-}
C=${2:-}
C=${C%/}
say() { printf '%s\n' "$*"; }
stop() { say "STOP: $*"; exit 1; }
[ -n "$P" ] && [ -n "$C" ] || stop "usage: sh install-check.sh <package folder> <Claude folder>"
case "$C" in
    /*|[A-Za-z]:/*) ;;
    *) stop "give the Claude folder as an absolute path (for example \"\$HOME/.claude\"), not $C" ;;
esac
[ -d "$C" ] || stop "the Claude folder $C does not exist: Claude Code makes it when it first runs, so check the path"
[ -f "$P/MANIFEST.sha256" ] && [ -f "$P/versions/1.sha256" ] && [ -f "$P/versions/2.sha256" ] && [ -f "$P/versions/3.sha256" ] \
    && [ -f "$P/versions/4.sha256" ] && [ -f "$P/versions/5.sha256" ] && [ -f "$P/versions/6.sha256" ] \
    && [ -f "$P/versions/7.sha256" ] \
    || stop "$P is not the package folder"
if command -v sha256sum >/dev/null 2>&1; then SUM="sha256sum"
elif command -v shasum >/dev/null 2>&1; then SUM="shasum -a 256"
else stop "neither sha256sum nor shasum is available"; fi
hash() { $SUM < "$1" | cut -d ' ' -f 1; }
hash_lf() { tr -d '\r' < "$1" | $SUM | cut -d ' ' -f 1; }

# 1. the package
bad=0
while read -r h f; do
    [ -n "$f" ] || continue
    if [ ! -f "$P/$f" ] || [ "$(hash "$P/$f")" != "$h" ]; then say "BAD $f"; bad=$((bad + 1)); fi
done < "$P/MANIFEST.sha256"
[ "$bad" -eq 0 ] || stop "$bad package file(s) missing or different from MANIFEST.sha256: the download is incomplete or was changed"
[ "$(cat "$P/VERSION" 2>/dev/null)" = "8" ] || stop "VERSION does not hold 8"
pkg=$(awk '{print $2}' "$P/MANIFEST.sha256" | grep -E '^(skills|agents)/')
total=$(printf '%s\n' "$pkg" | grep -c .)
[ "$total" -eq 43 ] || stop "expected 43 package files, found $total"
say "package: OK, version 8, 43 package files"

# 2. the Claude folder
say "Claude folder: $C"
new=0; up=0; old=0; chg=0; link=0; dlink=0
for d in skills agents backups skills/o skills/op skills/o1 skills/a skills/a-medium skills/a-high skills/a-xhigh skills/a-max skills/s \
    skills/o-on skills/o-off skills/a-on skills/a-off skills/e skills/h skills/hf skills/hx skills/i skills/vc skills/vg skills/vx; do
    if [ -L "$C/$d" ]; then say "LINK $d/ (a symbolic link to $(cd "$C/$d" 2>/dev/null && pwd -P))"; dlink=$((dlink + 1))
    elif [ -e "$C/$d" ] && [ ! -d "$C/$d" ]; then say "LINK $d (not a folder)"; dlink=$((dlink + 1)); fi
done
for f in $pkg; do
    t="$C/$f"
    v1=$(awk -v f="$f" '$2 == f {print $1}' "$P/versions/1.sha256")
    v2=$(awk -v f="$f" '$2 == f {print $1}' "$P/versions/2.sha256")
    v3=$(awk -v f="$f" '$2 == f {print $1}' "$P/versions/3.sha256")
    v4=$(awk -v f="$f" '$2 == f {print $1}' "$P/versions/4.sha256")
    v5=$(awk -v f="$f" '$2 == f {print $1}' "$P/versions/5.sha256")
    v6=$(awk -v f="$f" '$2 == f {print $1}' "$P/versions/6.sha256")
    v7=$(awk -v f="$f" '$2 == f {print $1}' "$P/versions/7.sha256")
    if { [ -L "$t" ] && { [ "$LINKS_OK" -eq 0 ] || [ ! -f "$t" ]; }; } || { [ -e "$t" ] && [ ! -f "$t" ]; }; then
        say "LINK $f (a symbolic link, or not a plain file)"; link=$((link + 1)); continue
    fi
    [ -L "$t" ] && say "NOTE $f is a symbolic link, followed because links were allowed"
    if [ ! -e "$t" ]; then
        say "NEW $f"; new=$((new + 1))
    else
        ht=$(hash "$t"); hp=$(hash "$P/$f")
        if [ "$ht" = "$hp" ]; then
            say "UP-TO-DATE $f"; up=$((up + 1))
        elif [ -n "$v7" ] && [ "$ht" = "$v7" ]; then
            say "OLDER $f (version 7, unchanged)"; old=$((old + 1))
        elif [ -n "$v6" ] && [ "$ht" = "$v6" ]; then
            say "OLDER $f (version 6, unchanged)"; old=$((old + 1))
        elif [ -n "$v5" ] && [ "$ht" = "$v5" ]; then
            say "OLDER $f (version 5, unchanged)"; old=$((old + 1))
        elif [ -n "$v4" ] && [ "$ht" = "$v4" ]; then
            say "OLDER $f (version 4, unchanged)"; old=$((old + 1))
        elif [ -n "$v3" ] && [ "$ht" = "$v3" ]; then
            say "OLDER $f (version 3, unchanged)"; old=$((old + 1))
        elif [ -n "$v2" ] && [ "$ht" = "$v2" ]; then
            say "OLDER $f (version 2, unchanged)"; old=$((old + 1))
        elif [ -n "$v1" ] && [ "$ht" = "$v1" ]; then
            say "OLDER $f (version 1, unchanged)"; old=$((old + 1))
        else
            hl=$(hash_lf "$t")
            if [ "$hl" = "$hp" ] || { [ -n "$v7" ] && [ "$hl" = "$v7" ]; } || { [ -n "$v6" ] && [ "$hl" = "$v6" ]; } || { [ -n "$v5" ] && [ "$hl" = "$v5" ]; } || { [ -n "$v4" ] && [ "$hl" = "$v4" ]; } || { [ -n "$v3" ] && [ "$hl" = "$v3" ]; } || { [ -n "$v2" ] && [ "$hl" = "$v2" ]; } \
                || { [ -n "$v1" ] && [ "$hl" = "$v1" ]; }; then
                say "OLDER $f (only its line endings differ)"; old=$((old + 1))
            else
                say "CHANGED $f"; chg=$((chg + 1))
            fi
        fi
    fi
done

# 3. files an install keeps
pr="$C/skills/o/profile.md"
if [ -f "$pr" ]; then say "PROFILE skills/o/profile.md (kept), sha256 $(hash "$pr")"
elif [ -L "$pr" ] || [ -e "$pr" ]; then say "PROFILE skills/o/profile.md (kept), not a readable plain file"
else say "PROFILE none"; fi
for d in o op o1 a a-medium a-high a-xhigh a-max s o-on o-off a-on a-off e h hf hx i vc vg vx; do
    [ -d "$C/skills/$d" ] && [ ! -L "$C/skills/$d" ] || continue
    find "$C/skills/$d" \( -type f -o -type l \) -print | while read -r x; do
        r=${x#"$C/"}
        [ "$r" = "skills/o/profile.md" ] && continue
        printf '%s\n' "$pkg" | grep -qxF "$r" || say "OTHER $r (kept)"
    done
done

for n in o op o1 a a-medium a-high a-xhigh a-max s o-on o-off a-on a-off e h hf hx i vc vg vx; do
    if [ -e "$C/commands/$n.md" ]; then say "CLASH commands/$n.md (a command with the same name as the skill /$n)"; fi
done

say "groups: new=$new up-to-date=$up older=$old changed=$chg links=$link (package files: $((new + up + old + chg + link)) of 43)"
if [ $((link + dlink)) -gt 0 ] && [ "$LINKS_OK" -eq 0 ]; then
    stop "symbolic links or other unusual paths found: copying through a link writes outside the Claude folder; show the user the LINK lines and ask"
fi
if [ $((old + chg)) -gt 0 ]; then say "result: update"
elif [ "$new" -eq 43 ]; then say "result: new install"
elif [ "$new" -eq 0 ] && [ "$link" -eq 0 ]; then say "result: already up to date: nothing to copy"
else say "result: unfinished install: only new files to copy"; fi
exit 0
