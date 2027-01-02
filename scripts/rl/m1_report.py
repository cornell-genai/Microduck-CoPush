"""m1 (exploratory): tables, the rule and figures for the mixed 2 and 3 duck training run. Called by run_m1_mixed.py report.

The rule is PLAN.md's, scored by `score` (pure; tests/test_m1.py), written before any result existed.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import g1_report as R  # noqa: E402
import run_g1_neighbours as G  # noqa: E402

BASE = [("n1s1", "n1 seed 1"), ("l1s1_1M", "l1 seed 1"), ("l1s2_1M", "l1 seed 2")]
L1 = ["l1s1_1M", "l1s2_1M"]
SEEDS = (1, 2)
COLOURS = {"n1s1": "#6b7280", "l1s1_1M": "#2a78d6", "l1s2_1M": "#7fb2ee", 1: "#d9622b", 2: "#f0a57c"}


def score(S, finals):
    """PLAN.md's rule. S: {label: {n: summary}}; finals: the two final-checkpoint labels. Pure."""
    bar2 = S["n1s1"][2]["coop"] - 10
    bar3 = min(S[b][3]["bins"][G.HEADLINE]["coop"] for b in L1)
    top3 = max(S[b][3]["bins"][G.HEADLINE]["coop"] for b in L1)
    rows = []
    for f in finals:
        v2, v3 = S[f][2]["coop"], S[f][3]["bins"][G.HEADLINE]["coop"]
        rows.append(dict(label=f, two=v2, a=v2 >= bar2, three=v3, b=v3 >= bar3, above_l1=v3 > top3))
    a, b = all(r["a"] for r in rows), all(r["b"] for r in rows)
    answer = ("mixing holds 2 ducks at l1's 3-duck level" if a and b else
              "mixing holds 2 ducks, but 3 ducks is below l1" if a else "the 2-duck loss is not avoided by mixing")
    return dict(bar_2_ducks=bar2, n1_2_ducks=S["n1s1"][2]["coop"], bar_3_ducks=bar3, l1_3_ducks=[S[b][3]["bins"][G.HEADLINE]["coop"] for b in L1],
                rows=rows, a=a, b=b, answer=answer, above_l1_both=all(r["above_l1"] for r in rows))


