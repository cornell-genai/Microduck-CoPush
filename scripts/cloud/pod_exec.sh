#!/bin/sh
# Run one short command on the pod through RunPod's API (no SSH needed; at most 25 s). Used to add the SSH key to a pod
# that was created without it, and for quick checks.
#   scripts/cloud/pod_exec.sh 'nproc'            scripts/cloud/pod_exec.sh --add-ssh-key
set -eu
. "$(dirname "$0")/lib.sh"
if [ "$1" = "--add-ssh-key" ]; then
  CMD="mkdir -p /root/.ssh && echo '$(cat "$SSH_KEY.pub")' >> /root/.ssh/authorized_keys && chmod 600 /root/.ssh/authorized_keys && echo key added"
else
  CMD="$1"
fi
$PY -c "import json,sys; json.dump({'command': ['sh', '-c', sys.argv[1]], 'timeoutSeconds': 25}, open(sys.argv[2], 'w'))" "$CMD" "$STATE_DIR/exec_body.json"
rp_api POST "/pods/$(pod_field id)/exec" "$STATE_DIR/exec_body.json" | $PY -c "
import json, sys
body, code = sys.stdin.read().rsplit('\n', 1)
d = json.loads(body) if body.strip().startswith('{') else {'stdout': body}
print((d.get('stdout') or '') + (d.get('stderr') or ''), end='')
print(f'[HTTP {code}, exit {d.get(\"exitCode\")}]')"
