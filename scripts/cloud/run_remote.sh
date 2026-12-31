#!/bin/sh
# Start a command on the pod inside tmux, so it keeps running after you disconnect. Output goes to runs/NAME.log on
# the pod (synced back by sync_down.sh); the last line is "EXIT <code>" when it ends.
#   scripts/cloud/run_remote.sh NAME 'COMMAND'
#   scripts/cloud/run_remote.sh z1 'scripts/rl.sh scripts/rl/run_z1_zeroshot.py --workers $WORKERS'
# On the pod: the macOS memory guard is off (MEMGUARD=off, COPUSH_MEM_LIMIT_GB=0), WORKERS is cores minus 2, and MuJoCo
# renders without a screen (MUJOCO_GL, set by pod_setup.sh in ~/copush_env.sh).
set -eu
. "$(dirname "$0")/lib.sh"
NAME="$1"; CMD="$2"
# the command goes to the pod as a small script file, so $WORKERS and quotes are read there, not here
printf 'cd %s/copush && . ~/copush_env.sh\n( %s ) > runs/%s.log 2>&1\necho EXIT $? >> runs/%s.log\n' "$REMOTE_DIR" "$CMD" "$NAME" "$NAME" |
  pod_ssh "mkdir -p $REMOTE_DIR/copush/runs && cat > $REMOTE_DIR/copush/runs/$NAME.cmd.sh && tmux new-session -d -s $NAME sh $REMOTE_DIR/copush/runs/$NAME.cmd.sh"
echo "started '$NAME' on the pod in tmux; its log is runs/$NAME.log there and ends with EXIT <code> when it is done"
