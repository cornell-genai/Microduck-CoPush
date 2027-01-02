"""g1 (Stage 3, neighbour information, exploratory): the results tables, the rule, the figures and the demo clips.

    scripts/rl.sh scripts/rl/run_g1_neighbours.py report        # results/{results,curve}.{md,json}, episodes.json, figures/*.png
    scripts/rl.sh scripts/rl/run_g1_neighbours.py clips         # gifs/*.gif and gifs/clips.json (Mac; needs the Mac replays)

Reads the evaluations run_g1_neighbours.py wrote under runs/stage3-scaling/g1/evals (one machine, the pod) and scores the
rule of the run folder's PLAN.md, part 2, as written there.
"""
from __future__ import annotations

import json
import math
import os
import random

import run_g1_neighbours as G

POLICIES = [("n1s1", "n1 seed 1 (no teammate information, never trained at 3 ducks)"),
            ("l1s1_1M", "l1 seed 1 at 1M (no teammate information, trained at 3 ducks)"),
            ("l1s2_1M", "l1 seed 2 at 1M (no teammate information, trained at 3 ducks)"),
            (f"s1_{G.FINAL}", "g1 seed 1 at 1M (neighbour information)"),
            (f"s2_{G.FINAL}", "g1 seed 2 at 1M (neighbour information)")]
SHORT = {"n1s1": "n1 seed 1", "l1s1_1M": "l1 seed 1", "l1s2_1M": "l1 seed 2", f"s1_{G.FINAL}": "g1 seed 1", f"s2_{G.FINAL}": "g1 seed 2"}
G1 = [f"s1_{G.FINAL}", f"s2_{G.FINAL}"]
L1 = ["l1s1_1M", "l1s2_1M"]
COLOURS = {"n1s1": "#6b7280", "l1s1_1M": "#2a78d6", "l1s2_1M": "#7fb2ee", f"s1_{G.FINAL}": "#d9622b", f"s2_{G.FINAL}": "#f0a57c"}
BIN_ORDER = ["below -15", "-15 to +15", "+15 to +45", G.HEADLINE, "above +45"]
N_SET = 200
RANDOM_CLIP_SEED = 20270102


def wilson(k, n, z=1.96):
    if not n:
        return (0.0, 0.0)
    p, d = k / n, 1 + z * z / n
    c, h = (p + z * z / (2 * n)) / d, z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def rate(k, n):
    lo, hi = wilson(k, n)
    return "%d/%d (%.0f%%, %.0f to %.0f)" % (k, n, 100.0 * k / n, 100 * lo, 100 * hi) if n else "-"


def paired(a_ids, b_ids, ids):
    """Rate of b minus rate of a over the same starts, in points, with a normal 95% interval."""
    x = [(i in b_ids) - (i in a_ids) for i in ids]
    n, m = len(x), sum(x) / len(x)
    sd = math.sqrt(sum((v - m) ** 2 for v in x) / (n - 1))
    return 100 * m, 100 * (m - 1.96 * sd / math.sqrt(n)), 100 * (m + 1.96 * sd / math.sqrt(n))


def score(S3, S2):
    """The plan's rule. S3: {label: summary at N = 3}, S2: {label: summary at N = 2}. Pure."""
    parts, ok = [], True
    for g in G1:
        h = S3[g]["bins"][G.HEADLINE]["coop"]
        rows = [("more cooperative successes on the starts up to +45 degrees than both l1 seeds", h,
                 [S3[b]["bins"][G.HEADLINE]["coop"] for b in L1], lambda v, ref: v > max(ref)),
                ("fewer falls than both l1 seeds (all 200 starts)", S3[g]["falls"], [S3[b]["falls"] for b in L1], lambda v, ref: v < min(ref)),
                ("fewer team stalls than both l1 seeds (all 200 starts)", S3[g]["stalls"], [S3[b]["stalls"] for b in L1], lambda v, ref: v < min(ref)),
                ("at 2 ducks, at most 10 fewer cooperative successes of 200 than n1 seed 1", S2[g]["coop"], [S2["n1s1"]["coop"]],
                 lambda v, ref: v >= ref[0] - 10)]
        for what, v, ref, test in rows:
            met = bool(test(v, ref))
            ok &= met
            parts.append({"policy": g, "what": what, "value": v, "against": ref, "met": met})
    return {"helps": ok, "parts": parts,
            "verdict": "Neighbour information helps at 3 ducks, by the rule" if ok else "Neighbour information is not shown to help at 3 ducks, by the rule"}


