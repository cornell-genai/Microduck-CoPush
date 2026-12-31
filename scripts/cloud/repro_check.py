"""Reproducibility check for a new machine: n1 seed 1 at 2 ducks on the 200-start heavy check set, the evaluation that
is cached on the Mac (runs/stage2-nopartner-n1/evals/n1_s1__check__both.json).

  on the new machine:   scripts/rl.sh scripts/cloud/repro_check.py run --workers 14     -> runs/cloud-repro/evals/...
  on the Mac, after sync_down:   /usr/bin/python3 scripts/cloud/repro_check.py compare  -> runs/cloud-repro/compare.json
"""
import json
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "rl")]
os.chdir(ROOT)
RUN, LABEL, POLICY = "runs/cloud-repro", "n1_s1", "runs/stage2-nopartner-n1/s1/best.zip@own"
CONFIG = "experiments/stage2-nopartner/n1-distill/config.yaml"
MAC = "runs/stage2-nopartner-n1/evals/n1_s1__check__both.json"
NEW = f"{RUN}/evals/{LABEL}__check__both.json"
TH = 0.25                                # cooperative: each of the 2 ducks at least 25% of the contact impulse


def coop(e):
    s = e["contact_share_a"]
    return bool(e["success_overlap"] and s is not None and TH <= s <= 1 - TH)


KEYS = ["check", "heavy_clean", "heavy_L2", "heavy_noisy", "heavy_L1"]      # check: the set the plan names; the four test sets: not used to pick the policy


def run(workers, keys):
    import run_h3_overlap as R
    os.makedirs(f"{RUN}/evals", exist_ok=True)
    R.RUN_DIR = RUN
    for key in keys:
        eps = R.Evaluator(RUN, CONFIG, workers)(LABEL, POLICY, key, "both")
        print(f"{key}: {len(eps)} episodes; cooperative (80% rule) {sum(coop(e) for e in eps)}, task {sum(e['success_overlap'] for e in eps)}", flush=True)


def paired(a, b):
    d = [float(coop(y)) - float(coop(x)) for x, y in zip(a, b)]
    n = len(d)
    m = sum(d) / n
    sd = math.sqrt(sum((v - m) ** 2 for v in d) / (n - 1))
    h = 1.96 * sd / math.sqrt(n)
    return {"episodes": n, "identical_in_every_field": sum(x == y for x, y in zip(a, b)),
            "same_outcome": sum((x["reason"], x["success_overlap"], coop(x)) == (y["reason"], y["success_overlap"], coop(y)) for x, y in zip(a, b)),
            "cooperative_mac": sum(coop(e) for e in a), "cooperative_new": sum(coop(e) for e in b),
            "task_mac": sum(e["success_overlap"] for e in a), "task_new": sum(e["success_overlap"] for e in b),
            "cooperative_difference_points": 100 * m, "paired_95_interval_points": [100 * (m - h), 100 * (m + h)],
            "measurable": not (m - h <= 0 <= m + h), "coop_flips": {"mac_only": sum(v < 0 for v in d), "new_only": sum(v > 0 for v in d)},
            "mean_abs_step_difference": sum(abs(x["steps"] - y["steps"]) for x, y in zip(a, b)) / n}


def compare():
    out, A, B = {}, [], []
    for key in KEYS:
        new = f"{RUN}/evals/{LABEL}__{key}__both.json"
        if not os.path.exists(new):
            continue
        a = json.load(open(MAC.replace("__check__", f"__{key}__")))["episodes"]
        b = json.load(open(new))["episodes"]
        assert [e["id"] for e in a] == [e["id"] for e in b]
        out[key] = paired(a, b)
        if key != "check":
            A += a
            B += b
    if A:
        out["four_test_sets_pooled"] = paired(A, B)
    json.dump(out, open(f"{RUN}/compare.json", "w"), indent=1)
    for k, v in out.items():
        print(f"{k}: Mac {v['cooperative_mac']}/{v['episodes']}, new machine {v['cooperative_new']}; difference {v['cooperative_difference_points']:+.1f} points "
              f"({v['paired_95_interval_points'][0]:+.1f} to {v['paired_95_interval_points'][1]:+.1f}), measurable {v['measurable']}; identical {v['identical_in_every_field']}, "
              f"same outcome {v['same_outcome']}, flips Mac-only {v['coop_flips']['mac_only']} / new-only {v['coop_flips']['new_only']}")


if __name__ == "__main__":
    if sys.argv[1] == "run":
        run(int(sys.argv[sys.argv.index("--workers") + 1]) if "--workers" in sys.argv else 8, KEYS)
    else:
        compare()
