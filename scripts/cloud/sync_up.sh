#!/bin/sh
# Copy the code and the files a run needs to the pod, over SSH. No GitHub token goes to the pod.
#   scripts/cloud/sync_up.sh [POLICY_FILE ...]      e.g. scripts/cloud/sync_up.sh runs/stage2-nopartner-n1/s1/best.zip
# Copies: this worktree (without runs/, .git and caches), ../microduck_rl (without its .venv and .git), data/policies
# (the frozen walking and pushing networks), and each POLICY_FILE with its config.yaml. Then checks every copied
# policy's sha256 against the Mac's.
set -eu
. "$(dirname "$0")/lib.sh"
RL="${DUCK_SIM_RL:-$(cd "$ROOT/.." && pwd)/microduck_rl}"
pod_ssh "command -v rsync >/dev/null || (apt-get update -qq && apt-get install -y -qq rsync >/dev/null); mkdir -p $REMOTE_DIR/copush/runs $REMOTE_DIR/copush/data $REMOTE_DIR/microduck_rl"
rsync -az --delete -e "$(RSYNC_SSH)" --exclude runs --exclude .git --exclude __pycache__ --exclude .venv --exclude .pytest_cache \
      --exclude data/policies --exclude '*.mp4' "$ROOT/" "root@$(pod_field host):$REMOTE_DIR/copush/"
rsync -az -e "$(RSYNC_SSH)" --exclude .venv --exclude .git --exclude __pycache__ "$RL/" "root@$(pod_field host):$REMOTE_DIR/microduck_rl/"
rsync -azL -e "$(RSYNC_SSH)" "$ROOT/data/policies/" "root@$(pod_field host):$REMOTE_DIR/copush/data/policies/"
for f in "$@"; do
  d="$(dirname "$f")"
  pod_ssh "mkdir -p $REMOTE_DIR/copush/$d"
  rsync -azL -e "$(RSYNC_SSH)" "$ROOT/$f" "root@$(pod_field host):$REMOTE_DIR/copush/$f"
  [ -f "$ROOT/$d/config.yaml" ] && rsync -azL -e "$(RSYNC_SSH)" "$ROOT/$d/config.yaml" "root@$(pod_field host):$REMOTE_DIR/copush/$d/config.yaml"
  here="$(shasum -a 256 "$ROOT/$f" | cut -d' ' -f1)"; there="$(pod_ssh "sha256sum $REMOTE_DIR/copush/$f" | cut -d' ' -f1)"
  [ "$here" = "$there" ] && echo "sha256 ok: $f $here" || { echo "sha256 MISMATCH: $f" >&2; exit 1; }
done
echo "synced up"