def load_eval(run, label, n):
    return G.read_json(os.path.join(run, "evals", f"{label}_n{n}.json"))


def _rows(doc):
    import l1_falls_report as R
    lim = doc["limit"]
    return [[e["id"], e["turn"], e["reason"], e["steps"], int(e["cooperative"]),
             int(e["reason"] == "timeout" and R.stall_step(e, lim) is not None), [int(f) for f in e["fell"]]] for e in doc["episodes"]]


def collect(a):
    """Every evaluation's summary (and its per-episode rows), one file in memory at a time."""
    S, eps, meta = {}, {}, {}
    labels = [p for p, _ in POLICIES] + [f"s{s}_{st}" for s in G.SEEDS for st in G.LEGS[1:-1]] + ["start"]
    for label in labels:
        for n in (3, 2, 1):
            doc = load_eval(a.run, label, n)
            if not doc:
                continue
            S.setdefault(label, {})[n] = G.summary(doc)
            eps[f"{label}_n{n}"] = _rows(doc)
            meta[f"{label}_n{n}"] = {k: doc[k] for k in ("policy", "policy_sha256", "neighbours", "config", "set", "limit", "box_size", "box_mass",
                                                       "machine", "workers", "seconds")}
    return S, eps, meta


def fmt(v, f="%.1f"):
    return "-" if v is None else f % v


