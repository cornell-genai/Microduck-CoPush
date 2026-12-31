#!/bin/sh
# Shared memory-guard functions and settings (sourced by scripts/rl.sh, memguard.sh and memcheck.sh; also a small
# command-line tool: `sh scripts/guard/memlib.sh status|avail|swap|pressure|top N|workers REQUESTED`).
#
# The job's own memory cap is scripts/guard/memwatch.sh. This file is about the REST of the computer: it measures
# what is free for new work, keeps a reserve for other apps, sizes evaluation worker pools, and sends notifications.
#
# Settings (environment variables, all optional) and their defaults:
MEMGUARD="${MEMGUARD:-on}"                                   # off: no pre-check, no monitor, no notifications
MEMGUARD_RESERVE_GB="${MEMGUARD_RESERVE_GB:-2.5}"              # memory kept free for the rest of the computer
MEMGUARD_GB_PER_WORKER="${MEMGUARD_GB_PER_WORKER:-1.1}"      # what one simulator worker needs
MEMGUARD_INTERVAL_S="${MEMGUARD_INTERVAL_S:-30}"             # how often the monitor checks
MEMGUARD_WARN_SPACING_S="${MEMGUARD_WARN_SPACING_S:-600}"    # at most one warning per this many seconds
MEMGUARD_SWAP_GROWTH_GB="${MEMGUARD_SWAP_GROWTH_GB:-2}"      # swap growing by this much ...
MEMGUARD_SWAP_WINDOW_S="${MEMGUARD_SWAP_WINDOW_S:-600}"      # ... within this window is a warning
MEMGUARD_BANNER="${MEMGUARD_BANNER:-on}"                     # on|off: macOS notification banner with a sound
MEMGUARD_VOICE="${MEMGUARD_VOICE:-pause}"                    # off|pause|all: the macOS `say` command. pause: only when a run is
                                                             #   paused, not launch refusals or warnings (critical is the old name for pause)
MEMGUARD_NTFY_TOPIC="${MEMGUARD_NTFY_TOPIC:-}"               # ntfy.sh topic for phone pushes (empty: off; never commit it)
MEMGUARD_IMESSAGE_TO="${MEMGUARD_IMESSAGE_TO:-}"             # iMessage number or address (empty: off; never commit it)
MEMGUARD_STATUS_MIN_S="${MEMGUARD_STATUS_MIN_S:-300}"        # finished/crashed notifications only for runs this long
MEMGUARD_LOG="${MEMGUARD_LOG:-}"                             # set by rl.sh: runs/memguard/<run>-<time>.log
# For tests only: MEMGUARD_FAKE_FILE (a file with "AVAIL_GB SWAP_GB PRESSURE" replaces the measurements),
# MEMGUARD_DRY_NOTIFY=1 (no banner, voice, phone or iMessage), MEMGUARD_NOTIFY_LOG (every notification appended here).

_mg_fake() { [ -n "${MEMGUARD_FAKE_FILE:-}" ] && [ -r "$MEMGUARD_FAKE_FILE" ]; }

# Memory available to new work, in GB: free + inactive + speculative + purgeable pages (vm_stat).
memguard_avail_gb() {
  if _mg_fake; then awk '{print $1; exit}' "$MEMGUARD_FAKE_FILE"; return; fi
  vm_stat 2>/dev/null | awk '
    /page size of/ { for (i = 1; i <= NF; i++) if ($i ~ /^[0-9]+$/) ps = $i }
    /^Pages free:/ || /^Pages inactive:/ || /^Pages speculative:/ || /^Pages purgeable:/ { gsub(/\./, "", $NF); n += $NF }
    END { if (!ps) ps = 16384; printf "%.2f", n * ps / 1073741824 }'
}

