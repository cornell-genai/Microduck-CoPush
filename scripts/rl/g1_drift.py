"""g1 part 1, the drift test: where along the box do the ducks end up? (analysis of existing per-step traces, no simulator)

    scripts/rl.sh scripts/rl/g1_drift.py --out experiments/stage3-scaling/decentralized/g1-neighbours

Reads runs/stage3-scaling/l1-a/falls/*.json (made by scripts/rl/l1_falls.py replay) and writes results/drift.{md,json} and
figures/drift_*.png. The rule it scores is in the run folder's PLAN.md, part 1, fixed before this was computed.
"""
import argparse
import json
import os

from l1_falls import OUT, ROOT
from l1_falls_report import DUCKS, POS, med, stall_step

CASES3 = [("n3a_start", "n1 seed 1", "A", 0.20), ("n3a_s1", "l1 seed 1 at 1M", "A", 0.20),
          ("n3e_start", "n1 seed 1", "E", 0.20), ("n3e_s1", "l1 seed 1 at 1M", "E", 0.20),
          ("n3w_start", "n1 seed 1", "W", 0.30), ("n3w_s1", "l1 seed 1 at 1M", "W", 0.30)]
CASES2 = [("n2_10", "n1 seed 1", "2 ducks, 10 cm deep box", 0.10), ("n2_14", "n1 seed 1", "2 ducks, 14 cm deep box", 0.10)]
LAST, FIRST, TARGET, MIDDLE_MAX = 50, 5, 0.10, 0.05
OUTCOMES = ["success", "fall", "team stall", "other"]


def outcome(e, lim):
    if e["steps"] <= lim:
        return e["reason"] if e["reason"] in ("success", "fall") else "other"
    return "team stall" if stall_step(e, lim) is not None else "other"


