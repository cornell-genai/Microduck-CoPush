#!/bin/sh
# Terminate the pod in runs/cloud/pod.json (irreversible: its disk is deleted with it; sync down first), then list the
# account's pods to confirm it is gone, and print what it cost.
#   scripts/cloud/stop_pod.sh
set -eu
. "$(dirname "$0")/lib.sh"
[ -f "$STATE" ] || { echo "no runs/cloud/pod.json: nothing to stop"; exit 0; }
ID="$(pod_field id)"
rp_api DELETE "/pods/$ID" > "$STATE_DIR/delete_resp.json" || true
echo "delete pod $ID: HTTP $(tail -1 "$STATE_DIR/delete_resp.json")"
sleep 5
rp_api GET /pods > "$STATE_DIR/pods_after.json"
$PY - "$STATE_DIR/pods_after.json" "$STATE" "$ID" <<'P'
import json, sys, time
pods = json.loads(open(sys.argv[1]).read().rsplit("\n", 1)[0])["pods"]
st = json.load(open(sys.argv[2]))
hours = (time.time() - st["created_unix"]) / 3600
print(f"ran {hours:.2f} h at ${st['price_per_hour']}/h: about ${hours * st['price_per_hour']:.2f}")
left = [p for p in pods if p["id"] == sys.argv[3]]
print("still listed: " + str(left) if left else f"pod {sys.argv[3]} is gone from the pod list")
print("pods on the account now:", [(p["id"], p.get("name"), p.get("status")) for p in pods])
sys.exit(1 if left else 0)
P
mv "$STATE" "$STATE_DIR/pod_$ID.done.json"