# Swap in use, in GB (sysctl vm.swapusage).
memguard_swap_gb() {
  if _mg_fake; then awk '{print $2; exit}' "$MEMGUARD_FAKE_FILE"; return; fi
  sysctl -n vm.swapusage 2>/dev/null | awk '{ for (i = 1; i <= NF; i++) if ($i == "used") { v = $(i + 2); u = substr(v, length(v))
    n = substr(v, 1, length(v) - 1) + 0; if (u == "M") n /= 1024; else if (u == "K") n /= 1048576; printf "%.2f", n; exit } }'
}

# The system memory pressure level: normal, warn or critical (the kernel level memory_pressure reports).
memguard_pressure() {
  if _mg_fake; then awk '{print $3; exit}' "$MEMGUARD_FAKE_FILE"; return; fi
  case "$(sysctl -n kern.memorystatus_vm_pressure_level 2>/dev/null)" in
    1) echo normal ;; 2) echo warn ;; 4) echo critical ;;
    *) memory_pressure 2>/dev/null | awk '/free percentage/ { p = $NF + 0; if (p < 5) print "critical"; else if (p < 15) print "warn"; else print "normal"; f = 1 }
         END { if (!f) print "normal" }' ;;
  esac
}

# The N biggest apps by memory (resident size summed over an app's processes), one per line: "Name  X.X GB".
# `ps` can hang on a machine that is paging hard, so it gets 8 s and the list says so if it did not finish.
memguard_top_apps() {
  n="${1:-5}"
  if _mg_fake && [ "$(wc -l < "$MEMGUARD_FAKE_FILE")" -gt 1 ]; then sed -n '2,$p' "$MEMGUARD_FAKE_FILE" | head -n "$n"; return; fi
  tmp="${TMPDIR:-/tmp}/memguard_ps.$$"
  ps -axo rss=,comm= > "$tmp" 2>/dev/null &
  pid=$!; i=0
  while kill -0 "$pid" 2>/dev/null && [ "$i" -lt 80 ]; do sleep 0.1; i=$((i + 1)); done
  if kill -0 "$pid" 2>/dev/null; then kill "$pid" 2>/dev/null; rm -f "$tmp"; echo "(process list unavailable: ps did not answer in 8 s)"; return; fi
  awk '{ rss = $1; $1 = ""; name = substr($0, 2)
         if (match(name, /[^\/]*\.app\//)) { name = substr(name, RSTART, RLENGTH - 5) } else { sub(/.*\//, "", name) }
         m[name] += rss }
       END { for (k in m) printf "%.1f\t%s\n", m[k] / 1048576, k }' "$tmp" | sort -rn | head -n "$n" \
    | awk -F '\t' '{ printf "%s %s GB\n", $2, $1 }'
  rm -f "$tmp"
}

# memguard_workers AVAIL_GB RESERVE_GB REQUESTED [GB_PER_WORKER] -> how many workers fit (0 = not even one).
memguard_workers() {
  awk -v a="$1" -v r="$2" -v q="$3" -v per="${4:-$MEMGUARD_GB_PER_WORKER}" 'BEGIN {
    n = int((a - r) / per + 1e-9); if (n > q) n = q; if (n < 0) n = 0; print n }'
}

_mg_log() {                                                   # _mg_log TEXT: one timestamped line in the guard log
  line="$(date '+%Y-%m-%d %H:%M:%S')  $1"
  [ -n "${MEMGUARD_LOG:-}" ] && { mkdir -p "$(dirname "$MEMGUARD_LOG")" 2>/dev/null; echo "$line" >> "$MEMGUARD_LOG" 2>/dev/null; }
  return 0
}

_mg_esc() { printf '%s' "$1" | sed 's/\\/\\\\/g; s/"/\\"/g'; }