def middle_index(e):
    p = [d[POS] for d in e["trace"][0][DUCKS]]
    return sorted(range(len(p)), key=lambda j: p[j])[len(p) // 2] if len(p) == 3 else None


def duck_medians(e, lim):
    """Per duck: (is middle, median distance from the centre in the first second, in the last 10 s)."""
    rows, m = e["trace"][:lim], middle_index(e)
    out = []
    for j in range(len(rows[0][DUCKS])):
        dist = [abs(r[DUCKS][j][POS]) for r in rows]
        out.append((j == m, med(dist[:FIRST]), med(dist[-LAST:])))
    return out


def summarize(E, lim):
    """Median over ducks and episodes of the per-duck medians: ends and middle, first second and last 10 s."""
    v = {"end_first": [], "end_last": [], "mid_first": [], "mid_last": []}
    for e in E:
        for mid, a, b in duck_medians(e, lim):
            v["mid_first" if mid else "end_first"].append(a)
            v["mid_last" if mid else "end_last"].append(b)
    return {k: med(x) for k, x in v.items()} | {"episodes": len(E)}


def load(case):
    p = os.path.join(ROOT, OUT, case + ".json")
    return json.load(open(p)) if os.path.exists(p) else None


def cm(v):
    return "-" if v is None else "%.1f" % (100 * v)


def figure(case, label, d, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    lim, E = d["limit"], sorted(d["episodes"], key=lambda e: e["id"])
    kinds = ["success", "fall", "team stall"]
    fig, ax = plt.subplots(3, 3, figsize=(12, 8), sharey=True)
    picked = {}
    for i, k in enumerate(kinds):
        G = [e for e in E if outcome(e, lim) == k][:3]                    # the three lowest start ids of this outcome
        picked[k] = [e["id"] for e in G]
        for j in range(3):
            a = ax[i][j]
            if j >= len(G):
                a.axis("off")
                continue
            e = G[j]
            rows = e["trace"][:lim]
            t = [0.2 * s for s in range(len(rows))]
            for q in range(len(rows[0][DUCKS])):
                a.plot(t, [100 * r[DUCKS][q][POS] for r in rows], lw=1.6, color=["#2a78d6", "#1baa6f", "#e08a00"][q], label="duck %d" % (q + 1))
            half = 100 * d["box_size"][0] / 2
            for y in (-half, half):
                a.axhline(y, color="#888", lw=0.8, ls=":")
            for y in (-10, 10):
                a.axhline(y, color="#c33", lw=0.8, ls="--")
            a.set_title("%s, start %d, turn needed %+.0f deg" % (k, e["id"], e["turn"]), fontsize=9)
            if j == 0:
                a.set_ylabel("position along the box (cm)")
            if i == 2:
                a.set_xlabel("time (s)")
    ax[0][0].legend(fontsize=7, loc="upper right")
    fig.suptitle("%s: each duck's position along the box, from the box centre\n(dotted: the box ends; dashed red: 10 cm either side, "
                 "the 2-duck places)" % label, fontsize=10)
    fig.tight_layout()
    fig.savefig(path, dpi=110)
    plt.close(fig)
    return picked


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    res, L, ok_all, fails = {"cases": {}, "figures": {}}, [], True, []
    L += ["# g1 part 1: the drift test (exploratory)", "",
          "Made by `scripts/rl/g1_drift.py` from the existing per-step Mac replays (200 clean check starts per case, rows up to the "
          "step limit). Distances are from the box centre along the box's long side, in cm. Each duck in each episode gives its "
          "median over the first second (5 steps) and over its last 10 s (50 steps); the table shows the median of those over ducks "
          "and episodes.", "", "## The rule", "",
          "Supported if, in all six 3-duck cases, the end ducks' figure for the last 10 s is closer to 10 cm than to their start "
          "(below 15 cm on boxes A and E, below 20 cm on box W) and the middle duck's is at most 5 cm.", "",
          "| box | policy | end ducks start | end ducks, last 10 s | closer to 10 cm? | middle duck, last 10 s | within 5 cm? | both |",
          "|---|---|---|---|---|---|---|---|"]
    detail = []
    for case, pol, box, start in CASES3 + CASES2:
        d = load(case)
        if not d:
            continue
        lim, E = d["limit"], d["episodes"]
        s = summarize(E, lim)
        three = (case, pol, box, start) in CASES3
        groups = {}
        for k in OUTCOMES:
            for g, test in (("straight", lambda t: abs(t) <= 15), ("turns", lambda t: abs(t) > 15)):
                G = [e for e in E if outcome(e, lim) == k and test(e["turn"])]
                groups["%s, %s" % (k, g)] = summarize(G, lim)
        res["cases"][case] = {"policy": pol, "box": box, "start_m": start, "all": s, "groups": groups}
        if three:
            end_ok = s["end_last"] < (start + TARGET) / 2
            mid_ok = s["mid_last"] <= MIDDLE_MAX
            ok_all &= end_ok and mid_ok
            if not (end_ok and mid_ok):
                fails.append("box %s, %s" % (box, pol))
            res["cases"][case].update(end_closer_to_10cm=end_ok, middle_within_5cm=mid_ok)
            L.append("| %s | %s | %s | %s | %s | %s | %s | %s |" % (box, pol, cm(start), cm(s["end_last"]), "yes" if end_ok else "no",
                                                                 cm(s["mid_last"]), "yes" if mid_ok else "no", "yes" if end_ok and mid_ok else "no"))
        detail += ["**%s, %s** (ducks start %s cm from the centre%s)" % (box if not three else "Box " + box, pol, cm(start),
                                                                        ", middle duck at 0" if three else ""), "",
                   "| outcome | episodes | end ducks: first second | last 10 s |" + (" middle duck: first second | last 10 s |" if three else ""),
                   "|---|---|---|---|" + ("---|---|" if three else "")]
        for name, g in [("all episodes", s)] + list(groups.items()):
            if g["episodes"]:
                detail.append("| %s | %d | %s | %s |" % (name, g["episodes"], cm(g["end_first"]), cm(g["end_last"]))
                              + (" %s | %s |" % (cm(g["mid_first"]), cm(g["mid_last"])) if three else ""))
        detail.append("")
        fig = os.path.join(a.out, "figures", "drift_%s.png" % case)
        res["figures"][case] = {"file": os.path.relpath(fig, a.out), "start_ids": figure(case, "%s, %s" % (box if not three else "box " + box, pol), d, fig)}
    res["supported"] = ok_all
    res["cases_that_fail"] = fails
    L += ["", "**%s**" % ("SUPPORTED by the rule." if ok_all else "NOT SUPPORTED by the rule. Cases that fail: %s." % "; ".join(fails)), "",
          "## By outcome, and straight pushes against turns", "",
          "\"Team stall\" is an episode still running at the step limit in which every duck stood still for 5 s straight; \"other\" is "
          "a timeout without a stall, or the box lost. Straight is a turn needed within 15 degrees either way.", ""] + detail
    L += ["## Figures", "", "Three episodes per outcome, the three lowest start ids of that outcome (fixed before looking): "
          + "; ".join("`%s`" % v["file"] for v in res["figures"].values()) + "."]
    open(os.path.join(a.out, "results", "drift.md"), "w").write("\n".join(L) + "\n")
    json.dump(res, open(os.path.join(a.out, "results", "drift.json"), "w"), indent=1)
    print("\n".join(L))


if __name__ == "__main__":
    main()