def report(a):
    S, eps, meta = collect(a)
    missing = [p for p, _ in POLICIES if p not in S or any(n not in S[p] for n in (3, 2, 1))]
    out = a.results
    os.makedirs(G.rp(out), exist_ok=True)
    G.write_json(os.path.join(out, "episodes.json"),
                 {"what": "every evaluation's episodes: [start id, turn needed (degrees), ending, steps, cooperative, team stall, fell per duck]",
                  "evaluations": eps, "meta": meta}, indent=None)
    L = ["# g1 results: 3 ducks with neighbour information (exploratory)", "",
         "Made by `scripts/rl/run_g1_neighbours.py report` from evaluations on one RunPod `cpu5c` pod: 200 clean check starts per "
         "team size, every duck active, up to the step limit (444, 130, 115 steps for 3, 2, 1 ducks), the 14 cm deep box at 0.30 kg "
         "per duck. Exploratory: 2 seeds, check sets only. Rates are shown with 95% intervals (Wilson).", ""]
    res = {"missing": missing}
    if missing:
        L += ["**Not every evaluation is there yet: %s.**" % ", ".join(missing), ""]
    else:
        S3, S2 = {p: S[p][3] for p, _ in POLICIES}, {p: S[p][2] for p, _ in POLICIES}
        sc = score(S3, S2)
        res["rule"] = sc
        L += ["## The rule (fixed before training)", "",
              "Neighbour information helps at 3 ducks if, on the 3-duck check set, the final checkpoint of both seeds beats l1 at 1M on "
              "cooperative success (starts with turn needed up to +45 degrees, 137 of 200), with falls and team stalls both lower (all 200 "
              "starts); and 2-duck cooperative success is not more than 5 points (10 of 200) below n1's.", "",
              "| policy | condition | value | against | met |", "|---|---|---|---|---|"]
        for p in sc["parts"]:
            L.append("| %s | %s | %d | %s | %s |" % (SHORT[p["policy"]], p["what"], p["value"], ", ".join(str(v) for v in p["against"]),
                                                     "yes" if p["met"] else "no"))
        L += ["", "**%s.**" % sc["verdict"], ""]
    for n in (3, 2, 1):
        have = [(p, name) for p, name in POLICIES if p in S and n in S[p]]
        if not have:
            continue
        L += ["## %d duck%s" % (n, "" if n == 1 else "s"), "",
              "| | " + " | ".join(SHORT[p] for p, _ in have) + " |", "|---|" + "---|" * len(have)]
        row = lambda label, f: L.append("| %s | %s |" % (label, " | ".join(f(S[p][n]) for p, _ in have)))      # noqa: E731
        what = "cooperative success" if n > 1 else "success (1 duck: task success)"
        for b in BIN_ORDER:
            nb = S[have[0][0]][n]["bins"][b]["n"]
            row("%s, turn needed %s (%d starts)%s" % (what, b, nb, " **headline**" if b == G.HEADLINE else (" known limit" if b == "above +45" else "")),
                lambda s, b=b: rate(s["bins"][b]["coop"], s["bins"][b]["n"]))
        row("%s, all 200 starts" % what, lambda s: rate(s["coop"], s["n"]))
        row("task success (80% rule), all starts", lambda s: "%d" % s["task"])
        row("falls, all starts", lambda s: "%d" % s["falls"])
        row("falls, turn needed up to +45", lambda s: "%d" % s["bins"][G.HEADLINE]["falls"])
        row("timeouts, all starts", lambda s: "%d" % s["timeouts"])
        row("team stalls, all starts", lambda s: "%d" % s["stalls"])
        row("team stalls, turn needed up to +45", lambda s: "%d" % s["bins"][G.HEADLINE]["stalls"])
        if n > 1:
            row("steps with two ducks touching, every step", lambda s: fmt(None if s["touch_all"] is None else 100 * s["touch_all"], "%.0f%%"))
            row("steps with two ducks touching, in successes", lambda s: fmt(None if s["touch_success"] is None else 100 * s["touch_success"], "%.0f%%"))
            row("median distance between neighbours, in successes (m)", lambda s: fmt(s["gap_success"], "%.3f"))
            roles = ("outer", "middle", "inner") if n == 3 else ("outer", "inner")
            row("push share on turns, median per duck: " + ", ".join(roles),
                lambda s: ", ".join(fmt(None if s["push_share_on_turns"].get(r) is None else 100 * s["push_share_on_turns"][r], "%.0f%%") for r in roles))
        L.append("")
        if n == 3 and not missing:
            ids = list(range(N_SET))
            L += ["Paired on the same 200 starts, each new seed minus each l1 seed, in points with 95% intervals:", "",
                  "| | cooperative, all starts | falls | team stalls |", "|---|---|---|---|"]
            res["paired"] = {}
            for g in G1:
                for b in L1:
                    d = {k: paired(set(S[b][3][k + "_ids"]), set(S[g][3][k + "_ids"]), ids) for k in ("coop", "fall", "stall")}
                    res["paired"][f"{g} minus {b}"] = d
                    L.append("| %s minus %s | %s |" % (SHORT[g], SHORT[b], " | ".join("%+.1f (%.1f to %.1f)" % d[k] for k in ("coop", "fall", "stall"))))
            L.append("")
    res["summaries"] = {p: {str(n): S[p][n] for n in S[p]} for p in S}
    open(G.rp(os.path.join(out, "results.md")), "w").write("\n".join(L) + "\n")
    G.write_json(os.path.join(out, "results.json"), res)
    curve(a, S)
    figures(a, S, missing)
    print("\n".join(L))
    return 0


