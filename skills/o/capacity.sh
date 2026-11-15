#!/bin/sh
# capacity.sh: how many orchestrator helpers may run at once right now.
#
# Usage: sh capacity.sh [--cap N]
#   --cap N  the most helpers ever allowed at once. Default: the
#            CLAUDE_CODE_MAX_CONCURRENT_SUBAGENTS environment variable, else 4.
#
# Prints one line, for example:
#   helpers=5 level=normal avail_mib=5914 swap_free_mib=6158 swapping_kib_s=0 load=0.84 cores=4 cap=5 reason=ok
#
# The rule (a running helper adds only about 10 MiB to the chat's process; the
# memory that matters is the commands helpers start, which run one at a time):
#   normal      the cap
#   tight       2: under 2 GiB available, under 512 MiB of free swap, swapping
#               over 256 KiB/s, or a 1-minute load above the number of cores
#   very tight  0 (no new launches): under 1 GiB available, under 256 MiB of
#               free swap, or swapping over 5 MiB/s
# A figure this system can't report is shown as "na" and left out of the rule.
#
# Linux (and Windows Git Bash, which has /proc) and macOS. Writes nothing,
# needs no root, and takes about 3 seconds (it samples swapping over 3 s).

set -u

cap=""
while [ $# -gt 0 ]; do
  case "$1" in
    --cap) [ $# -ge 2 ] || { echo "capacity.sh: --cap needs a number" >&2; exit 2; }; cap="$2"; shift 2 ;;
    --cap=*) cap="${1#--cap=}"; shift ;;
    -h|--help) awk 'NR > 1 && /^#/ {sub(/^# ?/, ""); print; next} NR > 1 {exit}' "$0"; exit 0 ;;
    *) echo "usage: sh capacity.sh [--cap N]" >&2; exit 2 ;;
  esac
done
[ -n "$cap" ] || cap="${CLAUDE_CODE_MAX_CONCURRENT_SUBAGENTS:-4}"
case "$cap" in ''|*[!0-9]*) cap=4 ;; esac

avail=na; swapfree=na; swapping=na; load=na; cores=na
window=3

if [ -n "${CAPACITY_FAKE:-}" ]; then
  # Test hook: CAPACITY_FAKE="avail_mib swap_free_mib swapping_kib_s load cores"
  # (any of them "na") replaces the measurements, so the rule can be tested offline.
  # shellcheck disable=SC2086
  set -- $CAPACITY_FAKE
  avail="${1:-na}"; swapfree="${2:-na}"; swapping="${3:-na}"; load="${4:-na}"; cores="${5:-na}"
elif [ -r /proc/meminfo ]; then
  # Linux, or Cygwin/MSYS (Git Bash) on Windows.
  avail=$(awk '/^MemAvailable:/ {print int($2/1024); f=1} END {if (!f) print "na"}' /proc/meminfo)
  if [ "$avail" = na ]; then
    avail=$(awk '/^MemFree:/ {print int($2/1024); f=1} END {if (!f) print "na"}' /proc/meminfo)
  fi
  swapfree=$(awk '/^SwapTotal:/ {t=$2} /^SwapFree:/ {f=$2} END {if (t > 0) print int(f/1024); else print "na"}' /proc/meminfo)
  if [ -r /proc/vmstat ] && grep -q '^pswpin ' /proc/vmstat; then
    pg=$(getconf PAGESIZE 2>/dev/null || echo 4096)
    s1=$(awk '/^pswp(in|out) / {s+=$2} END {print s+0}' /proc/vmstat)
    sleep "$window"
    s2=$(awk '/^pswp(in|out) / {s+=$2} END {print s+0}' /proc/vmstat)
    swapping=$(awk -v a="$s1" -v b="$s2" -v p="$pg" -v w="$window" 'BEGIN {print int((b-a)*p/1024/w)}')
  fi
  [ -r /proc/loadavg ] && load=$(awk '{print $1}' /proc/loadavg)
  cores=$(nproc 2>/dev/null || getconf _NPROCESSORS_ONLN 2>/dev/null || echo na)
elif [ "$(uname -s 2>/dev/null)" = Darwin ]; then
  pg=$(sysctl -n hw.pagesize 2>/dev/null || echo 4096)
  avail=$(vm_stat 2>/dev/null | awk -v p="$pg" '
    /^Pages free:/ || /^Pages inactive:/ || /^Pages speculative:/ {gsub(/\./, "", $NF); s += $NF; f=1}
    END {if (f) print int(s*p/1048576); else print "na"}')
  # macOS grows swap on demand, so free swap isn't a useful limit there.
  w1=$(vm_stat 2>/dev/null | awk '/^Swapins:/ || /^Swapouts:/ {gsub(/\./, "", $NF); s += $NF} END {print s+0}')
  sleep "$window"
  w2=$(vm_stat 2>/dev/null | awk '/^Swapins:/ || /^Swapouts:/ {gsub(/\./, "", $NF); s += $NF} END {print s+0}')
  swapping=$(awk -v a="$w1" -v b="$w2" -v p="$pg" -v w="$window" 'BEGIN {print int((b-a)*p/1024/w)}')
  load=$(sysctl -n vm.loadavg 2>/dev/null | awk '{print $2}')
  [ -n "$load" ] || load=na
  cores=$(sysctl -n hw.ncpu 2>/dev/null || echo na)
fi

awk -v avail="$avail" -v swapfree="$swapfree" -v swapping="$swapping" \
    -v ldavg="$load" -v cores="$cores" -v cap="$cap" '
function add(r) { reason = (reason == "" ? r : reason "," r) }
BEGIN {
  level = 0   # 0 normal, 1 tight, 2 very tight
  if (avail != "na") {
    if (avail < 1024) { level = 2; add("under-1GiB-available") }
    else if (avail < 2048) { level = 1; add("under-2GiB-available") }
  } else add("memory-unknown")
  if (swapfree != "na") {
    if (swapfree < 256) { level = 2; add("swap-under-256MiB") }
    else if (swapfree < 512) { if (level < 1) level = 1; add("swap-under-512MiB") }
  }
  if (swapping != "na") {
    if (swapping > 5120) { level = 2; add("swapping-over-5MiB/s") }
    else if (swapping > 256) { if (level < 1) level = 1; add("swapping") }
  }
  if (ldavg != "na" && cores != "na" && ldavg + 0 > cores + 0) { if (level < 1) level = 1; add("load-above-cores") }

  if (level == 2) n = 0
  else if (level == 1) n = 2
  else n = cap + 0
  if (n > cap + 0) n = cap + 0
  name = (level == 2 ? "very-tight" : (level == 1 ? "tight" : "normal"))
  if (reason == "") reason = "ok"
  printf "helpers=%d level=%s avail_mib=%s swap_free_mib=%s swapping_kib_s=%s load=%s cores=%s cap=%s reason=%s\n", \
    n, name, avail, swapfree, swapping, ldavg, cores, cap, reason
}'
