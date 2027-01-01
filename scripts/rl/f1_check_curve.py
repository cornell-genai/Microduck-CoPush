"""f1 check-set curve from the cached checkpoint evaluations (no simulator). f1 was stopped on 2027-01-01 after the
three fine-tune seeds and one specialist seed, before any test-set evaluation, so the check set is all there is.

    /usr/bin/python3 scripts/rl/f1_check_curve.py [RUN_DIR] [OUT_DIR]

Reads RUN_DIR/evals/{start,s<seed>@<steps>}__checks__all.json (default runs/stage3-scaling/f1) and writes
OUT_DIR/check_curve.json and check_curve.md (default experiments/stage3-scaling/decentralized/f1-finetune/results).
Per checkpoint: cooperative success, task success, and how the episodes ended, each of 200 with a 95% Wilson interval.
"""
import glob
import json
import math
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
KIND = {1: "fine-tune", 2: "fine-tune", 3: "fine-tune", 4: "specialist", 5: "specialist", 6: "specialist"}


def wilson(k: int, n: int):
    """95% Wilson interval of k successes in n, as (low, high) fractions."""
    if n == 0:
        return (0.0, 1.0)
    z, p = 1.959963984540054, k / n
    mid, half = (p + z * z / (2 * n)) / (1 + z * z / n), z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return (max(0.0, mid - half), min(1.0, mid + half))


def summarise(eps: list) -> dict:
    """Counts for one evaluation: cooperative and task success and each ending."""
    n = len(eps)
    out = {"episodes": n, "cooperative": sum(bool(e["cooperative"]) for e in eps), "task": sum(bool(e["success"]) for e in eps),
           "box_tipped": sum(e["reason"] == "box_tipped" for e in eps), "fall": sum(e["reason"] == "fall" for e in eps),
           "timeout": sum(e["reason"] == "timeout" for e in eps), "box_lost": sum(e["reason"] == "box_lost" for e in eps),
           "final_overlap_mean": sum(e["final_overlap"] for e in eps) / n if n else None}
    out["cooperative_ci"], out["box_tipped_ci"] = wilson(out["cooperative"], n), wilson(out["box_tipped"], n)
    return out


def rate(k: int, n: int) -> str:
    lo, hi = wilson(k, n)
    return f"{k}/{n} ({100 * k / n:.1f}%, {100 * lo:.1f} to {100 * hi:.1f})"


def main() -> int:
    run = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "runs/stage3-scaling/f1")
    out_dir = sys.argv[2] if len(sys.argv) > 2 else os.path.join(ROOT, "experiments/stage3-scaling/decentralized/f1-finetune/results")
    rows = []
    start = json.load(open(os.path.join(run, "evals/start__checks__all.json")))
    rows.append({"seed": 0, "kind": "start policy (n1 seed 1, no training at N = 3)", "plan_steps": 0, **summarise(start["episodes"])})
    for path in glob.glob(os.path.join(run, "evals/s*@*__checks__all.json")):
        m = re.match(r"s(\d+)@(\d+)__checks__all\.json", os.path.basename(path))
        seed, steps = int(m.group(1)), int(m.group(2))
        rows.append({"seed": seed, "kind": KIND[seed], "plan_steps": steps, **summarise(json.load(open(path))["episodes"])})
    rows.sort(key=lambda r: (r["seed"], r["plan_steps"]))
    os.makedirs(out_dir, exist_ok=True)
    json.dump({"run": os.path.relpath(run, ROOT), "set": "experiments/test_sets/stage3_n3_checks.json", "rows": rows},
              open(os.path.join(out_dir, "check_curve.json"), "w"), indent=1)
    L = ["# f1 on the N = 3 check set, per checkpoint", "",
         "Made by `scripts/rl/f1_check_curve.py` from the cached checkpoint evaluations. 200 starts per row, all ducks active, 95% Wilson "
         "intervals. Steps are the plan's duck steps (3 duck steps are 1 simulator step at N = 3; the real checkpoint is the nearest "
         "multiple of 6,144 duck steps at or below). The check set picks checkpoints; no trained checkpoint was evaluated on a test set because the run was stopped.", "",
         "| run | seed | duck steps | simulator steps | cooperative success | task success | box tipped | falls | timeouts | mean share of the box inside |",
         "|---|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        n = r["episodes"]
        L.append(f"| {r['kind']} | {r['seed'] or ''} | {r['plan_steps']:,} | {r['plan_steps'] // 3:,} | {rate(r['cooperative'], n)} | {r['task']}/{n} | "
                 f"{rate(r['box_tipped'], n)} | {r['fall']}/{n} | {r['timeout']}/{n} | {100 * r['final_overlap_mean']:.0f}% |")
    open(os.path.join(out_dir, "check_curve.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))
    return 0


if __name__ == "__main__":
    sys.exit(main())
