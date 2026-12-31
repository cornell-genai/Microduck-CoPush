#!/usr/bin/env python3
"""Cooperative and task success by TURN NEEDED, from cached heavy-box evaluations (no simulation, plain Python).

    python3 scripts/rl/turn_needed_table.py                      # the n1 addendum (teacher and the three n1 picks)
    python3 scripts/rl/turn_needed_table.py --evals runs/<run>/evals --policies label=name ... --out <folder>/by_turn_needed

Turn needed (copush/angles.py): the clockwise rotation that points the box's pushing face at the target centre. It is not
the box start angle (the set's `dyaw`, at most 45 degrees). Bins: below -15, -15 to +15, +15 to +45, above +45.
Reads <evals>/<label>__<set>__both.json as written by scripts/rl/run_h3_overlap.py's Evaluator; success is the 80% rule
(`success_overlap`), cooperative success adds "each duck at least 25% of the contact impulse". 95% Wilson intervals.
Writes <out>.json and <out>.md.
"""
from __future__ import annotations

import argparse
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
from copush.angles import TURN_BIN_NAMES, by_turn_needed, turn_needed_deg     # noqa: E402
from copush.cooperation import is_cooperative, wilson                         # noqa: E402

SETS = {"check": "stage1_heavy_checks", "heavy_clean": "stage1_heavy_clean_200", "heavy_L2": "stage1_heavy_L2_200",
        "heavy_noisy": "stage1_heavy_noisy_200", "heavy_L1": "stage1_heavy_L1_200"}
TESTS = ["heavy_clean", "heavy_L2", "heavy_noisy", "heavy_L1"]
TITLE = {"check": "check set", "heavy_clean": "clean test set", "heavy_L2": "L2 test set", "heavy_noisy": "noisy test set",
         "heavy_L1": "L1 test set", "pooled": "four test sets pooled"}
TH = 0.25
COUNTERS = {"cooperative": lambda e: is_cooperative(bool(e["success_overlap"]), e["contact_share_a"], TH),
            "task": lambda e: bool(e["success_overlap"])}


def table(evals: str, label: str, key: str) -> dict:
    doc = json.load(open(os.path.join(evals, f"{label}__{key}__both.json")))
    st = json.load(open(os.path.join(ROOT, "experiments", "test_sets", SETS[key] + ".json")))
    for e in doc["episodes"]:
        assert st["starts"][e["k"]]["id"] == e["id"], (label, key, e["k"])
    return by_turn_needed(doc["episodes"], st["starts"], st["target"], COUNTERS)


def add(a: dict, b: dict) -> dict:
    return {n: {k: a[n][k] + b[n][k] for k in a[n]} for n in a}


def cell(c: dict, what: str = "cooperative") -> str:
    if not c["n"]:
        return "none"
    lo, hi = wilson(c[what], c["n"])
    return f"{c[what]}/{c['n']} ({100 * c[what] / c['n']:.0f}%, {100 * lo:.0f} to {100 * hi:.0f})"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--evals", default="runs/stage2-nopartner-n1/evals")
    ap.add_argument("--policies", nargs="+", default=["teacher=teacher (h3 seed 1)", "n1_s1=n1 seed 1", "n1_s2=n1 seed 2", "n1_s3=n1 seed 3"],
                    help="label=name pairs; label is the evaluation file prefix")
    ap.add_argument("--out", default="experiments/stage2-nopartner/n1-distill/results/by_turn_needed")
    a = ap.parse_args()
    evals = a.evals if os.path.isabs(a.evals) else os.path.join(ROOT, a.evals)
    out = a.out if os.path.isabs(a.out) else os.path.join(ROOT, a.out)
    pols = dict(p.split("=", 1) for p in a.policies)
    res = {"definition": "turn needed = clockwise rotation (degrees) that points the box's pushing face at the target centre "
                         "(copush.angles.turn_needed_deg); success under the 80% rule; cooperative = each duck at least 25% of the contact impulse",
           "bins": list(TURN_BIN_NAMES), "policies": pols, "sets": {}, "range_deg": {}}
    for key, name in SETS.items():
        st = json.load(open(os.path.join(ROOT, "experiments", "test_sets", name + ".json")))
        t = [turn_needed_deg(s, st["target"]) for s in st["starts"]]
        res["range_deg"][key] = {"min": min(t), "max": max(t), "box_start_angle_max": max(abs(s["dyaw"]) for s in st["starts"])}
        res["sets"][key] = {lab: table(evals, lab, key) for lab in pols}
    res["sets"]["pooled"] = {}
    for lab in pols:
        tot = res["sets"][TESTS[0]][lab]
        for key in TESTS[1:]:
            tot = add(tot, res["sets"][key][lab])
        res["sets"]["pooled"][lab] = tot
    L = ["# Success by turn needed", "",
         "Turn needed: the clockwise rotation that points the box's pushing face at the target centre (`copush/angles.py`). "
         "It is not the box start angle (the `dyaw` of a start, at most 45 degrees). Each cell: cooperative successes / starts "
         "(rate, 95% Wilson interval), 80% rule. Made by `scripts/rl/turn_needed_table.py` from the cached evaluations; nothing was re-run.", ""]
    for key in ["pooled", "check"] + TESTS:
        r = res["range_deg"].get(key)
        L += [f"## {TITLE[key]}" + (f" (turn needed from {r['min']:+.0f} to {r['max']:+.0f} degrees)" if r else " (800 episodes per policy)"), "",
              "| policy | " + " | ".join(TURN_BIN_NAMES) + " | all |", "|---|" + "---|" * (len(TURN_BIN_NAMES) + 1)]
        for lab, name in pols.items():
            b = res["sets"][key][lab]
            tot = {k: sum(c[k] for c in b.values()) for k in ("n", "cooperative", "task")}
            L.append(f"| {name} | " + " | ".join(cell(b[n]) for n in TURN_BIN_NAMES) + f" | {cell(tot)} |")
        L += ["", "Task success (80% rule) for the same cells:", "", "| policy | " + " | ".join(TURN_BIN_NAMES) + " |", "|---|" + "---|" * len(TURN_BIN_NAMES)]
        for lab, name in pols.items():
            L.append(f"| {name} | " + " | ".join(cell(res["sets"][key][lab][n], "task") for n in TURN_BIN_NAMES) + " |")
        L.append("")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    json.dump(res, open(out + ".json", "w"), indent=1)
    open(out + ".md", "w").write("\n".join(L))
    print("\n".join(L[:22]))


if __name__ == "__main__":
    main()
