#!/bin/sh
# Copy results back from the pod. Safe to run while a job is running.
#   scripts/cloud/sync_down.sh [--every SECONDS] [PATH ...]
# Always copies the pod's runs/ (logs, cached evaluations) into this worktree's runs/. Each extra PATH (relative to the
# repo, e.g. experiments/stage3-scaling/decentralized/z1-zeroshot) is copied too. With --every it repeats until the pod
# stops answering or runs/cloud/pod.json is gone.
set -eu
. "$(dirname "$0")/lib.sh"
EVERY=0
if [ "${1:-}" = "--every" ]; then EVERY="$2"; shift 2; fi
while :; do
  [ -f "$STATE" ] || { echo "no pod"; exit 0; }
  ok=1
  rsync -az -e "$(RSYNC_SSH)" --exclude 'stage2-nopartner-n1' --exclude cloud "root@$(pod_field host):$REMOTE_DIR/copush/runs/" "$ROOT/runs/" || ok=0
  for p in "$@"; do
    mkdir -p "$ROOT/$p"
    rsync -az -e "$(RSYNC_SSH)" "root@$(pod_field host):$REMOTE_DIR/copush/$p/" "$ROOT/$p/" 2>/dev/null || true
  done
  echo "$(date '+%H:%M:%S') sync down $([ $ok -eq 1 ] && echo ok || echo FAILED)"
  [ "$EVERY" -gt 0 ] || exit $((1 - ok))
  sleep "$EVERY"
done
