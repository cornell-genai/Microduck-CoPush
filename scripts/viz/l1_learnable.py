"""The l1 figure (is the N = 3 task learnable on a given box?), from the report only. No simulation.

    MEMGUARD=off scripts/rl.sh scripts/viz/l1_learnable.py > runs/viz_l1.log 2>&1                       # the real run
    MEMGUARD=off scripts/rl.sh scripts/viz/l1_learnable.py --results runs/stage3-scaling/dryrun/l1-a/results \
        --out runs/stage3-scaling/dryrun/l1-a/figures > runs/viz_l1_dry.log 2>&1                        # a dry run

Reads <results>/curve.json (written by scripts/rl/run_l1_learnable.py --stage report) and writes l1_learnable.png and
captions.md (the policy, the set, the number of episodes, what the error bars are) to the output folder.

One figure, two panels that share the x axis (duck steps trained at N = 3; simulator steps on the top axis):
  top     cooperative success on the check set at every checkpoint, one line per seed, the rule's 30% line marked
  bottom  the tip-over rate (tipped or propped) at every checkpoint, one line per seed, the rule's 10% line marked
The starting policy (no training) is the point at 0 in both. Every seed is drawn; the checkpoint the rule scores for a
seed (its most cooperative successes, ties to the earliest) is ringed in both panels. Error bars are the 95% Wilson
interval of each rate (copush.cooperation.wilson, the one the report's tables use).
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "rl"), os.path.dirname(os.path.abspath(__file__))]
os.chdir(ROOT)

import house as H  # noqa: E402
from f1_finetune import steps_word  # noqa: E402  (200000 -> 200k, as the f1 figures write steps)
from house import plt  # noqa: E402

E = "experiments/stage3-scaling/decentralized/l1-learnable"
NAME = "l1_learnable.png"
PANELS = (("cooperative", "cooperative success"), ("tipped_or_propped", "tip-over rate (tipped or propped)"))


# ── the data (no plotting; tests/test_l1_learnable.py) ───────────────────────

def rp(path: str) -> str:
    return path if os.path.isabs(path) else os.path.join(ROOT, path)


def read_json(path: str):
    return json.load(open(rp(path))) if os.path.isfile(rp(path)) else None


def point(row: dict, measure: str) -> dict:
    """One plotted point: the checkpoint's real step and the rate of `measure` in percent with its Wilson interval."""
    c = row[measure]
    lo, hi = H.wilson(c["k"], c["n"])
    return {"x": row["duck_steps"], "nominal": row["nominal"], "k": c["k"], "n": c["n"], "y": 100.0 * c["k"] / c["n"] if c["n"] else None,
            "lo": 100.0 * lo if c["n"] else None, "hi": 100.0 * hi if c["n"] else None}


def series(res: dict, measure: str) -> dict:
    """{"start": point or None, "seeds": {seed: [points in step order]}, "best": {seed: the rule's checkpoint or None}}.
    Every seed of the plan is there, with an empty list when it has no evaluation yet."""
    out = {"start": point(res["start_policy"], measure) if res.get("start_policy") else None, "seeds": {}, "best": {}}
    for s in res["plan"]["seeds"]:
        rows = sorted(res["seeds"].get(str(s), {}).get("rows", []), key=lambda r: r["duck_steps"])
        out["seeds"][s] = [point(r, measure) for r in rows if r["episodes"]]
        best = res["gate"]["seeds"].get(str(s), {}).get("best")
        out["best"][s] = best["nominal"] if best else None
    return out


def stamp_of(res: dict):
    return H.DRY_STAMP if res.get("dry_run") else ("INVENTED EPISODES\nnot a result" if res.get("invented") else None)


# ── the figure ───────────────────────────────────────────────────────────────

