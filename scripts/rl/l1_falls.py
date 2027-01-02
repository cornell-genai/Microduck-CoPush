"""Why ducks fall and why the team stops at N = 3 on the 14 cm deep box: per-step replays, tables and clips.

Analysis only: no training, and no config file is changed. The 2-duck run on a 14 cm deep box is built in memory from
n2.yaml (depth 0.10 -> 0.14, ducks the same 4.5 cm behind the rear face), nothing is written to the configs.

    scripts/rl.sh scripts/rl/l1_falls.py replay --case n3a_s1 --workers 2        # one case, every start of its check set
    /usr/bin/python3 scripts/rl/l1_falls.py report --out experiments/.../results/falls
    scripts/rl.sh scripts/rl/l1_falls.py clips --out experiments/.../gifs

Replays are run on this machine with clean starts (as the check-set evaluations) at TWICE the case's step limit; the
policy does not see the time, so up to the normal limit an episode is what the normal evaluation gives here.
"""
import argparse
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT)
sys.path.insert(0, HERE)

OUT = "runs/stage3-scaling/l1-a/falls"
N1 = "runs/stage2-nopartner-n1/s1/best.zip"
CASES = {   # name: (label, config, set, policy, normal step limit, box depth override or None)
    "n2_10": ("N = 2, 10 cm deep box (the task in use), n1 seed 1", "experiments/stage3-scaling/configs/n2.yaml",
              "experiments/test_sets/stage3_n2_checks.json", N1, 130, None),
    "n2_14": ("N = 2, 14 cm deep box (built in memory), n1 seed 1", "experiments/stage3-scaling/configs/n2.yaml",
              "experiments/test_sets/stage3_n2_checks.json", N1, 130, 0.14),
    "n3a_start": ("N = 3, 14 cm deep box, n1 seed 1 (no training at N = 3)", "experiments/stage3-scaling/configs/variants/n3-a.yaml",
                  "experiments/test_sets/variants/stage3_n3a_checks.json", N1, 444, None),
    "n3a_s1": ("N = 3, 14 cm deep box, l1 seed 1 at 1M", "experiments/stage3-scaling/configs/variants/n3-a.yaml",
               "experiments/test_sets/variants/stage3_n3a_checks.json", "runs/stage3-scaling/l1-a/s1/checkpoints/ckpt_995328.zip", 444, None),
    # the spacing test (experiments/stage3-scaling/decentralized/s1-spacing): ducks 30 cm apart on a 0.68 m long box
    "n3w_start": ("N = 3, 30 cm spacing (0.68 m box, 14 cm deep), n1 seed 1 (no training at N = 3)", "experiments/stage3-scaling/configs/variants/n3-w.yaml",
                  "experiments/test_sets/variants/stage3_n3w_checks.json", N1, 444, None),
    "n3w_s1": ("N = 3, 30 cm spacing (0.68 m box, 14 cm deep), l1 seed 1 at 1M", "experiments/stage3-scaling/configs/variants/n3-w.yaml",
               "experiments/test_sets/variants/stage3_n3w_checks.json", "runs/stage3-scaling/l1-a/s1/checkpoints/ckpt_995328.zip", 444, None),
    # the box-ends test (experiments/stage3-scaling/decentralized/s2-box-ends): the 0.68 m box with ducks 20 cm apart
    "n3e_start": ("N = 3, 20 cm spacing on the 0.68 m box (14 cm deep), n1 seed 1 (no training at N = 3)", "experiments/stage3-scaling/configs/variants/n3-e.yaml",
                  "experiments/test_sets/variants/stage3_n3e_checks.json", N1, 444, None),
    "n3e_s1": ("N = 3, 20 cm spacing on the 0.68 m box (14 cm deep), l1 seed 1 at 1M", "experiments/stage3-scaling/configs/variants/n3-e.yaml",
               "experiments/test_sets/variants/stage3_n3e_checks.json", "runs/stage3-scaling/l1-a/s1/checkpoints/ckpt_995328.zip", 444, None),
}
STILL_VX, WINDOW = 0.02, 10          # a stand-still command; the 2 s (10 control steps) before a fall
_R = {}


def wrap_deg(a):
    return (a + 180.0) % 360.0 - 180.0


def build_cfg(case):
    import tip_eval as T
    import scaling_setup as S
    _, config, _, _, limit, depth = CASES[case]
    cfg = T.load_cfg(config, noise=S.CLEAN_NOISE, max_steps=2 * limit, history=4)
    cfg["env"]["push_log"] = True                       # read-only sums of each duck's force on the box
    if depth is not None:
        extra = depth - cfg["box"]["size"][1]
        cfg["box"]["size"] = [cfg["box"]["size"][0], depth, cfg["box"]["size"][2]]
        cfg["env"]["contact_setback"] = float(cfg["env"]["contact_setback"]) + extra / 2.0
    return cfg


def _rinit(case):
    import torch
    torch.set_num_threads(1)
    os.chdir(ROOT)
    _R.clear()
    _R.update(case=case, env=None)


