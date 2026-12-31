#!/usr/bin/env python3
"""Figures for the n2 (more big turns in training) run, made from its tracked results.

    MEMGUARD=off scripts/rl.sh scripts/viz/n2_turning.py      # needs matplotlib; no simulation
    writes experiments/stage2-nopartner/n2-turning/figures/*.png

Reads experiments/stage2-nopartner/n2-turning/results/{results,episodes,push_by_position_*}.json. The push-force trace
(figure 5) needs one episode's per-step log; the first time, it is copied out of the git-ignored
runs/stage2-nopartner-n2/pushlog/n2_s2.json into results/push_trace.json, and later runs read that small file.

Rules fixed here before looking at any figure:
- the trace episode (rule set when this script was written, after the run and before the figure was drawn) is the replayed cooperative success of the best n2 pick with a turn needed above +45 degrees whose
  length is the median of those successes (the lower middle one; ties go to the lowest start id);
- one colour per policy and per duck in every figure (POLICY, DUCK below).
"""
from __future__ import annotations

import json
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
from copush.angles import TURN_BIN_NAMES, turn_bin, turn_needed_deg  # noqa: E402
from copush.cooperation import is_cooperative, wilson                # noqa: E402

RUN = os.path.join(ROOT, "experiments", "stage2-nopartner", "n2-turning")
RES, FIG = os.path.join(RUN, "results"), os.path.join(RUN, "figures")
SETS = {"check": "stage1_heavy_checks", "heavy_clean": "stage1_heavy_clean_200", "heavy_L2": "stage1_heavy_L2_200",
        "heavy_noisy": "stage1_heavy_noisy_200", "heavy_L1": "stage1_heavy_L1_200"}
TESTS = ["heavy_clean", "heavy_L2", "heavy_noisy", "heavy_L1"]
POLICY = {"n1_s1": ("n1 seed 1 (start)", "#257de0"), "n2_s1": ("n2 seed 1", "#f47230"), "n2_s2": ("n2 seed 2", "#00b894"),
          "n2_s3": ("n2 seed 3", "#f2a600")}
DUCK = {"duck_a": ("duck A (left, outer end in a clockwise turn)", "#6a4ce2"), "duck_b": ("duck B (right, inner end)", "#008a17")}
ENDS = (("timeout, box angle off", "#ec4647"), ("timeout, angle ok, under 80% in", "#ee7fac"), ("fall", "#6a4ce2"),
        ("tip-over or box lost", "#666666"))
INK, INK2, GRID, AXIS = "#191919", "#666666", "#e7e7e7", "#c2c2c2"
TH, TOL, OV = 0.25, 15.0, 0.80

plt.rcParams.update({"font.size": 9, "axes.edgecolor": AXIS, "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2,
                     "text.color": INK, "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
                     "grid.color": GRID, "grid.linewidth": 0.6, "axes.axisbelow": True, "legend.frameon": False,
                     "figure.dpi": 110, "savefig.dpi": 110, "savefig.bbox": "tight"})


def jload(name):
    return json.load(open(os.path.join(RES, name)))


def coop(e) -> bool:
    return is_cooperative(bool(e["success_overlap"]), e["contact_share_a"], TH)


def check_turns(E) -> None:
    """Every episode's stored turn needed must be the shared function's value for its start."""
    for key, name in SETS.items():
        doc = json.load(open(os.path.join(ROOT, "experiments", "test_sets", name + ".json")))
        by_id = {s["id"]: turn_needed_deg(s, doc["target"]) for s in doc["starts"]}
        for e in (e_ for lab in E[key] for mode in E[key][lab] for e_ in E[key][lab][mode]):
            assert abs(by_id[e["id"]] - e["turn"]) < 0.01 and turn_bin(by_id[e["id"]]) == turn_bin(e["turn"]), (key, e["id"])   # stored rounded


def binned(eps, f) -> dict:
    out = {n: [0, 0] for n in TURN_BIN_NAMES}
    for e in eps:
        c = out[turn_bin(e["turn"])]
        c[0] += bool(f(e))
        c[1] += 1
    return out


def ending(e):
    if e["success_overlap"]:
        return None
    if e["fell"]:
        return 2
    if e["reason"] in ("box_tipped", "box_lost"):
        return 3
    return 0 if abs(e["final_yaw_deg"]) > TOL else 1


def save(fig, name):
    os.makedirs(FIG, exist_ok=True)
    path = os.path.join(FIG, name)
    fig.savefig(path)
    plt.close(fig)
    print(f"{name}: {os.path.getsize(path) // 1024} KB")


