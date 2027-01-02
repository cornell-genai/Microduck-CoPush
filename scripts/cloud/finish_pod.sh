#!/bin/sh
# Runs ON THE MAC, started by run_remote.sh: wait for the job, copy everything back, check it, delete the pod.
#   scripts/cloud/finish_pod.sh NAME [PATH ...]        (PATHs as for sync_down.sh; runs/ is always copied)
# One command does all of it, so the pod is deleted without anyone having to come back:
#   1. waits until runs/NAME.log on the pod ends with "EXIT <code>" (the Mac is kept awake meanwhile);
#   2. copies the pod's runs/ and each PATH back;
#   3. compares the SHA-256 of every file on the pod with the copy here;
#   4. if they all match: writes runs/NAME.synced on the pod (the pod then deletes itself, pod_selfdelete.sh) and deletes
#      the pod through the API as well (stop_pod.sh), then lists the account's pods to confirm it is gone;
#      if they do not match after three tries: writes runs/NAME.hold so the pod waits, deletes nothing, and says so.
# Deleting is permanent (the pod's disk goes with it), which is why step 3 comes first.
set -u
. "$(dirname "$0")/lib.sh"
NAME="$1"; shift
say() { echo "$(date '+%Y-%m-%d %H:%M:%S') $*"; }
[ -f "$STATE" ] || { say "no pod state file: nothing to finish"; exit 0; }
ID="$(pod_field id)"
command -v caffeinate >/dev/null 2>&1 && caffeinate -is -w $$ &       # macOS: no idle sleep while this runs
say "waiting for job $NAME on pod $ID"
miss=0
while :; do
  [ -f "$STATE" ] || { say "the pod state file is gone (pod stopped by hand?): nothing more to do"; exit 0; }
  last="$(pod_ssh "tail -1 $REMOTE_DIR/copush/runs/$NAME.log" 2>/dev/null)" && miss=0 || miss=$((miss + 1))
  case "$last" in EXIT*) say "job ended: $last"; break ;; esac
  if [ "$miss" -ge 30 ]; then say "the pod has not answered for 30 minutes: giving up (check the account's pod list)"; exit 1; fi
  sleep 60
done
ok=0
for try in 1 2 3; do
  sh "$(dirname "$0")/sync_down.sh" "$@" || { say "copy failed (try $try)"; sleep 20; continue; }
  # every file under the pod's runs/ (as sync_down.sh copies it) and under each PATH: path and SHA-256
  pod_ssh "cd $REMOTE_DIR/copush && find runs $* -type f ! -path 'runs/cloud/*' ! -path 'runs/stage2-nopartner-n1/*' ! -name '$NAME.log' ! -name '$NAME.selfdelete.log' -print0 | sort -z | xargs -0 sha256sum" > "$STATE_DIR/finish_$NAME.pod.sha" 2>/dev/null \
    || { say "could not list the pod's files (try $try)"; sleep 20; continue; }
  bad="$($PY - "$STATE_DIR/finish_$NAME.pod.sha" "$ROOT" <<'P'
import hashlib, os, sys
bad = n = 0
for line in open(sys.argv[1]):
    h, p = line.rstrip("\n").split("  ", 1)
    n += 1
    q = os.path.join(sys.argv[2], p)
    if not os.path.isfile(q) or hashlib.sha256(open(q, "rb").read()).hexdigest() != h:
        bad += 1
        print("MISMATCH", p, file=sys.stderr)
print(bad if n else -1)
P
)"
  n="$(wc -l < "$STATE_DIR/finish_$NAME.pod.sha" | tr -d ' ')"
  if [ "$bad" = "0" ]; then say "all $n files on the pod match the copies here"; ok=1; break; fi
  say "$bad of $n files do not match yet (try $try)"; sleep 20
done
if [ "$ok" != "1" ]; then
  pod_ssh "touch $REMOTE_DIR/copush/runs/$NAME.hold" 2>/dev/null
  say "NOT DELETED: the copy could not be verified. The pod is held (runs/$NAME.hold) until its stop time. Look, then run scripts/cloud/stop_pod.sh"
  exit 1
fi
pod_ssh "touch $REMOTE_DIR/copush/runs/$NAME.synced" 2>/dev/null
sh "$(dirname "$0")/stop_pod.sh"
say "finished: job $NAME copied, verified, pod $ID deleted"
