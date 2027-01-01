# Shared by the scripts in scripts/cloud/ (RunPod). Source it; do not run it.
# The API key lives only in ~/.config/copush/secrets.env (RUNPOD_API_KEY=...), outside the repo. It is read here and
# handed to curl on standard input, so it never appears in a command line, a log or the repo.
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
SECRETS="${COPUSH_SECRETS:-$HOME/.config/copush/secrets.env}"
API="https://api.runpod.io/v2"
STATE_DIR="$ROOT/runs/cloud"
STATE="${COPUSH_POD_STATE:-$STATE_DIR/pod.json}"   # the pod in use: id, ssh host and port, price, created. Set COPUSH_POD_STATE to a second file to drive a second pod
REMOTE_DIR="/root/work"                        # on the pod: $REMOTE_DIR/copush and $REMOTE_DIR/microduck_rl
PY=/usr/bin/python3
SSH_KEY="${COPUSH_SSH_KEY:-$HOME/.config/copush/runpod_ssh_ed25519}"   # a no-passphrase key used only for RunPod pods (create_pod.sh makes it)
HARD_MAX_PER_HOUR="1.00"                       # no pod above this, whatever is asked for
mkdir -p "$STATE_DIR"

rp_key_ok() {                                  # only tests that the key is non-empty; never prints it
  [ -f "$SECRETS" ] || { echo "no $SECRETS" >&2; return 1; }
  ( set -a; . "$SECRETS"; set +a; [ -n "${RUNPOD_API_KEY:-}" ] ) || { echo "RUNPOD_API_KEY is empty in $SECRETS" >&2; return 1; }
}

rp_api() {                                     # rp_api METHOD PATH [JSON_BODY_FILE] -> response body, then the HTTP code on a last line of its own
  rp_key_ok || return 1
  ( set -a; . "$SECRETS"; set +a
    { printf 'header = "Authorization: Bearer %s"\n' "$RUNPOD_API_KEY"
      printf 'header = "Content-Type: application/json"\n'; } |
      curl -sS -m 60 -K - -X "$1" ${3:+--data-binary @"$3"} -w '\n%{http_code}' "$API$2" )
}

pod_field() { $PY -c "import json,sys; print(json.load(open('$STATE')).get('$1',''))"; }

pod_ssh() {                                    # pod_ssh COMMAND...   (direct SSH to the pod in $STATE)
  ssh -p "$(pod_field port)" -i "$SSH_KEY" -o IdentitiesOnly=yes -o BatchMode=yes -o StrictHostKeyChecking=accept-new -o UserKnownHostsFile="$STATE_DIR/known_hosts" \
      -o ServerAliveInterval=30 -o ConnectTimeout=20 "root@$(pod_field host)" "$@"
}

RSYNC_SSH() { echo "ssh -p $(pod_field port) -i $SSH_KEY -o IdentitiesOnly=yes -o BatchMode=yes -o StrictHostKeyChecking=accept-new -o UserKnownHostsFile=$STATE_DIR/known_hosts -o ConnectTimeout=20"; }