def fig_success_by_turn(E):
    fig, axes = plt.subplots(1, 2, figsize=(11, 3.8), sharey=True)
    w = 0.2
    for ax, title, keys, bars in ((axes[0], "Check set (200 starts; the set the rule is scored on)", ["check"], True),
                                  (axes[1], "Four test sets pooled (800 episodes per policy)", TESTS, False)):
        for i, (lab, (name, col)) in enumerate(POLICY.items()):
            tot = {n: [0, 0] for n in TURN_BIN_NAMES}
            for key in keys:
                for n, (k, m) in binned(E[key][lab]["both"], coop).items():
                    tot[n][0] += k
                    tot[n][1] += m
            xs = [j + (i - 1.5) * w for j in range(len(TURN_BIN_NAMES))]
            rates = [100 * tot[n][0] / tot[n][1] for n in TURN_BIN_NAMES]
            err = None
            if bars:
                ci = [wilson(*tot[n]) for n in TURN_BIN_NAMES]
                err = [[r - 100 * lo for r, (lo, _) in zip(rates, ci)], [100 * hi - r for r, (_, hi) in zip(rates, ci)]]
            ax.bar(xs, rates, w - 0.02, color=col, label=name, yerr=err, error_kw={"ecolor": INK, "elinewidth": 0.8, "capsize": 2})
        ax.set_xticks(range(len(TURN_BIN_NAMES)))
        ax.set_xticklabels([f"{n}\n({tot[n][1]} starts)" for n in TURN_BIN_NAMES])
        ax.set_title(title, fontsize=9, loc="left")
        ax.set_xlabel("turn needed (degrees, clockwise)")
        ax.grid(axis="x", visible=False)
    axes[0].set_ylabel("cooperative success, 80% rule (%)")
    axes[0].set_ylim(0, 105)
    axes[0].legend(loc="lower left", bbox_to_anchor=(0.0, 1.08), ncol=4, fontsize=8)
    save(fig, "success_by_turn_needed.png")


def fig_curve(R, E):
    fig, ax = plt.subplots(figsize=(7, 3.6))
    n1 = sum(coop(e) for e in E["check"]["n1_s1"]["both"])
    ax.axhline(n1 / 2, color=POLICY["n1_s1"][1], linewidth=1.2, linestyle="--")
    ax.text(1010000, n1 / 2 + 0.4, f"n1 seed 1 (start), {n1 / 2:.1f}%", color=INK2, fontsize=8, ha="right", va="bottom")
    for s, lab in (("s1", "n2_s1"), ("s2", "n2_s2"), ("s3", "n2_s3")):
        c = R["seeds"][s]["curve"]
        ax.plot([p["step"] for p in c], [p["coop_new"] / 2 for p in c], color=POLICY[lab][1], linewidth=2, marker="o", markersize=5,
                label=POLICY[lab][0])
        pick = R["seeds"][s]["pick"]["step"]
        y = next(p["coop_new"] / 2 for p in c if p["step"] == pick)
        ax.plot([pick], [y], marker="o", markersize=11, markerfacecolor="none", markeredgecolor=INK, markeredgewidth=1.2)
    ctl = R["n1_seed1_later_checkpoints_check"]
    base = int(R["baseline"]["step"]) if isinstance(R.get("baseline"), dict) and "step" in R["baseline"] else 1201408
    xs = [int(k) - base for k in sorted(ctl, key=int)]
    ys = [ctl[k]["all"]["coop_new"]["k"] / 2 for k in sorted(ctl, key=int)]
    ax.plot(xs, ys, color=INK2, linewidth=1.5, marker="s", markersize=4, linestyle=":", label="control: n1 seed 1 trained on, no extra big turns")
    ax.set_xlabel("training steps after the start policy")
    ax.set_ylabel("cooperative success on the check set (%)")
    ax.set_ylim(55, 80)
    ax.set_xticks([200000, 400000, 600000, 800000, 1000000])
    ax.set_xticklabels(["200k", "400k", "600k", "800k", "1M"])
    ax.legend(fontsize=8, loc="lower left")
    save(fig, "check_set_by_checkpoint.png")


def fig_endings(E):
    fig, ax = plt.subplots(figsize=(7, 3.4))
    labs = list(POLICY)
    for i, lab in enumerate(labs):
        cnt, n = [0, 0, 0, 0], 0
        for key in TESTS:
            for e in E[key][lab]["both"]:
                if e["turn"] > 45:
                    n += 1
                    k = ending(e)
                    if k is not None:
                        cnt[k] += 1
        left = 0
        for (name, col), c in zip(ENDS, cnt):
            ax.barh(i, c, left=left, color=col, edgecolor="white", linewidth=2, height=0.6, label=name if i == 0 else None)
            if c >= 8:
                ax.text(left + c / 2, i, str(c), ha="center", va="center", color="white", fontsize=8)
            left += c
        ax.text(left + 2, i, f"{left} of {n} failed", va="center", color=INK2, fontsize=8)
    ax.set_yticks(range(len(labs)))
    ax.set_yticklabels([POLICY[lab][0] for lab in labs])
    ax.invert_yaxis()
    ax.set_xlim(0, 229)
    ax.set_xlabel("episodes with a turn needed above +45 degrees (229 per policy, four test sets pooled)")
    ax.grid(axis="y", visible=False)
    ax.legend(fontsize=8, ncol=2, loc="lower center", bbox_to_anchor=(0.5, 1.0))
    save(fig, "big_turn_failure_endings.png")


