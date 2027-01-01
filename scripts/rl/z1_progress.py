"""z1 follow-up table (added after the run, 2026-12-31, to describe the failures at N = 3 to 5): how far the box got.
From the cached z1 evaluations (runs/stage3-scaling/z1/evals), the set files and the scripted push speeds measured when
the tasks were sized (experiments/stage3-scaling/results/limits_n{N}.json). No simulator is run.

    /usr/bin/python3 scripts/rl/z1_progress.py
"""
import json
import math
import os

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(ROOT)
Z = "experiments/stage3-scaling/decentralized/z1-zeroshot/results"
q = lambda xs, p: sorted(xs)[min(len(xs) - 1, int(p * len(xs)))]          # noqa: E731
out, L = {}, ["# z1: how far the box got (clean and L2 test sets pooled, 400 episodes per N)", "",
              "Progress = the box centre's distance to the target centre at the start minus at the end of the episode. The scripted "
              "speed is what N ducks walking straight ahead (command 0.2, no steering) moved this box at when the task was sized "
              "(`experiments/stage3-scaling/results/limits_n{N}.json`), times the step limit: what steady straight pushing would cover.", "",
              "| N | start distance, median | progress, median (10th to 90th percentile) | share of the start distance covered, median | "
              "scripted straight push over the step limit | mean final share of the box inside the target | episodes ending with 0% inside |",
              "|---|---|---|---|---|---|---|"]
for n in range(1, 6):
    prog, start, frac, fo = [], [], [], []
    for key in ("clean", "L2"):
        doc = json.load(open(f"experiments/test_sets/stage3_n{n}_{'clean_200' if key == 'clean' else 'L2_200'}.json"))
        t = doc["target"]
        for e in json.load(open(f"runs/stage3-scaling/z1/evals/n{n}__{key}__all.json"))["episodes"]:
            s = doc["starts"][e["k"]]
            d0 = math.hypot(t["x"] - s["x"], t["y"] - s["y"])
            start.append(d0), prog.append(d0 - e["final_dist"]), frac.append((d0 - e["final_dist"]) / d0), fo.append(e["final_overlap"])
    lim = json.load(open(f"experiments/stage3-scaling/results/limits_n{n}.json"))
    cfgmass = json.load(open(f"experiments/test_sets/stage3_n{n}_clean_200.json"))["box"]["mass"]
    steps = json.load(open(f"experiments/test_sets/stage3_n{n}_clean_200.json"))["max_steps"]
    row = next((r for r in lim["rows"] if abs(r["mass"] - cfgmass) < 1e-9), None)
    reach = row["speed_n_m_step"] * steps if row else None
    out[n] = {"episodes": len(prog), "start_dist_p50": q(start, .5), "progress_p10": q(prog, .1), "progress_p50": q(prog, .5), "progress_p90": q(prog, .9),
              "share_covered_p50": q(frac, .5), "scripted_reach_m": reach, "scripted_speed_m_step": row["speed_n_m_step"] if row else None,
              "final_overlap_mean": sum(fo) / len(fo), "episodes_with_zero_overlap": sum(v == 0 for v in fo)}
    o = out[n]
    L.append(f"| {n} | {o['start_dist_p50']:.2f} m | {o['progress_p50']:.2f} m ({o['progress_p10']:.2f} to {o['progress_p90']:.2f}) | {100 * o['share_covered_p50']:.0f}% | "
             f"{'n/a' if reach is None else f'{reach:.2f} m'} | {100 * o['final_overlap_mean']:.0f}% | {o['episodes_with_zero_overlap']}/{o['episodes']} |")
json.dump(out, open(f"{Z}/progress.json", "w"), indent=1)
open(f"{Z}/progress.md", "w").write("\n".join(L) + "\n")
print("\n".join(L))
