#!/bin/sh
# Create one CPU pod on RunPod and wait until SSH works. Billing starts when this succeeds.
#   scripts/cloud/create_pod.sh CPU_ID VCPUS MAX_DOLLARS_PER_HOUR [HOURS_UNTIL_AUTO_STOP=6] [NAME=copush]
#   scripts/cloud/create_pod.sh cpu5c 16 0.60
# It refuses when the listed price is above MAX_DOLLARS_PER_HOUR or above $1.00, and when runs/cloud/pod.json already
# names a pod. The pod stops itself HOURS after creation (RunPod's stopAt). No volume is created.
set -eu
. "$(dirname "$0")/lib.sh"
CPU="$1"; VCPUS="$2"; LIMIT="$3"; HOURS="${4:-6}"; NAME="${5:-copush}"
[ -f "$STATE" ] && { echo "runs/cloud/pod.json exists (pod $(pod_field id)); stop it first with scripts/cloud/stop_pod.sh" >&2; exit 1; }
[ -f "$SSH_KEY" ] || { ssh-keygen -q -t ed25519 -N "" -C copush-runpod -f "$SSH_KEY"; chmod 600 "$SSH_KEY"; }
rp_api GET /catalog/cpus > "$STATE_DIR/cpus.json"
PRICE="$($PY - "$STATE_DIR/cpus.json" "$CPU" "$VCPUS" "$LIMIT" "$HARD_MAX_PER_HOUR" <<'P'
import json, sys
f, cpu, n, limit, hard = sys.argv[1], sys.argv[2], int(sys.argv[3]), float(sys.argv[4]), float(sys.argv[5])
body = open(f).read().rsplit("\n", 1)[0]
c = next((x for x in json.loads(body)["cpus"] if x["id"] == cpu), None)
if c is None: sys.exit(f"no CPU type {cpu}")
price = round(c["price"]["securePerVcpu"] * n, 4)
if price > min(limit, hard): sys.exit(f"{cpu} x {n} vCPUs costs ${price}/h, above the limit ${min(limit, hard)}/h")
print(price)
P
)"
echo "creating $NAME: $CPU, $VCPUS vCPUs, \$$PRICE per hour, auto-stop after $HOURS h"
$PY - "$NAME" "$CPU" "$VCPUS" "$HOURS" "$SSH_KEY.pub" > "$STATE_DIR/create_body.json" <<'P'
import datetime as dt, json, os, sys
name, cpu, n, hours = sys.argv[1], sys.argv[2], int(sys.argv[3]), float(sys.argv[4])
stop = (dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=hours)).strftime("%Y-%m-%dT%H:%M:%SZ")
key = open(sys.argv[5]).read().strip()          # a public key: not a secret
print(json.dumps({"name": name, "image": "runpod/base:3.1.1-ubuntu2404", "cpu": {"id": cpu, "vcpuCount": n}, "disk": 40,
                  "ports": ["22/tcp"], "env": {"PUBLIC_KEY": key}, "startSsh": True, "stopAt": stop}))
P
rp_api POST /pods "$STATE_DIR/create_body.json" > "$STATE_DIR/create_resp.json"
CODE="$(tail -1 "$STATE_DIR/create_resp.json")"
case "$CODE" in 2*) ;; *) echo "create failed (HTTP $CODE):" >&2; sed '$d' "$STATE_DIR/create_resp.json" | cut -c1-600 >&2; exit 1 ;; esac
ID="$($PY -c "import json; d=json.loads(open('$STATE_DIR/create_resp.json').read().rsplit(chr(10),1)[0]); print(d.get('id') or d['pod']['id'])")"
$PY -c "import json,time; json.dump({'id':'$ID','name':'$NAME','cpu':'$CPU','vcpus':$VCPUS,'price_per_hour':$PRICE,'created_unix':time.time(),'created':time.strftime('%Y-%m-%d %H:%M:%S'),'auto_stop_hours':$HOURS}, open('$STATE','w'), indent=1)"
echo "pod $ID created; waiting for SSH"
i=0
while [ $i -lt 60 ]; do
  rp_api GET "/pods/$ID" > "$STATE_DIR/pod_resp.json"
  if $PY - "$STATE_DIR/pod_resp.json" "$STATE" <<'P'
import json, sys
d = json.loads(open(sys.argv[1]).read().rsplit("\n", 1)[0]); d = d.get("pod", d)
s = (d.get("ssh") or {}).get("direct")
if not s: sys.exit(1)
st = json.load(open(sys.argv[2])); st.update(host=s["host"], port=s["port"], status=d.get("status"))
json.dump(st, open(sys.argv[2], "w"), indent=1)
P
  then
    if pod_ssh true 2>/dev/null; then echo "SSH ready: root@$(pod_field host) port $(pod_field port)"; exit 0; fi
  fi
  i=$((i + 1)); sleep 10
done
echo "the pod exists (id $ID) but SSH did not come up in 10 minutes; check it, or run scripts/cloud/stop_pod.sh" >&2
exit 1
