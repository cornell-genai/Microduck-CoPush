"""Figures for z1 (the 2-duck no-partner policy on 1 to 5 ducks with no extra training), from the per-episode results.

    MEMGUARD=off scripts/rl.sh scripts/viz/z1_zeroshot.py > runs/viz_z1.log 2>&1
    MEMGUARD=off scripts/rl.sh scripts/viz/z1_zeroshot.py runs/stage3-scaling/z1-dry/results /tmp/figs     # another results folder

Reads results/episodes.json (one row per episode: n, set, turn needed, outcome) and results/results.json (the push
log summaries, which are per replayed episode inside it). Writes PNGs to figures/. Every count shown is recomputed here
from the episodes and checked against results.json.
"""
import json
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
os.chdir(ROOT)
import matplotlib  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from copush.angles import TURN_BIN_NAMES, turn_bin  # noqa: E402

E = "experiments/stage3-scaling/decentralized/z1-zeroshot"
RES = sys.argv[1] if len(sys.argv) > 1 else f"{E}/results"
FIG = sys.argv[2] if len(sys.argv) > 2 else f"{E}/figures"
INK, MUTED, GRID, AXIS = "#191919", "#666666", "#e7e7e7", "#c2c2c2"
COOP, TASK = "#257de0", "#f47230"                               # cooperative success, task success
BINS = dict(zip(TURN_BIN_NAMES, ("#6a4ce2", "#00b894", "#f2a600", "#f47230")))
ENDS = {"timeout, angle off": "#f47230", "timeout, angle fine": "#f2a600", "fall": "#6a4ce2", "other": "#9a9a9a"}
POS = ["#0b3d91", "#257de0", "#6aa9ee", "#a8cdf5", "#d6e7fb"]  # position along the box: outer end (dark) to inner end (light)
plt.rcParams.update({"font.size": 9, "axes.edgecolor": AXIS, "axes.labelcolor": INK, "xtick.color": MUTED, "ytick.color": MUTED,
                     "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.color": GRID, "axes.axisbelow": True,
                     "figure.dpi": 130, "savefig.bbox": "tight", "legend.frameon": False})


def wilson(k, n):
    if not n:
        return float("nan"), float("nan")
    z, p = 1.96, k / n
    c, h = (p + z * z / (2 * n)) / (1 + z * z / n), z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return c - h, c + h


def yerr(y, ci):
    """Error-bar lengths from rates in % and Wilson intervals; an empty cell (no interval) gets none."""
    f = lambda v: 0.0 if v != v else max(0.0, v)                # noqa: E731
    return [[f(v - 100 * c[0]) for v, c in zip(y, ci)], [f(100 * c[1] - v) for v, c in zip(y, ci)]]


def save(fig, name):
    os.makedirs(FIG, exist_ok=True)
    path = os.path.join(FIG, name)
    fig.savefig(path)
    plt.close(fig)
    print(f"{path}: {os.path.getsize(path) / 1024:.0f} KB")


