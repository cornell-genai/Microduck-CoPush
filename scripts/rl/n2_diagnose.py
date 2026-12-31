#!/usr/bin/env python3
"""n2 (turning), step 1: where and how n1 fails on long turns, from the cached n1 evaluations (no simulation).

    python3 scripts/rl/n2_diagnose.py            # plain Python is enough: it only reads JSON
    writes experiments/stage2-nopartner/n2-turning/diagnosis/diagnosis.json and diagnosis.md

Turn angle of a start: the rotation that points the box's pushing face at the target centre, in degrees, POSITIVE =
CLOCKWISE (seen from above). The target of every heavy set is ahead and to the right of the box, so clockwise is the
long side. This is `aim_deg` of scripts/rl/diagnose_turn.py with the sign flipped. It is not the set's `dyaw` (the box's
start yaw offset from the target's yaw, at most 45 degrees), which the n1 summary's three-column table uses; both are
reported. Bins: below -15, -15 to +15, +15 to +45, above +45.

Policy: the n1 seed with the most cooperative successes on the check set (computed here, not hard-wired).
How an episode that is not a success under the 80% rule ends, exclusive, in this order: fall (a duck fell), box tipped,
box lost, timeout with the box angle more than 15 degrees off at the last step, timeout with the angle within 15 degrees
and under 80% of the box inside, timeout with both met at the last step (not held 1 s).
"""
from __future__ import annotations

import json
import math
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
from copush.angles import turn_needed_deg     # noqa: E402
EVALS = os.path.join(ROOT, "runs", "stage2-nopartner-n1", "evals")
OUT = os.path.join(ROOT, "experiments", "stage2-nopartner", "n2-turning", "diagnosis")
SETS = {"check": "stage1_heavy_checks", "heavy_clean": "stage1_heavy_clean_200", "heavy_L2": "stage1_heavy_L2_200",
        "heavy_noisy": "stage1_heavy_noisy_200", "heavy_L1": "stage1_heavy_L1_200"}
TESTS = ["heavy_clean", "heavy_L2", "heavy_noisy", "heavy_L1"]
BINS = (("below -15", lambda t: t < -15), ("-15 to +15", lambda t: -15 <= t <= 15), ("+15 to +45", lambda t: 15 < t <= 45),
        ("above +45", lambda t: t > 45))
ENDS = ("fall", "box tipped", "box lost", "timeout, angle off", "timeout, angle ok, under 80% in", "timeout, both met, not held")
TH, TOL, OV, LIMIT = 0.25, 15.0, 0.80, 130
TRAIN = {"x": 0.35, "y": 0.0, "yaw": 90.0, "dx": 0.15, "dy": 0.15, "dyaw": 45.0}     # env.box_start of the n1 / h3 config
Z = 1.96


def wilson(k, n):
    if n == 0:
        return float("nan"), float("nan")
    p, d = k / n, 1 + Z * Z / n
    c, h = (p + Z * Z / (2 * n)) / d, Z * math.sqrt(p * (1 - p) / n + Z * Z / (4 * n * n)) / d
    return c - h, c + h


def turn_deg(x, y, yaw, tg) -> float:
    """Clockwise rotation (deg) that points the pushing face (the long-face normal nearest the bearing) at the target."""
    return turn_needed_deg({"x": x, "y": y, "yaw": yaw}, tg)       # the one shared definition, copush/angles.py


def bin_of(t) -> str:
    return next(n for n, f in BINS if f(t))


def coop(e) -> bool:
    a = e["contact_share_a"]
    return bool(e["success_overlap"]) and a is not None and min(a, 1 - a) >= TH - 1e-12


def ending(e) -> str:
    if e["success_overlap"]:
        return "success"
    if e["fell"]:
        return ENDS[0]
    if e["reason"] == "box_tipped":
        return ENDS[1]
    if e["reason"] == "box_lost":
        return ENDS[2]
    if abs(e["final_yaw_deg"]) > TOL:
        return ENDS[3]
    return ENDS[4] if e["final_overlap"] < OV else ENDS[5]


def load(label, key, mode="both"):
    doc = json.load(open(os.path.join(EVALS, f"{label}__{key}__{mode}.json")))
    st = json.load(open(os.path.join(ROOT, "experiments", "test_sets", SETS[key] + ".json")))
    out = []
    for e in doc["episodes"]:
        s = st["starts"][e["k"]]
        assert s["id"] == e["id"]
        out.append(dict(e, set=key, dyaw=s["dyaw"], turn=turn_deg(s["x"], s["y"], s["yaw"], st["target"])))
    return out


def q(xs, ps=(50, 10, 90)):
    return None if not len(xs) else [float(np.percentile(xs, p)) for p in ps]


def rate(k, n) -> str:
    lo, hi = wilson(k, n)
    return f"{k}/{n} ({100 * k / n:.0f}%, {100 * lo:.0f} to {100 * hi:.0f})" if n else "none"