def curve(a, S):
    C = ["# g1 learning curve (exploratory)", "",
         "Each seed's checkpoints on the check sets (200 clean starts each, on the pod). Duck steps are 3 per simulator step at 3 ducks. "
         "Training was at 3 ducks only; the 1 and 2 duck columns are evaluations of the same checkpoint. Step 0 is the starting "
         "policy, which acts exactly as n1 seed 1 (shown from n1 seed 1's own evaluation).", ""]
    doc = {}
    for seed in G.SEEDS:
        C += ["**Seed %d**" % seed, "",
              "| duck steps | simulator steps | 3 ducks: cooperative, turn up to +45 (of 137) | cooperative, all (of 200) | falls | team stalls | "
              "2 ducks: cooperative (of 200) | falls | 1 duck: success (of 200) |", "|---|---|---|---|---|---|---|---|---|"]
        rows = []
        for step in (0,) + G.LEGS[1:]:
            label = "n1s1" if step == 0 else f"s{seed}_{step}"
            if label not in S or any(n not in S[label] for n in (3, 2, 1)):
                continue
            s3, s2, s1 = S[label][3], S[label][2], S[label][1]
            rows.append({"step": step, "sim_steps": step // 3, "n3_headline": s3["bins"][G.HEADLINE]["coop"], "n3_headline_n": s3["bins"][G.HEADLINE]["n"],
                         "n3_coop": s3["coop"], "n3_falls": s3["falls"], "n3_stalls": s3["stalls"], "n2_coop": s2["coop"], "n2_falls": s2["falls"],
                         "n1_success": s1["task"]})
            r = rows[-1]
            C.append("| %s | %s | %d | %d | %d | %d | %d | %d | %d |" % ("{:,}".format(step), "{:,}".format(step // 3), r["n3_headline"], r["n3_coop"],
                                                                      r["n3_falls"], r["n3_stalls"], r["n2_coop"], r["n2_falls"], r["n1_success"]))
        doc[str(seed)] = rows
        prog = G.read_json(os.path.join(a.run, f"s{seed}", "g1.json")) or {}
        if prog.get("timing"):
            t = prog["timing"]
            C += ["", "Timing leg: %s duck steps in %.1f min (%.0f duck steps/s, %.0f simulator steps/s); projected training for both seeds "
                  "%.2f h, $%.2f at $%.2f per hour, evaluations on top." % ("{:,}".format(t["duck_steps"]), t["train_wall_s"] / 60, t["duck_steps_per_s"],
                                                                         t["sim_steps_per_s"], t["projected_training_hours_both_seeds"],
                                                                         t["projected_training_cost_both_seeds"], t["price_per_hour"])]
            doc[f"timing_{seed}"] = t
        if prog.get("legs"):
            w = prog["legs"][-1].get("train_wall_s")
            if w:
                C.append("Trained %s duck steps in %.1f min of training." % ("{:,}".format(prog["legs"][-1]["step"]), w / 60))
        C.append("")
    refs = {p: {"n3_headline": S[p][3]["bins"][G.HEADLINE]["coop"], "n3_coop": S[p][3]["coop"], "n2_coop": S[p][2]["coop"], "n1_success": S[p][1]["task"]}
            for p in ("n1s1", "l1s1_1M", "l1s2_1M") if p in S and all(n in S[p] for n in (3, 2, 1))}
    doc["references"] = refs
    open(G.rp(os.path.join(a.results, "curve.md")), "w").write("\n".join(C) + "\n")
    G.write_json(os.path.join(a.results, "curve.json"), doc)
    return doc


def figures(a, S, missing):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    figs = os.path.join(os.path.dirname(a.results), "figures")
    os.makedirs(G.rp(figs), exist_ok=True)
    ink, grid = "#1f2937", "#e5e7eb"

    def style(ax):
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
        ax.grid(axis="y", color=grid, lw=0.8)
        ax.set_axisbelow(True)
        ax.tick_params(colors=ink, labelsize=8)

    # 1. the learning curve: 3 ducks (headline group), with 2 ducks and 1 duck alongside
    fig, axes = plt.subplots(1, 3, figsize=(13, 4.2))
    panels = [(3, lambda s: (s["bins"][G.HEADLINE]["coop"], s["bins"][G.HEADLINE]["n"]), "3 ducks: cooperative success,\nturn needed up to +45 degrees (137 starts)"),
              (2, lambda s: (s["coop"], s["n"]), "2 ducks: cooperative success\n(200 starts, evaluation only)"),
              (1, lambda s: (s["task"], s["n"]), "1 duck: task success\n(200 starts, evaluation only)")]
    for ax, (n, get, title) in zip(axes, panels):
        for seed, col, mark in zip(G.SEEDS, (COLOURS[G1[0]], COLOURS[G1[1]]), ("o", "s")):
            xs, ys, lo, hi = [], [], [], []
            for step in (0,) + G.LEGS[1:]:
                label = "n1s1" if step == 0 else f"s{seed}_{step}"
                if label in S and n in S[label]:
                    k, m = get(S[label][n])
                    w = wilson(k, m)
                    xs.append(step / 1e6), ys.append(100 * k / m), lo.append(100 * (k / m - w[0])), hi.append(100 * (w[1] - k / m))
            if xs:
                ax.errorbar(xs, ys, yerr=[lo, hi], color=col, marker=mark, ms=5, lw=2, capsize=2, elinewidth=1, label="g1 seed %d (neighbour information)" % seed)
        for p, ls in (("l1s1_1M", "--"), ("l1s2_1M", ":")):
            if n == 3 and p in S and 3 in S[p]:
                k, m = get(S[p][3])
                ax.axhline(100 * k / m, color=COLOURS["l1s1_1M"], ls=ls, lw=1.4, label="%s at 1M (no teammate information)" % SHORT[p])
        ax.set_title(title, fontsize=9, color=ink)
        ax.set_xlabel("duck steps trained at 3 ducks (millions); 0 = n1 seed 1", fontsize=8, color=ink)
        ax.set_ylim(0, 100)
        style(ax)
    axes[0].set_ylabel("% of starts", fontsize=8, color=ink)
    axes[0].legend(fontsize=7, frameon=False, loc="upper left")
    fig.suptitle("g1 (exploratory): learning curve on the check sets, every seed shown, 95% intervals", fontsize=10, color=ink)
    fig.tight_layout()
    fig.savefig(G.rp(os.path.join(figs, "g1_curve.png")), dpi=120)
    plt.close(fig)
    if missing:
        return
    # 2. 3 ducks: cooperative success by turn needed, and how episodes end
    fig, axes = plt.subplots(1, 2, figsize=(13, 4.4), gridspec_kw={"width_ratios": [3, 2]})
    ax, order = axes[0], ["below -15", "-15 to +15", "+15 to +45", "above +45"]
    w = 0.16
    for i, (p, _) in enumerate(POLICIES):
        xs = [j + (i - 2) * (w + 0.012) for j in range(len(order))]
        ks = [(S[p][3]["bins"][b]["coop"], S[p][3]["bins"][b]["n"]) for b in order]
        ys = [100 * k / m for k, m in ks]
        err = [[100 * (k / m - wilson(k, m)[0]) for k, m in ks], [100 * (wilson(k, m)[1] - k / m) for k, m in ks]]
        ax.bar(xs, ys, width=w, color=COLOURS[p], label=SHORT[p], yerr=err, error_kw={"elinewidth": 0.9, "capsize": 1.5, "ecolor": ink})
    ax.set_xticks(range(len(order)))
    ax.set_xticklabels(["%s\n(%d starts)%s" % (b, S["n1s1"][3]["bins"][b]["n"], "\nknown limit" if b == "above +45" else "") for b in order], fontsize=8)
    ax.set_ylabel("cooperative success, % of starts", fontsize=8, color=ink)
    ax.set_xlabel("turn needed (degrees)", fontsize=8, color=ink)
    ax.set_ylim(0, 100)
    ax.set_title("3 ducks: cooperative success by turn needed", fontsize=9, color=ink)
    ax.legend(fontsize=7, frameon=False, ncol=5, loc="upper center")
    style(ax)
    ax = axes[1]
    kinds = [("falls", "falls"), ("stalls", "team stalls")]
    for i, (p, _) in enumerate(POLICIES):
        xs = [j + (i - 2) * (w + 0.012) for j in range(len(kinds))]
        ks = [(S[p][3][k], N_SET) for k, _ in kinds]
        ys = [100 * k / m for k, m in ks]
        err = [[100 * (k / m - wilson(k, m)[0]) for k, m in ks], [100 * (wilson(k, m)[1] - k / m) for k, m in ks]]
        ax.bar(xs, ys, width=w, color=COLOURS[p], yerr=err, error_kw={"elinewidth": 0.9, "capsize": 1.5, "ecolor": ink})
    ax.set_xticks(range(len(kinds)))
    ax.set_xticklabels([name for _, name in kinds], fontsize=8)
    ax.set_ylim(0, 100)
    ax.set_ylabel("% of the 200 starts", fontsize=8, color=ink)
    ax.set_title("3 ducks: falls and team stalls (lower is better)", fontsize=9, color=ink)
    style(ax)
    fig.suptitle("g1 (exploratory): final checkpoints against the earlier policies, 3-duck check set, 95% intervals", fontsize=10, color=ink)
    fig.tight_layout()
    fig.savefig(G.rp(os.path.join(figs, "g1_results_n3.png")), dpi=120)
    plt.close(fig)
    # 3. crowding: touching and neighbour distance at 2 and 3 ducks
    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    for ax, key, title, scale, unit in ((axes[0], "touch_success", "steps with two ducks touching, in successes", 100.0, "% of steps"),
                                        (axes[1], "gap_success", "median distance between neighbours, in successes", 100.0, "cm")):
        for i, (p, _) in enumerate(POLICIES):
            vals = [S[p][n][key] for n in (2, 3)]
            ax.bar([j + (i - 2) * (w + 0.012) for j in range(2)], [0 if v is None else scale * v for v in vals], width=w, color=COLOURS[p], label=SHORT[p])
        ax.set_xticks(range(2))
        ax.set_xticklabels(["2 ducks", "3 ducks"], fontsize=8)
        ax.set_ylabel(unit, fontsize=8, color=ink)
        ax.set_title(title, fontsize=9, color=ink)
        style(ax)
    axes[1].axhline(20, color=ink, lw=0.8, ls=":")
    axes[1].text(1.45, 20.4, "start spacing, 20 cm", fontsize=7, color=ink, ha="right")
    axes[0].legend(fontsize=7, frameon=False)
    fig.suptitle("g1 (exploratory): crowding (no intervals: these are medians and shares over steps, not rates over starts)", fontsize=10, color=ink)
    fig.tight_layout()
    fig.savefig(G.rp(os.path.join(figs, "g1_crowding.png")), dpi=120)
    plt.close(fig)


# ── demo clips (Mac) ─────────────────────────────────────────────────────────────────────────────────────────────────

DUCK_RGB = [(42, 120, 214), (27, 170, 111), (214, 72, 160)]       # blue, green, pink (the box is orange)
PANEL_W, PANEL_H, BAR_H = 400, 300, 74
FORCE_MAX = 8.0


def _render(policy, n, k, title):
    """One episode as a list of panel images (one per 0.4 s), with its ending. Ducks coloured, push-force bars under the view."""
    import mujoco
    import numpy as np
    from PIL import Image, ImageDraw, ImageFont
    from stable_baselines3 import PPO
    from copush.decentral import decentral_action
    from copush.env import CoPushEnv
    from copush.sim import CONTROL_DT
    nb = G.uses_neighbours(policy)
    env = CoPushEnv(G.eval_cfg(n, nb), split="eval")
    model = PPO.load(G.rp(policy), device="cpu")
    doc = G.read_json(G.TASKS[n][1])
    m, ducks = env.sim.m, list(env.ducks)
    for g, (duck, _) in env.sim.geom_owner.items():                 # colour every duck
        m.geom_matid[g] = -1
        m.geom_rgba[g] = [c / 255.0 for c in DUCK_RGB[ducks.index(duck)]] + [1.0]
    q = m.vis
    q.quality.shadowsize, q.quality.offsamples, q.global_.offwidth, q.global_.offheight = 512, 0, PANEL_W, PANEL_H
    renderer = mujoco.Renderer(m, height=PANEL_H, width=PANEL_W)
    cam = mujoco.MjvCamera()
    cam.type = mujoco.mjtCamera.mjCAMERA_FREE
    cam.distance, cam.azimuth, cam.elevation = 1.55, 180.0, -55.0
    font, small = ImageFont.load_default(size=13), ImageFont.load_default(size=11)
    every, count, frames, force, look = max(1, round(0.4 / CONTROL_DT)), [0], [], [0.0] * len(ducks), [None]

    def panel(st, note):
        pts = [st["box"]["position"], st["goal"]["position"]] + [st[d]["position"] for d in ducks]
        tgt = np.array([np.mean([p[0] for p in pts]), np.mean([p[1] for p in pts]), 0.05])
        look[0] = tgt if look[0] is None else 0.9 * look[0] + 0.1 * tgt
        cam.lookat[:] = look[0]
        renderer.update_scene(env.sim.d, cam)
        img = Image.new("RGB", (PANEL_W, PANEL_H + BAR_H), (17, 24, 39))
        img.paste(Image.fromarray(renderer.render()), (0, 0))
        d = ImageDraw.Draw(img)
        d.text((9, 7), title, font=font, fill=(0, 0, 0))
        d.text((8, 6), title, font=font, fill=(255, 255, 255))
        d.text((9, 25), note, font=small, fill=(0, 0, 0))
        d.text((8, 24), note, font=small, fill=(255, 255, 255))
        d.text((8, PANEL_H + 3), "push force on the box (N)", font=small, fill=(209, 213, 219))
        for j, dk in enumerate(ducks):
            y = PANEL_H + 20 + j * 17
            d.rectangle([70, y, PANEL_W - 50, y + 11], fill=(55, 65, 81))
            wbar = int((PANEL_W - 120) * min(force[j], FORCE_MAX) / FORCE_MAX)
            d.rectangle([70, y, 70 + wbar, y + 11], fill=DUCK_RGB[j])
            d.text((8, y - 1), "duck %d" % (j + 1) + (" DOWN" if st[dk].get("down") else ""), font=small, fill=DUCK_RGB[j])
            d.text((PANEL_W - 44, y - 1), "%.1f" % force[j], font=small, fill=(209, 213, 219))
        return img

    def hook(st, _ret):
        for j, dk in enumerate(ducks):                              # smoothed, so the bars can be read
            force[j] = 0.8 * force[j] + 0.2 * float(st["contact"][dk].get("push_force") or 0.0)
        if count[0] % every == 0:
            frames.append(panel(st, "step %d of %d, %.0f%% of the box in the target" % (env.steps + 1, env.max_steps, 100 * st.get("overlap", 0.0))))
        count[0] += 1

    s = doc["starts"][k]
    try:
        obs, _ = env.reset(seed=doc["episode_seed0"] + s["id"], options={"box": s})
        env.frame_hook = hook
        while True:
            act = decentral_action(model, env.state, False)
            obs, _, te, tc, info = env.step(act)
            if te or tc:
                es = info["episode_stats"]
                break
        end = {"success": "SUCCESS", "fall": "A DUCK FELL", "timeout": "OUT OF TIME", "box_lost": "BOX LOST", "box_tipped": "BOX TIPPED"}.get(es["reason"], es["reason"])
        if es["reason"] == "success" and not es["cooperative"]:
            end = "SUCCESS (not cooperative)"
        last = panel(env.state, "%s at step %d" % (end, es["steps"]))
        frames += [last] * 6
    finally:
        env.frame_hook = None
        renderer.close()
        env.close()
    return frames, {"reason": es["reason"], "steps": int(es["steps"]), "cooperative": bool(es["cooperative"]), "start": s["id"]}


def _gif(frames, path, max_bytes=1_500_000):
    import subprocess
    import tempfile
    for skip, width in ((1, frames[0].width), (2, frames[0].width), (2, 640), (3, 560), (4, 480)):
        with tempfile.TemporaryDirectory() as tmp:
            use = frames[::skip]
            for i, f in enumerate(use):
                f.save(os.path.join(tmp, "f%05d.png" % i))
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", "5", "-i", os.path.join(tmp, "f%05d.png"), "-filter_complex",
                            f"scale={width}:-2,split[x][y];[x]palettegen=max_colors=48:stats_mode=diff[p];[y][p]paletteuse=dither=none:diff_mode=rectangle",
                            "-loop", "0", path], check=True)
        if os.path.getsize(path) <= max_bytes:
            break
    return {"frames": len(use), "speed": "%dx" % (2 * skip), "width": width, "bytes": os.path.getsize(path)}


