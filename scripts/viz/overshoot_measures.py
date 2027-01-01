"""Figure: was the box turned too far? The corrected overshoot measures of a recount, per team size N (z1) or per
policy group (f1), from the JSON that scripts/rl/overshoot_recount.py writes. No simulation; reads that one file.

    MEMGUARD=off scripts/rl.sh scripts/viz/overshoot_measures.py <recount.json> <out.png> > runs/viz_overshoot_measures.log 2>&1
  z1 (first run):    ... experiments/stage3-scaling/decentralized/z1-zeroshot/results/overshoot_recount.json \
                         experiments/stage3-scaling/decentralized/z1-zeroshot/figures/overshoot_measures.png
  f1:                ... experiments/stage3-scaling/decentralized/f1-finetune/results/overshoot_recount.json \
                         experiments/stage3-scaling/decentralized/f1-finetune/figures/overshoot_measures.png

Left: the aim category of every replayed big-turn episode (short / reached / overshoot; definitions in
copush/overshoot.py, approach ending 0.10 m from the target centre), stacked, with the counts written on the bars.
Right: how many episodes end in the target with the heading more than 15 degrees past the target's heading, with a
95% Wilson interval. Prints the caption; --caption-out also writes it to a file.
"""
import argparse
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [ROOT, os.path.dirname(os.path.abspath(__file__))]

import house as H  # noqa: E402
from house import plt  # noqa: E402

CATS = ("short", "reached", "overshoot")
CAT_WORDS = {"short": "short: the face never came within 15 deg of the target centre",
             "reached": "reached: within 15 deg, never more than 15 deg past",
             "overshoot": "overshoot: more than 15 deg past the target centre",
             "no approach": "no approach: the start is already within 0.10 m"}


def rows_of(recount: dict) -> list:
    """One row per bar, in reporting order: {"name", "replays", "task_success", "cats" (short, reached, overshoot, no
    approach), "past_in_target", "aim_overshoot_far", "pooled"}. z1: one row per requested N, with 0 replays for an N
    that has no push log (N = 1 is never replayed). f1: one row per policy group."""
    def row(name, r, pooled=False):
        c = r["all"]
        return {"name": name, "replays": c["replays"], "task_success": c["task_success"],
                "cats": {**{k: c["aim_category"][k] for k in CATS}, "no approach": c["no_approach"]},
                "past_in_target": c["past_in_target_at_end"], "aim_overshoot_far": c["aim_overshoot_far"], "pooled": pooled}
    empty = lambda name: {"name": name, "replays": 0, "task_success": 0, "cats": {k: 0 for k in CATS + ("no approach",)},   # noqa: E731
                          "past_in_target": 0, "aim_overshoot_far": 0, "pooled": False}
    if "groups" in recount:
        return [row(name, recount["groups"][name], recount["groups"][name]["pooled"]) for name in recount["group_order"]]
    return [row("N = %d" % n, recount["n"][str(n)]) if str(n) in recount["n"] else empty("N = %d" % n) for n in recount["ns"]]