def main() -> int:
    check = {s: sum(coop(e) for e in load(f"n1_s{s}", "check")) for s in (1, 2, 3)}
    best = max(check, key=lambda s: (check[s], -s))
    label = f"n1_s{best}"
    eps = [e for k in TESTS for e in load(label, k)]
    doc = {"policy": label, "check_cooperative": check, "bins": {}, "per_set": {}, "other_policies": {}, "by_dyaw": {}}
    L = ["# n2 diagnosis: where and how n1 fails on long turns", "",
         f"Written by `scripts/rl/n2_diagnose.py` from the cached n1 evaluations (`runs/stage2-nopartner-n1/evals/`); no simulation. "
         f"Policy: n1 seed {best}, the seed with the most cooperative successes on the check set "
         f"({', '.join(f'seed {s} {k}/200' for s, k in check.items())}). Data: the four 200-start heavy test sets pooled (800 episodes) "
         "unless a row names a set. Cooperative success is under the 80% rule (at least 80% of the box inside the target, angle within "
         "15 degrees, both ducks standing, held 1 s, and each duck at least 25% of the contact impulse). Intervals are 95% Wilson intervals.",
         "", "**Turn angle** of a start: the rotation that points the box's pushing face at the target centre, positive = clockwise "
         "(the target is ahead and to the right, so clockwise is the long side). It is not the box's start yaw offset `dyaw` "
         "(at most 45 degrees) that the n1 summary's table uses; the last table here gives that view.", "",
         "## 1. Cooperative success and how the failures end, by turn angle", "",
         "| turn angle | episodes | cooperative success | task success | failures | " + " | ".join(ENDS) + " |", "|---|---|---|---|---|" + "---|" * len(ENDS)]
    for name, f in BINS:
        sel = [e for e in eps if f(e["turn"])]
        fails = [e for e in sel if not e["success_overlap"]]
        ends = {k: sum(ending(e) == k for e in fails) for k in ENDS}
        to = [e for e in fails if e["reason"] == "timeout" and not e["fell"]]
        ok = [e for e in sel if e["success_overlap"]]
        doc["bins"][name] = {"n": len(sel), "cooperative": sum(coop(e) for e in sel), "task": len(ok), "failures": len(fails), "endings": ends,
                             "timeouts": {"n": len(to), "final_abs_yaw_deg": q([abs(e["final_yaw_deg"]) for e in to]),
                                          "final_signed_yaw_deg": q([e["final_yaw_deg"] for e in to]),
                                          "final_overlap": q([e["final_overlap"] for e in to]), "max_overlap": q([e["max_overlap"] for e in to]),
                                          "final_dist_m": q([e["final_dist"] for e in to]),
                                          "centre_rule_met": sum(e["success_centre"] for e in to),
                                          "max_overlap_at_least_80": sum(e["max_overlap"] >= OV for e in to)},
                             "steps_to_success": {"n": len(ok), "mean": float(np.mean([e["steps"] for e in ok])) if ok else None,
                                                  "q50_10_90": q([e["steps"] for e in ok]), "max": max((e["steps"] for e in ok), default=None),
                                                  "over_100": sum(e["steps"] > 100 for e in ok)}}
        L.append(f"| {name} | {len(sel)} | {rate(sum(coop(e) for e in sel), len(sel))} | {len(ok)}/{len(sel)} | {len(fails)} | "
                 + " | ".join(f"{v} ({100 * v / len(fails):.0f}%)" if fails and v else str(v) for v in ends.values()) + " |")
    L += ["", "Percentages in the ending columns are of that row's failures. A fall is counted ahead of every other ending.", "",
          "## 2. The timeouts: where the box was at the last step", "",
          "| turn angle | timeouts | angle error at the end, deg: median (10th to 90th) | signed angle error: median (10th to 90th) | share of the box inside at the end | "
          "largest share inside at any time | distance to the target centre at the end, m | reached 80% inside at some point | passed the centre rule |",
          "|---|---|---|---|---|---|---|---|---|"]
    f3 = lambda v, d=2: "none" if v is None else f"{v[0]:.{d}f} ({v[1]:.{d}f} to {v[2]:.{d}f})"      # noqa: E731
    for name, b in doc["bins"].items():
        t = b["timeouts"]
        L.append(f"| {name} | {t['n']} | {f3(t['final_abs_yaw_deg'], 0)} | {f3(t['final_signed_yaw_deg'], 0)} | {f3(t['final_overlap'])} | "
                 f"{f3(t['max_overlap'])} | {f3(t['final_dist_m'])} | {t['max_overlap_at_least_80']} | {t['centre_rule_met']} |")
    L += ["", "The cached evaluations hold only the last step. When the angle first came within 15 degrees, and whether it was still improving at the "
          "end, come from the replays with per-step logging: [push_by_position_n1_s1.md](push_by_position_n1_s1.md).", "",
          "## 3. Steps to success against the 130-step limit", "",
          "| turn angle | successes | mean steps | median (10th to 90th) | longest | successes after step 100 |", "|---|---|---|---|---|---|"]
    for name, b in doc["bins"].items():
        s = b["steps_to_success"]
        L.append(f"| {name} | {s['n']} | " + ("none | none | none | none |" if not s["n"] else
                                              f"{s['mean']:.0f} | {f3(s['q50_10_90'], 0)} | {s['max']} | {s['over_100']} ({100 * s['over_100'] / s['n']:.0f}%) |"))
    # training starts: the env draws dx, dy and dyaw uniformly (env.box_start, hard_frac 0), around the nominal box, target of the overnight layout
    tg = json.load(open(os.path.join(ROOT, "experiments", "test_sets", SETS["heavy_clean"] + ".json")))["target"]
    rng = np.random.default_rng(0)
    n = 200000
    dx, dy, dyaw = (rng.uniform(-TRAIN[k], TRAIN[k], n) for k in ("dx", "dy", "dyaw"))
    tt = np.array([turn_deg(TRAIN["x"] + a, TRAIN["y"] + b, TRAIN["yaw"] + c, tg) for a, b, c in zip(dx, dy, dyaw)])
    doc["training_share"] = {name: float(np.mean([f(t) for t in tt])) for name, f in BINS}
    doc["training_share"]["abs_over_15"] = float(np.mean(np.abs(tt) > 15))
    doc["training_turn_range"] = [float(tt.min()), float(tt.max())]
    test_share = {name: sum(f(e["turn"]) for e in eps) / len(eps) for name, f in BINS}
    L += ["", "## 4. How often each turn angle appears in training", "",
          f"Training draws the box's offset uniformly (x and y within 0.15 m, yaw within 45 degrees of the target's; `env.box_start`, "
          f"`hard_frac` 0), with the target fixed at ({tg['x']}, {tg['y']}). {n} simulated draws of that rule (turn angles from "
          f"{tt.min():.0f} to {tt.max():.0f} degrees):", "",
          "| turn angle | share of training starts | share of the test starts |", "|---|---|---|"]
    L += [f"| {name} | {100 * doc['training_share'][name]:.1f}% | {100 * test_share[name]:.1f}% |" for name, _ in BINS]
    L += ["", f"Training starts with a turn above 15 degrees on either side: {100 * doc['training_share']['abs_over_15']:.1f}%. "
          "The test sets also keep only starts whose box must travel more than 0.507 m, which training does not.", ""]
    # context: every seed and the teacher, by turn angle and by set
    L += ["## Context: every n1 seed and the teacher by turn angle (four test sets pooled, cooperative success)", "",
          "| policy | " + " | ".join(n_ for n_, _ in BINS) + " | all |", "|---|" + "---|" * (len(BINS) + 1)]
    for lab, nm in (("teacher", "h3 seed 1 (teacher)"), ("n1_s1", "n1 seed 1"), ("n1_s2", "n1 seed 2"), ("n1_s3", "n1 seed 3")):
        ee = [e for k in TESTS for e in load(lab, k)]
        row = {name: (sum(coop(e) for e in ee if f(e["turn"])), sum(f(e["turn"]) for e in ee)) for name, f in BINS}
        doc["other_policies"][lab] = row
        L.append(f"| {nm} | " + " | ".join(f"{k}/{m} ({100 * k / m:.0f}%)" for k, m in row.values()) + f" | {sum(coop(e) for e in ee)}/{len(ee)} |")
    L += ["", f"## Context: n1 seed {best} per test set (cooperative success by turn angle)", "", "| set | " + " | ".join(n_ for n_, _ in BINS) + " |",
          "|---|" + "---|" * len(BINS)]
    for k in ["check"] + TESTS:
        ee = load(label, k)
        row = {name: (sum(coop(e) for e in ee if f(e["turn"])), sum(f(e["turn"]) for e in ee)) for name, f in BINS}
        doc["per_set"][k] = row
        L.append(f"| {k.replace('heavy_', '')} | " + " | ".join(f"{a}/{m} ({100 * a / m:.0f}%)" if m else "none" for a, m in row.values()) + " |")
    dy_bins = (("dyaw below -15", lambda d: d < -15), ("dyaw -15 to +15", lambda d: -15 <= d <= 15), ("dyaw above +15", lambda d: d > 15))
    L += ["", f"## Context: the same episodes by the box's start yaw offset (the n1 summary's bins), n1 seed {best}, four test sets pooled", "",
          "| start yaw offset | episodes | cooperative success | turn angle in that bin: median (10th to 90th) |", "|---|---|---|---|"]
    for name, f in dy_bins:
        sel = [e for e in eps if f(e["dyaw"])]
        doc["by_dyaw"][name] = {"n": len(sel), "cooperative": sum(coop(e) for e in sel), "turn": q([e["turn"] for e in sel])}
        L.append(f"| {name} | {len(sel)} | {rate(sum(coop(e) for e in sel), len(sel))} | {f3(q([e['turn'] for e in sel]), 0)} |")
    os.makedirs(OUT, exist_ok=True)
    json.dump(doc, open(os.path.join(OUT, "diagnosis.json"), "w"), indent=1)
    open(os.path.join(OUT, "diagnosis.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))
    return 0


if __name__ == "__main__":
    sys.exit(main())