def _episode(k):
    from copush.env import CoPushEnv
    case = _R["case"]
    if _R["env"] is None:
        from stable_baselines3 import PPO
        from copush.decentral import decentral_action
        env = _R["env"] = CoPushEnv(build_cfg(case), split="eval")
        model = PPO.load(os.path.join(ROOT, CASES[case][3]), device="cpu")
        _R["act"] = lambda obs: decentral_action(model, env.state, False)
        _R["doc"] = json.load(open(os.path.join(ROOT, CASES[case][2])))
    return trace_episode(_R["env"], _R["act"], _R["doc"], k)


def trace_episode(env, act, doc, k):
    """Start k of the set `doc` on `env` with the controller `act`: the episode's ending and one row per step."""
    import numpy as np
    from copush.angles import turn_needed_deg
    sim, D = env.sim, list(env.ducks)
    start = doc["starts"][k]
    touch = set()

    def hook(st, _ret):                                  # after every control sample: which ducks touch each other
        d = sim.d
        for i in range(d.ncon):
            c = d.contact[i]
            a, b = sim.geom_owner.get(int(c.geom[0])), sim.geom_owner.get(int(c.geom[1]))
            if a and b and a[0] != b[0]:
                touch.add(tuple(sorted((D.index(a[0]), D.index(b[0])))))

    obs, _ = env.reset(seed=doc["episode_seed0"] + start["id"], options={"box": start})
    env.frame_hook = hook
    rows, prev = [], env.state["box"]["position"]
    try:
        while True:
            a = np.array(act(obs), dtype="float32").reshape(-1)
            touch.clear()
            obs, _, te, tc, info = env.step(a)
            st, rec = env.state, env.push_log[-1]
            ducks = []
            for d in D:
                r = rec["ducks"][d]
                ducks.append([r["vx"], r["vyaw"], int(bool(env.hold[d])), round(r["force"], 2), round(r["along"], 2), round(r["across"], 2),
                              round(r["torque"], 3), round(r["pos"], 3), int(r["contact_s"] > 0), round(st[d]["tilt_deg"], 1),
                              round(wrap_deg(math.degrees(st[d]["yaw"] - st["box"]["yaw"])), 1)])
            gaps = [round(math.dist(st[D[i]]["position"], st[D[i + 1]]["position"]), 3) for i in range(len(D) - 1)]
            rows.append([round(rec["dist"], 4), rec["yaw_error_deg"], round(rec["overlap"], 3), rec["yaw_rate_dps"],
                         round(1000.0 * math.dist(st["box"]["position"], prev), 2), ducks, sorted(touch), gaps])
            prev = st["box"]["position"]
            if te or tc:
                es = info["episode_stats"]
                break
    finally:
        env.frame_hook = None
    import tip_eval as T
    return {"k": k, "id": start["id"], "turn": round(turn_needed_deg(start, doc["target"]), 3), "reason": es["reason"], "steps": int(es["steps"]),
            "cooperative": bool(es["cooperative"]), "fell": [bool(v) for v in es["fell"].values()], "trace": rows, "rss_mb": round(T.rss_mb(), 1)}


def replay(a):
    import multiprocessing as mp
    os.chdir(ROOT)
    os.makedirs(OUT, exist_ok=True)
    label, config, sset, policy, limit, depth = CASES[a.case]
    doc = json.load(open(sset))
    ks = list(range(len(doc["starts"]) if a.limit is None else a.limit))
    cfg = build_cfg(a.case)
    print("%s: box %s, %.2f kg, setback %.3f, %d ducks, step limit %d (twice %d), %d starts, clean starts" % (
        label, cfg["box"]["size"], cfg["box"]["mass"], cfg["env"]["contact_setback"], cfg["env"]["n_ducks"], cfg["env"]["max_steps"], limit, len(ks)), flush=True)
    eps = []
    with mp.get_context("spawn").Pool(a.workers, initializer=_rinit, initargs=(a.case,)) as pool:
        for r in pool.imap(_episode, ks):
            eps.append(r)
            if len(eps) % 20 == 0:
                print("%d done, last: start %d %s at step %d, rss %.0f MB" % (len(eps), r["id"], r["reason"], r["steps"], r["rss_mb"]), flush=True)
    out = os.path.join(OUT, a.case + ("" if a.limit is None else "_first%d" % a.limit) + ".json")
    json.dump({"case": a.case, "label": label, "config": config, "set": sset, "policy": policy, "limit": limit, "max_steps": 2 * limit,
               "box_size": cfg["box"]["size"], "contact_setback": cfg["env"]["contact_setback"], "n_ducks": cfg["env"]["n_ducks"],
               "machine": " ".join(os.uname()[i] for i in (0, 2, 4)), "noise": "clean", "episodes": eps}, open(out, "w"))
    print("written", out, flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["replay", "report", "clips", "spacing", "ends"])
    ap.add_argument("--case", choices=sorted(CASES))
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--out")
    a = ap.parse_args()
    if a.cmd == "replay":
        return replay(a)
    import l1_falls_report as R
    return {"report": R.report, "clips": R.clips, "spacing": R.spacing, "ends": R.ends}[a.cmd](a)


if __name__ == "__main__":
    main()