def main():
    eps = json.load(open(os.path.join(RES, "episodes.json")))
    res = json.load(open(os.path.join(RES, "results.json")))
    ns = sorted({e["n"] for e in eps})
    tests = [e for e in eps if e["set"] in ("clean", "L2")]
    for n in ns:                                                 # the episodes must give the counts in results.json
        t = [e for e in tests if e["n"] == n]
        r = res["n"][str(n)]["tests_pooled"]["all"]
        assert (sum(e["coop"] for e in t), sum(e["task"] for e in t), len(t)) == (r["cooperative"]["k"], r["task"]["k"], r["n"]), n
        for b in TURN_BIN_NAMES:
            tb = [e for e in t if turn_bin(e["turn"]) == b]
            rb = res["n"][str(n)]["tests_pooled"]["by_turn_needed"][b]
            assert (sum(e["coop"] for e in tb), len(tb)) == (rb["cooperative"]["k"], rb["n"]), (n, b)
    print("episodes.json reproduces the counts in results.json")

    # 1. success against team size
    fig, ax = plt.subplots(figsize=(5.6, 3.4))
    for key, col, lab, dx in (("coop", COOP, "cooperative success", -0.05), ("task", TASK, "task success (80% rule)", 0.05)):
        ks = [sum(e[key] for e in tests if e["n"] == n) for n in ns]
        tot = [sum(1 for e in tests if e["n"] == n) for n in ns]
        y = [100 * k / t for k, t in zip(ks, tot)]
        ci = [wilson(k, t) for k, t in zip(ks, tot)]
        ax.errorbar([n + dx for n in ns], y, yerr=yerr(y, ci),
                    color=col, marker="o", ms=6, lw=2, capsize=3, label=lab)
        for n, v in zip(ns, y):
            if key == "coop":
                ax.annotate(f"{v:.0f}%", (n + dx, v), textcoords="offset points", xytext=(-9, 12), ha="right", color=INK, fontsize=8)
        for s, mk in (("clean", "^"), ("L2", "v")):
            ys = [100 * sum(e[key] for e in tests if e["n"] == n and e["set"] == s) / max(1, sum(1 for e in tests if e["n"] == n and e["set"] == s)) for n in ns]
            ax.scatter([n + dx for n in ns], ys, marker=mk, s=14, color=col, alpha=0.45, zorder=3)
    ax.scatter([], [], marker="^", s=14, color=MUTED, label="clean set alone")
    ax.scatter([], [], marker="v", s=14, color=MUTED, label="L2 set alone")
    ax.set_xticks(ns)
    ax.set_xlabel("ducks on the box (N); the policy was trained at N = 2 only")
    ax.set_ylabel("success, % of 400 test starts")
    ax.set_ylim(-3, 100)
    ax.legend(loc="upper right", fontsize=8)
    save(fig, "success_vs_team_size.png")

    # 2. cooperative success by turn needed, per N
    fig, ax = plt.subplots(figsize=(6.4, 3.4))
    w = 0.2
    for i, b in enumerate(TURN_BIN_NAMES):
        ks = [sum(e["coop"] for e in tests if e["n"] == n and turn_bin(e["turn"]) == b) for n in ns]
        tot = [sum(1 for e in tests if e["n"] == n and turn_bin(e["turn"]) == b) for n in ns]
        y = [100 * k / t if t else 0 for k, t in zip(ks, tot)]
        ci = [wilson(k, t) for k, t in zip(ks, tot)]
        x = [n + (i - 1.5) * w for n in ns]
        ax.bar(x, y, w * 0.9, color=BINS[b], label=f"{b} deg")
        ax.errorbar(x, y, yerr=yerr(y, ci), fmt="none", ecolor=INK, lw=0.8, capsize=1.5)
    ax.set_xticks(ns)
    ax.set_xlabel("ducks on the box (N)")
    ax.set_ylabel("cooperative success, %")
    ax.set_ylim(0, 105)
    ax.legend(title="turn needed", ncol=4, loc="upper center", bbox_to_anchor=(0.5, 1.2), fontsize=8, title_fontsize=8)
    save(fig, "success_by_turn_needed.png")

    # 3. push share by position during big turns
    pn = [n for n in ns if res["n"][str(n)].get("push")]
    if pn:
        fig, axes = plt.subplots(1, len(pn), figsize=(2.3 * len(pn) + 0.6, 3.1), sharey=True)
        axes = [axes] if len(pn) == 1 else list(axes)
        for ax, n in zip(axes, pn):
            p = res["n"][str(n)]["push"]
            sh = [c for c in p["share_by_position"] if c["n"]]
            if sh:
                x = list(range(1, len(sh) + 1))
                y = [100 * c["mean"] for c in sh]
                ax.bar(x, y, 0.7, color=POS[:len(sh)])
                ax.errorbar(x, y, yerr=[[100 * (c["mean"] - c["lo"]) for c in sh], [100 * (c["hi"] - c["mean"]) for c in sh]], fmt="none", ecolor=INK, lw=0.9, capsize=2)
                for xi, v in zip(x, y):
                    ax.annotate(f"{v:.0f}%", (xi, 2), ha="center", color="white" if xi < 3 else INK, fontsize=8)
            else:
                ax.text((n + 1) / 2, 28, "the box never turned\nat 10 deg per second\nin any replay", ha="center", color=MUTED, fontsize=8)
            ax.axhline(100 / n, color=MUTED, ls="--", lw=1)
            ax.set_title(f"N = {n} ({p['episodes_with_turning']} ep.)", fontsize=9, color=INK)
            ax.set_xticks(range(1, n + 1))
            ax.set_xticklabels(["outer"] + [""] * (n - 2) + ["inner"] if n > 1 else ["only"])
        axes[0].set_ylabel("share of contact force\nwhile the box turns, %")
        fig.text(0.5, -0.02, "duck position along the box, outer end of the turn to inner end; dashed line = equal shares (1/N)", ha="center", color=MUTED, fontsize=8)
        save(fig, "push_share_by_position.png")

    # 4. how big-turn episodes end
    fig, ax = plt.subplots(figsize=(5.8, 3.3))
    bottom = [0] * len(ns)
    big = {n: [e for e in tests if e["n"] == n and e["turn"] > 45] for n in ns}
    cats = [("cooperative success", COOP, lambda e: e["coop"]), ("task success, a duck under 1/(2N)", "#9cc4f2", lambda e: e["task"] and not e["coop"])]
    def failed_as(k):
        return lambda e: not e["task"] and (e["ending"] == k if k != "other" else e["ending"] not in ENDS)
    cats += [(k, c, failed_as(k)) for k, c in ENDS.items()]
    for lab, col, f in cats:
        y = [sum(1 for e in big[n] if f(e)) for n in ns]
        if not any(y):
            continue
        ax.bar(ns, y, 0.62, bottom=bottom, color=col, label=lab, edgecolor="white", linewidth=1)
        for n, v, b0 in zip(ns, y, bottom):
            if v >= 8:
                ax.annotate(str(v), (n, b0 + v / 2), ha="center", va="center", color="white" if col in (COOP, "#6a4ce2", "#f47230") else INK, fontsize=8)
        bottom = [b0 + v for b0, v in zip(bottom, y)]
    ax.set_xticks(ns)
    ax.set_xlabel("ducks on the box (N)")
    ax.set_ylim(0, max(bottom) * 1.06)
    ax.set_ylabel("big-turn episodes\n(turn needed above +45 deg)")
    ax.legend(fontsize=8, loc="center left", bbox_to_anchor=(1.0, 0.5))
    save(fig, "big_turn_endings.png")

    # 5. stand-still use, overshoot against no overshoot
    if pn:
        fig, ax = plt.subplots(figsize=(5.6, 3.2))
        for i, (g, col, lab) in enumerate((("overshoot", "#f47230", "episodes where the box overshoots"), ("no_overshoot", "#9a9a9a", "episodes with no overshoot"))):
            xs, ys, txt = [], [], []
            for n in pn:
                s = res["n"][str(n)]["push"]["stand_still"][g]["whole_episode"]
                if s["steps"]:
                    xs.append(n + (i - 0.5) * 0.36)
                    ys.append(100 * s["any_still_share"])
                    txt.append(f"{s['episodes']} ep")
            ax.bar(xs, ys, 0.34, color=col, label=lab)
            for x, y, t in zip(xs, ys, txt):
                ax.annotate(t, (x, y), textcoords="offset points", xytext=(0, 3), ha="center", color=MUTED, fontsize=7)
        ax.set_xticks(pn)
        ax.set_xlabel("ducks on the box (N); replayed big-turn episodes")
        ax.set_ylabel("steps with any duck standing still, %")
        ax.legend(fontsize=8, loc="upper center", bbox_to_anchor=(0.5, 1.2), ncol=2)
        save(fig, "stand_still_on_overshoot.png")


if __name__ == "__main__":
    main()
