#!/usr/bin/env python3
"""Box design comparison: one table from the scripted-controller runs at N = 4 and 5 (both designs, both steer variants).

    /usr/bin/python3 scripts/rl/box_design_scripted_table.py      # no simulation; standard library only

Reads experiments/stage3-scaling/box-design/results/scripted-d{1,2}-{cart,toward}[-held]/results.json (made by
scripts/rl/run_scripted_baseline.py on the pod) and writes results/scripted_summary.md and .json. Every number is copied
from those files; nothing is recomputed here except the row layout.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RES = os.path.join(ROOT, "experiments/stage3-scaling/box-design/results")
STRAIGHT = "-15 to +15"


def rate(c):
    return f"{c['k']}/{c['n']} ({100 * c['rate']:.1f}%, {100 * max(0.0, c['ci'][0]):.1f} to {100 * c['ci'][1]:.1f})"


def med(m):
    return f"{100 * m['median']:.1f}% ({100 * m['lo']:.1f} to {100 * m['hi']:.1f}; n {m['n']})"


def load(name):
    p = os.path.join(RES, name, "results.json")
    return json.load(open(p)) if os.path.exists(p) else None


def main() -> int:
    rows, held_rows, out = [], [], {"all": [], "held": []}
    for design in ("1", "2"):
        for steer in ("cart", "toward"):
            doc = load(f"scripted-d{design}-{steer}")
            if doc:
                for n, blk in sorted(doc["n"].items()):
                    for noise in ("pooled", "clean", "L2"):
                        a = blk["all"][noise]["all"]
                        st = blk["all"][noise]["by_turn_needed"][STRAIGHT]
                        r = {"design": design, "steer": steer, "n": int(n), "noise": noise, "mass_kg": blk["env_box_mass"][0],
                             "step_limit": blk["env_max_steps"][0], "task": a["task"], "cooperative": a["cooperative"],
                             "centre": a["centre"], "falls": a["falls"], "tipped": a["tipped"], "timeouts": a["timeouts"],
                             "progress_median": a["progress_median"], "straight_task": st["task"], "straight_falls": st["falls"],
                             "straight_progress_median": st["progress_median"]}
                        out["all"].append(r)
                        rows.append(f"| {design} | {steer} | {n} | {r['mass_kg']:.2f} kg | {r['step_limit']} | {noise} | {rate(r['task'])} | "
                                    f"{rate(r['cooperative'])} | {rate(r['falls'])} | {r['tipped']['k']} | {rate(r['timeouts'])} | "
                                    f"{med(r['progress_median'])} | {med(r['straight_progress_median'])} |")
            hd = load(f"scripted-d{design}-{steer}-held")
            if hd:
                for n, blk in sorted(hd["n"].items()):
                    h = blk["held"]["clean"]
                    per = {k.upper(): {"task": v["task"]["k"], "falls": v["falls"]["k"], "progress_median": v["progress_median"]["median"]}
                           for k, v in sorted(h["per_held_duck"].items())}
                    r = {"design": design, "steer": steer, "n": int(n), "mass_kg": blk["env_box_mass"][0], "step_limit": blk["env_max_steps"][0],
                         "starts": h["starts"], "all_ducks_task": h["all_ducks_task"]["k"], "per_held_duck": per,
                         "starts_where_a_team_missing_one_duck_succeeds": h["starts_where_a_team_missing_one_duck_succeeds"]}
                    out["held"].append(r)
                    held_rows.append(f"| {design} | {steer} | {n} | {r['mass_kg']:.2f} kg | {r['step_limit']} | {r['all_ducks_task']}/{r['starts']} | "
                                     + ", ".join(f"{k} {v['task']}" for k, v in per.items()) + " | "
                                     + ", ".join(f"{k} {100 * v['progress_median']:.0f}%" for k, v in per.items()) + " | "
                                     + ", ".join(f"{k} {v['falls']}" for k, v in per.items()) + " | "
                                     f"{r['starts_where_a_team_missing_one_duck_succeeds']}/{r['starts']} |")
    md = ["# Scripted controller at N = 4 and 5, both box designs (collected from the per-run result files)", "",
          "Made by `scripts/rl/box_design_scripted_table.py` from the `scripted-d*/results.json` files in this folder. Design 1 is the "
          "current box (1.80 kg and 135 steps at N = 4, 2.70 kg and 198 steps at N = 5). Design 2 is 0.30 kg of box per duck with the step "
          "limit the rule gives from the measured speed. Check sets, 200 starts, run with clean and with L2 duck start noise (pooled = both, "
          "400 episodes over the same 200 starts). Rates carry 95% Wilson intervals; medians a 95% bootstrap interval. Straight pushes are "
          "starts with a turn needed from -15 to +15 degrees.", "",
          "## All ducks active", "",
          "| design | steer | N | mass | step limit | start noise | task success | cooperative success | falls | box tipped | timeouts | median progress | median progress, straight pushes |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|---|"] + rows + ["",
          "## One duck held still (clean starts, 200 per held duck)", "",
          "| design | steer | N | mass | step limit | all ducks: task success | task successes with each duck held | median progress with each duck held | falls with each duck held | starts where some team missing one duck succeeds |",
          "|---|---|---|---|---|---|---|---|---|---|"] + held_rows
    with open(os.path.join(RES, "scripted_summary.md"), "w") as f:
        f.write("\n".join(md) + "\n")
    json.dump(out, open(os.path.join(RES, "scripted_summary.json"), "w"), indent=1)
    print("\n".join(md))
    return 0


if __name__ == "__main__":
    sys.exit(main())
