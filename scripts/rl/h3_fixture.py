#!/usr/bin/env python3
"""The old-config fixture for h3 (overlap): episodes recorded BEFORE the overlap code existed, and the check that the
same episodes still come out identical afterwards.

    scripts/rl.sh scripts/rl/h3_fixture.py record     # (done once, before the overlap change) -> tests/fixtures/h3_old_config_episodes.json
    scripts/rl.sh scripts/rl/h3_fixture.py check      # replays them, prints any difference, exit 1 if there is one

Cases (all deterministic, one env built once and reused, one worker):
  h1_s2_own_config   h1 seed 2 (runs/d2-heavybox-h1/s2/best.zip) on h1's own config, the first 20 starts of
                     experiments/test_sets/stage1_heavy_L2_200.json (the L2 duck start noise, 0.60 kg, 130 steps)
  default_config     the same policy on configs/copush.yaml as it was when recorded (the centre rule; since 2026-12-08 the
                     default is the 80% overlap rule, so this case pins success_rule: centre), first 5 clean heavy starts
  light_box_config   the same policy on configs/copush-light-box.yaml, the first 5 starts of the clean heavy 200 set
Recorded per episode, at full precision: reason, steps, return, contact_share_a, push_share_a, final_dist, final_yaw_deg.
"""
from __future__ import annotations

import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "rl")]
os.chdir(ROOT)

FIXTURE = "tests/fixtures/h3_old_config_episodes.json"
POLICY = "runs/d2-heavybox-h1/s2/best.zip"
H1 = "experiments/d2-heavybox/h1-heavy-finetune.yaml"
FIELDS = ("reason", "steps", "return", "contact_share_a", "push_share_a", "final_dist", "final_yaw_deg")
CASES = {"h1_s2_own_config": ("experiments/test_sets/stage1_heavy_L2_200.json", 20),
         "default_config": ("experiments/test_sets/stage1_heavy_clean_200.json", 5),
         "light_box_config": ("experiments/test_sets/stage1_heavy_clean_200.json", 5)}


def case_cfg(name: str) -> dict:
    from copush.config import LIGHT_BOX_PATH, load_config
    if name == "h1_s2_own_config":
        import run_h1_heavy_finetune as H
        return H.set_cfg("heavy_L2")                     # h1's own evaluation config for the L2 sets
    cfg = load_config(LIGHT_BOX_PATH if name == "light_box_config" else None)
    cfg["env"]["stand_still"] = {**cfg["env"]["stand_still"], "enabled": True}
    if name == "default_config":
        cfg["reward"]["success_rule"] = "centre"        # the default at recording time (the overlap rule is the default now)
    return cfg


def run_case(name: str) -> list:
    from copush.env import CoPushEnv
    from copush.experiments import load_test_set
    from test_set import make_act_factory
    path, n = CASES[name]
    doc = load_test_set(path)
    env = CoPushEnv(case_cfg(name), split="eval")                    # one env, reused for every episode
    make = make_act_factory("p", {"path": POLICY, "decentral": {"include_partner": True}, "standstill": True})
    out = []
    for start in doc["starts"][:n]:
        seed = doc.get("episode_seed0", 10000) + start["id"]
        act = make(env, seed)
        obs, _ = env.reset(seed=seed, options={"box": start})
        while True:
            obs, _, te, tr, info = env.step(act(obs))
            if te or tr:
                break
        es = info["episode_stats"]
        out.append({"id": start["id"], "reason": es["reason"], "steps": int(es["steps"]), "return": float(es["return"]),
                    "contact_share_a": float(es["contact_share"]["duck_a"]), "push_share_a": float(es["push_share"]["duck_a"]),
                    "final_dist": float(es["final_dist"]), "final_yaw_deg": float(es["final_yaw_deg"])})
    return out


def main() -> int:
    mode = sys.argv[1] if len(sys.argv) > 1 else "check"
    if mode == "record":
        doc = {"policy": POLICY, "note": "recorded before the overlap change (branch d2-overlap); see scripts/rl/h3_fixture.py",
               "cases": {k: run_case(k) for k in CASES}}
        json.dump(doc, open(os.path.join(ROOT, FIXTURE), "w"), indent=1)
        print("recorded", {k: len(v) for k, v in doc["cases"].items()})
        return 0
    want = json.load(open(os.path.join(ROOT, FIXTURE)))["cases"]
    bad = 0
    for k in CASES:
        got = run_case(k)
        for g, w in zip(got, want[k]):
            diff = {f: (w[f], g[f]) for f in FIELDS if w[f] != g[f] and not (w[f] != w[f] and g[f] != g[f])}
            if diff:
                bad += 1
                print("DIFFERENT", k, w["id"], diff)
        print(f"{k}: {len(got)} episodes checked")
    print("identical" if not bad else f"{bad} episodes differ")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
