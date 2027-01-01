"""Apply the box-shape choice rule of TIPPING.md part 2 (fixed before the runs) to the tip_eval run folders.

    /usr/bin/python3 scripts/rl/box_shape_choice.py [RUNS_DIR] [OUT_DIR]

RUNS_DIR (default runs/stage3-scaling/tip-eval) holds, per shape prefix (n3 = current, n3a, n3b, n3c), the folders
<prefix>_scripted_toward, <prefix>_scripted_cart and <prefix>_policy, each with episodes.json from `tip_eval.py run`.
Writes OUT_DIR/shape_choice.json and shape_choice.md (default experiments/stage3-scaling/box-design/results). No simulator.

The rule: a shape's tipping rate is tipped-or-propped over both steering signs pooled (400 episodes); a shape hurts
progress if its median progress on straight pushes (turn needed within 15 degrees, both signs pooled) is more than 5
points below the current box's; among A, B, C that do not hurt progress take the lowest tipping rate; if A's paired
difference to that best shape has a 95% interval that includes 0, take A.
"""
import json
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SHAPES = {"current": "n3", "a": "n3a", "b": "n3b", "c": "n3c"}
WHAT = {"current": "the box in use: 10 cm deep", "a": "A: 14 cm deep", "b": "B: centre of mass 2.5 cm lower", "c": "C: both"}
HURT_POINTS = 5.0


def wilson(k: int, n: int):
    """95% Wilson interval of k in n, as (low, high) fractions."""
    z, p = 1.959963984540054, k / n
    mid, half = (p + z * z / (2 * n)) / (1 + z * z / n), z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return (max(0.0, mid - half), min(1.0, mid + half))


