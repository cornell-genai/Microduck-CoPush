"""Figure for the overshoot-label check: six N = 2 big-turn replays, the box's heading and its aim against time.

    MEMGUARD=off scripts/rl.sh scripts/viz/overshoot_label.py > runs/viz_overshoot_label.log 2>&1
    MEMGUARD=off scripts/rl.sh scripts/viz/overshoot_label.py --pushlog-dir <folder> --n 2 --out <png>

Which replays: fixed before any count (results/overshoot_label.md): from the clean set the first 3 task successes and the
first 3 task failures by start id; if the clean set has fewer than 3 of a kind, the rest come from the L2 set by start id.
Read-only on the push logs; no simulation. Prints the caption data (policy, set, start ids, what each panel shows).
"""
import argparse
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
os.chdir(ROOT)
import matplotlib  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from copush import overshoot as O  # noqa: E402

E = "experiments/stage3-scaling/decentralized/z1-zeroshot"
INK, MUTED, GRID, AXIS = "#191919", "#666666", "#e7e7e7", "#c2c2c2"
HEAD, AIM = "#257de0", "#f47230"            # heading against the target's heading, face against the target centre
plt.rcParams.update({"font.size": 9, "axes.edgecolor": AXIS, "axes.labelcolor": INK, "xtick.color": MUTED, "ytick.color": MUTED,
                     "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.color": GRID, "axes.axisbelow": True,
                     "figure.dpi": 130, "savefig.bbox": "tight", "legend.frameon": False})


def pick(eps_by_set: dict, ok: bool, k: int = 3) -> list:
    """The first k episodes of the kind by start id, clean set first, then L2."""
    out = []
    for key in ("clean", "L2"):
        out += [(key, e) for e in sorted(eps_by_set.get(key, []), key=lambda e: e["id"]) if bool(e["success"]) == ok][:k - len(out)]
    return out