def side_by_side(left, right, n, k, path):
    from PIL import Image
    fl, el = _render(left[1], n, k, left[0])
    fr, er = _render(right[1], n, k, right[0])
    m = max(len(fl), len(fr))
    fl, fr = fl + [fl[-1]] * (m - len(fl)), fr + [fr[-1]] * (m - len(fr))
    frames = []
    for a_, b_ in zip(fl, fr):
        img = Image.new("RGB", (a_.width + b_.width + 6, a_.height), (17, 24, 39))
        img.paste(a_, (0, 0))
        img.paste(b_, (a_.width + 6, 0))
        frames.append(img)
    return {"left": el, "right": er, "gif": _gif(frames, path)}


def pick_clips(blind, aware):
    """Which 3-duck starts to show. blind, aware: per-episode rows [id, turn, reason, steps, cooperative, stall, fell] on one
    machine. Three that show the difference (fixed rule, lowest ids) and one at random with a fixed seed."""
    B, A = {r[0]: r for r in blind}, {r[0]: r for r in aware}
    won = [i for i in sorted(B) if B[i][1] <= 45 and A[i][4] and not B[i][4]]           # aware cooperative, blind not, headline starts
    picks, used = [], set()
    for why, test in (("blind: a duck falls on a straight push; neighbour-aware: cooperative success", lambda i: B[i][2] == "fall" and abs(B[i][1]) <= 15),
                      ("blind: the team stands still short of the target; neighbour-aware: cooperative success", lambda i: bool(B[i][5])),
                      ("blind: fails on a moderate turn; neighbour-aware: cooperative success", lambda i: 15 < B[i][1] <= 45)):
        i = next((i for i in won if i not in used and test(i)), None)
        if i is None:
            i = next((i for i in won if i not in used), None)
            why = "blind fails, neighbour-aware succeeds (no start matched the intended kind)"
        if i is not None:
            used.add(i)
            picks.append({"start": i, "kind": "picked to show the difference", "why": why})
    r = random.Random(RANDOM_CLIP_SEED).choice(sorted(B))
    picks.append({"start": r, "kind": "picked at random", "why": "random.Random(%d).choice over the 200 start ids" % RANDOM_CLIP_SEED})
    return picks


