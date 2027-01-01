"""z1 follow-up table (added after the run, 2026-12-31, to describe the failures at N = 3 to 5): how far the box got.
From the cached z1 evaluations (runs/stage3-scaling/z1/evals), the set files and the scripted push speeds measured when
the tasks were sized (experiments/stage3-scaling/results/limits_n{N}.json). No simulator is run.

    /usr/bin/python3 scripts/rl/z1_progress.py                     # the first z1 (old N = 3 to 5 boxes, sets in superseded/design1)
    /usr/bin/python3 scripts/rl/z1_progress.py constant-load       # the rerun on the constant-load boxes (2027-01-01)
"""
import sys
import json
import math
import os

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(ROOT)
TAG = sys.argv[1] if len(sys.argv) > 1 else ""
Z = "experiments/stage3-scaling/decentralized/z1-zeroshot" + (f"-{TAG}" if TAG else "") + "/results"
RUN = "runs/stage3-scaling/z1" + (f"-{TAG}" if TAG else "")


def set_path(n, key):
    """The set a z1 run used: the first z1 ran N = 3 to 5 on the old boxes, whose sets are in superseded/design1."""
    old = not TAG and n >= 3
    return f"experiments/test_sets/{'superseded/design1/' if old else ''}stage3_n{n}_{'clean_200' if key == 'clean' else 'L2_200'}.json"


def straight_speed(n, mass):
    """All-duck straight-push speed (m per step): the constant-load boxes from limits_constant_load.json, else limits_n{N}.json."""
    if TAG and n >= 3:
        r = next(r for r in json.load(open("experiments/stage3-scaling/results/limits_constant_load.json"))["rows"] if r["n"] == n)
        return r["speed_all_m_step"]
    lim = json.load(open(f"experiments/stage3-scaling/results/limits_n{n}.json"))
    row = next((r for r in lim["rows"] if abs(r["mass"] - mass) < 1e-9), None)
    return row["speed_n_m_step"] if row else None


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
        doc = json.load(open(set_path(n, key)))
        t = doc["target"]
        for e in json.load(open(f"{RUN}/evals/n{n}__{key}__all.json"))["episodes"]:
            s = doc["starts"][e["k"]]
            d0 = math.hypot(t["x"] - s["x"], t["y"] - s["y"])
            start.append(d0), prog.append(d0 - e["final_dist"]), frac.append((d0 - e["final_dist"]) / d0), fo.append(e["final_overlap"])
    cfgmass = json.load(open(set_path(n, "clean")))["box"]["mass"]
    steps = json.load(open(set_path(n, "clean")))["max_steps"]
    speed = straight_speed(n, cfgmass)
    reach = speed * steps if speed else None
    out[n] = {"episodes": len(prog), "start_dist_p50": q(start, .5), "progress_p10": q(prog, .1), "progress_p50": q(prog, .5), "progress_p90": q(prog, .9),
              "share_covered_p50": q(frac, .5), "scripted_reach_m": reach, "scripted_speed_m_step": speed,
              "final_overlap_mean": sum(fo) / len(fo), "episodes_with_zero_overlap": sum(v == 0 for v in fo)}
    o = out[n]
    L.append(f"| {n} | {o['start_dist_p50']:.2f} m | {o['progress_p50']:.2f} m ({o['progress_p10']:.2f} to {o['progress_p90']:.2f}) | {100 * o['share_covered_p50']:.0f}% | "
             f"{'n/a' if reach is None else f'{reach:.2f} m'} | {100 * o['final_overlap_mean']:.0f}% | {o['episodes_with_zero_overlap']}/{o['episodes']} |")
if TAG == "constant-load":
    # The rerun changed the box mass and the step limit at once. Count what had already happened by the old step limit
    # (the first z1's limit for that N), next to the first z1's own counts, so the extra time is not read as the lighter box.
    OLD = {3: 117, 4: 135, 5: 198}
    first = json.load(open("experiments/stage3-scaling/decentralized/z1-zeroshot/results/episodes.json"))
    now = json.load(open(f"{Z}/episodes.json"))
    tests = lambda eps, n: [e for e in eps if e["n"] == n and e["set"] in ("clean", "L2")]          # noqa: E731
    L += ["", "## Within the old step limit (clean and L2 test sets pooled, 400 episodes per N)", "",
          "The rerun changed the box mass and the step limit together. This table counts the rerun's episodes that had already ended "
          "by the first z1's step limit for that N, next to the first z1's counts on the old boxes. The sets are not identical "
          "(the old sets dropped starts a team missing one duck could reach), so the two columns are a description, not a paired "
          "comparison. An episode still running at the old limit counts as not yet ended.", "",
          "| N | old step limit | run | task success | cooperative success | falls | box tipped |", "|---|---|---|---|---|---|---|"]
    out["within_old_limit"] = {}
    for n in (3, 4, 5):
        rows = {"first z1, old box": [(e, True) for e in tests(first, n)],
                "rerun, by the old limit": [(e, e["steps"] <= OLD[n]) for e in tests(now, n)],
                "rerun, whole episode": [(e, True) for e in tests(now, n)]}
        out["within_old_limit"][n] = {}
        for name, eps in rows.items():
            c = {"episodes": len(eps), "task": sum(e["task"] and ok for e, ok in eps), "cooperative": sum(e["coop"] and ok for e, ok in eps),
                 "falls": sum(e["reason"] == "fall" and ok for e, ok in eps), "box_tipped": sum(e["reason"] == "box_tipped" and ok for e, ok in eps)}
            out["within_old_limit"][n][name] = c
            L.append(f"| {n} | {OLD[n]} | {name} | {c['task']}/{c['episodes']} | {c['cooperative']}/{c['episodes']} | {c['falls']}/{c['episodes']} | {c['box_tipped']}/{c['episodes']} |")
json.dump(out, open(f"{Z}/progress.json", "w"), indent=1)
open(f"{Z}/progress.md", "w").write("\n".join(L) + "\n")
print("\n".join(L))