def panel(ax, key: str, e: dict, first: bool) -> dict:
    pl = e["push_log"]
    t = [r["t"] for r in pl]
    d = O.describe(pl)
    a = O.aim_track(pl)
    head = O.end_state(pl)["heading_past_deg"]
    m = a["approach_records"]
    ax.axhspan(-O.TOL, O.TOL, color="#000000", alpha=0.06, lw=0)
    ax.axhline(0, color=AXIS, lw=1)
    ax.plot(t, head, color=HEAD, lw=2, solid_capstyle="round")
    ax.plot(t[:m], a["past_deg"], color=AIM, lw=2, solid_capstyle="round")
    if m < len(pl):                                       # the approach ended: the box centre is within 0.10 m of the target centre
        ax.plot([t[m - 1]], [a["past_deg"][-1]], "o", color=AIM, ms=6, mec="white", mew=1.5)
    if d["old_step"] is not None:
        to = pl[d["old_step"] - 1]["t"]
        ax.axvline(to, color=MUTED, lw=1.5, dashes=(6, 4))
        ax.annotate("old label", (to, 86), xytext=(3, 0), textcoords="offset points", color=MUTED, fontsize=8, va="top")
    if d["overshoot_step"] is not None:
        ta = pl[d["overshoot_step"] - 1]["t"]
        ax.axvline(ta, color=INK, lw=1.5, dashes=(2, 3))
        ax.annotate("aim overshoot", (ta, -86), xytext=(3, 0), textcoords="offset points", color=INK, fontsize=8, va="bottom")
    if d["entry_step"] is not None:
        te = pl[d["entry_step"] - 1]["t"]
        ax.plot([te], [head[d["entry_step"] - 1]], "o", color=HEAD, ms=6, mec="white", mew=1.5)
    if first:
        i, j = min(len(t) - 1, 12), min(m - 1, 55)
        ax.annotate("box heading\npast the target's\nheading", (t[i], head[i]), xytext=(0.4, 44), textcoords="data",
                    color=INK, fontsize=8, arrowprops={"arrowstyle": "-", "color": HEAD, "lw": 1})
        ax.annotate("pushing face past\nthe target centre", (t[j], a["past_deg"][j]), xytext=(8.5, -72), textcoords="data",
                    color=INK, fontsize=8, arrowprops={"arrowstyle": "-", "color": AIM, "lw": 1})
    what = "task success" if e["success"] else ("fall" if any(e["fell"]) else e["reason"])
    ax.set_title("%s set, start %d: %s\nturn needed %.0f deg, ends %.0f%% inside" % (key, e["id"], what, -pl[0]["aim_deg"], 100 * pl[-1]["overlap"]),
                 fontsize=9, color=INK, loc="left")
    ax.set_ylim(-90, 90)
    ax.set_yticks([-90, -60, -30, -15, 0, 15, 30, 60, 90])
    ax.set_xlim(0, 26.5)
    return {"set": key, "id": e["id"], "outcome": what, "turn_needed_deg": round(-pl[0]["aim_deg"], 1), "steps": len(pl),
            "old_label_step": d["old_step"], "old_label_time_s": None if d["old_step"] is None else pl[d["old_step"] - 1]["t"],
            "aim_past_at_old_label_deg": None if d["old_step"] is None else round(O.aim_track(pl, min_dist=0.0)["past_deg"][d["old_step"] - 1], 1),
            "aim_category": d["category"], "aim_overshoot_step": d["overshoot_step"], "peak_aim_past_deg": round(d["peak_past_deg"], 1),
            "most_heading_past_deg": round(max(head), 1), "end_heading_past_deg": round(head[-1], 1), "end_overlap": pl[-1]["overlap"],
            "entry_step": d["entry_step"]}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pushlog-dir", default="runs/stage3-scaling/z1/pushlog")
    ap.add_argument("--n", type=int, default=2)
    ap.add_argument("--out", default=f"{E}/figures/overshoot_label_n2_replays.png")
    a = ap.parse_args()
    docs = {}
    for key in ("clean", "L2"):
        path = os.path.join(a.pushlog_dir, "n%d__%s__all.json" % (a.n, key))
        if os.path.isfile(path):
            docs[key] = json.load(open(path))
    eps = {key: d["episodes"] for key, d in docs.items()}
    rows = [pick(eps, True), pick(eps, False)]
    cols = max(len(r) for r in rows)
    if not cols:
        raise SystemExit("no episodes in " + a.pushlog_dir)
    fig, axes = plt.subplots(2, cols, figsize=(4.3 * cols, 6.4), sharex=True, sharey=True, constrained_layout=True, squeeze=False)
    cap, first = [], True
    for i, row in enumerate(rows):
        for j in range(cols):
            ax = axes[i][j]
            if j >= len(row):
                ax.set_visible(False)
                continue
            cap.append(panel(ax, row[j][0], row[j][1], first))
            first = False
            if i == 1:
                ax.set_xlabel("time (s)")
            if j == 0:
                ax.set_ylabel("degrees past (+) or short (-)")
    handles = [plt.Line2D([], [], color=HEAD, lw=2, label="box heading against the target's heading (dot: 80% of the box first inside)"),
               plt.Line2D([], [], color=AIM, lw=2, label="pushing face against the target centre, on the approach (dot: box centre within 0.10 m)"),
               plt.Line2D([], [], color=MUTED, lw=1.5, dashes=(6, 4), label="step at which the old label fires"),
               plt.Rectangle((0, 0), 1, 1, color="#000000", alpha=0.06, lw=0, label="within 15 degrees")]
    fig.legend(handles=handles, loc="outside lower center", ncol=2, fontsize=8)
    policy = next(iter(docs.values())).get("policy", "")
    fig.suptitle("N = %d big-turn replays: when the old label fires, the pushing face is still short of the target centre" % a.n,
                 fontsize=11, color=INK, x=0.01, ha="left")
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    fig.savefig(a.out)
    plt.close(fig)
    print("%s: %.0f KB" % (a.out, os.path.getsize(a.out) / 1024))
    print("policy:", policy, "| sets:", {k: d.get("set") for k, d in docs.items()})
    for c in cap:
        print(json.dumps(c))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