# memguard_notify LEVEL MESSAGE [speak]: LEVEL is info, warn, critical or status. Every channel can be off (settings above).
# With MEMGUARD_VOICE=pause (the default) only a call that passes `speak` is spoken; the monitor passes it when it pauses a run.
memguard_notify() {
  level="$1"; msg="$2"; title="CoPush run"; voice=0
  case "$MEMGUARD_VOICE" in all) voice=1 ;; pause|critical) [ "${3:-}" = "speak" ] && voice=1 ;; esac
  _mg_log "NOTIFY [$level] $msg"
  [ -n "${MEMGUARD_NOTIFY_LOG:-}" ] && echo "$(date '+%Y-%m-%d %H:%M:%S')  NOTIFY [$level] $msg" >> "$MEMGUARD_NOTIFY_LOG" 2>/dev/null
  [ "$voice" = "1" ] && [ -n "${MEMGUARD_NOTIFY_LOG:-}" ] && echo "$(date '+%Y-%m-%d %H:%M:%S')  VOICE [$level] $msg" >> "$MEMGUARD_NOTIFY_LOG" 2>/dev/null
  [ "${MEMGUARD_DRY_NOTIFY:-}" = "1" ] && return 0
  sound="Glass"; [ "$level" = "critical" ] && sound="Basso"
  if [ "$MEMGUARD_BANNER" = "on" ] && command -v osascript >/dev/null 2>&1; then
    osascript -e "display notification \"$(_mg_esc "$msg")\" with title \"$title\" sound name \"$sound\"" >/dev/null 2>&1 || true
  fi
  if [ "$voice" = "1" ] && command -v say >/dev/null 2>&1; then
    say "$msg" </dev/null >/dev/null 2>&1 &
  fi
  if [ -n "$MEMGUARD_NTFY_TOPIC" ] && command -v curl >/dev/null 2>&1; then
    curl -s -m 10 -H "Title: $title" --data-binary "$msg" "https://ntfy.sh/$MEMGUARD_NTFY_TOPIC" >/dev/null 2>&1 || _mg_log "ntfy push failed"
  fi
  if [ -n "$MEMGUARD_IMESSAGE_TO" ] && command -v osascript >/dev/null 2>&1; then
    osascript -e "tell application \"Messages\" to send \"$(_mg_esc "$title: $msg")\" to participant \"$(_mg_esc "$MEMGUARD_IMESSAGE_TO")\" of (1st account whose service type = iMessage)" >/dev/null 2>&1 || _mg_log "iMessage send failed"
  fi
  return 0
}

# memguard_status: a few lines a person can read, plus the worker count a run asking for REQUESTED (default 8) would get.
memguard_status() {
  req="${1:-8}"; a="$(memguard_avail_gb)"; s="$(memguard_swap_gb)"; p="$(memguard_pressure)"
  w="$(memguard_workers "$a" "$MEMGUARD_RESERVE_GB" "$req")"
  echo "available for new work: $a GB (free + inactive + purgeable)"
  echo "swap used: $s GB"
  echo "memory pressure: $p"
  echo "reserve for the rest of the computer: $MEMGUARD_RESERVE_GB GB (MEMGUARD_RESERVE_GB)"
  echo "a run asking for $req evaluation workers would get: $w (at $MEMGUARD_GB_PER_WORKER GB each)"
  echo "biggest apps by memory:"
  memguard_top_apps 5 | sed 's/^/  /'
}

# Only when run as a command (not sourced): a small CLI.
case "${0##*/}" in
  memlib.sh)
    case "${1:-status}" in
      avail) memguard_avail_gb; echo ;; swap) memguard_swap_gb; echo ;; pressure) memguard_pressure ;;
      top) memguard_top_apps "${2:-5}" ;; workers) memguard_workers "$(memguard_avail_gb)" "$MEMGUARD_RESERVE_GB" "${2:-8}" ;;
      workers-for) memguard_workers "$2" "$3" "$4" "${5:-$MEMGUARD_GB_PER_WORKER}" ;;
      notify) memguard_notify "${2:-info}" "${3:-test message}" "${4:-}" ;;
      status) memguard_status "${2:-8}" ;;
      *) echo "usage: memlib.sh status|avail|swap|pressure|top N|workers REQUESTED|workers-for AVAIL RESERVE REQUESTED [PER]|notify LEVEL MSG" >&2; exit 2 ;;
    esac ;;
esac
