#!/usr/bin/env python3
"""Box design comparison: how many clean test-set starts a team could reach at its open-loop speed within the step limit.

    scripts/rl.sh scripts/rl/box_design_reach.py        # no simulation; reads openloop.json and the clean test sets

A geometric count, not a run: a start counts as "within reach" when its entry distance (how far the box has to travel
to enter the target, `target_entry_m` as scaling_setup computes it) is at most speed x step limit, with the speed measured open loop
(every duck full speed ahead, no steering; experiments/stage3-scaling/box-design/results/openloop.json). It is given
for the full team and for the fastest team missing one duck, for each design and step limit. It ignores turning, so
it is an upper bound on what straight pushing can reach. Writes results/missing_one_reach.json and .md.
"""
from __future__ import annotations

import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "rl")]
os.chdir(ROOT)

import scaling_setup as S  # noqa: E402

RES = "experiments/stage3-scaling/box-design/results"


def within(entries: list, speed_m_step: float, limit: int) -> int:
    return sum(e <= speed_m_step * limit + 1e-12 for e in entries)


def main() -> int:
    ol = S.read_json(f"{RES}/openloop.json")
    rows = []
    for s in ol["summary"]:
        n = s["n"]
        if n < 2:
            continue
        doc = S.read_json(S.SETS["clean"].format(n=n))
        cfg = S.load_stage(S.CFG[n])[1]                    # entry distance as scaling_setup.entry_distances computes it
        tg = dict(cfg["layouts"][cfg["env"]["layout"]]["target"])
        entries = [float(S.target_entry_m(st, tg, cfg["target"]["size"])) for st in doc["starts"]]
        limits = [("formula", s["step_limit_formula"])]
        if s["design"] == "design1":
            limits.insert(0, ("config", s["step_limit_config"]))
        for kind, limit in limits:
            rows.append({"n": n, "design": s["design"], "mass_kg": s["mass_kg"], "step_limit": limit, "step_limit_from": kind,
                         "starts": len(entries), "speed_all_m_step": s["speed_all_m_step"],
                         "speed_missing_one_m_step": s["speed_missing_one_m_step"],
                         "missing_one_mode": s["missing_one_fastest_mode"],
                         "all_reach_m": round(s["speed_all_m_step"] * limit, 4),
                         "missing_one_reach_m": round(s["speed_missing_one_m_step"] * limit, 4),
                         "starts_within_reach_all": within(entries, s["speed_all_m_step"], limit),
                         "starts_within_reach_missing_one": within(entries, s["speed_missing_one_m_step"], limit)})
    out = {"what": __doc__.strip().split("\n\n")[1].replace("\n", " "), "openloop_tag": ol["tag"], "rows": rows}
    S.write_json(f"{RES}/missing_one_reach.json", out)
    md = ["# Starts within straight-line reach at open-loop speed (a geometric count, not a run)", "", out["what"], "",
          "| N | design | mass | step limit | full team covers | starts within reach, full team | fastest team missing one covers | starts within reach, missing one |",
          "|---|---|---|---|---|---|---|---|"]
    for r in rows:
        md.append(f"| {r['n']} | {r['design'][-1]} | {r['mass_kg']:.2f} kg | {r['step_limit']} ({r['step_limit_from']}) | {r['all_reach_m']:.3f} m | "
                  f"{r['starts_within_reach_all']}/{r['starts']} | {r['missing_one_reach_m']:.3f} m (duck {r['missing_one_mode'][-1].upper()} held) | "
                  f"{r['starts_within_reach_missing_one']}/{r['starts']} |")
    with open(S.rp(f"{RES}/missing_one_reach.md"), "w") as f:
        f.write("\n".join(md) + "\n")
    print("\n".join(md))
    return 0


if __name__ == "__main__":
    sys.exit(main())
