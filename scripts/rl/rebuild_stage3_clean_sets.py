"""Rebuild the Stage 3 check and clean sets whose touch check ran under L2 start noise and removed starts that pass with
clean starts (found by scripts/rl/check_stage3_touch.py, results/touch_check_clean.json). The rule is unchanged: walk the
pool in order and keep the first 200 starts that pass. A start wrongly removed goes back in at its place in the pool
order, and the last kept start drops off the end. Same pool, same poses per id, same episode seeds (episode_seed0 + id).
The old file moves to experiments/test_sets/superseded/. No simulator is run here.

    /usr/bin/python3 scripts/rl/rebuild_stage3_clean_sets.py
"""
import datetime as dt
import json
import os
import shutil

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(ROOT)
T = "experiments/test_sets"
chk = json.load(open("experiments/stage3-scaling/results/touch_check_clean.json"))["sets"]
pool = json.load(open("experiments/stage3-scaling/results/pose_pool.json"))["pools"]
os.makedirs(f"{T}/superseded", exist_ok=True)
out = {}
for name, c in chk.items():
    back = c["removed_starts_that_pass_clean"]
    if c["kept_starts_that_fail_clean"]:
        raise SystemExit(f"{name}: kept starts fail the clean check; this script does not handle that")
    if not back:
        continue
    n, kind = name[1], name.split("_")[1]
    fn = f"{T}/stage3_n{n}_{'checks' if kind == 'checks' else 'clean_200'}.json"
    doc = json.load(open(fn))
    if doc.get("rebuilt"):
        continue
    order = [s["id"] for s in pool["checks" if kind == "checks" else "tests"]["starts"]]
    by_id = {s["id"]: s for s in pool["checks" if kind == "checks" else "tests"]["starts"]}
    ids = sorted({s["id"] for s in doc["starts"]} | set(back), key=order.index)
    keep, off = ids[:200], ids[200:]
    shutil.copyfile(fn, f"{T}/superseded/{os.path.basename(fn)}")
    doc["starts"] = [by_id[i] for i in keep]
    doc["created"] = str(dt.date.today())
    doc["filter"]["removed_no_touch_ids"] = []
    doc["filter"]["touch_check_start_noise"] = "none (clean starts)"
    doc["rebuilt"] = {"date": str(dt.date.today()), "why": "the touch check that built this set ran with L2 duck start noise; rerun with clean "
                      "starts, every start passes", "starts_put_back": back, "starts_dropped_off_the_end": off,
                      "previous_file": f"{T}/superseded/{os.path.basename(fn)}", "check": "experiments/stage3-scaling/results/touch_check_clean.json"}
    json.dump(doc, open(fn, "w"), indent=1)
    out[name] = {"put_back": back, "dropped_off_the_end": off}
    print(name, out[name])
json.dump(out, open("experiments/stage3-scaling/results/rebuilt_sets.json", "w"), indent=1)
