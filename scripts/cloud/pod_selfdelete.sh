#!/bin/sh
# Runs ON THE POD, after a job started by run_remote.sh ends: the pod deletes itself.
#   pod_selfdelete.sh NAME GRACE_MINUTES
# It deletes the pod as soon as runs/NAME.synced exists (the Mac writes it once every result file is copied back and its
# SHA-256 matches, scripts/cloud/finish_pod.sh), or GRACE_MINUTES after the job ended if the Mac never answers (asleep,
# offline), so an idle pod never bills for hours. While runs/NAME.hold exists it waits (the Mac writes that when a copy
# does not verify); the pod's stop time set at creation is the last line of defence.
# Deleting is permanent: the pod's disk goes with it. Anything not copied back by then is lost.
# It uses the pod's own id and the pod-scoped key RunPod puts in the container's environment (never printed); the
# account key never leaves the Mac.
NAME="$1"; GRACE="${2:-30}"
cd "$(dirname "$0")" || exit 1
say() { echo "$(date -u '+%Y-%m-%d %H:%M:%S') $*"; }
if [ -z "${RUNPOD_POD_ID:-}" ] || [ -z "${RUNPOD_API_KEY:-}" ]; then     # not in an SSH or tmux shell: read them from PID 1
  while IFS='=' read -r k v; do
    case "$k" in RUNPOD_POD_ID|RUNPOD_API_KEY) export "$k=$v" ;; esac
  done <<ENV
$(tr '\0' '\n' < /proc/1/environ 2>/dev/null)
ENV
fi
[ -n "${RUNPOD_POD_ID:-}" ] || { say "no RUNPOD_POD_ID: cannot delete this pod from inside"; exit 1; }
say "job $NAME ended; pod $RUNPOD_POD_ID deletes itself when $NAME.synced appears, or after $GRACE minutes"
waited=0; why="no answer from the Mac in $GRACE minutes"
while [ "$waited" -lt $((GRACE * 60)) ] || [ -f "$NAME.hold" ]; do
  if [ -f "$NAME.synced" ]; then why="results copied back and verified"; break; fi
  sleep 10; waited=$((waited + 10))
done
say "deleting pod $RUNPOD_POD_ID: $why"
if command -v runpodctl >/dev/null 2>&1; then
  runpodctl remove pod "$RUNPOD_POD_ID" && exit 0
  say "runpodctl remove failed; trying the API"
fi
[ -n "${RUNPOD_API_KEY:-}" ] || { say "no pod key: cannot call the API"; exit 1; }
printf 'header = "Authorization: Bearer %s"\n' "$RUNPOD_API_KEY" |
  curl -sS -m 60 -K - -X DELETE -w 'HTTP %{http_code}\n' "https://rest.runpod.io/v1/pods/$RUNPOD_POD_ID"