def draw(recount: dict, out_path: str, stamp: str = None) -> str:
    """Draw the figure to out_path and return its caption. `stamp` is written across the figure (house.DRY_STAMP for a dry run)."""
    H.setup()
    rows = rows_of(recount)
    f1 = "groups" in recount
    if not rows:
        rows = [{"name": "no push log", "replays": 0, "task_success": 0, "cats": {k: 0 for k in CATS + ("no approach",)},
                 "past_in_target": 0, "aim_overshoot_far": 0, "pooled": False}]
    y = list(range(len(rows)))[::-1]                            # the first row on top
    height = 0.46 * len(rows) + 2.1
    fig, (ax, bx) = plt.subplots(1, 2, figsize=(11.4, height), sharey=True, gridspec_kw={"width_ratios": [1.55, 1], "wspace": 0.36})
    for yi, r in zip(y, rows):
        n = r["replays"]
        if not n:
            ax.text(1.5, yi, "n = 0: no replayed episode", va="center", color=H.MUTED, fontsize=8)
            bx.text(1.5, yi, "n = 0", va="center", color=H.MUTED, fontsize=8)
            continue
        left = 0.0
        for k in CATS + ("no approach",):
            v = r["cats"][k]
            if not v:
                continue
            w = 100.0 * v / n
            ax.barh(yi, w, 0.62, left=left, color=H.AIM[k], edgecolor="white", linewidth=1.5)
            if w >= 7:
                ax.text(left + w / 2, yi, str(v), ha="center", va="center", color="white" if k != "no approach" else H.INK, fontsize=8, fontweight="bold")
            left += w
        ax.text(101.5, yi, "%d / %d / %d" % tuple(r["cats"][k] for k in CATS) + (" (+%d)" % r["cats"]["no approach"] if r["cats"]["no approach"] else ""),
                va="center", color=H.INK, fontsize=8)
        k = r["past_in_target"]
        lo, hi = H.wilson(k, n)
        v = 100.0 * k / n
        bx.barh(yi, v, 0.62, color=H.INK)
        bx.errorbar([v], [yi], xerr=H.err(v, 100 * lo, 100 * hi), fmt="none", ecolor=H.MUTED, lw=1.2, capsize=3)
        bx.text(min(100 * hi + 3, 103), yi, "%d of %d" % (k, n), va="center", color=H.INK, fontsize=8)
    ax.set_yticks(y)
    ax.set_yticklabels(["%s  (%d replays)" % (r["name"], r["replays"]) for r in rows])
    for lab, r in zip(ax.get_yticklabels(), rows):
        lab.set_color(H.INK)
        lab.set_fontweight("bold" if r["pooled"] else "normal")
    ax.set_xlim(0, 100)
    bx.set_xlim(0, 100)
    ax.set_ylim(-0.6, len(rows) - 0.4)
    ax.set_xlabel("% of the row's replayed episodes\n(numbers on and beside the bars: episodes)")
    bx.set_xlabel("% of the row's replayed episodes\n(line: 95% Wilson interval)")
    ax.set_title("Where the pushing face pointed on the approach\n(right of each bar: short / reached / overshoot)", loc="left")
    bx.set_title("Ended in the target with the heading\nmore than 15 deg past the target's heading", loc="left")
    ax.grid(axis="y", visible=False)
    bx.grid(axis="y", visible=False)
    bx.tick_params(axis="y", length=0, labelleft=False)
    ax.text(101.5, len(rows) - 0.42, "episodes", va="bottom", color=H.MUTED, fontsize=7)
    handles = [plt.Rectangle((0, 0), 1, 1, color=H.AIM[k], label=CAT_WORDS[k]) for k in CATS + ("no approach",)
               if k != "no approach" or any(r["cats"][k] for r in rows)]
    fig.legend(handles=handles, loc="upper left", bbox_to_anchor=(0.125, 0.11 - 0.62 / height), ncol=2, fontsize=8)
    fig.suptitle("Was the box turned too far? Replayed big-turn starts (turn needed above +45 deg)\n%s" % recount["label"],
                 x=0.125, y=0.88 + 0.55 / height, ha="left", va="bottom", fontsize=11, color=H.INK)
    H.save(fig, out_path, stamp)
    total = sum(r["replays"] for r in rows if not r["pooled"])
    what = ("One row per policy group: the starting policy, each pick per seed, and the seeds pooled (bold; a pooled row adds its seeds' "
            "replays up, and the seeds replay the same starts, so its episodes are not independent starts)."
            if f1 else "One row per team size N; the same policy at every N, with no extra training.")
    far = "; ".join("%s %d" % (r["name"], r["aim_overshoot_far"]) for r in rows if r["replays"])
    return ("**%s.** Was the box turned too far? %s: the replayed big-turn starts (turn needed above +45 degrees, the first by start id of "
            "the clean and of the L2 test set), %d replayed episodes in all, from `%s`. %s Left: the aim category of each episode over its "
            "approach (until the box centre is first within 0.10 m of the target centre): short = the pushing face never came within 15 "
            "degrees of the target centre, reached = it did and was never more than 15 degrees past, overshoot = it was more than 15 "
            "degrees past (the box was turned too far). Bars are shares of the row's replays; the numbers on and beside the bars are "
            "counts of episodes (short / reached / overshoot); the left panel has no error bars because it shows every count. Right: "
            "episodes that end with at least 80%% of the box in the target and the heading more than 15 degrees past the target's "
            "heading, with the 95%% Wilson interval of that share. Aim overshoots that also show with the approach ending at 0.27 m "
            "(the less sensitive reading): %s. Definitions: `copush/overshoot.py`, fixed before the first count. Made by "
            "`scripts/viz/overshoot_measures.py` from the recount of %s.%s"
            % (os.path.basename(out_path), recount["label"], total, recount["pushlog_dir"], what, far or "none", recount["created"],
               " " + " ".join(stamp.upper().split()) + "." if stamp else ""))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("recount", help="the JSON written by scripts/rl/overshoot_recount.py")
    ap.add_argument("out", help="the PNG to write")
    ap.add_argument("--caption-out", default=None, help="also write the caption to this file")
    ap.add_argument("--dry-run", action="store_true", help="stamp the figure and the caption as a dry run")
    a = ap.parse_args()
    recount = json.load(open(a.recount))
    cap = draw(recount, a.out, H.DRY_STAMP if a.dry_run else None)
    print(cap)
    if a.caption_out:
        with open(a.caption_out, "w") as f:
            f.write(cap + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
