#!/bin/sh
# Start a command on the pod inside tmux, so it keeps running after you disconnect. Output goes to runs/NAME.log on
# the pod (synced back by sync_down.sh); the last line is "EXIT <code>" when it ends.
#   scripts/cloud/run_remote.sh NAME 'COMMAND'
#   scripts/cloud/run_remote.sh z1 'scripts/rl.sh scripts/rl/run_z1_zeroshot.py --workers $WORKERS'
# On the pod: the macOS memory guard is off (MEMGUARD=off, COPUSH_MEM_LIMIT_GB=0), WORKERS is cores minus 2, and MuJoCo
# renders without a screen (MUJOCO_GL, set by pod_setup.sh in ~/copush_env.sh).
# WHEN THE JOB ENDS THE POD IS DELETED (permanent: its disk goes with it). Two things make sure of it:
#   - here on the Mac, finish_pod.sh is started in the background: it waits for the job, copies runs/ and every PATH
#     back, checks every file's SHA-256, and only then deletes the pod (log: runs/cloud/finish_NAME.log);
#   - on the pod, pod_selfdelete.sh deletes the pod once the Mac has marked the copy verified, or GRACE minutes after
#     the job ended if the Mac never answers (COPUSH_POD_GRACE_MIN, default 30), so an idle pod cannot bill for hours.
#   scripts/cloud/run_remote.sh NAME 'COMMAND' [PATH ...]      PATHs: result folders to copy back, as for sync_down.sh
# COPUSH_KEEP_POD=1 switches both off, for a job that is not the last one on its pod (the setup check, a repro run).
# COPUSH_NO_FINISH=1 switches off only the Mac side (used by the self-delete test).
set -eu
. "$(dirname "$0")/lib.sh"
NAME="$1"; CMD="$2"; shift 2
GRACE="${COPUSH_POD_GRACE_MIN:-30}"
if [ "${COPUSH_KEEP_POD:-0}" = "1" ]; then AFTER=""; else
  pod_ssh "mkdir -p $REMOTE_DIR/copush/runs && cat > $REMOTE_DIR/copush/runs/pod_selfdelete.sh" < "$(dirname "$0")/pod_selfdelete.sh"
  AFTER="sh $REMOTE_DIR/copush/runs/pod_selfdelete.sh $NAME $GRACE > $REMOTE_DIR/copush/runs/$NAME.selfdelete.log 2>&1"
fi
# the command goes to the pod as a small script file, so $WORKERS and quotes are read there, not here
printf 'cd %s/copush; [ -f ~/copush_env.sh ] && . ~/copush_env.sh\n( %s ) > runs/%s.log 2>&1\necho EXIT $? >> runs/%s.log\n%s\n' "$REMOTE_DIR" "$CMD" "$NAME" "$NAME" "$AFTER" |
  pod_ssh "mkdir -p $REMOTE_DIR/copush/runs && cat > $REMOTE_DIR/copush/runs/$NAME.cmd.sh && tmux new-session -d -s $NAME sh $REMOTE_DIR/copush/runs/$NAME.cmd.sh"
echo "started '$NAME' on the pod in tmux; its log is runs/$NAME.log there and ends with EXIT <code> when it is done"
if [ "${COPUSH_KEEP_POD:-0}" = "1" ]; then echo "COPUSH_KEEP_POD=1: the pod is NOT deleted when this job ends"
elif [ "${COPUSH_NO_FINISH:-0}" = "1" ]; then echo "the pod deletes itself $GRACE minutes after the job ends (no copy back: COPUSH_NO_FINISH=1)"
else
  nohup sh "$(dirname "$0")/finish_pod.sh" "$NAME" "$@" > "$STATE_DIR/finish_$NAME.log" 2>&1 &
  echo "when the job ends: results are copied back and checked, then the pod is deleted (log: runs/cloud/finish_$NAME.log); the pod deletes itself after $GRACE minutes if the Mac does not answer"
fi
