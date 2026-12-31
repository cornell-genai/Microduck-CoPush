#!/bin/sh
# Python in microduck_rl's environment plus the RL packages, added as a uv --with overlay (cached
# by uv, nothing is installed into microduck_rl's venv). Versions pinned for reproducibility.
#
#   scripts/rl.sh scripts/rl/check_env.py
#   scripts/rl.sh -m pytest tests/test_env.py
set -eu
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
RL="${DUCK_SIM_RL:-$(cd "$ROOT/.." && pwd)/microduck_rl}"
cd "$ROOT"
# Memory guard (scripts/guard/memwatch.sh): a watchdog next to the job stops the whole job if one of its processes
# passes COPUSH_MEM_LIMIT_GB (default 3) or all of them together pass COPUSH_MEM_TOTAL_GB (default 12), so a leak
# cannot fill the swap. COPUSH_MEM_LIMIT_GB=0 turns it off. One watchdog per job: nested rl.sh calls reuse it.
PGID="$(ps -o pgid= -p $$ | tr -d ' ')"
if [ "${COPUSH_MEM_LIMIT_GB:-3}" != "0" ] && [ "${COPUSH_MEM_WATCH:-}" != "$PGID" ]; then
  export COPUSH_MEM_WATCH="$PGID"
  if command -v perl >/dev/null 2>&1; then                      # perl only puts the watchdog in its own process group
    perl -e 'setpgrp(0, 0); exec @ARGV' sh "$ROOT/scripts/guard/memwatch.sh" "$PGID" "${COPUSH_MEM_LIMIT_GB:-3}" \
      "${COPUSH_MEM_TOTAL_GB:-12}" "$ROOT" "${COPUSH_MEM_GUARD_EVERY_S:-5}" </dev/null >/dev/null &
  else
    echo "rl.sh: perl not found, the memory guard is OFF for this job" >&2
  fi
fi
# System memory guard (scripts/guard/memlib.sh, memguard.sh): keeps MEMGUARD_RESERVE_GB (default 2.5) free for the rest
# of the computer. Before the job: sizes the evaluation worker pools to what is free (MEMGUARD_MAX_WORKERS, read by
# copush.memguard.cap_workers) and refuses to start when not even one worker fits or memory pressure is critical.
# During the job: a monitor warns you, pauses the job when memory is critical and resumes it when memory is back.
# After the job: tells you it finished or crashed. MEMGUARD=off turns all of this off. Settings: scripts/guard/memlib.sh.
GUARDED=0
if [ "${MEMGUARD:-on}" != "off" ] && [ "${MEMGUARD_ACTIVE:-}" != "$PGID" ] && command -v perl >/dev/null 2>&1; then
  export MEMGUARD_ACTIVE="$PGID"
  . "$ROOT/scripts/guard/memlib.sh"
  NAME=python; PREV=""
  for arg in "$@"; do case "$arg" in -*) ;; *) if [ "$PREV" = "-c" ]; then NAME="python-c"; else NAME="$(basename "$arg" .py)"; fi; break ;; esac; PREV="$arg"; done
  export MEMGUARD_LOG="${MEMGUARD_LOG:-$ROOT/runs/memguard/$NAME-$(date +%Y%m%d-%H%M%S).log}"
  AVAIL="$(memguard_avail_gb)"; SWAP="$(memguard_swap_gb)"; PRESSURE="$(memguard_pressure)"
  REQ="${MEMGUARD_REQUESTED_WORKERS:-8}"
  FIT="$(memguard_workers "$AVAIL" "$MEMGUARD_RESERVE_GB" "$REQ")"
  if [ "$FIT" -lt 1 ] || [ "$PRESSURE" = "critical" ]; then
    MSG="CoPush run $NAME not started: $AVAIL GB available for new work, $MEMGUARD_RESERVE_GB GB reserve, pressure $PRESSURE, swap $SWAP GB. Close some apps and retry (or MEMGUARD=off)."
    echo "memguard: $MSG" >&2
    echo "memguard: biggest apps by memory:" >&2
    memguard_top_apps 5 | sed 's/^/  /' >&2
    memguard_notify critical "$MSG"
    exit 75
  fi
  export MEMGUARD_MAX_WORKERS="$FIT"
  WHY="$AVAIL GB available for new work, $MEMGUARD_RESERVE_GB GB kept for the rest of the computer, pressure $PRESSURE, swap $SWAP GB: up to $FIT evaluation workers ($MEMGUARD_GB_PER_WORKER GB each, never more than a script asks for)"
  echo "memguard: $WHY. Log: $MEMGUARD_LOG" >&2
  _mg_log "start $NAME: $WHY"
  perl -e 'setpgrp(0, 0); exec @ARGV' sh "$ROOT/scripts/guard/memguard.sh" "$PGID" "$ROOT" </dev/null >/dev/null 2>&1 &
  MON_PID=$!
  GUARDED=1
fi
if [ "$GUARDED" -eq 1 ]; then
  START="$(date +%s)"
  set +e
  uv run --project "$RL" --with "gymnasium==1.4.0" --with "stable-baselines3==2.9.2" --with "pytest" python "$@"
  CODE=$?
  set -e
  DUR=$(( $(date +%s) - START ))
  if [ "$DUR" -ge "$MEMGUARD_STATUS_MIN_S" ]; then
    if [ "$CODE" -eq 0 ]; then memguard_notify status "CoPush run $NAME finished after ${DUR} s. Log: $MEMGUARD_LOG"
    else memguard_notify status "CoPush run $NAME crashed (exit code $CODE after ${DUR} s). Log: $MEMGUARD_LOG"; fi
  fi
  _mg_log "end $NAME: exit code $CODE after ${DUR} s"
  kill "$MON_PID" 2>/dev/null || true                           # the monitor is ours; it would otherwise watch the whole group
  exit "$CODE"
fi
exec uv run --project "$RL" --with "gymnasium==1.4.0" --with "stable-baselines3==2.9.2" --with "pytest" python "$@"