def clips(a):
    """The demo GIFs, on this machine (the Mac). The starts come from this machine's own replays of the two policies."""
    res = G.read_json(os.path.join(a.results, "results.json"))
    S3 = {g: res["summaries"][g]["3"] for g in G1}
    best = max(G1, key=lambda g: (S3[g]["bins"][G.HEADLINE]["coop"], -int(g[1])))       # most headline successes on the pod; seed 1 on a tie
    seed = int(best[1])
    aware_policy = G.ckpt(G.RUN, seed, G.FINAL)
    mac = "runs/stage3-scaling/g1/mac"
    blind_doc = G.evaluate(mac, "l1s1_1M", G.L1[1], 3, a.workers)
    aware_doc = G.evaluate(mac, best, aware_policy, 3, a.workers)
    picks = pick_clips(_rows(blind_doc), _rows(aware_doc))
    gifs = os.path.join(os.path.dirname(a.results), "gifs")
    os.makedirs(G.rp(gifs), exist_ok=True)
    out = {"machine": G.machine(), "best_seed": seed, "best_seed_rule": "the new seed with more cooperative successes on the starts up to +45 degrees (pod)",
           "blind": G.L1[1], "aware": aware_policy, "random_seed": RANDOM_CLIP_SEED,
           "mac_counts": {"blind": G.summary(blind_doc)["coop"], "aware": G.summary(aware_doc)["coop"]}, "clips": []}
    for i, p in enumerate(picks):
        name = "g1_n3_%d_%s_start%d.gif" % (i + 1, "random" if p["kind"] == "picked at random" else "picked", p["start"])
        r = side_by_side(("blind: l1 seed 1 at 1M", G.L1[1]), ("neighbour-aware: g1 seed %d at 1M" % seed, aware_policy), 3, p["start"], G.rp(os.path.join(gifs, name)))
        out["clips"].append(dict(p, file=name, n_ducks=3, **r))
        print(name, p["kind"], r["left"], r["right"], r["gif"], flush=True)
    name = "g1_n2_start0.gif"
    r = side_by_side(("no teammate information: n1 seed 1", G.N1), ("neighbour-aware: g1 seed %d at 1M" % seed, aware_policy), 2, 0, G.rp(os.path.join(gifs, name)))
    out["clips"].append({"start": 0, "kind": "2 ducks, the first start of the set", "why": "fixed before looking: start 0", "file": name, "n_ducks": 2, **r})
    print(name, r["left"], r["right"], r["gif"], flush=True)
    G.write_json(os.path.join(gifs, "clips.json"), out)
    return 0