def fig_push_share():
    fig, ax = plt.subplots(figsize=(7, 3.4))
    groups = ["successes", "failures"]
    for i, lab in enumerate(("n1_s1", "n2_s2")):
        g = jload(f"push_by_position_{lab}.json")["groups"]
        for j, name in enumerate(groups):
            f = g[name]["force"]
            mean, lo, hi = _mci(f)
            x = j + (i - 0.5) * 0.3
            ax.bar(x, mean, 0.27, color=POLICY[lab][1], label=POLICY[lab][0] if j == 0 else None,
                   yerr=[[mean - lo], [hi - mean]], error_kw={"ecolor": INK, "elinewidth": 0.8, "capsize": 3})
            ax.text(x, hi + 0.6, f"{mean:.1f}%", ha="center", fontsize=8, color=INK)
    ax.axhline(50, color=INK2, linewidth=1, linestyle="--")
    ax.text(0.5, 50.3, "50%: equal push", ha="center", fontsize=8, color=INK2)
    ax.set_xticks(range(len(groups)))
    ax.set_xticklabels(["successes (30 episodes,\nturn needed above +15)", "failures (30 episodes,\nturn needed above +15)"])
    ax.set_ylim(40, 64)
    ax.set_ylabel("outer duck's share of the push force\nwhile the box is turning (%)")
    ax.grid(axis="x", visible=False)
    ax.legend(fontsize=8, loc="upper left")
    save(fig, "push_share_outer_duck.png")


def _mci(f: dict):
    """mean, low, high in percent from a push_log.py summary cell, whatever its key names."""
    mean = f.get("mean", f.get("m"))
    ci = f.get("ci") or f.get("ci95") or [f.get("lo"), f.get("hi")]
    scale = 100.0 if mean <= 1.0 else 1.0
    return scale * mean, scale * ci[0], scale * ci[1]


def trace_episode() -> dict:
    path = os.path.join(RES, "push_trace.json")
    if os.path.exists(path):
        return json.load(open(path))
    src = os.path.join(ROOT, "runs", "stage2-nopartner-n2", "pushlog", "n2_s2.json")
    eps = [e for e in json.load(open(src))["episodes"] if e["turn"] > 45 and coop(e)]
    eps.sort(key=lambda e: (e["steps"], e["id"]))
    e = eps[(len(eps) - 1) // 2]
    out = {"policy": "n2_s2", "rule": "median-length cooperative success with a turn needed above +45 degrees among the replayed episodes "
                                      "(lower middle; ties to the lowest start id)", "candidates": len(eps),
           "set": e["set"], "id": e["id"], "turn_needed_deg": round(e["turn"], 1), "steps": e["steps"], "reason": e["reason"],
           "contact_share_a": e["contact_share_a"],
           "log": [{"t": r["t"], "yaw_error_deg": r["yaw_error_deg"], "aim_deg": r["aim_deg"], "overlap": r["overlap"],
                    "force": {d: round(r["ducks"][d]["force"], 4) for d in r["ducks"]}} for r in e["push_log"]]}
    json.dump(out, open(path, "w"))
    return out


def fig_trace():
    tr = trace_episode()
    t = [r["t"] for r in tr["log"]]
    fig, (a, b) = plt.subplots(2, 1, figsize=(8, 4.6), sharex=True, gridspec_kw={"height_ratios": [3, 2]})
    for d, (name, col) in DUCK.items():
        a.plot(t, [r["force"][d] for r in tr["log"]], color=col, linewidth=1.6, label=name)
    a.set_ylabel("push force on the box (N)")
    a.legend(fontsize=8, loc="lower left", bbox_to_anchor=(0.0, 1.0), ncol=2)
    a.set_ylim(0, 4)
    b.axhspan(-15, 15, color="#efefef")
    b.plot(t, [r["yaw_error_deg"] for r in tr["log"]], color=INK, linewidth=1.6)
    b.text(t[-1], 12, "within 15 degrees: angle good enough for success", ha="right", va="top", fontsize=8, color=INK2)
    b.set_ylabel("box angle error (degrees)")
    b.set_xlabel("time in the episode (s)")
    save(fig, "push_force_one_big_turn.png")
    return tr


def main():
    E, R = jload("episodes.json"), jload("results.json")
    check_turns(E)
    fig_success_by_turn(E)
    fig_curve(R, E)
    fig_endings(E)
    fig_push_share()
    tr = fig_trace()
    print(f"trace episode: {tr['set']} start {tr['id']}, turn needed {tr['turn_needed_deg']}, {tr['steps']} steps, of {tr['candidates']} candidates")


if __name__ == "__main__":
    main()