def report(a):
    os.chdir(G.ROOT)
    finals = [f"s{s}_{a.final}" for s in SEEDS]
    pol = BASE + [(f, "m1 seed %d" % s) for s, f in zip(SEEDS, finals)]
    labels = [p for p, _ in pol] + [f"s{s}_{st}" for s in SEEDS for st in a.legs[1:-1]]
    S, eps, meta = {}, {}, {}
    for label in labels:
        for n in (3, 2, 1):
            doc = R.load_eval(a.run, label, n)
            if not doc:
                continue
            S.setdefault(label, {})[n] = G.summary(doc)
            eps[f"{label}_n{n}"] = R._rows(doc)
            meta[f"{label}_n{n}"] = {k: doc[k] for k in ("policy", "policy_sha256", "config", "set", "limit", "box_size", "box_mass", "machine", "workers", "seconds")}
    missing = [f"{p}_n{n}" for p, _ in pol for n in (3, 2, 1) if n not in S.get(p, {})]
    if missing:
        raise SystemExit("missing evaluations: %s" % missing)
    sc = score(S, finals)
    names = dict(pol)
    L = ["# m1 results: training on 2 and 3 ducks mixed (exploratory)", "",
         "Made by `scripts/rl/run_m1_mixed.py report` from evaluations on one RunPod `cpu5c` pod (%s): 200 clean check starts per team "
         "size, every duck active, to the step limit (444, 130, 115 steps for 3, 2, 1 ducks), the 14 cm deep box at 0.30 kg per duck. "
         "Exploratory: 2 seeds, check sets only. Rates are shown with 95% intervals (Wilson)." % meta[f"{finals[0]}_n3"]["machine"], "",
         "## The rule (fixed before training)", "",
         "Final checkpoint (%s duck steps) of each seed. (a) 2 ducks: at most 10 fewer cooperative successes of 200 than n1 seed 1 "
         "(%d here, so %d or more). (b) 3 ducks: on the starts with turn needed up to +45 degrees, at least as many cooperative successes "
         "as the lower l1 seed (l1: %s here, so %d or more)." % (format(a.final, ","), sc["n1_2_ducks"], sc["bar_2_ducks"],
                                                               " and ".join(map(str, sc["l1_3_ducks"])), sc["bar_3_ducks"]), "",
         "| policy | 2 ducks, cooperative of 200 | (a) met | 3 ducks, cooperative on the starts up to +45 degrees | (b) met | above both l1 seeds (not part of the rule) |",
         "|---|---|---|---|---|---|"]
    for r in sc["rows"]:
        L.append(f"| {names[r['label']]} | {r['two']} | {'yes' if r['a'] else 'no'} | {r['three']} | {'yes' if r['b'] else 'no'} | {'yes' if r['above_l1'] else 'no'} |")
    L += ["", f"**By the rule: {sc['answer']}.**", ""]
    for n in (3, 2, 1):
        what = "cooperative success" if n > 1 else "success (1 duck: task success)"
        L += [f"## {n} duck{'s' if n > 1 else ''}", "", "| | " + " | ".join(nm for _, nm in pol) + " |", "|---|" + "---|" * len(pol)]
        for b in R.BIN_ORDER:
            tag = " **headline**" if b == G.HEADLINE else (" known limit" if b == "above +45" else "")
            k = S[pol[0][0]][n]["bins"][b]["n"]
            L.append(f"| {what}, turn needed {b} ({k} starts){tag} | " + " | ".join(R.rate(S[p][n]["bins"][b]["coop"], S[p][n]["bins"][b]["n"]) for p, _ in pol) + " |")
        L.append(f"| {what}, all 200 starts | " + " | ".join(R.rate(S[p][n]["coop"], S[p][n]["n"]) for p, _ in pol) + " |")
        for key, nm in (("task", "task success (80% rule)"), ("falls", "falls"), ("timeouts", "timeouts"), ("stalls", "team stalls")):
            L.append(f"| {nm}, all starts | " + " | ".join(str(S[p][n][key]) for p, _ in pol) + " |")
        L.append("")
        ids = list(range(200))
        refs = ["n1s1"] if n == 2 else (L1 + ["n1s1"] if n == 3 else [])
        if refs:
            L += ["Paired on the same 200 starts, cooperative success, in points with 95% intervals:", "", "| | difference |", "|---|---|"]
            for f in finals:
                for b in refs:
                    m, lo, hi = R.paired(set(S[b][n]["coop_ids"]), set(S[f][n]["coop_ids"]), ids)
                    L.append(f"| {names[f]} minus {names[b]} | {m:+.1f} ({lo:+.1f} to {hi:+.1f}) |")
            L.append("")
    # learning curve
    C = ["# m1 learning curve (exploratory)", "",
         "Each seed's checkpoints on the check sets (200 clean starts each, on the pod). Training mixed 3-duck and 2-duck simulators "
         "(12 of every 20 duck steps at 3 ducks); 1 duck is evaluation only. Step 0 is n1 seed 1, the starting policy.", ""]
    curve = {}
    for s in SEEDS:
        prog = G.read_json(os.path.join(a.run, f"s{s}", "m1.json")) or {}
        C += [f"**Seed {s}**", "", "| duck steps | simulator steps | 3 ducks: cooperative, turn up to +45 (of 137) | cooperative, all (of 200) | falls | team stalls | 2 ducks: cooperative (of 200) | falls | team stalls | 1 duck: success (of 200) |",
              "|---|---|---|---|---|---|---|---|---|---|"]
        pts = [(0, 0, "n1s1")] + [(st, st // a.update * a.sim, f"s{s}_{st}") for st in a.legs[1:]]
        curve[s] = []
        for st, sim, lb in pts:
            x = S[lb]
            curve[s].append(dict(step=st, sim_steps=sim, n3_headline=x[3]["bins"][G.HEADLINE]["coop"], n3_headline_n=x[3]["bins"][G.HEADLINE]["n"],
                                 n3=x[3]["coop"], n3_falls=x[3]["falls"], n3_stalls=x[3]["stalls"], n2=x[2]["coop"], n2_falls=x[2]["falls"],
                                 n2_stalls=x[2]["stalls"], n1=x[1]["coop"]))
            c = curve[s][-1]
            C.append(f"| {st:,} | {sim:,} | {c['n3_headline']} | {c['n3']} | {c['n3_falls']} | {c['n3_stalls']} | {c['n2']} | {c['n2_falls']} | {c['n2_stalls']} | {c['n1']} |")
        t = prog.get("timing")
        C.append("")
        if t:
            C.append(f"Timing leg: {t['duck_steps']:,} duck steps in {t['train_wall_s'] / 60:.1f} min ({t['duck_steps_per_s']:.0f} duck steps/s, "
                     f"{t['sim_steps_per_s']:.0f} simulator steps/s); projected training for both seeds {t['projected_training_hours_both_seeds']:.2f} h, "
                     f"${t['projected_training_cost_both_seeds']:.2f} at ${t['price_per_hour']:.2f} per hour, evaluations on top.")
        if prog.get("legs"):
            C.append(f"Trained {prog['legs'][-1]['step']:,} duck steps in {sum(l['train_wall_s'] or 0 for l in prog['legs'][-1:]) / 60:.1f} min of training. "
                     f"Final checkpoint SHA-256 `{prog['legs'][-1]['sha256']}`.")
        C.append("")
    os.makedirs(G.rp(a.results), exist_ok=True)
    open(G.rp(os.path.join(a.results, "results.md")), "w").write("\n".join(L) + "\n")
    open(G.rp(os.path.join(a.results, "curve.md")), "w").write("\n".join(C) + "\n")
    G.write_json(os.path.join(a.results, "results.json"), dict(rule=sc, summaries={p: {str(n): {k: v for k, v in S[p][n].items()} for n in S[p]} for p in S}, meta=meta))
    G.write_json(os.path.join(a.results, "curve.json"), curve)
    G.write_json(os.path.join(a.results, "episodes.json"), eps, indent=None)
    figure(a, S, curve)
    print("\n".join(L))
    print("\n".join(C))
    return 0


def figure(a, S, curve):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(1, 3, figsize=(16, 4.8))
    ink, grid = "#1f2937", "#e5e7eb"
    panels = (("n3_headline", 3, "3 ducks: cooperative success,\nturn needed up to +45 degrees (137 starts)", lambda p: S[p][3]["bins"][G.HEADLINE]),
              ("n2", 2, "2 ducks: cooperative success\n(200 starts)", lambda p: S[p][2]),
              ("n1", 1, "1 duck: task success\n(200 starts, evaluation only)", lambda p: S[p][1]))
    for x, (key, n, title, get) in zip(ax, panels):
        tot = get("n1s1")["n"]
        for b, style in (("l1s1_1M", "--"), ("l1s2_1M", ":")):
            x.axhline(100.0 * get(b)["coop"] / tot, color=COLOURS[b], ls=style, lw=1.6, label="l1 %s at 1M (3 ducks only)" % ("seed 1" if b == "l1s1_1M" else "seed 2"))
        for s in SEEDS:
            xs = [c["step"] / 1e6 for c in curve[s]]
            ys = [100.0 * c[key] / tot for c in curve[s]]
            lo = [100.0 * (c[key] / tot - R.wilson(c[key], tot)[0]) for c in curve[s]]
            hi = [100.0 * (R.wilson(c[key], tot)[1] - c[key] / tot) for c in curve[s]]
            x.errorbar(xs, ys, yerr=[lo, hi], color=COLOURS[s], marker="o" if s == 1 else "s", lw=2.2, capsize=2.5, label="m1 seed %d (2 and 3 ducks mixed)" % s)
        x.set_ylim(0, 100)
        x.set_title(title, fontsize=10, color=ink)
        x.set_xlabel("duck steps trained (millions); 0 = n1 seed 1")
        x.grid(axis="y", color=grid)
        x.set_axisbelow(True)
        for sp in ("top", "right"):
            x.spines[sp].set_visible(False)
    ax[0].set_ylabel("% of starts")
    ax[0].legend(frameon=False, fontsize=8, loc="upper left")
    fig.suptitle("m1 (exploratory): learning curve on the check sets, every seed shown, 95% intervals", fontsize=11, color=ink)
    fig.tight_layout()
    d = os.path.join(os.path.dirname(a.results), "figures")
    os.makedirs(G.rp(d), exist_ok=True)
    fig.savefig(G.rp(os.path.join(d, "m1_curve.png")), dpi=110)
