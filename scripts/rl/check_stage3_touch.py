"""Check of the Stage 3 set building (2026-12-31): the "every duck touches the box within 1 s of push_forward" check for
the clean and check sets ran with the config's L2 duck start noise (scaling_setup.cmd_sets passes noise=None, which keeps
the config's). This reruns that check with CLEAN starts on every kept start and every start the check removed, for the
check and clean sets of every N, and writes experiments/stage3-scaling/results/touch_check_clean.json.

    MEMGUARD=off scripts/rl.sh scripts/rl/check_stage3_touch.py > runs/touch_check.log 2>&1
"""
import os
import sys
from multiprocessing import Pool

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "rl")]
os.chdir(ROOT)
import scaling_setup as S  # noqa: E402


def main() -> int:
    pool = S.read_json(S.POOL_FILE)
    out = {"what": "touch check rerun with clean duck starts (no start noise)", "sets": {}}
    for n in range(1, 6):
        for kind, pool_name in (("checks", "checks"), ("clean", "tests")):
            doc = S.read_json(S.SETS[kind].format(n=n))
            by_id = {s["id"]: s for s in pool["pools"][pool_name]["starts"]}
            dropped = doc["filter"]["removed_no_touch_ids"]
            cand = list(doc["starts"]) + [by_id[i] for i in dropped]
            with Pool(2, initializer=S._touch_init, initargs=(n, S.CLEAN_NOISE)) as p:
                res = {i: t for i, t, _ in p.map(S._touch_job, [(s, doc["episode_seed0"] + s["id"]) for s in cand], chunksize=4)}
            kept_fail = [s["id"] for s in doc["starts"] if min(res[s["id"]].values()) <= 0.0]
            dropped_pass = [i for i in dropped if min(res[i].values()) > 0.0]
            out["sets"][f"n{n}_{kind}"] = {"kept": len(doc["starts"]), "removed_by_touch_check_when_built": dropped,
                                           "kept_starts_that_fail_clean": kept_fail, "removed_starts_that_pass_clean": dropped_pass,
                                           "removed_touch_s_clean": {str(i): res[i] for i in dropped}}
            print(f"n={n} {kind}: built-time touch removals {dropped}; with clean starts: kept that fail {kept_fail}, removed that pass {dropped_pass}", flush=True)
    S.write_json(f"{S.RES}/touch_check_clean.json", out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