def draw(res: dict, out: str) -> str:
    """Draw the figure to `out` and return its caption."""
    H.setup()
    n, seeds = int(res["n"]), list(res["plan"]["seeds"])
    if len(seeds) > len(H.SEEDS):
        raise SystemExit("more seeds than checked seed colours (%d): draw them as small multiples instead" % len(H.SEEDS))
    color = {s: H.SEEDS[i] for i, s in enumerate(seeds)}
    marker = {s: H.SEED_MARKERS[i] for i, s in enumerate(seeds)}
    rule = {"cooperative": res["gate"]["cooperative_pct_min"], "tipped_or_propped": res["gate"]["tip_over_pct_below"]}
    rule_word = {"cooperative": "the rule:\nat least %d%%", "tipped_or_propped": "the rule:\nunder %d%%"}
    # a dry run's few thousand steps would all sit on 0 of a 1M axis, so its axis ends at its own last checkpoint
    xmax = max([c["duck_steps"] for c in res["plan"]["checkpoints"]] + ([] if res.get("dry_run") else [res["plan"]["budget_duck_steps"]]))
    n_ep = res["episodes_per_evaluation"]
    fig, axes = plt.subplots(2, 1, figsize=(9.6, 7.4), sharex=True, gridspec_kw={"hspace": 0.16})
    for ax, (measure, word) in zip(axes, PANELS):
        d = series(res, measure)
        ax.axhline(rule[measure], color=H.INK, lw=1, ls=(0, (5, 3)), zorder=1)
        ax.annotate(rule_word[measure] % rule[measure], (1.0, rule[measure]), xycoords=ax.get_yaxis_transform(), textcoords="offset points",
                    xytext=(5, 0), ha="left", va="center", color=H.INK, fontsize=8, annotation_clip=False)   # in the margin, clear of the data
        for j, s in enumerate(seeds):
            pts = d["seeds"][s]
            if not pts:
                continue
            dx = (j - (len(seeds) - 1) / 2) * 0.008 * xmax             # side by side, so one seed's bars do not hide another's
            xs, ys = [p["x"] + dx for p in pts], [p["y"] for p in pts]
            if d["start"]:
                ax.plot([0, xs[0]], [d["start"]["y"], ys[0]], color=color[s], lw=1.2, alpha=0.55, zorder=2)
            ax.plot(xs, ys, color=color[s], lw=2, zorder=3)
            for p, x in zip(pts, xs):
                ax.plot([x, x], [p["lo"], p["hi"]], color=color[s], lw=1.1, alpha=0.6, zorder=2)
            ax.plot(xs, ys, marker=marker[s], ms=7, mfc=color[s], mec="white", mew=1, ls="none", zorder=4)
            bx = [(x, p["y"]) for p, x in zip(pts, xs) if p["nominal"] == d["best"][s]]
            if bx:
                ax.plot([bx[0][0]], [bx[0][1]], marker="o", ms=14, mfc="none", mec=H.INK, mew=1.2, ls="none", zorder=5)
        if d["start"]:
            p = d["start"]
            ax.errorbar([0], [p["y"]], yerr=H.err(p["y"], p["lo"], p["hi"]), fmt="D", ms=7, color=H.INK, mec="white", mew=0.8, capsize=3, lw=1.2, zorder=6)
        ax.set_ylim(-3, 104)
        ax.set_yticks(range(0, 101, 20))
        ax.set_ylabel("%s,\n%% of %d check starts" % (word, n_ep))
        ax.grid(axis="x", visible=False)
    axes[0].set_xlim(-0.04 * xmax, 1.05 * xmax)
    axes[1].xaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: steps_word(v) if v > 0 else "0"))
    axes[1].set_xlabel("duck steps trained at N = %d (one duck's action; the starting policy's own steps at N = 2 are not counted)" % n)
    top = axes[0].secondary_xaxis("top", functions=(lambda v: v / n, lambda v: v * n))
    top.xaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: steps_word(v) if v > 0 else "0"))
    top.set_xlabel("simulator steps (1 simulator step = %d duck steps)" % n, color=H.INK)
    top.tick_params(colors=H.MUTED)
    top.spines["top"].set_color(H.AXIS)
    axes[0].set_title("l1 at N = %d, box `%s` (%s): the check set at every checkpoint, every seed" % (n, res["variant"], res["variant_what"]),
                      loc="left", pad=34)
    none = [s for s in seeds if not series(res, "cooperative")["seeds"][s]]
    handles = [plt.Line2D([], [], color=color[s], lw=2, marker=marker[s], ms=7, mfc=color[s], mec="white",
                          label="seed %d%s" % (s, " (no evaluation yet)" if s in none else "")) for s in seeds]
    handles += [plt.Line2D([], [], marker="D", ms=7, color=H.INK, mec="white", ls="none", label="starting policy (no training at N = %d)" % n),
                plt.Line2D([], [], marker="o", ms=11, mfc="none", mec=H.INK, mew=1.2, ls="none", label="the checkpoint the rule scores for a seed"),
                plt.Line2D([], [], color=H.INK, lw=1, ls=(0, (5, 3)), label="the rule's line"),
                plt.Line2D([], [], color=H.MUTED, lw=1.1, marker="|", ms=9, ls="none", label="95% Wilson interval of a checkpoint")]
    axes[1].legend(handles=handles, loc="upper center", bbox_to_anchor=(0.5, -0.2), ncol=3, fontsize=8)
    H.save(fig, out, stamp_of(res))
    return caption(res, os.path.basename(out), none)