def median(xs: list):
    xs = sorted(xs)
    n = len(xs)
    return None if n == 0 else (xs[n // 2] if n % 2 else (xs[n // 2 - 1] + xs[n // 2]) / 2)


def paired(a: dict, b: dict, field: str) -> dict:
    """Mean paired difference a minus b of a 0/1 field over the shared keys, in points, with a 95% normal interval."""
    keys = sorted(set(a) & set(b))
    d = [float(bool(a[k][field])) - float(bool(b[k][field])) for k in keys]
    n, m = len(d), sum(d) / len(d)
    sd = math.sqrt(sum((x - m) ** 2 for x in d) / (n - 1)) if n > 1 else 0.0
    half = 1.959963984540054 * sd / math.sqrt(n)
    return {"n": n, "diff_points": 100 * m, "lo": 100 * (m - half), "hi": 100 * (m + half), "includes_zero": (m - half) <= 0 <= (m + half)}


def summarise(eps: list) -> dict:
    n = len(eps)
    straight = [e["progress_share"] for e in eps if abs(e["turn"]) <= 15.0]
    k = sum(bool(e["tipped_or_propped"]) for e in eps)
    return {"episodes": n, "tipped_or_propped": k, "tipping_ci": wilson(k, n), "tipped": sum(bool(e["tipped"]) for e in eps),
            "propped": sum(bool(e["propped"]) for e in eps), "task": sum(bool(e["task"]) for e in eps),
            "cooperative": sum(bool(e["cooperative"]) for e in eps), "falls": sum(bool(e["fell_any"]) for e in eps),
            "peak_tilt_median_deg": median([e["peak_tilt_deg"] for e in eps]),
            "peak_tilt_p90_deg": sorted(e["peak_tilt_deg"] for e in eps)[min(n - 1, int(0.9 * n))],
            "straight_episodes": len(straight), "straight_progress_median": median(straight),
            "progress_median": median([e["progress_share"] for e in eps])}


def choose(rows: dict, pairs: dict) -> dict:
    """The rule. rows: shape -> pooled scripted summary; pairs: (x, y) -> paired tipping difference x minus y."""
    base = rows["current"]["straight_progress_median"]
    hurts = {s: (100 * (base - rows[s]["straight_progress_median"]) > HURT_POINTS) for s in ("a", "b", "c")}
    ok = [s for s in ("a", "b", "c") if not hurts[s]]
    out = {"hurts_progress": hurts, "candidates": ok, "current_tipping": rows["current"]["tipped_or_propped"]}
    if not ok:
        return {**out, "choice": None, "reason": "every shape hurts progress"}
    best = min(ok, key=lambda s: (rows[s]["tipped_or_propped"], s))
    choice, reason = best, f"{best.upper()} has the lowest tipping rate among the shapes that do not hurt progress"
    if best != "a" and "a" in ok and pairs[("a", best)]["includes_zero"]:
        choice, reason = "a", f"{best.upper()} has the lowest tipping rate, but A's paired difference to it includes 0, so A is taken"
    out.update(choice=choice, best_by_rate=best, reason=reason,
               lower_than_current=rows[choice]["tipped_or_propped"] < rows["current"]["tipped_or_propped"])
    return out


def main() -> int:
    runs = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "runs/stage3-scaling/tip-eval")
    out_dir = sys.argv[2] if len(sys.argv) > 2 else os.path.join(ROOT, "experiments/stage3-scaling/box-design/results")
    load = lambda name: json.load(open(os.path.join(runs, name, "episodes.json")))      # noqa: E731
    per, pooled, keyed = {}, {}, {}
    for s, p in SHAPES.items():
        per[s] = {c: summarise(load(f"{p}_{c}")) for c in ("scripted_toward", "scripted_cart", "policy")}
        both = [(("toward", e["id"]), e) for e in load(f"{p}_scripted_toward")] + [(("cart", e["id"]), e) for e in load(f"{p}_scripted_cart")]
        keyed[s] = dict(both)
        pooled[s] = summarise([e for _, e in both])
        keyed[s + "_policy"] = {e["id"]: e for e in load(f"{p}_policy")}
    pairs = {(x, y): paired(keyed[x], keyed[y], "tipped_or_propped") for x in SHAPES for y in SHAPES if x != y}
    ppairs = {s: {"tipping": paired(keyed[s + "_policy"], keyed["current_policy"], "tipped_or_propped"),
                  "task": paired(keyed[s + "_policy"], keyed["current_policy"], "task"),
                  "cooperative": paired(keyed[s + "_policy"], keyed["current_policy"], "cooperative")} for s in ("a", "b", "c")}
    ch = choose(pooled, pairs)
    json.dump({"runs": os.path.relpath(runs, ROOT), "step_limit": 365, "per_controller": per, "scripted_pooled": pooled,
               "paired_tipping_scripted": {f"{x} minus {y}": v for (x, y), v in pairs.items()}, "policy_vs_current": ppairs, "choice": ch},
              open(os.path.join(out_dir, "shape_choice.json"), "w"), indent=1)
    rate = lambda k, n: f"{k}/{n} ({100 * k / n:.1f}%, {100 * wilson(k, n)[0]:.1f} to {100 * wilson(k, n)[1]:.1f})"      # noqa: E731
    L = ["# Box shapes at N = 3: the comparison and the choice", "",
         "Made by `scripts/rl/box_shape_choice.py` from the `tip_eval.py` run folders. Every run: the shape's N = 3 check set (the same 200 "
         "box and target poses), all three ducks active, a 365-step limit, one RunPod `cpu5c` pod. Tipped: the episode ended with the box "
         "tilted above 30 degrees. Propped: tilt of at least 15 degrees for at least 2 s. Rates carry 95% Wilson intervals.", "",
         "## Scripted controller, both steering signs pooled (400 episodes per shape): what the choice uses", "",
         "| shape | tipped or propped | tipped | propped | peak tilt, median (90th percentile), degrees | falls | task success | median progress, straight pushes (episodes) | median progress, all |",
         "|---|---|---|---|---|---|---|---|---|"]
    for s in SHAPES:
        r = pooled[s]
        L.append(f"| {WHAT[s]} | {rate(r['tipped_or_propped'], r['episodes'])} | {r['tipped']} | {r['propped']} | {r['peak_tilt_median_deg']:.1f} ({r['peak_tilt_p90_deg']:.1f}) | "
                 f"{rate(r['falls'], r['episodes'])} | {rate(r['task'], r['episodes'])} | {100 * r['straight_progress_median']:.1f}% ({r['straight_episodes']}) | {100 * r['progress_median']:.1f}% |")
    L += ["", "## Each controller on its own (200 episodes per cell)", "",
          "| shape | controller | tipped or propped | tipped | propped | peak tilt, median | falls | task success | cooperative success | median progress, straight pushes |",
          "|---|---|---|---|---|---|---|---|---|---|"]
    for s in SHAPES:
        for c, name in (("scripted_toward", "scripted, `toward`"), ("scripted_cart", "scripted, `cart`"), ("policy", "n1 seed 1, untrained at N = 3 (not part of the choice)")):
            r = per[s][c]
            L.append(f"| {WHAT[s]} | {name} | {rate(r['tipped_or_propped'], 200)} | {r['tipped']} | {r['propped']} | {r['peak_tilt_median_deg']:.1f} | {r['falls']}/200 | "
                     f"{rate(r['task'], 200)} | {rate(r['cooperative'], 200)} | {100 * r['straight_progress_median']:.1f}% |")
    L += ["", "## Paired differences in the tipping rate, scripted controller (same starts and steering sign, 400 pairs)", "",
          "| pair | difference (points) | 95% interval | includes 0 |", "|---|---|---|---|"]
    for x, y in (("a", "current"), ("b", "current"), ("c", "current"), ("a", "b"), ("a", "c"), ("b", "c")):
        v = pairs[(x, y)]
        L.append(f"| {x.upper() if x != 'current' else x} minus {y.upper() if y != 'current' else y} | {v['diff_points']:+.2f} | {v['lo']:+.2f} to {v['hi']:+.2f} | {'yes' if v['includes_zero'] else 'no'} |")
    L += ["", "## n1 seed 1 on each shape against the current box (same 200 starts; extra information, not part of the choice)", "",
          "| shape | tipping rate difference (points) | task success difference | cooperative success difference |", "|---|---|---|---|"]
    for s in ("a", "b", "c"):
        f = lambda v: f"{v['diff_points']:+.1f} ({v['lo']:+.1f} to {v['hi']:+.1f})"      # noqa: E731
        L.append(f"| {WHAT[s]} | {f(ppairs[s]['tipping'])} | {f(ppairs[s]['task'])} | {f(ppairs[s]['cooperative'])} |")
    L += ["", "## The rule applied", "",
          f"- Median progress on straight pushes, current box: {100 * pooled['current']['straight_progress_median']:.1f}%. Hurts progress (more than {HURT_POINTS:g} points below): "
          + ", ".join(f"{s.upper()} {'yes' if ch['hurts_progress'][s] else 'no'} ({100 * pooled[s]['straight_progress_median']:.1f}%)" for s in ("a", "b", "c")) + ".",
          f"- Result: **{'none' if ch['choice'] is None else ch['choice'].upper()}**. {ch['reason']}."
          + ("" if ch["choice"] is None else f" Its tipping rate is {'lower than' if ch['lower_than_current'] else 'not lower than'} the current box's.")]
    open(os.path.join(out_dir, "shape_choice.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))
    return 0


if __name__ == "__main__":
    sys.exit(main())
