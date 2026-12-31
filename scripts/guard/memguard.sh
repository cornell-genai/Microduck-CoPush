#!/bin/sh
# System memory monitor for a job started through scripts/rl.sh (a sibling of memwatch.sh, which caps the job's own
# memory). Every MEMGUARD_INTERVAL_S it checks the memory available to the whole computer, swap and the pressure level.
#   warning:  available under the reserve, pressure "warn", or swap up by MEMGUARD_SWAP_GROWTH_GB within the window:
#             one notification naming the biggest apps, at most one per MEMGUARD_WARN_SPACING_S.
#   critical: available under half the reserve, or pressure "critical" on 2 checks in a row: the job's process group is
#             PAUSED (SIGSTOP; only processes the job started) and you are told. It RESUMES (SIGCONT) by itself once
#             available memory is back above the reserve on 2 checks in a row, and you are told again.
# It never kills anything. Every pause and resume is logged with a timestamp in the run's guard log.
#
#   memguard.sh PGID ROOT        (rl.sh starts it in its own process group, so a pause never stops the monitor itself)
PGID="$1"; ROOT="$2"
. "$ROOT/scripts/guard/memlib.sh"
EVERY="$MEMGUARD_INTERVAL_S"
paused=0; crit_run=0; ok_run=0; last_warn=0; swaps=""; tick=0
nsamples=$(( MEMGUARD_SWAP_WINDOW_S / (EVERY > 0 ? EVERY : 1) )); [ "$nsamples" -lt 2 ] && nsamples=2
_mg_log "monitor started for process group $PGID: reserve $MEMGUARD_RESERVE_GB GB, every $EVERY s"
while :; do
  sleep 1
  if ! kill -0 -- "-$PGID" 2>/dev/null; then _mg_log "monitor stopped: the job is gone"; exit 0; fi
  tick=$((tick + 1)); [ $((tick % EVERY)) -eq 0 ] || continue
  a="$(memguard_avail_gb)"; s="$(memguard_swap_gb)"; p="$(memguard_pressure)"
  swaps="$swaps $s"; set -- $swaps; while [ $# -gt "$nsamples" ]; do shift; done; swaps="$*"; oldest="$1"
  half="$(awk -v r="$MEMGUARD_RESERVE_GB" 'BEGIN { print r / 2 }')"
  low="$(awk -v a="$a" -v r="$MEMGUARD_RESERVE_GB" 'BEGIN { print (a < r) ? 1 : 0 }')"
  verylow="$(awk -v a="$a" -v h="$half" 'BEGIN { print (a < h) ? 1 : 0 }')"
  grown="$(awk -v s="$s" -v o="$oldest" -v g="$MEMGUARD_SWAP_GROWTH_GB" 'BEGIN { print (s - o > g) ? 1 : 0 }')"
  if [ "$p" = "critical" ]; then crit_run=$((crit_run + 1)); else crit_run=0; fi
  if [ "$paused" -eq 0 ]; then
    if [ "$verylow" -eq 1 ] || [ "$crit_run" -ge 2 ]; then
      kill -STOP -- "-$PGID" 2>/dev/null; paused=1; ok_run=0
      why="available $a GB, swap $s GB, pressure $p"
      _mg_log "PAUSED the job (SIGSTOP to process group $PGID): $why"
      memguard_notify critical "CoPush run paused. Memory is low ($why). Biggest apps: $(memguard_top_apps 3 | tr '\n' ',' | sed 's/,$//; s/,/, /g'). It resumes by itself when memory is back." speak
      continue
    fi
    if { [ "$low" -eq 1 ] || [ "$p" = "warn" ] || [ "$grown" -eq 1 ]; }; then
      now="$(date +%s)"
      if [ $((now - last_warn)) -ge "$MEMGUARD_WARN_SPACING_S" ]; then
        last_warn="$now"
        memguard_notify warn "CoPush run: memory low (available $a GB, swap $s GB, pressure $p). Biggest apps: $(memguard_top_apps 3 | tr '\n' ',' | sed 's/,$//; s/,/, /g')"
      fi
    fi
  else
    if [ "$low" -eq 0 ]; then ok_run=$((ok_run + 1)); else ok_run=0; fi
    if [ "$ok_run" -ge 2 ]; then
      kill -CONT -- "-$PGID" 2>/dev/null; paused=0; crit_run=0
      _mg_log "RESUMED the job (SIGCONT to process group $PGID): available $a GB, swap $s GB, pressure $p"
      memguard_notify info "CoPush run resumed. Memory is back (available $a GB)."
    fi
  fi
done