def caption(res: dict, name: str, none: list) -> str:
    n, g, t = int(res["n"]), res["gate"], res["task"]
    cks = res["plan"]["checkpoints"]
    seeds = res["plan"]["seeds"]
    shown = [s for s in seeds if s not in none]
    return ("**%s.** l1, the learnability check at N = %d on box `%s` (%s: %.2f x %.2f x %.2f m, centre of mass %+.0f mm from the middle, %.2f kg, "
            "%d-step limit). Policy: the N = %d specialist, n1 seed 1 (`%s`, sha256 `%s...`) trained on at N = %d with the same reward as n1 and no "
            "reward for how the push is split; seeds %s, every seed drawn%s. Set: the check set `%s`, %d starts per checkpoint, all ducks active, "
            "clean start noise; checkpoints at %s duck steps (the real steps: %s). Top panel: cooperative success (task success under the 80%% rule "
            "with every duck at least 1/(2N) = %.0f%% of the contact impulse). Bottom panel: the tip-over rate, the share of episodes that ended "
            "`box_tipped` or had the box tilted at least 15 degrees for at least 10 consecutive steps (2 s). Bottom axis: duck steps added at N = %d "
            "(one duck's action); top axis: simulator steps (1 simulator step = %d duck steps). The black diamond at 0 is the starting policy with "
            "no training%s. Error bars: the 95%% Wilson interval of each checkpoint's rate (%d episodes). Dashed lines: the rule's two numbers "
            "(at least %d%% cooperative success, a tip-over rate under %d%%). Rings: the checkpoint the rule scores for each seed (the most "
            "cooperative successes, ties to the earliest), ringed in both panels because the tip-over rate is read at that same checkpoint. "
            "Points of different seeds are drawn side by side (up to %s duck steps apart) so they do not hide each other; the exact numbers, and the "
            "plain `box_tipped` share, are in curve.md. These are check-set numbers; no test set was run. The rule, scored as written: %s"
            % (name, n, res["variant"], res["variant_what"], t["box"][0], t["box"][1], t["box"][2], 1000 * t["com_offset_z_m"], t["mass"], t["max_steps"],
               n, res["start"]["path"], res["start"]["sha256"][:12], n, ", ".join(map(str, seeds)),
               "" if not none else " (seed%s %s: no evaluation yet, so no line)" % ("s" if len(none) > 1 else "", ", ".join(map(str, none))),
               res["check_set"], res["episodes_per_evaluation"], ", ".join(steps_word(c["nominal"]) for c in cks),
               ", ".join("%s" % format(c["duck_steps"], ",") for c in cks), 100.0 / (2 * n), n, n,
               "" if res.get("start_policy") else " (NOT EVALUATED in this report, so it is not drawn)", res["episodes_per_evaluation"],
               g["cooperative_pct_min"], g["tip_over_pct_below"], steps_word((len(seeds) - 1) * 0.008 * max(c["duck_steps"] for c in cks)) if shown else "0",
               g["sentence"]))


def make(results: str, out: str) -> str:
    res = read_json(os.path.join(results, "curve.json"))
    if res is None:
        raise SystemExit("no curve.json in %s: run scripts/rl/run_l1_learnable.py --stage report first" % results)
    os.makedirs(rp(out), exist_ok=True)
    cap = draw(res, os.path.join(rp(out), NAME))
    note = (" **DRY RUN: a few thousand training steps and a handful of starts; the numbers mean nothing.**" if res.get("dry_run") else
            " **INVENTED EPISODES (tests/test_l1_learnable.py), not a result.**" if res.get("invented") else "")
    with open(os.path.join(rp(out), "captions.md"), "w") as fh:
        fh.write("\n".join(["# l1 figure caption", "", "Made by `scripts/viz/l1_learnable.py` on %s from `%s` (curve.json written %s). Ready to paste.%s"
                            % (time.strftime("%Y-%m-%d"), os.path.join(results, "curve.json"), res["created"], note), "", "## %s" % NAME, "", cap, ""]))
    print("%s: 1 figure and captions.md" % out)
    return cap


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--results", default="%s/results" % E, help="the folder with curve.json")
    ap.add_argument("--out", default="%s/figures" % E, help="where the PNG and captions.md go")
    a = ap.parse_args()
    make(a.results, a.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
